"""Object-based land-cover classification with human-in-the-loop (HITL) review and retraining.

Pipeline: orthophoto (+ DSM/DTM) -> work grid -> SLIC superpixels -> per-segment features ->
Random Forest trained on a few labelled polygons -> class raster -> minimum-mapping-unit sieve ->
polygons with confidence in a GeoPackage that a human edits in QGIS -> retrain with the human
corrections locked.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import joblib
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio import Affine
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.features import rasterize, shapes, sieve
from rasterio.vrt import WarpedVRT
from scipy import ndimage
from skimage.color import rgb2lab
from skimage.measure import label as cc_label
from skimage.segmentation import slic
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import GroupKFold

from .schema import ClassScheme, embed_style_in_gpkg, load_scheme

LOCK_OFFSET = 10000  # composite raster value = LOCK_OFFSET + row number of a locked polygon
LAYER = "lulc"
REVIEW_STATES = ("auto", "todo", "ok", "changed", "skip")


@dataclass
class Config:
    work_res: float = 0.10  # m/pixel of the analysis grid (coarser than the orthophoto => faster)
    segment_m2: float = 3.0  # target size of one superpixel
    compactness: float = 10.0  # SLIC: higher => more regular, lower => follows colour edges
    mmu_m2: float = 25.0  # minimum mapping unit applied to automatic polygons
    min_purity: float = 0.7  # share of a segment's labelled pixels that must agree
    min_coverage: float = 0.5  # share of a segment that must lie inside labelled polygons
    n_trees: int = 300
    block_m: float = 30.0  # edge of the spatial cross-validation blocks
    review_conf: float = 0.7  # automatic polygons below this confidence are flagged 'todo'
    max_seg_per_locked: int = 30  # retraining: at most this many segments per reviewed polygon become training data
    seed: int = 0
    max_pixels: float = 6e7  # refuse (with advice) to process more pixels than this

    def key(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k in ("work_res", "segment_m2", "compactness")}


@dataclass
class Prepared:
    seg: np.ndarray  # int32, 0 = invalid, 1..n = segments
    valid: np.ndarray
    ndsm: np.ndarray | None
    features: pd.DataFrame  # index 1..n
    cx: np.ndarray  # segment centroids, map coordinates, index 0 unused
    cy: np.ndarray
    transform: Affine
    crs: CRS
    res: float
    from_cache: bool = False

    @property
    def n(self) -> int:
        return len(self.features)


# --------------------------------------------------------------------------- reading

def _read_aligned(path, crs, transform, shape, resampling) -> np.ndarray:
    with rasterio.open(path) as src:
        with WarpedVRT(src, crs=crs, transform=transform, width=shape[1], height=shape[0], resampling=resampling, nodata=src.nodata) as vrt:
            arr = vrt.read(1, masked=True)
    out = arr.astype("float32").filled(np.nan)
    out[out < -1000] = np.nan  # ODM writes -9999 even when nodata is not set on custom DEMs
    return out


def approx_ground(dsm: np.ndarray, res: float, window_m: float = 30.0) -> np.ndarray:
    """Very rough ground surface from a DSM alone: moving minimum over ``window_m``, then smoothed.

    Only a fallback when no DTM exists. Buildings or forests wider than the window are mistaken
    for ground and appear low in the nDSM.
    """
    step = max(1, int(round(1.0 / res)))  # work on a ~1 m grid
    h, w = dsm.shape
    hh, ww = math.ceil(h / step), math.ceil(w / step)
    pad = np.full((hh * step, ww * step), np.nan, dtype="float32")
    pad[:h, :w] = dsm
    with np.errstate(all="ignore"):
        coarse = np.nanmin(pad.reshape(hh, step, ww, step), axis=(1, 3)) if step > 1 else pad
    fill = np.nanmedian(coarse) if np.isfinite(coarse).any() else 0.0
    coarse = np.where(np.isfinite(coarse), coarse, fill)
    size = max(3, int(window_m / (step * res)))
    ground = ndimage.minimum_filter(coarse, size=size, mode="nearest")
    ground = ndimage.uniform_filter(ground, size=size, mode="nearest")
    full = np.kron(ground, np.ones((step, step), dtype="float32"))[:h, :w]
    return ndimage.gaussian_filter(full, sigma=step).astype("float32")


def read_grid(ortho, dsm, dtm, cfg: Config):
    """Read the orthophoto (+nDSM) onto the analysis grid: ``(rgb, valid, ndsm, transform, crs, res, notes)``."""
    notes: list[str] = []
    with rasterio.open(ortho) as src:
        if src.crs is None or not src.crs.is_projected:
            raise ValueError("The orthophoto must be in a projected CRS (metres), e.g. a UTM zone. Reproject it first (gdalwarp -t_srs EPSG:25832).")
        native = abs(src.transform.a)
        res_target = max(cfg.work_res, native)
        if res_target > cfg.work_res + 1e-9:
            notes.append(f"work_res {cfg.work_res} m is finer than the orthophoto ({native:.3f} m); using {native:.3f} m.")
        out_w = max(1, int(round(src.width * native / res_target)))
        out_h = max(1, int(round(src.height * native / res_target)))
        if out_w * out_h > cfg.max_pixels:
            raise MemoryError(
                f"{out_w}x{out_h} = {out_w*out_h/1e6:.0f} Mpx on the work grid exceeds the limit of {cfg.max_pixels/1e6:.0f} Mpx. "
                f"Use --work-res {res_target * math.sqrt(out_w * out_h / cfg.max_pixels) * 1.1:.2f} or tile the site."
            )
        transform = src.transform * Affine.scale(src.width / out_w, src.height / out_h)
        crs = src.crs
        bands = [1, 2, 3] if src.count >= 3 else [1, 1, 1]
        rgb = src.read(bands, out_shape=(3, out_h, out_w), resampling=Resampling.average).astype("float32")
        mask = src.dataset_mask(out_shape=(out_h, out_w), resampling=Resampling.average)
    valid = mask >= 250
    rgb = np.moveaxis(rgb, 0, -1)
    if rgb.max() > 1.5:
        rgb = rgb / (65535.0 if rgb.max() > 255 else 255.0)
    rgb = np.clip(rgb, 0, 1)
    rgb[~valid] = 0
    res = abs(transform.a)

    ndsm = None
    if dsm is not None:
        shape = (out_h, out_w)
        dsm_a = _read_aligned(dsm, crs, transform, shape, Resampling.bilinear)
        if dtm is not None:
            dtm_a = _read_aligned(dtm, crs, transform, shape, Resampling.bilinear)
        else:
            notes.append("No DTM given: ground estimated from the DSM with a moving minimum (crude; supply an external DTM under forest).")
            dtm_a = approx_ground(dsm_a, res)
        ndsm = dsm_a - dtm_a
        missing = ~np.isfinite(ndsm) & valid
        if missing.mean() > 0.2:
            notes.append(f"{missing.mean()*100:.0f} % of the area has no height data; nDSM set to 0 there.")
        ndsm = np.clip(np.nan_to_num(ndsm, nan=0.0), -1.0, 50.0).astype("float32")
        ndsm[~valid] = 0
    return rgb, valid, ndsm, transform, crs, res, notes


# --------------------------------------------------------------------------- segmentation and features

def segment(rgb: np.ndarray, valid: np.ndarray, ndsm: np.ndarray | None, res: float, cfg: Config) -> np.ndarray:
    """SLIC superpixels on CIE-Lab colour (+ scaled nDSM). Returns int32 labels, 0 = invalid, 1..n."""
    n_segments = max(4, int(valid.size * res * res / cfg.segment_m2))
    chans = [rgb2lab(rgb).astype("float32")]
    if ndsm is not None:
        chans.append((np.clip(ndsm, 0, 30) * 4.0)[..., None].astype("float32"))  # 1 m height ~ 4 Lab units
    img = np.concatenate(chans, axis=-1)
    img[~valid] = 0
    # skimage's `mask=` option is ~20x slower, so segment the whole frame and drop invalid pixels afterwards
    seg = slic(
        img, n_segments=n_segments, compactness=cfg.compactness, start_label=1,
        channel_axis=-1, convert2lab=False, enforce_connectivity=True, max_num_iter=10,
    )
    seg = np.where(valid, seg, 0)
    uniq, inv = np.unique(seg, return_inverse=True)  # consecutive labels; 0 (invalid) stays 0
    inv = inv.reshape(seg.shape).astype("int32")
    return inv if uniq[0] == 0 else inv + 1


def grouped_percentile(labels: np.ndarray, values: np.ndarray, n_labels: int, q: float) -> np.ndarray:
    """Percentile ``q`` (0..1) of ``values`` per label 0..n_labels (NaN for empty labels)."""
    order = np.lexsort((values, labels))
    lab_sorted, val_sorted = labels[order], values[order]
    counts = np.bincount(lab_sorted, minlength=n_labels + 1)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    idx = starts + np.floor(q * (np.maximum(counts, 1) - 1)).astype(np.int64)
    out = val_sorted[np.minimum(idx, len(val_sorted) - 1)].astype("float64")
    out[counts == 0] = np.nan
    return out


def _zonal_mean_std(lab_flat, values_flat, counts):
    s = np.bincount(lab_flat, weights=values_flat, minlength=len(counts))
    s2 = np.bincount(lab_flat, weights=values_flat.astype("float64") ** 2, minlength=len(counts))
    c = np.maximum(counts, 1)
    mean = s / c
    return mean, np.sqrt(np.maximum(s2 / c - mean**2, 0.0))


def segment_features(rgb, seg, ndsm, res) -> pd.DataFrame:
    """Per-segment spectral, texture and height features (vectorised); index = segment label 1..n."""
    n = int(seg.max())
    lab = seg.ravel()
    counts = np.bincount(lab, minlength=n + 1)
    r, g, b = (rgb[..., i].astype("float32") for i in range(3))
    eps = 1e-4
    total = r + g + b + eps
    rn, gn, bn = r / total, g / total, b / total
    exg = 2 * gn - rn - bn
    vari = np.clip((g - r) / (g + r - b + eps), -1, 1)
    gli = (2 * g - r - b) / (2 * g + r + b + eps)
    bright = (r + g + b) / 3.0
    mx = np.max(rgb, axis=-1)
    sat = (mx - np.min(rgb, axis=-1)) / (mx + eps)
    smooth = ndimage.gaussian_filter(bright, 1.0)
    tex = np.hypot(ndimage.sobel(smooth, axis=0), ndimage.sobel(smooth, axis=1)).astype("float32")

    cols: dict[str, np.ndarray] = {}
    for name, arr in (("r", r), ("g", g), ("b", b), ("exg", exg), ("vari", vari), ("gli", gli), ("sat", sat)):
        cols[f"{name}_mean"], _ = _zonal_mean_std(lab, arr.ravel(), counts)
    cols["bright_mean"], cols["bright_std"] = _zonal_mean_std(lab, bright.ravel(), counts)
    cols["exg_std"] = _zonal_mean_std(lab, exg.ravel(), counts)[1]
    cols["texture_mean"], _ = _zonal_mean_std(lab, tex.ravel(), counts)
    if ndsm is not None:
        cols["h_mean"], cols["h_std"] = _zonal_mean_std(lab, ndsm.ravel(), counts)
        inside = lab > 0
        cols["h_p95"] = np.nan_to_num(grouped_percentile(lab[inside], ndsm.ravel()[inside], n, 0.95))
        cols["h_max"] = np.concatenate([[0.0], ndimage.maximum(ndsm, seg, index=np.arange(1, n + 1))])
    cols["log_area_m2"] = np.log10(np.maximum(counts, 1) * res * res)
    return pd.DataFrame({k: v[1:] for k, v in cols.items()}, index=np.arange(1, n + 1)).astype("float32")


def _centroids(seg, transform, n):
    h, w = seg.shape
    flat = seg.ravel()
    counts = np.maximum(np.bincount(flat, minlength=n + 1), 1)
    cols = np.bincount(flat, weights=np.broadcast_to(np.arange(w, dtype="float64"), (h, w)).ravel(), minlength=n + 1) / counts
    rows = np.bincount(flat, weights=np.broadcast_to(np.arange(h, dtype="float64")[:, None], (h, w)).ravel(), minlength=n + 1) / counts
    return transform.c + transform.a * (cols + 0.5), transform.f + transform.e * (rows + 0.5)


def _cache_key(ortho, dsm, dtm, cfg: Config) -> str:
    parts = []
    for p in (ortho, dsm, dtm):
        if p is None:
            parts.append("-")
        else:
            st = Path(p).stat()
            parts.append(f"{Path(p).resolve()}|{st.st_size}|{int(st.st_mtime)}")
    return json.dumps({"files": parts, "cfg": cfg.key()}, sort_keys=True)


def prepare(ortho, dsm, dtm, cache_dir: str | Path, cfg: Config, log=print) -> Prepared:
    """Segment the scene and compute features; re-use ``cache_dir/segments.npz`` when inputs and settings are unchanged."""
    cache = Path(cache_dir) / "segments.npz"
    key = _cache_key(ortho, dsm, dtm, cfg)
    if cache.exists():
        try:
            z = np.load(cache, allow_pickle=False)
            if str(z["key"]) == key:
                names = [str(s) for s in z["feature_names"]]
                feats = pd.DataFrame(z["features"], columns=names, index=np.arange(1, len(z["features"]) + 1))
                ndsm = z["ndsm"] if z["ndsm"].size else None
                prep = Prepared(z["seg"], z["valid"], ndsm, feats, z["cx"], z["cy"], Affine(*z["transform"]), CRS.from_wkt(str(z["crs"])), float(z["res"]), True)
                log(f"  using cached segmentation ({cache.name})")
                return prep
        except (ValueError, KeyError, OSError):
            log("  cached segmentation unreadable; recomputing")
    rgb, valid, ndsm, transform, crs, res, notes = read_grid(ortho, dsm, dtm, cfg)
    for note in notes:
        log(f"  note: {note}")
    h, w = valid.shape
    log(f"  work grid {w}x{h} px at {res:.3f} m ({valid.sum()*res*res/1e4:.2f} ha valid)")
    seg = segment(rgb, valid, ndsm, res, cfg)
    n = int(seg.max())
    log(f"  {n} segments (~{valid.sum()*res*res/max(n,1):.1f} m2 each)")
    feats = segment_features(rgb, seg, ndsm, res)
    cx, cy = _centroids(seg, transform, n)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        cache, key=key, seg=seg, valid=valid, ndsm=ndsm if ndsm is not None else np.zeros(0, "float32"),
        features=feats.to_numpy(), feature_names=np.array(list(feats.columns), dtype=str), cx=cx, cy=cy,
        transform=np.array(transform[:6]), crs=crs.to_wkt(), res=res,
    )
    return Prepared(seg, valid, ndsm, feats, cx, cy, transform, crs, res, False)


# --------------------------------------------------------------------------- training data

def read_training(path: str | Path, crs: CRS, scheme: ClassScheme, layer: str | None = None, field_name: str | None = None) -> gpd.GeoDataFrame:
    gdf = gpd.read_file(path, layer=layer)
    if gdf.empty:
        raise ValueError(f"No training polygons in {path}")
    if field_name is None:
        field_name = next((c for c in ("class_id", "class", "cls", "id") if c in gdf.columns), None)
    if field_name is None or field_name not in gdf.columns:
        raise ValueError(f"Training polygons need an integer class id field (class_id). Found: {list(gdf.columns)}")
    gdf = gdf[[field_name, "geometry"]].rename(columns={field_name: "class_id"})
    if gdf.crs is None:
        raise ValueError("Training polygons have no CRS.")
    gdf = gdf.to_crs(crs)
    gdf["class_id"] = gdf["class_id"].astype(int)
    unknown = sorted(set(gdf["class_id"]) - set(scheme.ids))
    if unknown:
        raise ValueError(f"Training polygons use class ids {unknown} that are not in the class scheme {scheme.ids}.")
    return gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]


def label_segments(seg, n, label_raster, class_ids, min_purity, min_coverage) -> np.ndarray:
    """Class id per segment (index 0..n; 0 = unlabelled) from a raster of training labels."""
    class_ids = np.asarray(class_ids)
    idx_map = np.full(int(max(class_ids.max(), label_raster.max())) + 1, -1, dtype=np.int64)
    idx_map[class_ids] = np.arange(len(class_ids))
    k = len(class_ids)
    m = (label_raster > 0) & (seg > 0)
    ci = idx_map[label_raster[m]]
    s = seg[m].astype(np.int64)
    keep = ci >= 0
    counts = np.bincount(s[keep] * k + ci[keep], minlength=(n + 1) * k).reshape(n + 1, k)
    tot = counts.sum(1)
    share = counts.max(1) / np.maximum(tot, 1)
    area = np.bincount(seg.ravel(), minlength=n + 1)
    cover = tot / np.maximum(area, 1)
    ok = (tot > 0) & (share >= min_purity) & (cover >= min_coverage)
    out = np.where(ok, class_ids[counts.argmax(1)], 0)
    out[0] = 0
    return out


def read_locked(path: str | Path, crs: CRS) -> gpd.GeoDataFrame:
    """Polygons a human has confirmed or corrected in a previous round."""
    gdf = gpd.read_file(path, layer=LAYER).to_crs(crs)
    locked = gdf["review"].isin(["ok", "changed"]) | (gdf["class_final"] != gdf["class_auto"])
    return gdf[locked].reset_index(drop=True)


# --------------------------------------------------------------------------- model

def spatial_block_groups(cx, cy, block_m) -> np.ndarray:
    gx = np.floor((cx - cx.min()) / block_m).astype(np.int64)
    gy = np.floor((cy - cy.min()) / block_m).astype(np.int64)
    return gx * 100000 + gy


def train_model(X: pd.DataFrame, y: np.ndarray, groups: np.ndarray, cfg: Config):
    """Fit the Random Forest and estimate accuracy with spatial-block cross-validation."""
    rf_kw = dict(n_estimators=cfg.n_trees, class_weight="balanced_subsample", n_jobs=-1, random_state=cfg.seed)
    classes = np.unique(y)
    if len(classes) < 2:
        raise ValueError("Training data contains fewer than two classes.")
    report: dict = {"n_train_segments": int(len(y)), "per_class_segments": {int(c): int((y == c).sum()) for c in classes}, "cv": None}
    n_groups = len(np.unique(groups))
    if n_groups >= 3:
        k = min(5, n_groups)
        pred = np.empty_like(y)
        folds_ok = True
        for tr, te in GroupKFold(n_splits=k, shuffle=True, random_state=cfg.seed).split(X, y, groups):
            if len(np.unique(y[tr])) < 2:
                folds_ok = False
                break
            pred[te] = RandomForestClassifier(**rf_kw).fit(X.iloc[tr], y[tr]).predict(X.iloc[te])
        if folds_ok:
            p, r, f, _ = precision_recall_fscore_support(y, pred, labels=classes, average=None, zero_division=0)
            report["cv"] = {
                "method": f"GroupKFold(k={k}) on {cfg.block_m:g} m spatial blocks",
                "overall_accuracy": float(accuracy_score(y, pred)),
                "classes": [int(c) for c in classes],
                "precision": [float(v) for v in p], "recall": [float(v) for v in r], "f1": [float(v) for v in f],
                "confusion": confusion_matrix(y, pred, labels=classes).tolist(),
            }
    if report["cv"] is None:
        report["cv_note"] = "Too few spatially separate training blocks for cross-validation: add training polygons in more places."
    model = RandomForestClassifier(**rf_kw).fit(X, y)
    report["feature_importance"] = {c: float(v) for c, v in sorted(zip(X.columns, model.feature_importances_), key=lambda t: -t[1])}
    return model, report


def predict_segments(model, X: pd.DataFrame):
    proba = model.predict_proba(X)
    order = np.argsort(proba, axis=1)
    rows = np.arange(len(X))
    top = order[:, -1]
    p1 = proba[rows, top]
    p2 = proba[rows, order[:, -2]] if proba.shape[1] > 1 else np.zeros(len(X))
    return model.classes_[top], p1.astype("float32"), (p1 - p2).astype("float32")


# --------------------------------------------------------------------------- map composition

def _lookup(per_segment: np.ndarray, seg: np.ndarray, dtype) -> np.ndarray:
    table = np.zeros(len(per_segment) + 1, dtype=dtype)
    table[1:] = per_segment
    return table[seg]


def vectorise(comp, conf, margin, ndsm, transform: Affine, crs: CRS, res: float, simplify_m: float | None = None) -> gpd.GeoDataFrame:
    """Polygonise the composite raster; one polygon per 4-connected region of equal value, with statistics."""
    lab = cc_label(comp, connectivity=1, background=0).astype("int32")
    nl = int(lab.max())
    flat = lab.ravel()
    counts = np.bincount(flat, minlength=nl + 1)
    value = np.zeros(nl + 1, dtype=np.int32)
    value[flat] = comp.ravel()
    denom = np.maximum(counts, 1)
    stats = {
        "area_m2": counts * res * res,
        "conf": np.bincount(flat, weights=conf.ravel(), minlength=nl + 1) / denom,
        "margin": np.bincount(flat, weights=margin.ravel(), minlength=nl + 1) / denom,
    }
    if ndsm is not None:
        inside = flat > 0
        stats["h_mean"] = np.bincount(flat, weights=ndsm.ravel(), minlength=nl + 1) / denom
        stats["h_p95"] = np.nan_to_num(grouped_percentile(flat[inside], ndsm.ravel()[inside], nl, 0.95))
    geoms, ids = [], []
    for geom, val in shapes(lab, mask=lab > 0, transform=transform, connectivity=4):
        geoms.append(shapely.geometry.shape(geom))
        ids.append(int(val))
    tol = res if simplify_m is None else simplify_m
    if tol > 0 and geoms:
        try:
            geoms = list(shapely.coverage_simplify(np.array(geoms, dtype=object), tol))
        except Exception:  # invalid coverage or old GEOS: keep the raw outlines
            pass
    ids_arr = np.array(ids)
    data = {"value": value[ids_arr]}
    for k, v in stats.items():
        data[k] = v[ids_arr]
    return gpd.GeoDataFrame(data, geometry=geoms, crs=crs)


def next_version_name(previous: Path) -> Path:
    m = re.search(r"_v(\d+)$", previous.stem)
    stem = f"{previous.stem[:m.start()]}_v{int(m.group(1)) + 1}" if m else f"{previous.stem}_v2"
    return previous.with_name(stem + previous.suffix)


def run(
    ortho,
    training,
    out_dir,
    dsm=None,
    dtm=None,
    scheme: ClassScheme | None = None,
    cfg: Config | None = None,
    previous=None,
    output=None,
    log=print,
) -> dict:
    """Classify, or re-classify with human corrections locked when ``previous`` (a reviewed GeoPackage) is given."""
    scheme = scheme or load_scheme()
    cfg = cfg or Config()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    previous = Path(previous) if previous else None
    if output is None:
        output = out / next_version_name(previous).name if previous else out / "lulc_v1.gpkg"
    output = Path(output)
    if previous and output.resolve() == previous.resolve():
        raise ValueError("Refusing to overwrite the reviewed file; choose a different output name.")

    log("[1/5] segmenting and computing features")
    prep = prepare(ortho, dsm, dtm, out / "cache", cfg, log)
    n = prep.n
    shape = prep.seg.shape

    log("[2/5] preparing training labels")
    train_gdf = read_training(training, prep.crs, scheme)
    label_raster = rasterize(
        [(g, int(c)) for g, c in zip(train_gdf.geometry, train_gdf["class_id"])],
        out_shape=shape, transform=prep.transform, fill=0, dtype="int32",
    )
    locked = gpd.GeoDataFrame(geometry=[], crs=prep.crs)
    lock_r = np.zeros(shape, dtype=np.int32)
    train_labels = label_segments(prep.seg, n, label_raster, [c.id for c in scheme.trainable], cfg.min_purity, cfg.min_coverage)
    seg_labels = train_labels.copy()
    if previous is not None:
        locked = read_locked(previous, prep.crs)
        log(f"  {len(locked)} human-reviewed polygons will be kept")
        if len(locked):
            ids = [c.id for c in scheme.trainable]
            human = rasterize(
                [(g, int(c)) for g, c in zip(locked.geometry, locked["class_final"])],
                out_shape=shape, transform=prep.transform, fill=0, dtype="int32",
            )
            lock_r = rasterize(
                [(g, LOCK_OFFSET + k) for k, g in enumerate(locked.geometry)],
                out_shape=shape, transform=prep.transform, fill=0, dtype="int32",
            )
            lock_r[~prep.valid] = 0
            human_labels = label_segments(prep.seg, n, human, ids, cfg.min_purity, cfg.min_coverage)
            poly_of_seg = label_segments(prep.seg, n, lock_r, LOCK_OFFSET + np.arange(len(locked)), cfg.min_purity, cfg.min_coverage)
            # Extra training segments from reviewed polygons, capped per polygon so that large (often
            # confirmed-as-predicted) polygons cannot swamp the expert training polygons.
            rng = np.random.default_rng(cfg.seed)
            extra = np.where((human_labels > 0) & (train_labels == 0), human_labels, 0)
            for pid in np.unique(poly_of_seg[poly_of_seg > 0]):
                cand = np.flatnonzero((poly_of_seg == pid) & (extra > 0))
                if len(cand) > cfg.max_seg_per_locked:
                    extra[rng.choice(cand, len(cand) - cfg.max_seg_per_locked, replace=False)] = 0
            seg_labels = np.where(extra > 0, extra, seg_labels)
            conflict = (human_labels > 0) & (train_labels > 0) & (human_labels != train_labels)
            seg_labels[conflict] = human_labels[conflict]  # a human correction beats an old training polygon
            log(f"  {int((extra > 0).sum())} extra training segments taken from reviewed polygons (at most {cfg.max_seg_per_locked} per polygon)")
    sel = seg_labels[1:] > 0
    if sel.sum() < 10:
        raise ValueError(f"Only {int(sel.sum())} segments could be labelled from the training polygons. Draw larger or purer polygons, or lower --min-purity.")
    log(f"  {int(sel.sum())} labelled segments in {len(np.unique(seg_labels[1:][sel]))} classes")

    log("[3/5] training Random Forest (spatial-block cross-validation)")
    X = prep.features
    groups = spatial_block_groups(prep.cx[1:], prep.cy[1:], cfg.block_m)
    model, report = train_model(X[sel], seg_labels[1:][sel], groups[sel], cfg)
    cv = report["cv"]
    if cv:
        log(f"  cross-validated overall accuracy on training segments: {cv['overall_accuracy']*100:.1f} % (optimistic; use `dronemap validate` for the real figure)")
    else:
        log(f"  {report['cv_note']}")

    log("[4/5] predicting and building polygons")
    pred, conf_s, margin_s = predict_segments(model, X)
    cls_r = _lookup(pred, prep.seg, np.int32)
    conf_r = _lookup(conf_s, prep.seg, np.float32)
    margin_r = _lookup(margin_s, prep.seg, np.float32)

    free = prep.valid & (lock_r == 0)
    auto = np.where(free, cls_r, 0).astype("int32")
    mmu_px = max(1, int(round(cfg.mmu_m2 / prep.res**2)))
    auto = sieve(auto, size=mmu_px, mask=free.astype("uint8"), connectivity=4)
    comp = np.where(lock_r > 0, lock_r, auto).astype("int32")
    comp[~prep.valid] = 0

    gdf = vectorise(comp, conf_r, margin_r, prep.ndsm, prep.transform, prep.crs, prep.res)
    is_locked = (gdf["value"] >= LOCK_OFFSET).to_numpy()
    gdf["class_auto"] = np.where(is_locked, 0, gdf["value"]).astype(int)
    gdf["class_final"] = gdf["class_auto"]
    gdf["review"] = np.where(gdf["conf"] < cfg.review_conf, "todo", "auto")
    gdf["reviewer"] = ""
    gdf["note"] = ""
    if is_locked.any():
        src = locked.iloc[gdf.loc[is_locked, "value"].to_numpy() - LOCK_OFFSET]
        for col in ("class_auto", "class_final", "review", "reviewer", "note", "conf", "margin"):
            gdf.loc[is_locked, col] = src[col].to_numpy()
        gdf["class_auto"] = gdf["class_auto"].astype(int)
        gdf["class_final"] = gdf["class_final"].astype(int)
        gdf["reviewer"] = gdf["reviewer"].fillna("")
        gdf["note"] = gdf["note"].fillna("")
        relabelled = is_locked & (gdf["class_final"] != gdf["class_auto"]).to_numpy() & ~gdf["review"].isin(["ok", "changed"]).to_numpy()
        gdf.loc[relabelled, "review"] = "changed"
    prio = np.zeros(len(gdf), dtype="int64")
    free_idx = np.flatnonzero(~is_locked)
    score = (1.0 - gdf["conf"].to_numpy()[free_idx]) * gdf["area_m2"].to_numpy()[free_idx]
    prio[free_idx] = pd.Series(score).rank(ascending=False, method="first").to_numpy().astype("int64")
    gdf["prio"] = prio
    gdf = gdf.assign(_sort=np.where(prio > 0, prio, prio.max() + 1)).sort_values("_sort").drop(columns="_sort").reset_index(drop=True)
    gdf.insert(0, "poly_id", np.arange(1, len(gdf) + 1))
    cols = ["poly_id", "class_auto", "class_final", "conf", "margin", "review", "reviewer", "note", "prio", "area_m2"]
    cols += [c for c in ("h_mean", "h_p95") if c in gdf.columns]
    gdf = gdf[cols + ["geometry"]]
    for c in ("conf", "margin", "area_m2", "h_mean", "h_p95"):
        if c in gdf.columns:
            gdf[c] = gdf[c].astype(float).round(3)

    log("[5/5] writing results")
    if output.exists():
        output.unlink()
    gdf.to_file(output, layer=LAYER, driver="GPKG", engine="pyogrio")
    embed_style_in_gpkg(output, LAYER, scheme)
    joblib.dump({"model": model, "features": list(X.columns), "classes": [int(c) for c in model.classes_]}, output.with_suffix(".model.joblib"))
    area_by_class = gdf.groupby("class_final")["area_m2"].sum()
    summary = {
        "output": str(output),
        "n_polygons": int(len(gdf)),
        "n_todo": int((gdf["review"] == "todo").sum()),
        "n_locked_kept": int(is_locked.sum()),
        "area_ha": float(gdf["area_m2"].sum() / 1e4),
        "area_by_class_ha": {int(k): float(v / 1e4) for k, v in area_by_class.items()},
        "training": report,
        "config": asdict(cfg),
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs": {"ortho": str(ortho), "dsm": str(dsm) if dsm else None, "dtm": str(dtm) if dtm else None, "training": str(training)},
        "previous": str(previous) if previous else None,
        "note": "conf = Random Forest vote share of the predicted class, not a calibrated probability.",
    }
    output.with_suffix(".meta.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def class_table(summary: dict, scheme: ClassScheme) -> str:
    names = scheme.name_map()
    total = sum(summary["area_by_class_ha"].values()) or 1.0
    rows = [f"{'id':>3}  {'class':<36}{'area ha':>9}{'share':>8}"]
    for cid, ha in sorted(summary["area_by_class_ha"].items()):
        rows.append(f"{cid:>3}  {names.get(cid, '?'):<36}{ha:>9.2f}{ha/total*100:>7.1f}%")
    return "\n".join(rows)
