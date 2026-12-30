"""Review bookkeeping and the final product: statistics on human corrections, dissolve, MMU, attributes."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .classify import LAYER, REVIEW_STATES
from .schema import ClassScheme, embed_style_in_gpkg

FINAL_LAYER = "lulc_final"
REQUIRED = ("poly_id", "class_auto", "class_final", "review", "area_m2")


def read_lulc(path: str | Path) -> gpd.GeoDataFrame:
    gdf = gpd.read_file(path, layer=LAYER)
    missing = [c for c in REQUIRED if c not in gdf.columns]
    if missing:
        raise ValueError(f"{path} is not a dronemap working file: missing fields {missing}")
    return gdf


def check_lulc(gdf: gpd.GeoDataFrame, scheme: ClassScheme) -> list[str]:
    """Problems a human may have introduced while editing in QGIS."""
    issues = []
    bad_cls = sorted(set(gdf["class_final"].dropna().astype(int)) - set(scheme.ids))
    if bad_cls:
        issues.append(f"class_final contains ids that are not in the class scheme: {bad_cls}")
    if gdf["class_final"].isna().any():
        issues.append(f"{int(gdf['class_final'].isna().sum())} polygon(s) have an empty class_final")
    bad_rev = sorted(set(gdf["review"].dropna()) - set(REVIEW_STATES))
    if bad_rev:
        issues.append(f"review contains unknown values: {bad_rev} (allowed: {', '.join(REVIEW_STATES)})")
    n_unknown = int((gdf["class_final"] == scheme.unknown_id).sum())
    if n_unknown:
        issues.append(f"{n_unknown} polygon(s) are still class {scheme.unknown_id} (unknown)")
    n_invalid = int((~gdf.geometry.is_valid).sum())
    if n_invalid:
        issues.append(f"{n_invalid} polygon(s) have invalid geometry (will be repaired on finalize)")
    if gdf.geometry.is_empty.any() or gdf.geometry.isna().any():
        issues.append("empty geometries present")
    return issues


def review_stats(path: str | Path, scheme: ClassScheme) -> dict:
    gdf = read_lulc(path)
    total = float(gdf["area_m2"].sum())
    by_state = {}
    for s in REVIEW_STATES:
        m = gdf["review"] == s
        by_state[s] = {"polygons": int(m.sum()), "area_ha": float(gdf.loc[m, "area_m2"].sum() / 1e4), "area_pct": float(gdf.loc[m, "area_m2"].sum() / total * 100) if total else 0.0}
    human = gdf["review"].isin(["ok", "changed"])
    changed = gdf["class_final"] != gdf["class_auto"]
    trans = (
        gdf[changed].groupby(["class_auto", "class_final"])["area_m2"].agg(["count", "sum"]).reset_index().sort_values("sum", ascending=False)
    )
    names = scheme.name_map()
    transitions = [
        {"from": names.get(int(r.class_auto), str(r.class_auto)), "to": names.get(int(r.class_final), str(r.class_final)), "polygons": int(r["count"]), "area_ha": float(r["sum"] / 1e4)}
        for _, r in trans.iterrows()
    ]
    return {
        "file": str(path),
        "polygons": int(len(gdf)),
        "area_ha": total / 1e4,
        "by_state": by_state,
        "reviewed_area_pct": float(gdf.loc[human, "area_m2"].sum() / total * 100) if total else 0.0,
        "corrected_area_pct": float(gdf.loc[changed, "area_m2"].sum() / total * 100) if total else 0.0,
        "correction_rate_of_reviewed_pct": float(changed[human].mean() * 100) if human.any() else None,
        "transitions": transitions,
        "issues": check_lulc(gdf, scheme),
    }


def format_review_stats(s: dict) -> str:
    lines = [f"{s['file']}: {s['polygons']} polygons, {s['area_ha']:.2f} ha", "", f"{'review state':<14}{'polygons':>9}{'area ha':>10}{'area %':>8}"]
    for k, v in s["by_state"].items():
        lines.append(f"{k:<14}{v['polygons']:>9}{v['area_ha']:>10.2f}{v['area_pct']:>7.1f}%")
    lines.append("")
    lines.append(f"Area reviewed by a human (ok + changed): {s['reviewed_area_pct']:.1f} %")
    lines.append(f"Area whose class was corrected         : {s['corrected_area_pct']:.1f} %")
    if s["correction_rate_of_reviewed_pct"] is not None:
        lines.append(f"Corrected share of reviewed polygons   : {s['correction_rate_of_reviewed_pct']:.0f} % (biased: reviewers start with the least certain polygons)")
    if s["transitions"]:
        lines.append("")
        lines.append("Corrections (auto -> final):")
        for t in s["transitions"][:10]:
            lines.append(f"  {t['from']} -> {t['to']}: {t['polygons']} polygons, {t['area_ha']:.2f} ha")
    if s["issues"]:
        lines.append("")
        lines.append("Issues to fix before finalize:")
        lines.extend(f"  - {i}" for i in s["issues"])
    return "\n".join(lines)


# --------------------------------------------------------------------------- finalize

def _components(geoms: np.ndarray, classes: np.ndarray) -> np.ndarray:
    """Component id per polygon: polygons of the same class that share a boundary get the same id."""
    n = len(geoms)
    tree = shapely.STRtree(geoms)
    left, right = tree.query(geoms, predicate="intersects")
    keep = left < right
    left, right = left[keep], right[keep]
    same = classes[left] == classes[right]
    left, right = left[same], right[same]
    shared = shapely.length(shapely.intersection(geoms[left], geoms[right]))
    left, right = left[shared > 1e-9], right[shared > 1e-9]
    graph = coo_matrix((np.ones(len(left)), (left, right)), shape=(n, n))
    return connected_components(graph, directed=False)[1]


def _merge(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    comp = _components(gdf.geometry.to_numpy(), gdf["class_id"].to_numpy())
    agg = gdf.assign(_comp=comp).groupby("_comp").agg(
        class_id=("class_id", "first"), a_conf=("a_conf", "sum"), a_human=("a_human", "sum"), n_src=("n_src", "sum"),
    )
    geoms = gdf.geometry.groupby(comp).apply(lambda s: shapely.union_all(s.to_numpy()))
    out = gpd.GeoDataFrame(agg, geometry=geoms.loc[agg.index].to_numpy(), crs=gdf.crs)
    out["area_m2"] = out.geometry.area
    return out.reset_index(drop=True)


def _absorb_small(gdf: gpd.GeoDataFrame, mmu_m2: float) -> gpd.GeoDataFrame:
    """Give polygons below the MMU the class of the neighbour with which they share the longest boundary."""
    for _ in range(6):
        small = np.flatnonzero(gdf["area_m2"].to_numpy() < mmu_m2)
        if len(small) == 0:
            break
        geoms = gdf.geometry.to_numpy()
        tree = shapely.STRtree(geoms)
        classes = gdf["class_id"].to_numpy().copy()
        changed = False
        for i in small[np.argsort(gdf["area_m2"].to_numpy()[small])]:
            cand = [j for j in tree.query(geoms[i], predicate="intersects") if j != i and classes[j] != classes[i]]
            if not cand:
                continue
            lengths = [shapely.length(shapely.intersection(geoms[i], geoms[j])) for j in cand]
            if max(lengths) > 0:
                classes[i] = classes[cand[int(np.argmax(lengths))]]
                changed = True
        if not changed:
            break
        gdf = _merge(gdf.assign(class_id=classes))
    return gdf


def finalize(
    path: str | Path,
    out_path: str | Path,
    scheme: ClassScheme,
    mmu_m2: float = 25.0,
    enforce_mmu: bool = False,
    allow_unknown: bool = False,
    survey: str = "",
    date: str = "",
) -> dict:
    """Turn the reviewed working file into the deliverable LULC polygon layer."""
    gdf = read_lulc(path)
    issues = [i for i in check_lulc(gdf, scheme) if "invalid geometry" not in i]
    if (gdf["class_final"] == scheme.unknown_id).any() and allow_unknown:
        issues = [i for i in issues if "unknown)" not in i]
    if issues:
        raise ValueError("Cannot finalize:\n  - " + "\n  - ".join(issues) + "\nFix these in QGIS (or use --allow-unknown) and run again.")
    if not gdf.crs or not gdf.crs.is_projected:
        raise ValueError("The working file needs a projected CRS (metres).")
    gdf["geometry"] = shapely.make_valid(gdf.geometry.to_numpy())
    gdf = gdf[gdf.geometry.area > 0].copy()
    area = gdf.geometry.area
    human = gdf["review"].isin(["ok", "changed"]) | (gdf["class_final"] != gdf["class_auto"])
    work = gpd.GeoDataFrame(
        {
            "class_id": gdf["class_final"].astype(int).to_numpy(),
            "a_conf": (gdf["conf"].fillna(0) * area).to_numpy() if "conf" in gdf else 0.0,
            "a_human": (area * human).to_numpy(),
            "n_src": 1,
        },
        geometry=gdf.geometry.to_numpy(), crs=gdf.crs,
    )
    work["area_m2"] = work.geometry.area
    n_before = len(work)
    merged = _merge(work)
    n_small_before = int((merged["area_m2"] < mmu_m2).sum())
    if enforce_mmu:
        merged = _absorb_small(merged, mmu_m2)
    n_small_after = int((merged["area_m2"] < mmu_m2).sum())

    cls = {c.id: c for c in scheme.classes}
    out = gpd.GeoDataFrame(
        {
            "class_id": merged["class_id"].astype(int),
            "class_key": merged["class_id"].map(lambda i: cls[i].key),
            "class_name": merged["class_id"].map(lambda i: cls[i].name),
            "clc": merged["class_id"].map(lambda i: cls[i].clc),
            "eunis": merged["class_id"].map(lambda i: cls[i].eunis),
            "area_m2": merged["area_m2"].round(2),
            "area_ha": (merged["area_m2"] / 1e4).round(4),
            "conf": (merged["a_conf"] / merged["area_m2"].where(merged["area_m2"] > 0, 1)).round(3),
            "human_pct": (merged["a_human"] / merged["area_m2"].where(merged["area_m2"] > 0, 1) * 100).clip(0, 100).round(1),
            "n_src": merged["n_src"].astype(int),
            "survey": survey,
            "date": date,
        },
        geometry=merged.geometry.to_numpy(), crs=gdf.crs,
    ).sort_values("area_m2", ascending=False).reset_index(drop=True)
    out.insert(0, "id", np.arange(1, len(out) + 1))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()
    suffix = out_path.suffix.lower()
    if suffix == ".gpkg":
        out.to_file(out_path, layer=FINAL_LAYER, driver="GPKG", engine="pyogrio")
        embed_style_in_gpkg(out_path, FINAL_LAYER, scheme, field="class_id")
    elif suffix == ".geojson":
        out.to_crs(4326).to_file(out_path, driver="GeoJSON")
    elif suffix == ".shp":
        out.to_file(out_path, driver="ESRI Shapefile")
    else:
        raise ValueError("Use .gpkg, .geojson or .shp for the output file.")
    by_class = out.groupby("class_id").agg(polygons=("id", "count"), area_ha=("area_ha", "sum")).reset_index()
    by_class["share_pct"] = by_class["area_ha"] / by_class["area_ha"].sum() * 100
    by_class.insert(1, "class_name", by_class["class_id"].map(lambda i: cls[i].name))
    by_class.round(3).to_csv(out_path.with_name(out_path.stem + "_class_areas.csv"), index=False)
    summary = {
        "output": str(out_path),
        "polygons_in": int(n_before),
        "polygons_out": int(len(out)),
        "area_ha": float(out["area_ha"].sum()),
        "human_reviewed_area_pct": float((out["human_pct"] * out["area_m2"]).sum() / out["area_m2"].sum()) if len(out) else 0.0,
        "polygons_below_mmu_before": n_small_before,
        "polygons_below_mmu_after": n_small_after,
        "mmu_m2": mmu_m2,
        "classes": by_class.to_dict(orient="records"),
    }
    out_path.with_name(out_path.stem + "_meta.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def format_finalize(s: dict) -> str:
    lines = [
        f"Wrote {s['output']}",
        f"  {s['polygons_in']} working polygons merged into {s['polygons_out']} final polygons, {s['area_ha']:.2f} ha",
        f"  area covered by human-reviewed polygons: {s['human_reviewed_area_pct']:.0f} %",
        f"  polygons below the {s['mmu_m2']:g} m2 minimum mapping unit: {s['polygons_below_mmu_before']} before, {s['polygons_below_mmu_after']} after",
        "",
        f"{'id':>3}  {'class':<36}{'polygons':>9}{'area ha':>9}{'share':>8}",
    ]
    for r in s["classes"]:
        lines.append(f"{r['class_id']:>3}  {r['class_name']:<36}{r['polygons']:>9}{r['area_ha']:>9.2f}{r['share_pct']:>7.1f}%")
    return "\n".join(lines)
