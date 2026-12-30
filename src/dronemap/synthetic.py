"""Synthetic test data: an orthophoto + height model with known land cover, and fake DJI-style photos.

Everything here is invented. It exists so that the whole pipeline can be exercised (tests, ``dronemap
demo``, documentation examples) without a drone. Accuracy numbers obtained on synthetic data say
nothing about real-world performance.
"""
from __future__ import annotations

import io
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from PIL import Image, TiffImagePlugin
from pyproj import Transformer
from rasterio.transform import from_origin
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import box

from .camera import CameraProfile
from .schema import ClassScheme, load_scheme

# Mean RGB per class key. Some classes overlap on purpose (grassland/cropland/wetland, shrub/tree).
_RGB = {
    "tree_canopy": (45, 85, 45), "shrub_scrub": (85, 125, 55), "grassland_herb": (125, 160, 70),
    "cropland": (150, 150, 80), "wetland_veg": (100, 135, 85), "water": (45, 75, 105),
    "bare_soil": (170, 150, 130), "built_up": (170, 95, 85), "paved": (120, 120, 125),
}
# Vegetation height above ground (m): (mean, sd of smooth noise)
_HEIGHT = {
    "tree_canopy": (11.0, 3.0), "shrub_scrub": (1.6, 0.5), "grassland_herb": (0.3, 0.1),
    "cropland": (0.6, 0.15), "wetland_veg": (1.2, 0.3), "water": (0.0, 0.0),
    "bare_soil": (0.0, 0.03), "built_up": (7.0, 0.1), "paved": (0.0, 0.02),
}
_TEXTURE = {"tree_canopy": 22.0, "shrub_scrub": 16.0, "cropland": 9.0}


def _smooth_noise(rng, shape, sigma):
    n = ndimage.gaussian_filter(rng.standard_normal(shape), sigma)
    return n / (n.std() + 1e-9)


