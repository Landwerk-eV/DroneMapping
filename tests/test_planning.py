import json
import math

import pytest

from dronemap import odm, planner
from dronemap.camera import get_profile


def test_gsd_and_footprint_scale_linearly_with_height():
    cam = get_profile("mini5pro-50mp")
    assert cam.gsd_m(120) == pytest.approx(2 * cam.gsd_m(60))
    long_side, short_side = cam.footprint_m(60)
    assert long_side == pytest.approx(60 * cam.sensor_width_mm / cam.focal_length_mm)
    assert short_side == pytest.approx(long_side * 6144 / 8192)
    assert cam.agl_for_gsd(cam.gsd_m(75)) == pytest.approx(75)


def test_photo_geometry_matches_overlap_and_camera_limits():
    cam = get_profile("mini5pro-50mp")
    g = planner.photo_geometry(cam, 60, 0.8, 0.7)
    assert g.line_spacing_m == pytest.approx(g.footprint_across_m * 0.3)
    assert g.photo_spacing_m == pytest.approx(g.footprint_along_m * 0.2)
    assert g.interval_s >= 5  # 50 MP mode cannot shoot faster than every 5 s
    assert g.speed_mps == pytest.approx(g.photo_spacing_m / g.interval_s)
    assert g.speed_mps <= 8.0


def test_interval_below_camera_minimum_is_rejected():
    cam = get_profile("mini5pro-50mp")
    with pytest.raises(ValueError, match="below the camera minimum"):
        planner.photo_geometry(cam, 60, 0.8, 0.7, interval_s=2)


def test_high_flight_is_slow_enough_to_not_need_the_speed_cap():
    cam = get_profile("mini5pro-50mp")
    low = planner.photo_geometry(cam, 30, 0.8, 0.7)
    assert low.speed_mps <= 8.0
    assert low.interval_s >= 5
    assert planner.shutter_for_blur(5.0, 0.01) >= 1000


def test_invalid_overlap_is_rejected():
    with pytest.raises(ValueError):
        planner.photo_geometry(get_profile("mini5pro-50mp"), 60, 80, 0.7)


def test_plan_mission_writes_geojson(tmp_path):
    aoi = tmp_path / "aoi.geojson"
    aoi.write_text(json.dumps({
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [[
            [9.0, 49.0], [9.0027, 49.0], [9.0027, 49.00135], [9.0, 49.00135], [9.0, 49.0]]]}}],
    }), encoding="utf-8")
    plan = planner.plan_mission(aoi, get_profile("mini5pro-50mp"), 60, 0.8, 0.7, out_dir=tmp_path / "plan")
    assert 150 < plan.aoi_area_ha * 100 < 600  # roughly 200 x 150 m
    assert plan.n_legs >= 5 and plan.n_photos > 50 and plan.n_batteries >= 1
    assert math.isclose(plan.heading_deg, 90, abs_tol=2) or math.isclose(plan.heading_deg, 270, abs_tol=2)
    for name in ("flight_lines", "photo_points", "aoi_buffered"):
        assert (tmp_path / "plan" / f"{name}.geojson").exists()
    assert "Dronelink" in planner.format_plan(plan)


def test_quick_table_trades_height_against_flight_time():
    cam = get_profile("mini5pro-50mp")
    rows = planner.quick_table(cam, 10, [60, 120], 0.8, 0.7)
    assert rows[0]["photos"] > 2 * rows[1]["photos"]
    assert rows[0]["time_min"] > rows[1]["time_min"]
    assert rows[1]["gsd_cm"] == pytest.approx(2 * rows[0]["gsd_cm"])


def test_odm_presets_and_commands(tmp_path):
    args = odm.build_args("standard", ["--gcp", "gcp_list.txt"])
    assert "--dtm" in args and "--rolling-shutter" in args and args[-2:] == ["--gcp", "gcp_list.txt"]
    assert "--rolling-shutter" not in odm.build_args("standard", rolling_shutter=False)
    assert "--dsm" not in odm.build_args("preview")
    cmd = odm.docker_command(tmp_path / "site1", "standard")
    assert cmd[:3] == ["docker", "run", "--rm"] and "site1" in cmd and odm.DEFAULT_IMAGE in cmd
    assert ("dtm", True) in odm.webodm_options("standard")
    assert ("orthophoto-resolution", "3") in odm.webodm_options("standard")
    with pytest.raises(ValueError):
        odm.build_args("nonsense")
