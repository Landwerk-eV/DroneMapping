"""Mission design maths: GSD, overlap, photo interval, speed, flight lines, battery estimate.

The output of this module is a *parameter sheet* to type into a mission planner (Dronelink) plus
GeoJSON files (flight lines, expected photo positions) to inspect in QGIS. It deliberately does not
write DJI KMZ files: Dronelink produces those (see docs, "Plan the mission in Dronelink").
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Point

from .camera import CameraProfile

# Common shutter speeds (1/x s) offered as a recommendation, fastest last.
STANDARD_SHUTTERS = (500, 640, 800, 1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000, 6400, 8000)

# Planning assumptions. They are conservative defaults, not DJI figures: calibrate them with your
# own logged flights (see docs/development/validation-status.md).
DEFAULT_VMAX_MPS = 8.0
DEFAULT_TURN_S = 6.0
DEFAULT_OVERHEAD_S = 120.0
DEFAULT_BATTERY_MIN = 15.0


@dataclass
class PhotoGeometry:
    agl_m: float
    gsd_cm: float
    footprint_across_m: float
    footprint_along_m: float
    front_overlap: float
    side_overlap: float
    line_spacing_m: float
    photo_spacing_m: float
    interval_s: float
    speed_mps: float
    shutter_min_denominator: int
    blur_px_at_shutter: float


def choose_interval(
    camera: CameraProfile, spacing_m: float, vmax_mps: float, override: float | None = None
) -> tuple[float, float]:
    """Pick the camera interval and resulting ground speed.

    The speed is ``spacing / interval`` so that the requested front overlap is met exactly.
    The smallest allowed interval whose speed does not exceed ``vmax_mps`` is chosen.
    """
    if override is not None:
        if override < camera.min_interval_s:
            raise ValueError(
                f"Interval {override:g} s is below the camera minimum of {camera.min_interval_s:g} s "
                f"for {camera.name}; photos would be skipped."
            )
        return float(override), spacing_m / override
    for t in sorted(camera.intervals_s):
        if spacing_m / t <= vmax_mps:
            return float(t), spacing_m / t
    t = max(camera.intervals_s)
    return float(t), spacing_m / t


def shutter_for_blur(speed_mps: float, gsd_m: float, max_blur_px: float = 0.5) -> int:
    """Smallest standard shutter denominator (1/x s) keeping motion blur below ``max_blur_px``."""
    needed = speed_mps / (max_blur_px * gsd_m)
    for den in STANDARD_SHUTTERS:
        if den >= needed:
            return den
    return STANDARD_SHUTTERS[-1]


def photo_geometry(
    camera: CameraProfile,
    agl_m: float,
    front: float,
    side: float,
    vmax_mps: float = DEFAULT_VMAX_MPS,
    interval_s: float | None = None,
) -> PhotoGeometry:
    if not 0 < front < 1 or not 0 < side < 1:
        raise ValueError("Overlaps must be fractions between 0 and 1 (e.g. 0.8 for 80 %).")
    if agl_m <= 0:
        raise ValueError("Height above ground must be positive.")
    across, along = camera.footprint_m(agl_m)
    line_spacing = across * (1 - side)
    photo_spacing = along * (1 - front)
    interval, speed = choose_interval(camera, photo_spacing, vmax_mps, interval_s)
    gsd = camera.gsd_m(agl_m)
    den = shutter_for_blur(speed, gsd)
    return PhotoGeometry(
        agl_m=agl_m,
        gsd_cm=gsd * 100,
        footprint_across_m=across,
        footprint_along_m=along,
        front_overlap=front,
        side_overlap=side,
        line_spacing_m=line_spacing,
        photo_spacing_m=photo_spacing,
        interval_s=interval,
        speed_mps=speed,
        shutter_min_denominator=den,
        blur_px_at_shutter=speed / den / gsd,
    )


# --------------------------------------------------------------------------- flight lines

def read_aoi(path: str | Path) -> gpd.GeoDataFrame:
    """Read the area of interest (any vector format) and return a single-row GeoDataFrame in WGS84."""
    gdf = gpd.read_file(path)
    if gdf.empty:
        raise ValueError(f"No features in {path}")
    if gdf.crs is None:
        gdf = gdf.set_crs(4326)
    geom = gdf.to_crs(4326).union_all()
    if geom.geom_type not in ("Polygon", "MultiPolygon"):
        raise ValueError("The area of interest must contain polygons.")
    return gpd.GeoDataFrame({"name": ["aoi"]}, geometry=[geom], crs=4326)


def auto_heading(geom) -> float:
    """Compass bearing (0-180, clockwise from north) of the longest side of the minimum rotated rectangle."""
    rect = geom.minimum_rotated_rectangle
    xs, ys = rect.exterior.coords.xy
    best_len, best_az = -1.0, 0.0
    for i in range(2):
        dx, dy = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        length = math.hypot(dx, dy)
        if length > best_len:
            best_len = length
            best_az = math.degrees(math.atan2(dx, dy)) % 180.0
    return best_az


def _line_parts(geom) -> list[LineString]:
    if geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    if isinstance(geom, MultiLineString):
        return list(geom.geoms)
    if hasattr(geom, "geoms"):
        out: list[LineString] = []
        for g in geom.geoms:
            out.extend(_line_parts(g))
        return out
    return []


def flight_lines(area, heading_deg: float, spacing_m: float, min_leg_m: float = 1.0) -> list[LineString]:
    """Parallel serpentine flight legs covering ``area`` (projected, metres).

    ``heading_deg`` is the compass bearing of the legs (0 = north, 90 = east).
    """
    cx, cy = area.centroid.coords[0]
    theta = 90.0 - heading_deg  # math angle of the flight direction
    rot = affinity.rotate(area, -theta, origin=(cx, cy))
    minx, miny, maxx, maxy = rot.bounds
    height = maxy - miny
    n = max(1, math.ceil(height / spacing_m))
    y0 = miny + (height - (n - 1) * spacing_m) / 2.0
    legs: list[LineString] = []
    for i in range(n):
        y = y0 + i * spacing_m
        probe = LineString([(minx - 1.0, y), (maxx + 1.0, y)])
        parts = [p for p in _line_parts(probe.intersection(rot)) if p.length >= min_leg_m]
        parts.sort(key=lambda p: min(p.coords[0][0], p.coords[-1][0]))
        parts = [LineString(sorted(p.coords, key=lambda c: c[0])) for p in parts]
        if i % 2 == 1:
            parts = [LineString(list(p.coords)[::-1]) for p in reversed(parts)]
        legs.extend(parts)
    return [affinity.rotate(leg, theta, origin=(cx, cy)) for leg in legs]


def photo_positions(legs: list[LineString], spacing_m: float) -> list[tuple[int, int, float, Point]]:
    out = []
    for i, leg in enumerate(legs):
        dists = list(np.arange(0.0, leg.length + 1e-9, spacing_m))
        for k, d in enumerate(dists):
            out.append((i, k, float(d), leg.interpolate(d)))
    return out


def _azimuth(line: LineString) -> float:
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    return math.degrees(math.atan2(x1 - x0, y1 - y0)) % 360.0


# --------------------------------------------------------------------------- plan

@dataclass
class MissionPlan:
    geometry: PhotoGeometry
    camera: str
    aoi_area_ha: float
    buffer_m: float
    heading_deg: float
    n_legs: int
    line_length_km: float
    n_photos: int
    flight_time_min: float
    battery_min_assumed: float
    n_batteries: int
    utm_epsg: int

    def as_dict(self) -> dict:
        d = asdict(self)
        d["geometry"] = asdict(self.geometry)
        return d


def _flight_time_s(line_length_m: float, n_legs: int, speed: float, turn_s: float, overhead_s: float) -> float:
    return line_length_m / speed + max(0, n_legs - 1) * turn_s + overhead_s


def plan_mission(
    aoi_path: str | Path,
    camera: CameraProfile,
    agl_m: float,
    front: float,
    side: float,
    out_dir: str | Path | None = None,
    heading_deg: float | None = None,
    buffer_m: float | None = None,
    vmax_mps: float = DEFAULT_VMAX_MPS,
    interval_s: float | None = None,
    turn_s: float = DEFAULT_TURN_S,
    overhead_s: float = DEFAULT_OVERHEAD_S,
    battery_min: float = DEFAULT_BATTERY_MIN,
) -> MissionPlan:
    geo = photo_geometry(camera, agl_m, front, side, vmax_mps, interval_s)
    aoi = read_aoi(aoi_path)
    utm = aoi.estimate_utm_crs()
    area = aoi.to_crs(utm).geometry.iloc[0]
    buf = geo.line_spacing_m if buffer_m is None else buffer_m
    flown = area.buffer(buf, join_style="mitre", mitre_limit=2.0) if buf > 0 else area
    heading = auto_heading(area) if heading_deg is None else heading_deg % 360.0
    legs = flight_lines(flown, heading, geo.line_spacing_m)
    if not legs:
        raise ValueError("No flight lines could be generated; is the area of interest too small?")
    points = photo_positions(legs, geo.photo_spacing_m)
    total_len = sum(leg.length for leg in legs)
    time_s = _flight_time_s(total_len, len(legs), geo.speed_mps, turn_s, overhead_s)
    plan = MissionPlan(
        geometry=geo,
        camera=camera.name,
        aoi_area_ha=area.area / 1e4,
        buffer_m=buf,
        heading_deg=heading,
        n_legs=len(legs),
        line_length_km=total_len / 1e3,
        n_photos=len(points),
        flight_time_min=time_s / 60.0,
        battery_min_assumed=battery_min,
        n_batteries=max(1, math.ceil(time_s / 60.0 / battery_min)),
        utm_epsg=utm.to_epsg() or 0,
    )
    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        lines = gpd.GeoDataFrame(
            {"leg": range(1, len(legs) + 1), "length_m": [leg.length for leg in legs],
             "bearing_deg": [_azimuth(leg) for leg in legs]},
            geometry=legs, crs=utm,
        )
        pts = gpd.GeoDataFrame(
            {"leg": [p[0] + 1 for p in points], "seq": [p[1] for p in points],
             "dist_m": [p[2] for p in points], "photo_no": range(1, len(points) + 1)},
            geometry=[p[3] for p in points], crs=utm,
        )
        flown_gdf = gpd.GeoDataFrame({"name": ["aoi_buffered"]}, geometry=[flown], crs=utm)
        lines.to_crs(4326).to_file(out / "flight_lines.geojson", driver="GeoJSON")
        pts.to_crs(4326).to_file(out / "photo_points.geojson", driver="GeoJSON")
        flown_gdf.to_crs(4326).to_file(out / "aoi_buffered.geojson", driver="GeoJSON")
    return plan


def quick_table(
    camera: CameraProfile,
    area_ha: float,
    agls: list[float],
    front: float,
    side: float,
    vmax_mps: float = DEFAULT_VMAX_MPS,
    turn_s: float = DEFAULT_TURN_S,
    overhead_s: float = DEFAULT_OVERHEAD_S,
    battery_min: float = DEFAULT_BATTERY_MIN,
) -> list[dict]:
    """Rough planning table for a square area of ``area_ha`` hectares at several heights."""
    rows = []
    side_m = math.sqrt(area_ha * 1e4)
    for agl in agls:
        g = photo_geometry(camera, agl, front, side, vmax_mps)
        span = side_m + 2 * g.line_spacing_m
        n_lines = math.ceil(span / g.line_spacing_m)
        length = n_lines * span
        t = _flight_time_s(length, n_lines, g.speed_mps, turn_s, overhead_s)
        rows.append(
            {
                "agl_m": agl,
                "gsd_cm": g.gsd_cm,
                "line_spacing_m": g.line_spacing_m,
                "photo_spacing_m": g.photo_spacing_m,
                "interval_s": g.interval_s,
                "speed_mps": g.speed_mps,
                "photos": n_lines * (math.floor(span / g.photo_spacing_m) + 1),
                "time_min": t / 60,
                "batteries": max(1, math.ceil(t / 60 / battery_min)),
            }
        )
    return rows


def format_plan(plan: MissionPlan) -> str:
    g = plan.geometry
    lines = [
        f"Camera mode          : {plan.camera}",
        f"Area (flown AOI)     : {plan.aoi_area_ha:.2f} ha (+{plan.buffer_m:.0f} m buffer for flight lines)",
        "",
        "--- Enter in Dronelink (Mapping plan) --------------------------------",
        f"Altitude AGL         : {g.agl_m:.0f} m  -> GSD {g.gsd_cm:.2f} cm/px",
        f"Front / side overlap : {g.front_overlap*100:.0f} % / {g.side_overlap*100:.0f} %",
        f"Flight direction     : {plan.heading_deg:.0f} deg (compass bearing of the flight lines)",
        f"Speed                : {g.speed_mps:.1f} m/s  (= photo spacing {g.photo_spacing_m:.1f} m / interval {g.interval_s:g} s)",
        f"Line spacing         : {g.line_spacing_m:.1f} m   Footprint {g.footprint_across_m:.0f} x {g.footprint_along_m:.0f} m",
        "",
        "--- Set in DJI Fly ---------------------------------------------------",
        f"Timed shooting       : {g.interval_s:g} s interval, photo size from profile ({plan.camera})",
        f"Shutter speed        : 1/{g.shutter_min_denominator} s or faster "
        f"(motion blur ~{g.blur_px_at_shutter:.2f} px at {g.speed_mps:.1f} m/s)",
        "",
        "--- Expected ---------------------------------------------------------",
        f"Flight legs          : {plan.n_legs}   Line length {plan.line_length_km:.2f} km",
        f"Photos               : ~{plan.n_photos}",
        f"Flight time          : ~{plan.flight_time_min:.0f} min -> {plan.n_batteries} battery(ies) "
        f"at {plan.battery_min_assumed:g} min usable each (assumption)",
    ]
    return "\n".join(lines)


def format_table(rows: list[dict], camera: CameraProfile, area_ha: float, front: float, side: float) -> str:
    head = (
        f"{camera.name}: {area_ha:g} ha square area, overlap {front*100:.0f} % front / {side*100:.0f} % side "
        "(rough estimate)\n"
        "AGL m | GSD cm/px | line sp. m | photo sp. m | interval s | speed m/s | photos | time min | batteries\n"
        "------+-----------+------------+-------------+------------+-----------+--------+----------+----------"
    )
    body = [
        f"{r['agl_m']:5.0f} | {r['gsd_cm']:9.2f} | {r['line_spacing_m']:10.1f} | {r['photo_spacing_m']:11.1f} | "
        f"{r['interval_s']:10g} | {r['speed_mps']:9.1f} | {r['photos']:6d} | {r['time_min']:8.0f} | {r['batteries']:9d}"
        for r in rows
    ]
    return head + "\n" + "\n".join(body)