def make_scene(
    out_dir: str | Path,
    size_m: tuple[float, float] = (200.0, 150.0),
    res: float = 0.10,
    seed: int = 42,
    epsg: int = 32632,
    origin: tuple[float, float] = (550000.0, 5700150.0),
    n_regions: int = 70,
    n_train_per_class: int = 4,
    scheme: ClassScheme | None = None,
) -> dict[str, Path]:
    """Write ``ortho.tif``, ``dsm.tif``, ``dtm.tif``, ``truth.tif`` and ``training.gpkg`` into ``out_dir``."""
    scheme = scheme or load_scheme()
    keys = [c.key for c in scheme.trainable]
    ids = {c.key: c.id for c in scheme.trainable}
    if any(k not in _RGB for k in keys):
        raise ValueError("make_scene only knows the default class keys; use the default class scheme.")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    w, h = int(size_m[0] / res), int(size_m[1] / res)
    transform = from_origin(origin[0], origin[1], res, res)

    # --- class regions: nearest-seed (Voronoi) on a warped grid -> organic boundaries
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    warp = 25.0 / res
    xw = xx + _smooth_noise(rng, (h, w), 40).astype("float32") * warp * 0.3
    yw = yy + _smooth_noise(rng, (h, w), 40).astype("float32") * warp * 0.3
    seeds = np.column_stack([rng.uniform(0, w, n_regions), rng.uniform(0, h, n_regions)])
    weights = {"tree_canopy": 3, "shrub_scrub": 2, "grassland_herb": 4, "cropland": 3, "wetland_veg": 2, "bare_soil": 1}
    pool = [k for k, n in weights.items() for _ in range(n)]
    region_class = np.array([pool[i] for i in rng.integers(0, len(pool), n_regions)])
    for i, k in enumerate(weights):  # every vegetation class occurs at least once
        region_class[i] = k
    _, nearest = cKDTree(seeds).query(np.column_stack([xw.ravel(), yw.ravel()]))
    region_id = nearest.reshape(h, w)
    cls_key = region_class[region_id]
    truth = np.zeros((h, w), dtype="uint8")
    for k in keys:
        truth[cls_key == k] = ids[k]

    # --- anthropogenic and water features on top
    def paint(mask, key):
        truth[mask] = ids[key]

    def px(m):
        return m / res

    road_y = px(size_m[1] * 0.62)
    paint(np.abs(yy - road_y - 0.08 * (xx - w / 2)) < px(2.0), "paved")
    for cx, cy, bw, bh in ((0.25, 0.25, 12, 9), (0.32, 0.30, 7, 6), (0.78, 0.78, 14, 10)):
        paint((np.abs(xx - cx * w) < px(bw / 2)) & (np.abs(yy - cy * h) < px(bh / 2)), "built_up")
    paint(((xx - 0.7 * w) / px(18)) ** 2 + ((yy - 0.28 * h) / px(11)) ** 2 < 1, "water")
    paint(((xx - 0.18 * w) / px(9)) ** 2 + ((yy - 0.75 * h) / px(6)) ** 2 < 1, "water")

    # --- imagery: class colour + region tone + correlated texture
    inv = {v: k for k, v in ids.items()}
    region_tone = rng.normal(0, 13, n_regions)[region_id]
    rgb = np.zeros((3, h, w), dtype="float32")
    height = np.zeros((h, w), dtype="float32")
    fine = _smooth_noise(rng, (h, w), 2.0)
    medium = _smooth_noise(rng, (h, w), 10.0)
    coarse = _smooth_noise(rng, (h, w), 35.0)
    for cid, key in inv.items():
        m = truth == cid
        tex = _TEXTURE.get(key, 8.0)
        hm, hs = _HEIGHT[key]
        height[m] = hm + hs * (0.6 * medium[m] + 0.4 * fine[m])
        for b in range(3):
            rgb[b][m] = _RGB[key][b] + tex * fine[m] * (1.0 if b != 2 else 0.6)
    rgb = (rgb + region_tone * 0.8) * (1 + 0.05 * coarse) + rng.normal(0, 4, rgb.shape)
    wm = truth == ids["water"]
    for b, v in enumerate(_RGB["water"]):  # water: darker, bluer and smooth
        rgb[b][wm] = v + 3 * fine[wm] + region_tone[wm] * 0.2
    rgb = np.clip(rgb, 0, 255).astype("uint8")

    dtm = (100.0 + 0.03 * xx * res - 0.02 * yy * res + 1.2 * coarse).astype("float32")
    dsm = (dtm + np.clip(height, 0, None) + rng.normal(0, 0.04, (h, w))).astype("float32")

    crs = f"EPSG:{epsg}"
    base = dict(driver="GTiff", height=h, width=w, crs=crs, transform=transform, compress="deflate", tiled=True, blockxsize=256, blockysize=256)
    paths = {name: out / f"{name}.tif" for name in ("ortho", "dsm", "dtm", "truth")}
    with rasterio.open(paths["ortho"], "w", count=3, dtype="uint8", photometric="RGB", **base) as dst:
        dst.write(rgb)
    with rasterio.open(paths["dsm"], "w", count=1, dtype="float32", nodata=-9999.0, **base) as dst:
        dst.write(dsm, 1)
    with rasterio.open(paths["dtm"], "w", count=1, dtype="float32", nodata=-9999.0, **base) as dst:
        dst.write(dtm, 1)
    with rasterio.open(paths["truth"], "w", count=1, dtype="uint8", nodata=0, **base) as dst:
        dst.write(truth, 1)

    # --- training polygons: squares well inside one class (smaller for narrow classes such as roads)
    polys, cls = [], []
    for key in keys:
        cid = ids[key]
        dist = ndimage.distance_transform_edt(truth == cid) * res
        half = float(np.clip(dist.max() - 0.5, 0.8, 3.0))
        cand = np.argwhere(dist >= half + 0.5)
        chosen: list[tuple[float, float]] = []
        for j in rng.permutation(len(cand)):
            r, c = cand[j]
            cx, cy = origin[0] + (c + 0.5) * res, origin[1] - (r + 0.5) * res
            if all(np.hypot(cx - a, cy - b) > 25 for a, b in chosen):
                chosen.append((cx, cy))
            if len(chosen) >= n_train_per_class:
                break
        for cx, cy in chosen:
            polys.append(box(cx - half, cy - half, cx + half, cy + half))
            cls.append(cid)
    paths["training"] = out / "training.gpkg"
    gpd.GeoDataFrame({"class_id": cls}, geometry=polys, crs=crs).to_file(paths["training"], layer="training", driver="GPKG")
    return paths


