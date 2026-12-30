"""Post-flight image QA: EXIF/XMP metadata, missed shots, nadir check and coverage (overlap) map."""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from PIL import Image
from rasterio.enums import MergeAlg
from rasterio.features import rasterize, shapes
from rasterio.transform import from_origin
from shapely.geometry import MultiPoint, Polygon, shape

from .camera import CameraProfile

IMAGE_EXTS = {".jpg", ".jpeg"}
_XMP_KEYS = (
    "RelativeAltitude",
    "AbsoluteAltitude",
    "GimbalPitchDegree",
    "GimbalYawDegree",
    "FlightYawDegree",
)
_EXIF_IFD, _GPS_IFD = 0x8769, 0x8825


@dataclass
class Finding:
    level: str  # OK | INFO | WARN | ERROR
    code: str
    message: str


def _rational(v) -> float:
    return float(v)


def _dms(values, ref) -> float | None:
    try:
        d, m, s = (_rational(v) for v in values)
    except (TypeError, ValueError):
        return None
    deg = d + m / 60.0 + s / 3600.0
    return -deg if str(ref).upper() in ("S", "W") else deg


def _read_xmp(path: Path) -> dict[str, float]:
    with open(path, "rb") as fh:
        head = fh.read(262144)
    out: dict[str, float] = {}
    for key in _XMP_KEYS:
        m = re.search(rb"drone-dji:" + key.encode() + rb'="([^"]*)"', head) or re.search(
            rb"<drone-dji:" + key.encode() + rb">([^<]*)<", head
        )
        if m:
            try:
                out[key] = float(m.group(1))
            except ValueError:
                pass
    return out


def read_meta(path: str | Path) -> dict:
    """Read the metadata needed for QA from one JPEG (cheap: no pixel decoding)."""
    path = Path(path)
    row: dict = {"file": path.name, "path": str(path)}
    with Image.open(path) as img:
        row["width"], row["height"] = img.size
        exif = img.getexif()
        ifd = exif.get_ifd(_EXIF_IFD)
        gps = exif.get_ifd(_GPS_IFD)
    row["make"] = str(exif.get(0x010F, "")).strip()
    row["model"] = str(exif.get(0x0110, "")).strip()
    stamp = ifd.get(0x9003) or exif.get(0x0132)
    row["time"] = pd.to_datetime(stamp, format="%Y:%m:%d %H:%M:%S", errors="coerce") if stamp else pd.NaT
    row["focal_mm"] = _rational(ifd[0x920A]) if 0x920A in ifd else np.nan
    row["focal35_mm"] = _rational(ifd[0xA405]) if 0xA405 in ifd else np.nan
    row["exposure_s"] = _rational(ifd[0x829A]) if 0x829A in ifd else np.nan
    row["iso"] = ifd.get(0x8827, np.nan)
    row["fnumber"] = _rational(ifd[0x829D]) if 0x829D in ifd else np.nan
    lat = _dms(gps.get(2), gps.get(1)) if gps.get(2) else None
    lon = _dms(gps.get(4), gps.get(3)) if gps.get(4) else None
    row["lat"], row["lon"] = (lat, lon) if lat is not None and lon is not None else (np.nan, np.nan)
    row["gps_alt_m"] = _rational(gps[6]) if 6 in gps else np.nan
    xmp = _read_xmp(path)
    row["rel_alt_m"] = xmp.get("RelativeAltitude", np.nan)
    row["abs_alt_m"] = xmp.get("AbsoluteAltitude", np.nan)
    row["gimbal_pitch"] = xmp.get("GimbalPitchDegree", np.nan)
    row["gimbal_yaw"] = xmp.get("GimbalYawDegree", np.nan)
    row["flight_yaw"] = xmp.get("FlightYawDegree", np.nan)
    return row


def scan_folder(folder: str | Path, recursive: bool = True) -> pd.DataFrame:
    folder = Path(folder)
    pattern = "**/*" if recursive else "*"
    files = sorted(p for p in folder.glob(pattern) if p.suffix.lower() in IMAGE_EXTS)
    rows = []
    for p in files:
        try:
            rows.append(read_meta(p))
        except Exception as exc:  # unreadable file: report, keep going
            rows.append({"file": p.name, "path": str(p), "error": f"{type(exc).__name__}: {exc}"})
    df = pd.DataFrame(rows)
    if "time" in df:
        df["time"] = pd.to_datetime(df["time"], errors="coerce")
    return df


# --------------------------------------------------------------------------- geometry

