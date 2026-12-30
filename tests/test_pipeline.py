import shutil

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

from dronemap import classify, review, synthetic, validate
from dronemap.cli import main as cli_main


def test_first_pass_classification(classified, scene, scheme):
    out, s = classified
    gdf = gpd.read_file(s["output"], layer="lulc")
    assert {"poly_id", "class_auto", "class_final", "conf", "review", "prio", "area_m2"} <= set(gdf.columns)
    assert (gdf["class_auto"] == gdf["class_final"]).all()
    assert set(gdf["class_final"]) <= set(scheme.ids)
    assert gdf.geometry.is_valid.all()
    assert gdf["area_m2"].sum() == pytest.approx(120 * 90, rel=0.01)
    assert gdf.loc[gdf["review"] == "todo", "conf"].max() < 0.7
    assert (gdf.loc[gdf["prio"] > 0, "prio"].sort_values().to_numpy() == np.arange(1, (gdf["prio"] > 0).sum() + 1)).all()
    assert synthetic.truth_agreement(s["output"], scene["truth"]) > 0.80
    assert (out / "lulc_v1.model.joblib").exists() and (out / "lulc_v1.meta.json").exists()


def test_retrain_keeps_reviewed_polygons_unchanged(classified, scene, scheme, tmp_path):
    out, s = classified
    work = tmp_path / "work"
    shutil.copytree(out, work)
    v1 = work / "lulc_v1.gpkg"
    r = synthetic.simulate_review(v1, scene["truth"], 8, scheme=scheme)
    assert r["reviewed"] >= 8
    before = gpd.read_file(v1, layer="lulc")
    reviewed = before[before["review"].isin(["ok", "changed"])]
    s2 = classify.run(scene["ortho"], scene["training"], work, dsm=scene["dsm"], dtm=scene["dtm"], scheme=scheme, previous=v1, log=lambda *_: None)
    assert s2["output"].endswith("lulc_v2.gpkg") and v1.exists()
    after = gpd.read_file(s2["output"], layer="lulc")
    kept = after[after["review"].isin(["ok", "changed"])]
    assert len(kept) == len(reviewed)
    # same total area and same class per reviewed area (geometry may move by at most one work pixel)
    for cls in set(reviewed["class_final"]):
        a0 = reviewed.loc[reviewed["class_final"] == cls, "area_m2"].sum()
        a1 = kept.loc[kept["class_final"] == cls, "area_m2"].sum()
        assert a1 == pytest.approx(a0, rel=0.03)
    assert (kept["prio"] == 0).all()
    assert (after.loc[after["review"] == "todo", "prio"] > 0).all()


def test_retrain_refuses_to_overwrite_reviewed_file(classified, scene, scheme):
    out, s = classified
    with pytest.raises(ValueError, match="overwrite"):
        classify.run(scene["ortho"], scene["training"], out, dsm=scene["dsm"], dtm=scene["dtm"], scheme=scheme, previous=s["output"], output=s["output"], log=lambda *_: None)


def test_review_stats_and_finalize(classified, scene, scheme, tmp_path):
    out, s = classified
    work = tmp_path / "w.gpkg"
    shutil.copy(s["output"], work)
    synthetic.simulate_review(work, scene["truth"], 6, scheme=scheme)
    st = review.review_stats(work, scheme)
    assert st["by_state"]["ok"]["polygons"] + st["by_state"]["changed"]["polygons"] >= 6
    assert not st["issues"] or all("unknown" in i for i in st["issues"])

    final = tmp_path / "final.gpkg"
    sf = review.finalize(work, final, scheme, mmu_m2=25, enforce_mmu=True, allow_unknown=True, survey="test", date="2026-06-12")
    g = gpd.read_file(final, layer="lulc_final")
    assert sf["polygons_out"] <= sf["polygons_in"] and len(g) == sf["polygons_out"]
    assert {"class_id", "class_key", "class_name", "clc", "eunis", "area_ha", "human_pct", "survey"} <= set(g.columns)
    assert (g["area_m2"] >= 25 - 1e-6).all()
    assert g["area_ha"].sum() == pytest.approx(gpd.read_file(work, layer="lulc")["area_m2"].sum() / 1e4, rel=1e-3)
    # no two touching polygons of the same class remain
    for i, geom in enumerate(g.geometry):
        for j in g.sindex.query(geom, predicate="intersects"):
            if j > i and g.at[j, "class_id"] == g.at[i, "class_id"]:
                assert geom.intersection(g.geometry.iloc[j]).length < 1e-6
    assert (tmp_path / "final_class_areas.csv").exists()


