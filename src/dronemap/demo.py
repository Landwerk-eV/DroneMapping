"""End-to-end demonstration on synthetic data: ``dronemap demo``.

Nothing here touches real imagery. It exists so that the toolchain, the documentation examples and the
tests can be run without a drone, and so people can try the review and validation steps before a real survey.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

import geopandas as gpd
import rasterio
from shapely.geometry import box

from . import classify, images, planner, review, synthetic, validate
from .camera import get_profile
from .schema import load_scheme


def _h(n: int, title: str) -> None:
    print(f"\n{'=' * 78}\n{n}. {title}\n{'=' * 78}")


def run_demo(out_dir: str | Path = "demo_out", seed: int = 42) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scheme = load_scheme()
    print("SYNTHETIC DEMO: all data below is computer-generated. It shows what each step does and how the outputs look;")
    print("the accuracy figures say nothing about real drone data.")

    _h(1, "Make a synthetic 200 x 150 m site (orthophoto, DSM, DTM, truth, training polygons)")
    p = synthetic.make_scene(out / "scene", size_m=(200, 150), seed=seed, scheme=scheme)
    print("written: " + ", ".join(f"{k}={v.name}" for k, v in p.items()))

    _h(2, "Plan the flight (Mini 5 Pro, 50 MP, 60 m AGL, 80 % / 70 % overlap)")
    cam = get_profile("mini5pro-50mp")
    with rasterio.open(p["truth"]) as src:
        b, crs = src.bounds, src.crs
    x0, y0 = b.left, b.bottom
    aoi = gpd.GeoDataFrame({"name": ["demo site"]}, geometry=[box(b.left, b.bottom, b.right, b.top)], crs=crs)
    aoi_path = out / "aoi.geojson"
    aoi.to_crs(4326).to_file(aoi_path, driver="GeoJSON")
    plan = planner.plan_mission(aoi_path, cam, 60.0, 0.80, 0.70, out_dir=out / "plan")
    print(planner.format_plan(plan))

    _h(3, "Check the photos after the flight (fake photos; 3 shots deliberately missing)")
    tiny = dataclasses.replace(cam, name="tiny-demo", image_width_px=80, image_height_px=60)
    photos = synthetic.make_survey_photos(
        out / "photos", tiny, 60.0, 0.8, 0.7, size_m=(200 + 2 * plan.buffer_m, 150 + 2 * plan.buffer_m),
        center_utm=(x0 + 100, y0 + 75), skip=(12, 13, 40),
    )
    df = images.scan_folder(out / "photos")
    findings, summary, df, foot, cov = images.analyse(df, tiny, aoi, expected_photos=plan.n_photos)
    print(images.format_report(findings, summary))
    print("(The demo photos are 80 x 60 px stand-ins, so the GSD printed above is meaningless; the checks are real.)")

    _h(4, "Classify automatically (object-based, Random Forest) -> reviewable GeoPackage")
    s1 = classify.run(p["ortho"], p["training"], out / "classify", dsm=p["dsm"], dtm=p["dtm"], scheme=scheme)
    v1 = Path(s1["output"])
    print(classify.class_table(s1, scheme))
    acc1 = synthetic.truth_agreement(v1, p["truth"])
    print(f"\n{s1['n_polygons']} polygons, {s1['n_todo']} flagged 'todo' for review (confidence < {s1['config']['review_conf']}).")
    print(f"Pixel agreement with the hidden truth (only possible on synthetic data): {acc1*100:.1f} %")

    _h(5, "Human review (simulated): work through the polygons in priority order")
    n_rev = 15
    r = synthetic.simulate_review(v1, p["truth"], n_rev, scheme=scheme)
    print(f"simulated reviewer looked at the 'todo' polygons and the highest-priority ones: {r['reviewed']} polygons, {r['confirmed']} confirmed, {r['corrected']} corrected")
    print(review.format_review_stats(review.review_stats(v1, scheme)))

    _h(6, "Retrain: reviewed polygons stay fixed and become extra training data")
    s2 = classify.run(p["ortho"], p["training"], out / "classify", dsm=p["dsm"], dtm=p["dtm"], scheme=scheme, previous=v1)
    v2 = Path(s2["output"])
    print(f"\n{s2['n_locked_kept']} reviewed polygons kept; {s2['n_polygons']} polygons, {s2['n_todo']} flagged 'todo'.")
    print(f"Pixel agreement with the hidden truth: {acc1*100:.1f} % (v1 before review) -> {synthetic.truth_agreement(v2, p['truth'])*100:.1f} % (v2)")

    _h(7, "Finalise: merge neighbours of the same class, enforce the 25 m2 minimum mapping unit, add attributes")
    final = out / "lulc_final.gpkg"
    sf = review.finalize(v2, final, scheme, mmu_m2=25.0, enforce_mmu=True, allow_unknown=True, survey="demo", date="2026-06-12")
    print(review.format_finalize(sf))

    _h(8, "Validate: blind stratified sample, reference labels, area-weighted accuracy")
    d = validate.draw_sample(final, out / "validation", scheme, n_total=300, min_per_class=30, seed=1)
    print(f"{d['n_total']} points drawn; points per map class: " + ", ".join(f"{k}: {v}" for k, v in d["n_per_class"].items()))
    ref = synthetic.label_points_from_truth(out / "validation" / "validation_points.gpkg", p["truth"], out / "validation" / "reference_labels.csv", error_rate=0.03, seed=3)
    est = validate.assess(out / "validation" / "validation_key.csv", ref, out / "validation" / "validation_design.json", scheme)
    print("(reference labels here = truth with 3 % random interpretation errors)\n")
    print(validate.format_assessment(est))
    validate.write_assessment(est, out / "validation")
    acc = synthetic.truth_agreement(final, p["truth"], field="class_id", layer="lulc_final")
    print(f"\nFor comparison (only possible on synthetic data): pixel agreement of the final map with the hidden truth = {acc*100:.1f} %")
    print(f"\nAll outputs are in {out}/ . Open {final.name} and the working files in QGIS to look at them.")
    return 0
