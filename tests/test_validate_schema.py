import numpy as np
import pytest

from dronemap import validate
from dronemap.schema import load_scheme, qml_style


def test_olofsson_matches_hand_calculation():
    # strata (map classes) of 100 and 300 area units; 50 samples each
    est = validate.olofsson(np.array([[40, 10], [5, 45]]), np.array([100.0, 300.0]))
    assert est["overall_accuracy"] == pytest.approx(0.875)
    assert est["overall_accuracy_se"] == pytest.approx(np.sqrt((0.25**2 * 0.8 * 0.2 + 0.75**2 * 0.9 * 0.1) / 49))
    assert est["users_accuracy"] == pytest.approx([0.8, 0.9])
    assert est["producers_accuracy"] == pytest.approx([0.2 / 0.275, 0.675 / 0.725])
    assert est["area_adjusted"] == pytest.approx([110, 290])
    # producer's accuracy SE, class 1 (hand-derived from Olofsson et al. 2014, eq. 7)
    assert est["producers_accuracy_se"][0] == pytest.approx(0.0862, abs=1e-4)
    assert est["area_adjusted_ci95"][0] == pytest.approx(1.96 * 400 * np.sqrt((0.25**2 * 0.16 + 0.75**2 * 0.09) / 49))


def test_unweighted_accuracy_is_not_the_area_weighted_one():
    # a rare class that is mapped badly barely changes the unweighted figure but matters per area
    est = validate.olofsson(np.array([[50, 0], [25, 25]]), np.array([900.0, 100.0]))
    assert est["overall_accuracy_unweighted"] == pytest.approx(0.75)
    assert est["overall_accuracy"] == pytest.approx(0.9 + 0.1 * 0.5)


def test_every_mapped_class_needs_samples():
    with pytest.raises(ValueError, match="no sample units"):
        validate.olofsson(np.array([[10, 0], [0, 0]]), np.array([50.0, 50.0]))


def test_allocation_oversamples_rare_classes():
    n = validate.allocate({1: 500, 2: 300, 3: 10, 4: 190}, 300, min_per_class=30)
    assert n[3] == 30 and sum(n.values()) == pytest.approx(300, abs=2)
    assert n[1] > n[2] > n[4]


def test_class_scheme_is_consistent():
    sc = load_scheme()
    assert 99 in sc.ids and 99 not in [c.id for c in sc.trainable]
    assert len({c.color for c in sc.classes}) == len(sc.classes)
    qml = qml_style(sc)
    assert qml.startswith("<!DOCTYPE qgis") and 'value="9"' in qml


def test_custom_scheme_is_validated(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("classes:\n  - {id: 1, key: a, name: A, color: '#ff0000'}\n  - {id: 1, key: b, name: B, color: '#00ff00'}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_scheme(bad)
    no_unknown = tmp_path / "nu.yaml"
    no_unknown.write_text("classes:\n  - {id: 1, key: a, name: A, color: '#ff0000'}\n  - {id: 2, key: b, name: B, color: '#00ff00'}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown"):
        load_scheme(no_unknown)
