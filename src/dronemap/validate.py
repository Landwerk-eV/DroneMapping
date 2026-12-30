"""Independent accuracy assessment: blind stratified sampling and area-weighted accuracy estimators.

Estimators follow Olofsson et al. (2014), "Good practices for estimating area and assessing accuracy
of land change", Remote Sensing of Environment 148, 42-57 (stratified random sampling, strata =
map classes). The class areas used as weights must come from the same map that was sampled.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from .schema import ClassScheme

Z95 = 1.96


# --------------------------------------------------------------------------- sampling

def allocate(areas: dict[int, float], n_total: int, min_per_class: int = 30) -> dict[int, int]:
    """Sample sizes per map class: proportional to area, but never fewer than ``min_per_class``.

    Rare classes are over-sampled so that their user's accuracy has a usable confidence interval.
    The total can exceed ``n_total`` when many rare classes exist.
    """
    classes = [c for c, a in areas.items() if a > 0]
    alloc: dict[int, int] = {}
    remaining, budget = set(classes), float(n_total)
    while remaining and budget > 0:
        tot = sum(areas[c] for c in remaining)
        low = [c for c in remaining if budget * areas[c] / tot < min_per_class]
        if not low:
            break
        for c in low:
            alloc[c] = min_per_class
            remaining.discard(c)
            budget -= min_per_class
    if remaining:
        tot = sum(areas[c] for c in remaining)
        for c in remaining:
            alloc[c] = max(2, int(round(max(budget, 0) * areas[c] / tot)))
    return {int(c): int(alloc[c]) for c in sorted(alloc)}


def draw_sample(
    final_path: str | Path,
    out_dir: str | Path,
    scheme: ClassScheme,
    n_total: int = 300,
    min_per_class: int = 30,
    edge_buffer_m: float = 0.0,
    seed: int = 1,
    layer: str | None = None,
) -> dict:
    """Draw a stratified random sample from the final map and write the blind reference-labelling files."""
    gdf = gpd.read_file(final_path, layer=layer)
    cid = "class_id" if "class_id" in gdf.columns else "class_final"
    if cid not in gdf.columns:
        raise ValueError("The map needs a class_id (final product) or class_final (working file) field.")
    if gdf.crs is None or not gdf.crs.is_projected:
        raise ValueError("The map needs a projected CRS (metres).")
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
    gdf["_area"] = gdf.geometry.area
    areas = {int(k): float(v) for k, v in gdf.groupby(cid)["_area"].sum().items() if int(k) != scheme.nodata_id}
    alloc = allocate(areas, n_total, min_per_class)
    rng = np.random.default_rng(seed)
    rows, warnings = [], []
    for c, n in alloc.items():
        geom = gdf.loc[gdf[cid] == c].geometry.union_all()
        inner = geom.buffer(-edge_buffer_m) if edge_buffer_m > 0 else geom
        if inner.is_empty:
            warnings.append(f"class {c}: no area left after the {edge_buffer_m:g} m edge buffer; sampled without buffer")
            inner = geom
        pts = gpd.GeoSeries([inner], crs=gdf.crs).sample_points(n, rng=rng).explode(index_parts=False).iloc[:n]
        rows.extend((c, p.x, p.y) for p in pts.geometry)
    df = pd.DataFrame(rows, columns=["map_class", "x", "y"])
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)  # shuffle: order must not reveal the stratum
    df.insert(0, "point_id", np.arange(1, len(df) + 1))
    pts = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.x, df.y), crs=gdf.crs)
    ll = pts.to_crs(4326)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    blind = gpd.GeoDataFrame(
        {"point_id": df["point_id"], "ref_class": pd.array([pd.NA] * len(df), dtype="Int64"), "ref_note": ""},
        geometry=pts.geometry, crs=gdf.crs,
    )
    gpkg = out / "validation_points.gpkg"
    if gpkg.exists():
        gpkg.unlink()
    blind.to_file(gpkg, layer="points", driver="GPKG", engine="pyogrio")
    pd.DataFrame({"point_id": df["point_id"], "lon": ll.geometry.x.round(7), "lat": ll.geometry.y.round(7), "ref_class": "", "ref_note": ""}).to_csv(out / "validation_points_wgs84.csv", index=False)
    df[["point_id", "map_class", "x", "y"]].to_csv(out / "validation_key.csv", index=False)
    design = {
        "source": str(final_path),
        "crs": gdf.crs.to_string(),
        "seed": seed,
        "edge_buffer_m": edge_buffer_m,
        "map_area_m2": {str(k): v for k, v in areas.items()},
        "n_per_class": {str(k): v for k, v in alloc.items()},
        "warnings": warnings,
    }
    (out / "validation_design.json").write_text(json.dumps(design, indent=2), encoding="utf-8")
    design["n_total"] = int(len(df))
    return design


# --------------------------------------------------------------------------- estimators

def olofsson(counts: np.ndarray, areas: np.ndarray) -> dict:
    """Area-weighted accuracy and area estimates for stratified sampling (strata = map classes).

    ``counts[i, j]`` = number of sample units of map class ``i`` (row) with reference class ``j`` (column);
    ``areas[i]`` = mapped area of class ``i`` (any unit; 0 for classes absent from the map).
    """
    counts = np.asarray(counts, dtype=float)
    areas = np.asarray(areas, dtype=float)
    q = counts.shape[0]
    if counts.shape != (q, q) or areas.shape != (q,):
        raise ValueError("counts must be square and areas must have one entry per class.")
    n_i = counts.sum(axis=1)
    if np.any((areas > 0) & (n_i == 0)):
        raise ValueError("A mapped class has no sample units; every stratum needs at least one (ideally 30+).")
    a_tot = areas.sum()
    w = areas / a_tot
    with np.errstate(divide="ignore", invalid="ignore"):
        frac = np.where(n_i[:, None] > 0, counts / np.where(n_i > 0, n_i, 1)[:, None], 0.0)  # n_ij / n_i.
        p = w[:, None] * frac  # p_ij
        denom = np.where(n_i > 1, n_i - 1, np.nan)  # n_i. - 1

        diag = np.diag(frac)  # user's accuracy U_i
        overall = float(np.trace(p))
        var_overall = float(np.nansum(w**2 * diag * (1 - diag) / denom))
        ua_se = np.sqrt(diag * (1 - diag) / denom)

        col = p.sum(axis=0)  # p_.j : estimated proportion of reference class j
        pa = np.where(col > 0, np.diag(p) / col, np.nan)
        n_hat = (areas / np.where(n_i > 0, n_i, np.nan))[:, None] * counts  # N_i/n_i * n_ij
        n_hat_col = np.nansum(n_hat, axis=0)  # N^_.j
        pa_se = np.full(q, np.nan)
        term_b = areas[:, None] ** 2 * frac * (1 - frac) / denom[:, None]  # N_i^2 (n_ij/n_i)(1-n_ij/n_i)/(n_i-1)
        for j in range(q):
            if n_hat_col[j] <= 0 or areas[j] == 0:
                continue
            others = np.nansum(np.delete(term_b[:, j], j))
            first = areas[j] ** 2 * (1 - pa[j]) ** 2 * diag[j] * (1 - diag[j]) / denom[j]
            pa_se[j] = np.sqrt(np.nansum([first, pa[j] ** 2 * others])) / n_hat_col[j]

        area_se = np.sqrt(np.nansum((w[:, None] ** 2) * frac * (1 - frac) / denom[:, None], axis=0))
    return {
        "overall_accuracy": overall,
        "overall_accuracy_se": float(np.sqrt(var_overall)),
        "overall_accuracy_unweighted": float(np.trace(counts) / counts.sum()),
        "users_accuracy": diag,
        "users_accuracy_se": ua_se,
        "producers_accuracy": pa,
        "producers_accuracy_se": pa_se,
        "proportion_ref": col,
        "proportion_ref_se": area_se,
        "area_mapped": areas,
        "area_adjusted": a_tot * col,
        "area_adjusted_ci95": Z95 * a_tot * area_se,
        "n_per_stratum": n_i,
        "proportions": p,
    }


def assess(key_csv: str | Path, reference_path: str | Path, design_json: str | Path, scheme: ClassScheme) -> dict:
    """Combine the sampling key, the labelled reference points and the design into accuracy estimates."""
    design = json.loads(Path(design_json).read_text(encoding="utf-8"))
    key = pd.read_csv(key_csv)
    ref_path = Path(reference_path)
    ref = gpd.read_file(ref_path) if ref_path.suffix.lower() in (".gpkg", ".geojson", ".shp") else pd.read_csv(ref_path)
    ref = pd.DataFrame(ref.drop(columns="geometry", errors="ignore"))
    missing = [c for c in ("point_id", "ref_class") if c not in ref.columns]
    if missing:
        raise ValueError(f"The reference file needs the columns point_id and ref_class (missing: {missing}).")
    df = key.merge(ref[["point_id", "ref_class"]], on="point_id", how="left")
    n_unlabelled = int(df["ref_class"].isna().sum())
    df = df.dropna(subset=["ref_class"])
    if df.empty:
        raise ValueError("No labelled reference points.")
    df["ref_class"] = df["ref_class"].astype(int)
    bad = sorted(set(df["ref_class"]) - set(scheme.ids))
    if bad:
        raise ValueError(f"ref_class contains ids that are not in the class scheme: {bad}")
    areas = {int(k): v for k, v in design["map_area_m2"].items()}
    classes = sorted(set(areas) | set(df["map_class"]) | set(df["ref_class"]))
    idx = {c: i for i, c in enumerate(classes)}
    counts = np.zeros((len(classes), len(classes)))
    for m, r in zip(df["map_class"], df["ref_class"]):
        counts[idx[int(m)], idx[int(r)]] += 1
    est = olofsson(counts, np.array([areas.get(c, 0.0) for c in classes]))
    est.update(classes=classes, counts=counts, n_labelled=int(len(df)), n_unlabelled=n_unlabelled, names=scheme.name_map())
    return est


def format_assessment(est: dict) -> str:
    names, cl = est["names"], est["classes"]
    n = len(cl)

    def pct(v, se):
        if np.isnan(v):
            return "n/a"
        return f"{v*100:5.1f}" if np.isnan(se) else f"{v*100:5.1f} +/-{Z95*se*100:4.1f}"

    lines = [
        f"Reference points: {est['n_labelled']} labelled" + (f", {est['n_unlabelled']} left unlabelled (excluded; may bias the result)" if est["n_unlabelled"] else ""),
        f"Overall accuracy (area-weighted): {est['overall_accuracy']*100:.1f} % +/- {Z95*est['overall_accuracy_se']*100:.1f} (95 % CI)",
        f"Overall accuracy (unweighted, for comparison only): {est['overall_accuracy_unweighted']*100:.1f} %",
        "",
        "Error matrix (counts; rows = map, columns = reference):",
        "      " + "".join(f"{c:>5}" for c in cl) + "   total",
    ]
    for i, c in enumerate(cl):
        lines.append(f"{c:>5} " + "".join(f"{int(est['counts'][i, j]):>5}" for j in range(n)) + f"{int(est['n_per_stratum'][i]):>8}")
    lines += ["", f"{'id':>3} {'class':<37}{'n':>4}  {'user acc. % (95% CI)':<22}{'producer acc. % (95% CI)':<26}{'mapped ha':>10}{'adjusted ha (95% CI)':>24}"]
    for i, c in enumerate(cl):
        adj = f"{est['area_adjusted'][i]/1e4:7.2f} +/-{est['area_adjusted_ci95'][i]/1e4:5.2f}"
        lines.append(
            f"{c:>3} {names.get(c, '?')[:36]:<37}{int(est['n_per_stratum'][i]):>4}  "
            f"{pct(est['users_accuracy'][i], est['users_accuracy_se'][i]):<22}{pct(est['producers_accuracy'][i], est['producers_accuracy_se'][i]):<26}"
            f"{est['area_mapped'][i]/1e4:>10.2f}{adj:>24}"
        )
    return "\n".join(lines)


def write_assessment(est: dict, out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cl = est["classes"]
    p1 = out / "error_matrix.csv"
    pd.DataFrame(est["counts"].astype(int), index=[f"map_{c}" for c in cl], columns=[f"ref_{c}" for c in cl]).to_csv(p1)
    p2 = out / "accuracy_by_class.csv"
    pd.DataFrame(
        {
            "class_id": cl,
            "class_name": [est["names"].get(c, "") for c in cl],
            "n_samples": est["n_per_stratum"].astype(int),
            "users_accuracy": est["users_accuracy"], "users_accuracy_ci95": Z95 * est["users_accuracy_se"],
            "producers_accuracy": est["producers_accuracy"], "producers_accuracy_ci95": Z95 * est["producers_accuracy_se"],
            "area_mapped_ha": est["area_mapped"] / 1e4,
            "area_adjusted_ha": est["area_adjusted"] / 1e4, "area_adjusted_ci95_ha": est["area_adjusted_ci95"] / 1e4,
        }
    ).round(4).to_csv(p2, index=False)
    p3 = out / "accuracy_summary.json"
    p3.write_text(
        json.dumps(
            {"overall_accuracy": est["overall_accuracy"], "overall_accuracy_ci95": Z95 * est["overall_accuracy_se"],
             "overall_accuracy_unweighted": est["overall_accuracy_unweighted"], "n_labelled": est["n_labelled"], "n_unlabelled": est["n_unlabelled"]},
            indent=2),
        encoding="utf-8",
    )
    return [p1, p2, p3]