# --------------------------------------------------------------------------- simulated humans (demo and tests)

def truth_agreement(gpkg: str | Path, truth_tif: str | Path, field: str = "class_final", layer: str | None = "lulc") -> float:
    """Share of mapped pixels whose class equals the synthetic truth (only possible on synthetic data)."""
    from rasterio.features import rasterize

    g = gpd.read_file(gpkg, layer=layer)
    col = field if field in g.columns else "class_id"
    with rasterio.open(truth_tif) as src:
        truth = src.read(1)
        tr = src.transform
    pred = rasterize([(geom, int(c)) for geom, c in zip(g.geometry, g[col])], out_shape=truth.shape, transform=tr, fill=0, dtype="uint8")
    m = pred > 0
    return float((pred[m] == truth[m]).mean())


def simulate_review(gpkg: str | Path, truth_tif: str | Path, n_polygons: int, reviewer: str = "simulated", scheme: ClassScheme | None = None) -> dict:
    """Stand-in for a human: review every polygon flagged 'todo' plus the ``n_polygons`` highest-priority ones, fixing them from the truth raster.

    Rewrites the GeoPackage (plain sqlite cannot update a GPKG that has spatial-index triggers, QGIS can).
    """
    from rasterio.features import geometry_mask

    from .schema import embed_style_in_gpkg

    g = gpd.read_file(gpkg, layer="lulc")
    queue = g[(g["prio"] > 0) & ((g["review"] == "todo") | (g["prio"] <= n_polygons))].sort_values("prio")
    n_ok = n_changed = 0
    with rasterio.open(truth_tif) as src:
        truth = src.read(1)
        for i, row in queue.iterrows():
            inside = ~geometry_mask([row.geometry], out_shape=truth.shape, transform=src.transform)
            vals = truth[inside]
            vals = vals[vals > 0]
            if len(vals) == 0:
                continue
            truth_cls = int(np.bincount(vals).argmax())
            if truth_cls == int(row["class_final"]):
                g.loc[i, ["review", "reviewer"]] = ["ok", reviewer]
                n_ok += 1
            else:
                g.loc[i, ["class_final", "review", "reviewer"]] = [truth_cls, "changed", reviewer]
                n_changed += 1
    g["class_final"] = g["class_final"].astype(int)
    Path(gpkg).unlink()
    g.to_file(gpkg, layer="lulc", driver="GPKG", engine="pyogrio")
    embed_style_in_gpkg(gpkg, "lulc", scheme or load_scheme())
    return {"reviewed": n_ok + n_changed, "confirmed": n_ok, "corrected": n_changed}


def label_points_from_truth(points_gpkg: str | Path, truth_tif: str | Path, out_csv: str | Path, error_rate: float = 0.0, seed: int = 0) -> Path:
    """Stand-in for the reference interpretation: read the truth at each validation point (optionally with random label errors)."""
    pts = gpd.read_file(points_gpkg, layer="points")
    with rasterio.open(truth_tif) as src:
        vals = [int(v[0]) for v in src.sample([(p.x, p.y) for p in pts.geometry])]
    rng = np.random.default_rng(seed)
    classes = sorted(set(vals))
    labels = [rng.choice(classes) if rng.random() < error_rate else v for v in vals]
    out = Path(out_csv)
    pd.DataFrame({"point_id": pts["point_id"], "ref_class": labels, "ref_note": ""}).to_csv(out, index=False)
    return out


# --------------------------------------------------------------------------- fake photos

