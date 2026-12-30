"""Command line interface: ``dronemap <command> --help``."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from pyogrio.errors import DataSourceError

from . import __version__


def _frac(v: str) -> float:
    x = float(v)
    return x / 100.0 if x > 1 else x


def _floats(v: str) -> list[float]:
    return [float(s) for s in v.split(",") if s.strip()]


def _print_findings(findings) -> None:
    for f in findings:
        print(f"[{f.level:<5}] {f.code:<14} {f.message}")


def _scheme(args):
    from .schema import load_scheme

    return load_scheme(getattr(args, "classes", None))


def _cfg(args):
    from .classify import Config

    return Config(
        work_res=args.work_res, segment_m2=args.segment_m2, compactness=args.compactness, mmu_m2=args.mmu,
        min_purity=args.min_purity, review_conf=args.review_conf, n_trees=args.trees, seed=args.seed,
    )


# --------------------------------------------------------------------------- commands

def cmd_plan(args) -> int:
    from . import planner
    from .camera import get_profile

    cam = get_profile(args.camera)
    if args.table:
        agls = _floats(args.agl)
        rows = planner.quick_table(cam, args.area_ha, agls, args.front, args.side, args.vmax, battery_min=args.battery_min)
        print(planner.format_table(rows, cam, args.area_ha, args.front, args.side))
        return 0
    if not args.aoi:
        print("error: give --aoi <polygon file> or use --table --area-ha N", file=sys.stderr)
        return 2
    agl = _floats(args.agl)[0]
    plan = planner.plan_mission(
        args.aoi, cam, agl, args.front, args.side, out_dir=args.out, heading_deg=args.heading, buffer_m=args.buffer,
        vmax_mps=args.vmax, interval_s=args.interval, battery_min=args.battery_min,
    )
    print(planner.format_plan(plan))
    print(f"\nGeoJSON written to {args.out}/ (flight_lines, photo_points, aoi_buffered): open in QGIS to check before flying.")
    return 0


def cmd_check_images(args) -> int:
    import geopandas as gpd

    from . import images
    from .camera import get_profile

    cam = get_profile(args.camera)
    df = images.scan_folder(args.folder)
    aoi = gpd.read_file(args.aoi) if args.aoi else None
    findings, summary, df, foot, cov = images.analyse(df, cam, aoi, args.expected, args.agl, args.gap)
    print(images.format_report(findings, summary))
    if args.out:
        written = images.write_outputs(args.out, findings, summary, df, foot, cov)
        print("\nWritten: " + ", ".join(p.name for p in written))
    return 1 if any(f.level == "ERROR" for f in findings) else 0


def cmd_gcp_check(args) -> int:
    from .gcp import check_gcp_file

    findings, stats = check_gcp_file(args.file, args.images)
    print(f"{stats.get('n_gcps', 0)} GCPs, {stats.get('n_observations', 0)} observations")
    _print_findings(findings)
    return 1 if any(f.level == "ERROR" for f in findings) else 0


def cmd_odm_cmd(args) -> int:
    from . import odm

    extra = args.extra.split() if args.extra else []
    if args.list:
        for k, v in odm.PRESETS.items():
            print(f"{k:<9} {v['description']}\n          {' '.join(odm.build_args(k))}")
        return 0
    if args.webodm:
        print(f"WebODM task options for preset '{args.preset}':")
        for name, val in odm.webodm_options(args.preset, extra, not args.no_rolling_shutter):
            print(f"  {name} = {val}")
        return 0
    cmd = odm.docker_command(args.project, args.preset, args.image, extra, not args.no_rolling_shutter)
    print(odm.render(cmd))
    return 0


def cmd_classes(args) -> int:
    from . import schema

    sc = _scheme(args)
    if args.qml:
        Path(args.qml).write_text(schema.qml_style(sc), encoding="utf-8")
        print(f"QGIS style written to {args.qml} (load via Layer Properties > Style > Load Style)")
    elif args.markdown:
        print(schema.scheme_markdown(sc))
    else:
        print(schema.scheme_table(sc))
    return 0


def cmd_classify(args) -> int:
    from . import classify

    sc = _scheme(args)
    s = classify.run(args.ortho, args.training, args.out, args.dsm, args.dtm, sc, _cfg(args), output=args.output)
    print()
    print(classify.class_table(s, sc))
    print(f"\n{s['n_polygons']} polygons, {s['n_todo']} flagged 'todo' (confidence < {s['config']['review_conf']}).")
    print(f"Open {s['output']} in QGIS and review in order of the 'prio' field (see docs: Office > Human review).")
    return 0


def cmd_retrain(args) -> int:
    from . import classify

    sc = _scheme(args)
    s = classify.run(args.ortho, args.training, args.out, args.dsm, args.dtm, sc, _cfg(args), previous=args.previous, output=args.output)
    print()
    print(classify.class_table(s, sc))
    print(f"\n{s['n_locked_kept']} reviewed polygons kept unchanged; {s['n_polygons']} polygons in total, {s['n_todo']} flagged 'todo'.")
    return 0


def cmd_review_stats(args) -> int:
    from .review import format_review_stats, review_stats

    s = review_stats(args.file, _scheme(args))
    print(format_review_stats(s))
    return 0


def cmd_finalize(args) -> int:
    from .review import finalize, format_finalize

    try:
        s = finalize(args.file, args.out, _scheme(args), args.mmu, args.enforce_mmu, args.allow_unknown, args.survey, args.date)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(format_finalize(s))
    return 0


def cmd_sample(args) -> int:
    from .validate import draw_sample

    d = draw_sample(args.file, args.out, _scheme(args), args.n, args.min_per_class, args.edge_buffer, args.seed, args.layer)
    print(f"{d['n_total']} validation points written to {args.out}/")
    print("  validation_points.gpkg / validation_points_wgs84.csv : give these to the person who labels (no map class inside)")
    print("  validation_key.csv, validation_design.json           : keep these for `dronemap validate`")
    print("Points per map class: " + ", ".join(f"{k}: {v}" for k, v in d["n_per_class"].items()))
    for w in d["warnings"]:
        print(f"warning: {w}")
    return 0


def cmd_validate(args) -> int:
    from .validate import assess, format_assessment, write_assessment

    est = assess(args.key, args.reference, args.design, _scheme(args))
    print(format_assessment(est))
    if args.out:
        files = write_assessment(est, args.out)
        print("\nWritten: " + ", ".join(p.name for p in files))
    return 0


def cmd_demo(args) -> int:
    from .demo import run_demo

    return run_demo(args.out, args.seed)


# --------------------------------------------------------------------------- parser

def _add_class_opt(p):
    p.add_argument("--classes", help="class scheme YAML (default: built-in 9-class scheme)")


def _add_cls_opts(p):
    p.add_argument("--ortho", required=True, help="orthophoto GeoTIFF in a projected CRS")
    p.add_argument("--training", required=True, help="training polygons (GPKG/SHP/GeoJSON) with an integer class_id field")
    p.add_argument("--out", required=True, help="output folder")
    p.add_argument("--dsm", help="DSM GeoTIFF (enables height features)")
    p.add_argument("--dtm", help="DTM GeoTIFF (from ODM --dtm or an external LiDAR DTM)")
    p.add_argument("--output", help="output GeoPackage (default: <out>/lulc_v1.gpkg)")
    p.add_argument("--work-res", type=float, default=0.10, help="analysis resolution in m/pixel [0.10]")
    p.add_argument("--segment-m2", type=float, default=3.0, help="target segment size in m2 [3]")
    p.add_argument("--compactness", type=float, default=10.0, help="SLIC compactness [10]")
    p.add_argument("--mmu", type=float, default=25.0, help="minimum mapping unit in m2 for automatic polygons [25]")
    p.add_argument("--min-purity", type=float, default=0.7, help="training segment purity [0.7]")
    p.add_argument("--review-conf", type=float, default=0.7, help="flag polygons below this confidence as 'todo' [0.7]")
    p.add_argument("--trees", type=int, default=300, help="Random Forest trees [300]")
    p.add_argument("--seed", type=int, default=0)
    _add_class_opt(p)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="dronemap", description="Drone mapping toolkit: flight planning, image QA, ODM presets, LULC classification with human review, accuracy assessment.")
    ap.add_argument("--version", action="version", version=f"dronemap {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("plan", help="mission parameters (GSD, speed, interval, batteries) and flight lines for an area")
    p.add_argument("--aoi", help="area of interest polygon (GeoJSON/GPKG/SHP)")
    p.add_argument("--table", action="store_true", help="print a rough comparison table for a square area instead")
    p.add_argument("--area-ha", type=float, default=10.0, help="area for --table [10]")
    p.add_argument("--agl", default="60", help="height above ground in m; comma list with --table [60]")
    p.add_argument("--camera", default="mini5pro-50mp")
    p.add_argument("--front", type=_frac, default=0.80, help="front overlap, 0.8 or 80 [0.8]")
    p.add_argument("--side", type=_frac, default=0.70, help="side overlap [0.7]")
    p.add_argument("--heading", type=float, help="flight line bearing in degrees (default: along the longest side)")
    p.add_argument("--buffer", type=float, help="extend the area by this many m (default: one line spacing)")
    p.add_argument("--vmax", type=float, default=8.0, help="maximum ground speed m/s [8]")
    p.add_argument("--interval", type=float, help="force a camera interval in s")
    p.add_argument("--battery-min", type=float, default=15.0, help="usable flight minutes per battery [15]")
    p.add_argument("--out", default="plan_out")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("check-images", help="post-flight QA of a photo folder: count, GPS, gimbal, missed shots, coverage")
    p.add_argument("folder")
    p.add_argument("--camera", default="mini5pro-50mp")
    p.add_argument("--aoi", help="area of interest, to find coverage gaps inside it")
    p.add_argument("--expected", type=int, help="photo count from the plan")
    p.add_argument("--agl", type=float, help="flight height if not in the image metadata")
    p.add_argument("--gap", type=float, default=120.0, help="seconds without photos that start a new flight [120]")
    p.add_argument("--out", help="write CSV/GeoJSON/GeoTIFF QA products here")
    p.set_defaults(func=cmd_check_images)

    p = sub.add_parser("gcp-check", help="validate an ODM gcp_list.txt")
    p.add_argument("file")
    p.add_argument("--images", help="folder with the images referenced by the file")
    p.set_defaults(func=cmd_gcp_check)

    p = sub.add_parser("odm-cmd", help="print the ODM docker command (or WebODM options) for a preset")
    p.add_argument("project", nargs="?", default="project", help="project folder that contains images/")
    p.add_argument("--preset", default="standard", choices=["preview", "standard", "high"])
    p.add_argument("--image", default="opendronemap/odm:3.6.2")
    p.add_argument("--extra", help='extra ODM options, e.g. "--gcp gcp_list.txt"')
    p.add_argument("--no-rolling-shutter", action="store_true")
    p.add_argument("--webodm", action="store_true", help="list the options to enter in WebODM instead")
    p.add_argument("--list", action="store_true", help="list presets")
    p.set_defaults(func=cmd_odm_cmd)

    p = sub.add_parser("classes", help="show the class scheme; export a QGIS style")
    _add_class_opt(p)
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--qml", help="write a QGIS style file here")
    p.set_defaults(func=cmd_classes)

    p = sub.add_parser("classify", help="automatic object-based classification -> reviewable GeoPackage")
    _add_cls_opts(p)
    p.set_defaults(func=cmd_classify)

    p = sub.add_parser("retrain", help="re-classify after human review; reviewed polygons stay fixed")
    _add_cls_opts(p)
    p.add_argument("--previous", required=True, help="the reviewed GeoPackage (never overwritten)")
    p.set_defaults(func=cmd_retrain)

    p = sub.add_parser("review-stats", help="how much has been reviewed and corrected; checks for editing mistakes")
    p.add_argument("file")
    _add_class_opt(p)
    p.set_defaults(func=cmd_review_stats)

    p = sub.add_parser("finalize", help="reviewed working file -> final LULC polygon product")
    p.add_argument("file")
    p.add_argument("--out", required=True, help=".gpkg, .geojson or .shp")
    p.add_argument("--mmu", type=float, default=25.0)
    p.add_argument("--enforce-mmu", action="store_true", help="merge polygons below the MMU into their neighbour")
    p.add_argument("--allow-unknown", action="store_true", help="accept class 99 polygons")
    p.add_argument("--survey", default="", help="survey name written to the attribute table")
    p.add_argument("--date", default="", help="survey date written to the attribute table")
    _add_class_opt(p)
    p.set_defaults(func=cmd_finalize)

    p = sub.add_parser("sample", help="draw blind stratified validation points from the final map")
    p.add_argument("file")
    p.add_argument("--out", required=True)
    p.add_argument("--n", type=int, default=300, help="total sample size [300]")
    p.add_argument("--min-per-class", type=int, default=30)
    p.add_argument("--edge-buffer", type=float, default=0.0, help="keep points this far (m) from polygon edges")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--layer")
    _add_class_opt(p)
    p.set_defaults(func=cmd_sample)

    p = sub.add_parser("validate", help="area-weighted accuracy (Olofsson et al. 2014) from labelled validation points")
    p.add_argument("--key", required=True, help="validation_key.csv")
    p.add_argument("--reference", required=True, help="CSV or GPKG with point_id and ref_class")
    p.add_argument("--design", required=True, help="validation_design.json")
    p.add_argument("--out")
    _add_class_opt(p)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("demo", help="run the whole workflow on synthetic data (no drone needed)")
    p.add_argument("--out", default="demo_out")
    p.add_argument("--seed", type=int, default=42)
    p.set_defaults(func=cmd_demo)
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # never crash on a console that cannot show a character
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except (ValueError, FileNotFoundError, MemoryError, DataSourceError) as e:
        if os.environ.get("DRONEMAP_DEBUG"):
            raise
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
