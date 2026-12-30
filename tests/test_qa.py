import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from dronemap import gcp, images, planner, synthetic

CENTER = (550100.0, 5700075.0)


def _aoi(size=(150.0, 100.0)):
    cx, cy = CENTER
    return gpd.GeoDataFrame(geometry=[box(cx - size[0] / 2, cy - size[1] / 2, cx + size[0] / 2, cy + size[1] / 2)], crs=32632)


def _codes(findings):
    return {f.code: f.level for f in findings}


def _run(folder, camera, aoi=None, expected=None):
    df = images.scan_folder(folder)
    return images.analyse(df, camera, aoi, expected_photos=expected)


def test_complete_survey_is_clean(tmp_path, tiny_camera):
    photos = synthetic.make_survey_photos(tmp_path, tiny_camera, size_m=(150, 100), center_utm=CENTER)
    findings, summary, *_ = _run(tmp_path, tiny_camera, _aoi(), expected=len(photos))
    codes = _codes(findings)
    assert codes.get("ALL_CLEAR") == "OK"
    assert summary["pct_aoi_below_3_images"] < 2


def test_missed_shots_are_detected_from_time_gaps(tmp_path, tiny_camera):
    photos = synthetic.make_survey_photos(tmp_path, tiny_camera, size_m=(150, 100), center_utm=CENTER, skip=(10, 11, 30))
    findings, summary, *_ = _run(tmp_path, tiny_camera, expected=len(photos) + 3)
    assert summary["missed_shots_est"] == 3
    assert "MISSED_SHOTS" in _codes(findings)


def test_unflown_edge_legs_are_a_coverage_problem(tmp_path, tiny_camera):
    synthetic.make_survey_photos(tmp_path, tiny_camera, size_m=(150, 100), center_utm=CENTER, skip_legs=(0, 1))
    findings, summary, *_ = _run(tmp_path, tiny_camera, _aoi())
    assert _codes(findings).get("COVERAGE") in ("WARN", "ERROR")
    assert summary["pct_aoi_below_3_images"] > 2


def test_one_missing_leg_is_tolerated_at_70_percent_side_overlap(tmp_path, tiny_camera):
    synthetic.make_survey_photos(tmp_path, tiny_camera, size_m=(150, 100), center_utm=CENTER, skip_legs=(1,))
    findings, summary, *_ = _run(tmp_path, tiny_camera, _aoi())
    assert _codes(findings).get("COVERAGE") == "OK"
    assert "MISSED_SHOTS" in _codes(findings)  # but the time gap still shows that something was skipped


def test_tilted_camera_is_flagged(tmp_path, tiny_camera):
    synthetic.make_survey_photos(tmp_path, tiny_camera, size_m=(60, 40), center_utm=CENTER, pitch=-60.0)
    findings, *_ = _run(tmp_path, tiny_camera)
    assert "NOT_NADIR" in _codes(findings)


def test_photos_without_gps_are_reported(tmp_path, tiny_camera):
    from PIL import Image

    Image.new("RGB", (80, 60)).save(tmp_path / "a.jpg")
    Image.new("RGB", (80, 60)).save(tmp_path / "b.jpg")
    findings, *_ = _run(tmp_path, tiny_camera)
    assert _codes(findings).get("NO_GPS") == "ERROR"


def test_qa_outputs_are_written(tmp_path, tiny_camera):
    synthetic.make_survey_photos(tmp_path / "p", tiny_camera, size_m=(60, 40), center_utm=CENTER)
    findings, summary, df, foot, cov = _run(tmp_path / "p", tiny_camera, _aoi((60, 40)))
    written = {p.name for p in images.write_outputs(tmp_path / "qa", findings, summary, df, foot, cov)}
    assert {"qa_images.csv", "qa_summary.json", "qa_coverage.tif"} <= written
    assert "n_images" in images.format_report(findings, summary)


def test_gcp_checker(tmp_path):
    good = ["EPSG:32632"]
    for k in range(5):
        for im in range(3):
            good.append(f"{550000 + k * 10} {5700000 + k * 5} 101.5 {100 + im} {200 + k} DJI_{k}{im}.JPG GCP{k}")
    f = tmp_path / "gcp_list.txt"
    f.write_text("\n".join(good), encoding="utf-8")
    findings, stats = gcp.check_gcp_file(f)
    assert stats["n_gcps"] == 5 and _codes(findings) == {"ALL_CLEAR": "OK"}

    f.write_text("\n".join(good[:7] + ["bad line"]), encoding="utf-8")
    findings, _ = gcp.check_gcp_file(f)
    codes = _codes(findings)
    assert codes["COLUMNS"] == "ERROR" and codes["FEW_GCPS"] == "WARN"

    f.write_text("550000 5700000 1 1 1 a.jpg\n", encoding="utf-8")
    assert _codes(gcp.check_gcp_file(f)[0])["HEADER"] == "ERROR"


def test_flight_lines_cover_the_area():
    area = box(0, 0, 200, 100)
    legs = planner.flight_lines(area, 90.0, 25.0)
    assert len(legs) in (4, 5)
    ys = sorted(round(leg.coords[0][1], 3) for leg in legs)
    assert min(ys) >= 0 and max(ys) <= 100
    assert all(abs(b - a - 25) < 1e-6 for a, b in zip(ys, ys[1:]))
    assert all(isinstance(pt[3].x, float) for pt in planner.photo_positions(legs, 10.0))
    assert pd.Series([leg.length for leg in legs]).min() > 150