def _xmp(rel_alt, abs_alt, pitch, yaw) -> bytes:
    return (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description xmlns:drone-dji="http://www.dji.com/drone-dji/1.0/" '
        f'drone-dji:AbsoluteAltitude="{abs_alt:+.3f}" drone-dji:RelativeAltitude="{rel_alt:+.3f}" '
        f'drone-dji:GimbalYawDegree="{yaw:+.1f}" drone-dji:GimbalPitchDegree="{pitch:+.1f}" '
        f'drone-dji:FlightYawDegree="{yaw:+.1f}"/></rdf:RDF></x:xmpmeta>'
    ).encode()


def _dms(value: float):
    value = abs(value)
    d = int(value)
    m = int((value - d) * 60)
    s = (value - d - m / 60) * 3600
    rat = TiffImagePlugin.IFDRational
    return (rat(d, 1), rat(m, 1), rat(int(round(s * 10000)), 10000))


def write_fake_photo(path: Path, lon: float, lat: float, when: pd.Timestamp, camera: CameraProfile, rel_alt: float, pitch: float = -90.0, yaw: float = 0.0, ground_alt: float = 150.0) -> None:
    """A tiny JPEG with DJI-like EXIF (GPS, time, focal length) and XMP (relative altitude, gimbal)."""
    img = Image.new("RGB", (camera.image_width_px, camera.image_height_px), (90, 120, 80))
    exif = Image.Exif()
    exif[0x010F], exif[0x0110] = "DJI", "FAKE-DRONE"
    ifd = exif.get_ifd(0x8769)
    ifd[0x9003] = when.strftime("%Y:%m:%d %H:%M:%S")
    ifd[0x920A] = TiffImagePlugin.IFDRational(int(camera.focal_length_mm * 100), 100)
    gps = exif.get_ifd(0x8825)
    gps[1], gps[2] = "N" if lat >= 0 else "S", _dms(lat)
    gps[3], gps[4] = "E" if lon >= 0 else "W", _dms(lon)
    gps[6] = TiffImagePlugin.IFDRational(int((ground_alt + rel_alt) * 100), 100)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif, xmp=_xmp(rel_alt, ground_alt + rel_alt, pitch, yaw), quality=50)
    path.write_bytes(buf.getvalue())


def make_survey_photos(
    out_dir: str | Path,
    camera: CameraProfile,
    agl_m: float = 60.0,
    front: float = 0.8,
    side: float = 0.7,
    size_m: tuple[float, float] = (150.0, 100.0),
    center_utm: tuple[float, float] = (550100.0, 5700075.0),
    epsg: int = 32632,
    skip: tuple[int, ...] = (),
    skip_legs: tuple[int, ...] = (),
    pitch: float = -90.0,
    start: str = "2026-06-12 10:00:00",
    interval_s: float | None = None,
) -> list[Path]:
    """Fake survey photos along planned flight lines. ``skip`` = photo numbers never taken, ``skip_legs`` = 0-based legs left unflown."""
    from .planner import flight_lines, photo_geometry, photo_positions

    geo = photo_geometry(camera, agl_m, front, side, interval_s=interval_s)
    cx, cy = center_utm
    area = box(cx - size_m[0] / 2, cy - size_m[1] / 2, cx + size_m[0] / 2, cy + size_m[1] / 2)
    legs = flight_lines(area, 90.0, geo.line_spacing_m)
    to_ll = Transformer.from_crs(epsg, 4326, always_xy=True)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = pd.Timestamp(start)
    paths = []
    for n, (leg, _k, _d, pt) in enumerate(photo_positions(legs, geo.photo_spacing_m), start=1):
        if n in skip or leg in skip_legs:
            continue
        lon, lat = to_ll.transform(pt.x, pt.y)
        yaw = 90.0 if leg % 2 == 0 else 270.0
        p = out / f"DJI_{n:04d}.JPG"
        write_fake_photo(p, lon, lat, t0 + pd.Timedelta(seconds=geo.interval_s * n), camera, rel_alt=agl_m, pitch=pitch, yaw=yaw)
        paths.append(p)
    return paths