def test_finalize_rejects_invalid_class_ids(classified, scheme, tmp_path):
    out, s = classified
    bad = tmp_path / "bad.gpkg"
    shutil.copy(s["output"], bad)
    # plain sqlite cannot edit a GPKG with spatial triggers, so rewrite through geopandas like a GIS would
    g = gpd.read_file(bad, layer="lulc")
    g.loc[0, "class_final"] = 55
    bad.unlink()
    g.to_file(bad, layer="lulc", driver="GPKG")
    with pytest.raises(ValueError, match="not in the class scheme"):
        review.finalize(bad, tmp_path / "x.gpkg", scheme)


def test_sampling_and_validation_roundtrip(classified, scene, scheme, tmp_path):
    out, s = classified
    final = tmp_path / "final.gpkg"
    review.finalize(s["output"], final, scheme, enforce_mmu=True, allow_unknown=True)
    d = validate.draw_sample(final, tmp_path / "val", scheme, n_total=120, min_per_class=10, seed=3)
    pts = gpd.read_file(tmp_path / "val" / "validation_points.gpkg", layer="points")
    assert len(pts) == d["n_total"] and pts["ref_class"].isna().all()
    assert "map_class" not in pts.columns  # blind: the labeller must not see the map class
    assert pts["point_id"].is_unique
    assert all(v >= 10 for v in d["n_per_class"].values())
    key = pd.read_csv(tmp_path / "val" / "validation_key.csv")
    # every point falls inside a polygon of its stratum
    final_g = gpd.read_file(final, layer="lulc_final")
    joined = gpd.sjoin(pts.merge(key, on="point_id")[["point_id", "map_class", "geometry"]].set_geometry("geometry"), final_g[["class_id", "geometry"]], how="left", predicate="within")
    assert (joined["map_class"] == joined["class_id"]).mean() > 0.99

    ref = synthetic.label_points_from_truth(tmp_path / "val" / "validation_points.gpkg", scene["truth"], tmp_path / "ref.csv")
    est = validate.assess(tmp_path / "val" / "validation_key.csv", ref, tmp_path / "val" / "validation_design.json", scheme)
    true_acc = synthetic.truth_agreement(final, scene["truth"], field="class_id", layer="lulc_final")
    assert abs(est["overall_accuracy"] - true_acc) < 3 * est["overall_accuracy_se"] + 0.02
    assert est["area_adjusted"].sum() == pytest.approx(est["area_mapped"].sum())
    files = validate.write_assessment(est, tmp_path / "val")
    assert all(p.exists() for p in files)
    assert "Overall accuracy" in validate.format_assessment(est)


def test_unlabelled_points_are_reported(classified, scene, scheme, tmp_path):
    out, s = classified
    final = tmp_path / "final.gpkg"
    review.finalize(s["output"], final, scheme, enforce_mmu=True, allow_unknown=True)
    validate.draw_sample(final, tmp_path / "val", scheme, n_total=100, min_per_class=10)
    ref = synthetic.label_points_from_truth(tmp_path / "val" / "validation_points.gpkg", scene["truth"], tmp_path / "ref.csv")
    df = pd.read_csv(ref)
    df.loc[:9, "ref_class"] = np.nan
    df.to_csv(ref, index=False)
    est = validate.assess(tmp_path / "val" / "validation_key.csv", ref, tmp_path / "val" / "validation_design.json", scheme)
    assert est["n_unlabelled"] == 10


def test_cli_end_to_end(classified, scene, tmp_path, capsys):
    out, s = classified
    assert cli_main(["plan", "--table", "--area-ha", "10", "--agl", "60,100"]) == 0
    assert "GSD" in capsys.readouterr().out
    assert cli_main(["classes"]) == 0
    assert cli_main(["odm-cmd", str(tmp_path / "proj")]) == 0
    assert "opendronemap/odm" in capsys.readouterr().out
    assert cli_main(["review-stats", s["output"]]) == 0
    capsys.readouterr()
    final = tmp_path / "f.gpkg"
    assert cli_main(["finalize", s["output"], "--out", str(final), "--allow-unknown", "--survey", "cli"]) == 0
    assert cli_main(["sample", str(final), "--out", str(tmp_path / "v"), "--n", "90", "--min-per-class", "10"]) == 0
    capsys.readouterr()
    ref = synthetic.label_points_from_truth(tmp_path / "v" / "validation_points.gpkg", scene["truth"], tmp_path / "r.csv")
    assert cli_main(["validate", "--key", str(tmp_path / "v" / "validation_key.csv"), "--reference", str(ref), "--design", str(tmp_path / "v" / "validation_design.json"), "--out", str(tmp_path / "v")]) == 0
    assert "Overall accuracy" in capsys.readouterr().out
    assert (tmp_path / "v" / "accuracy_summary.json").exists()


def test_cli_reports_errors_instead_of_tracebacks(tmp_path, capsys):
    assert cli_main(["plan", "--aoi", str(tmp_path / "missing.geojson")]) == 2
    assert "error" in capsys.readouterr().err.lower()
    assert cli_main(["finalize", str(tmp_path / "missing.gpkg"), "--out", str(tmp_path / "o.gpkg")]) != 0