def _footprint(x: float, y: float, yaw_deg: float, across: float, along: float) -> Polygon:
    s, c = math.sin(math.radians(yaw_deg)), math.cos(math.radians(yaw_deg))
    fwd, right = np.array([s, c]), np.array([c, -s])
    ctr = np.array([x, y])
    corners = [
        ctr + right * sx * across / 2 + fwd * sy * along / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    return Polygon(corners)


def _track_bearing(xy: np.ndarray, i: int) -> float:
    a, b = max(i - 1, 0), min(i + 1, len(xy) - 1)
    dx, dy = xy[b, 0] - xy[a, 0], xy[b, 1] - xy[a, 1]
    return math.degrees(math.atan2(dx, dy)) % 360.0 if (dx or dy) else 0.0


def analyse(
    df: pd.DataFrame,
    camera: CameraProfile,
    aoi: gpd.GeoDataFrame | None = None,
    expected_photos: int | None = None,
    agl_override: float | None = None,
    gap_s: float = 120.0,
):
    """Return ``(findings, summary, enriched_df, footprints_gdf, coverage)``.

    ``coverage`` is ``(count_array, transform, crs, aoi_mask)`` or ``None`` when no positions exist.
    """
    findings: list[Finding] = []
    df = df.copy()
    if "error" in df:
        bad = df["error"].notna()
        if bad.any():
            findings.append(Finding("ERROR", "UNREADABLE", f"{int(bad.sum())} file(s) could not be read."))
        df = df[~bad].copy()
    n = len(df)
    summary: dict = {"n_images": n}
    if n == 0:
        findings.append(Finding("ERROR", "NO_IMAGES", "No readable JPEG images found."))
        return findings, summary, df, None, None

    df = df.sort_values(["time", "file"], kind="stable").reset_index(drop=True)
    t = (df["time"] - df["time"].min()).dt.total_seconds()
    df["t_s"] = t
    df["dt_s"] = t.diff()
    df["flight"] = (df["dt_s"] > gap_s).fillna(False).cumsum() + 1
    summary["n_flights"] = int(df["flight"].nunique())

    # --- sizes, optics
    sizes = df.groupby(["width", "height"]).size()
    if len(sizes) > 1:
        findings.append(Finding("WARN", "MIXED_SIZES", f"Images have different sizes: {sizes.to_dict()}."))
    w = int(df["width"].mode().iloc[0])
    if w != camera.image_width_px:
        hint = " (12 MP mode instead of 50 MP? GSD is then 2x coarser)" if w * 2 == camera.image_width_px else ""
        findings.append(
            Finding("WARN", "SIZE_MISMATCH", f"Image width {w} px, profile {camera.name} expects {camera.image_width_px} px{hint}.")
        )
    focal = df["focal_mm"].median()
    if not np.isnan(focal) and abs(focal / camera.focal_length_mm - 1) > 0.05:
        findings.append(
            Finding("WARN", "FOCAL_MISMATCH", f"EXIF focal length {focal:.2f} mm differs from profile {camera.focal_length_mm} mm: GSD/footprint estimates are off.")
        )

    # --- GPS
    has_gps = df["lat"].notna() & df["lon"].notna()
    n_nogps = int((~has_gps).sum())
    if n_nogps:
        findings.append(Finding("ERROR" if n_nogps == n else "WARN", "NO_GPS", f"{n_nogps} of {n} images have no GPS position."))
    summary["n_without_gps"] = n_nogps

    # --- count vs plan
    if expected_photos:
        ratio = n / expected_photos
        lvl = "OK" if ratio >= 0.97 else ("WARN" if ratio >= 0.9 else "ERROR")
        findings.append(Finding(lvl, "COUNT", f"{n} images vs {expected_photos} planned ({ratio*100:.0f} %)."))
        summary["expected_photos"] = expected_photos

    # --- gimbal: nadir check
    if df["gimbal_pitch"].notna().any():
        off = (df["gimbal_pitch"] + 90.0).abs() > 5.0
        frac = float(off.mean())
        summary["pct_not_nadir"] = round(frac * 100, 1)
        if frac > 0.05:
            findings.append(Finding("WARN", "NOT_NADIR", f"{frac*100:.0f} % of images have a gimbal pitch more than 5 deg away from -90 deg."))
    else:
        findings.append(Finding("INFO", "NO_XMP", "No DJI XMP (gimbal angle, relative altitude) in the images; nadir and AGL checks skipped."))

    # --- positions in a metric CRS
    gdf = None
    if has_gps.any():
        gdf = gpd.GeoDataFrame(df[has_gps].copy(), geometry=gpd.points_from_xy(df.loc[has_gps, "lon"], df.loc[has_gps, "lat"]), crs=4326)
        crs = gdf.estimate_utm_crs()
        gdf = gdf.to_crs(crs)
        df.loc[has_gps, "x"] = gdf.geometry.x.values
        df.loc[has_gps, "y"] = gdf.geometry.y.values
        px = df[["x", "y"]].to_numpy()
        dist = np.hypot(np.diff(px[:, 0], prepend=np.nan), np.diff(px[:, 1], prepend=np.nan))
        df["dist_m"] = dist
    else:
        crs = None

    # --- interval / missed shots
    within = df["dt_s"].notna() & (df["dt_s"] <= gap_s)
    if within.sum() >= 3:
        med_dt = float(df.loc[within, "dt_s"].median())
        summary["median_interval_s"] = round(med_dt, 2)
        if med_dt >= 1:  # sub-second intervals (bursts) are not meaningful here
            missed = (df["dt_s"] / med_dt).round() - 1
            missed = missed.where(within & (df["dt_s"] > 1.5 * med_dt), 0).clip(lower=0)
            df["missed_before"] = missed
            n_missed = int(missed.sum())
            summary["missed_shots_est"] = n_missed
            if n_missed:
                pct = n_missed / (n + n_missed) * 100
                lvl = "WARN" if pct >= 2 else "INFO"
                findings.append(Finding(lvl, "MISSED_SHOTS", f"About {n_missed} missing shots ({pct:.0f} %) inferred from time gaps > 1.5x the median interval of {med_dt:.1f} s."))
        if "dist_m" in df:
            ok = within & (df["dt_s"] <= 1.5 * med_dt)
            if ok.sum() >= 3:
                summary["median_spacing_m"] = round(float(df.loc[ok, "dist_m"].median()), 2)

    # --- altitude
    agl = agl_override if agl_override else df["rel_alt_m"].median()
    if agl is not None and not np.isnan(agl):
        summary["agl_m"] = round(float(agl), 1)
        summary["gsd_cm"] = round(camera.gsd_m(float(agl)) * 100, 2)
        if df["rel_alt_m"].notna().any():
            spread = float(df["rel_alt_m"].quantile(0.95) - df["rel_alt_m"].quantile(0.05))
            summary["agl_spread_m"] = round(spread, 1)
            if agl > 0 and spread / agl > 0.15:
                findings.append(Finding("INFO", "ALT_SPREAD", f"Height above take-off varies by {spread:.0f} m (5-95 %): GSD and overlap vary across the site."))
        _, along = camera.footprint_m(float(agl))
        if "median_spacing_m" in summary:
            summary["front_overlap_est"] = round(1 - summary["median_spacing_m"] / along, 3)
    else:
        findings.append(Finding("INFO", "NO_AGL", "No height information; pass --agl to enable footprint and coverage estimates."))

    # --- footprints and coverage
    foot_gdf, coverage = None, None
    if crs is not None and agl is not None and not np.isnan(agl):
        d = df[has_gps].reset_index(drop=True)
        xy = d[["x", "y"]].to_numpy()
        polys, ids = [], []
        for i, r in d.iterrows():
            a = float(r["rel_alt_m"]) if pd.notna(r["rel_alt_m"]) and r["rel_alt_m"] > 5 and not agl_override else float(agl)
            across, along = camera.footprint_m(a)
            yaw = r["gimbal_yaw"] if pd.notna(r["gimbal_yaw"]) else (r["flight_yaw"] if pd.notna(r["flight_yaw"]) else _track_bearing(xy, i))
            polys.append(_footprint(r["x"], r["y"], float(yaw), across, along))
            ids.append(r["file"])
        foot_gdf = gpd.GeoDataFrame({"file": ids}, geometry=polys, crs=crs)
        coverage = _coverage(foot_gdf, aoi, crs, xy)
        if coverage is not None:
            counts, _, _, mask = coverage
            vals = counts[mask]
            if vals.size:
                below3 = float((vals < 3).mean() * 100)
                summary.update(
                    coverage_min=int(vals.min()),
                    coverage_median=float(np.median(vals)),
                    pct_aoi_below_3_images=round(below3, 1),
                    pct_aoi_below_5_images=round(float((vals < 5).mean() * 100), 1),
                )
                lvl = "OK" if below3 < 2 else ("WARN" if below3 < 10 else "ERROR")
                advice = "" if lvl == "OK" else " Re-fly the gaps before leaving the site."
                findings.append(Finding(lvl, "COVERAGE", f"{below3:.1f} % of the area is seen in fewer than 3 images (median {np.median(vals):.0f} images/point).{advice}"))
    if not any(f.level in ("WARN", "ERROR") for f in findings):
        findings.append(Finding("OK", "ALL_CLEAR", "No problems detected."))
    return findings, summary, df, foot_gdf, coverage


def _coverage(foot: gpd.GeoDataFrame, aoi: gpd.GeoDataFrame | None, crs, xy: np.ndarray):
    if foot.empty:
        return None
    cell = float(np.clip(math.sqrt(foot.geometry.iloc[0].area) / 60.0, 0.5, 5.0))
    if aoi is not None:
        area_geom = aoi.to_crs(crs).union_all()
    else:
        area_geom = MultiPoint(xy).convex_hull
    minx, miny, maxx, maxy = foot.total_bounds
    if not area_geom.is_empty:  # the grid must include all of the area of interest, also where no photo reaches
        ax0, ay0, ax1, ay1 = area_geom.bounds
        minx, miny, maxx, maxy = min(minx, ax0), min(miny, ay0), max(maxx, ax1), max(maxy, ay1)
    cell = max(cell, math.sqrt((maxx - minx) * (maxy - miny) / 4e6))  # keeps the grid small if the area is far from the photos
    width = max(1, math.ceil((maxx - minx) / cell))
    height = max(1, math.ceil((maxy - miny) / cell))
    transform = from_origin(minx, maxy, cell, cell)
    counts = rasterize(
        [(g, 1) for g in foot.geometry], out_shape=(height, width), transform=transform,
        fill=0, merge_alg=MergeAlg.add, dtype="uint16",
    )
    if area_geom.is_empty or area_geom.geom_type in ("Point", "LineString"):
        mask = counts >= 0
    else:
        mask = rasterize([(area_geom, 1)], out_shape=(height, width), transform=transform, fill=0, dtype="uint8").astype(bool)
    return counts, transform, crs, mask


def write_outputs(out_dir: str | Path, findings, summary, df, foot_gdf, coverage) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    csv = out / "qa_images.csv"
    df.drop(columns=["path"], errors="ignore").to_csv(csv, index=False)
    written.append(csv)
    js = out / "qa_summary.json"
    js.write_text(json.dumps({"summary": summary, "findings": [f.__dict__ for f in findings]}, indent=2, default=str), encoding="utf-8")
    written.append(js)
    if "x" in df and df["x"].notna().any() and foot_gdf is not None:
        pts = gpd.GeoDataFrame(df[df["x"].notna()].drop(columns=["path"], errors="ignore"),
                               geometry=gpd.points_from_xy(df.loc[df["x"].notna(), "x"], df.loc[df["x"].notna(), "y"]), crs=foot_gdf.crs)
        pts = pts.assign(time=pts["time"].astype(str))
        p = out / "qa_positions.geojson"
        pts.to_crs(4326).to_file(p, driver="GeoJSON")
        written.append(p)
        p = out / "qa_footprints.geojson"
        foot_gdf.to_crs(4326).to_file(p, driver="GeoJSON")
        written.append(p)
    if coverage is not None:
        counts, transform, crs, mask = coverage
        p = out / "qa_coverage.tif"
        with rasterio.open(p, "w", driver="GTiff", height=counts.shape[0], width=counts.shape[1], count=1,
                           dtype="uint16", crs=crs, transform=transform, compress="deflate") as dst:
            dst.write(counts, 1)
        written.append(p)
        weak = ((counts < 3) & mask).astype("uint8")
        geoms = [shape(g) for g, v in shapes(weak, mask=weak.astype(bool), transform=transform) if v == 1]
        if geoms:
            gdf = gpd.GeoDataFrame({"issue": ["fewer than 3 images"] * len(geoms)}, geometry=geoms, crs=crs)
            p = out / "qa_weak_coverage.geojson"
            gdf.to_crs(4326).to_file(p, driver="GeoJSON")
            written.append(p)
    return written


def format_report(findings: list[Finding], summary: dict) -> str:
    lines = ["Summary:"]
    for k, v in summary.items():
        lines.append(f"  {k:<26}{v}")
    lines.append("")
    lines.append("Findings:")
    for f in findings:
        lines.append(f"  [{f.level:<5}] {f.code:<14} {f.message}")
    return "\n".join(lines)
