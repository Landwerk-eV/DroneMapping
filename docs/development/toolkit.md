# Toolkit and tests

The `dronemap` Python package (`src/dronemap/`) backs the cookbook. It is deliberately small and
depends on the usual geospatial stack: numpy, pandas, scipy, shapely, pyproj, rasterio, geopandas, pyogrio,
scikit-learn, scikit-image, pillow, pyyaml. Python 3.10 or newer.

## Modules

```mermaid
flowchart LR
    cli --> planner & images & gcp & odm & schema & classify & review & validate & demo
    planner --> camera
    images --> camera
    classify --> schema
    review --> schema
    validate --> schema
    demo --> synthetic & classify & review & validate & planner & images
```

| Module | Responsibility | Notes |
|---|---|---|
| `camera.py` | Camera profiles; GSD, footprint | Values in one place; EXIF check in `images.py` |
| `planner.py` | Overlap → spacing, speed, interval, blur; flight lines; photos; batteries; comparison table | Flight lines are parallel lines over the buffered AOI, in the local UTM zone |
| `images.py` | Read EXIF/XMP; flights; missed shots; nadir; height; coverage raster; findings | Findings have a level (`OK`, `INFO`, `WARN`, `ERROR`) and a code |
| `gcp.py` | Check an ODM `gcp_list.txt` | |
| `odm.py` | Presets; docker command; WebODM option list | Option names verified against ODM 3.6.x |
| `schema.py` | Class scheme (YAML), validation, Markdown table, QGIS style, embedded style in GeoPackage | |
| `classify.py` | SLIC segments, features, Random Forest, spatial-block CV, vectorise, review fields, retrain | Work resolution 10 cm; refuses > 6 × 10⁷ pixels |
| `review.py` | Review statistics, consistency checks, merge, minimum mapping unit, final product | |
| `validate.py` | Stratified blind sample; Olofsson et al. (2014) estimators; output files | |
| `synthetic.py` | Synthetic scene with truth; fake survey photos with EXIF; simulated reviewer and reference labels | **Test and demo only** |
| `demo.py` | The whole workflow on synthetic data | |
| `cli.py` | Argument parsing, messages, exit codes | Errors are printed as `error: ...` |
| `data/classes.yaml` | The default class scheme | Packaged with the library |

## Design rules

* **Functions return data; the CLI prints it.** Every module can be used from Python or a notebook.
* **Never overwrite reviewed work.** `retrain` refuses to write to its input.
* **Report, don't guess.** Unknown ids, empty classes, unknown review states and missing columns are errors with a message that says how to fix them.
* **Honest outputs.** The training score is labelled optimistic, `conf` is labelled "vote share, not calibrated", the demo is labelled synthetic.
* **Seeded.** Random choices (synthetic scene, sampling, Random Forest) use explicit seeds, so runs with the same software versions repeat.
* **Plain files.** CSV, GeoJSON, GeoPackage, GeoTIFF, JSON, YAML.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

32 tests, about 20 seconds. They use a small synthetic scene (`tests/conftest.py`) and fake photos with the
Mini 5 Pro **optics** at 80 × 60 px so that they are fast. The list of what is covered, and what is not, is on the
[Validation status](validation-status.md) page.

A test is worth adding when it would have caught a real mistake. The most valuable existing tests:

| Test | Catches |
|---|---|
| `test_olofsson_matches_hand_calculation` | A wrong accuracy estimator |
| `test_unflown_edge_legs_are_a_coverage_problem` | Missing outer flight lines that time-gap checks cannot see |
| `test_retrain_keeps_reviewed_polygons_unchanged` | Loss of human work |
| `test_finalize_rejects_invalid_class_ids` | Editing mistakes reaching the product |
| `test_interval_below_camera_minimum_is_rejected` | A plan that would drop photos |

## Documentation build

```powershell
.\.venv\Scripts\python.exe -m mkdocs build --strict    # to site/
.\.venv\Scripts\python.exe -m mkdocs serve             # http://127.0.0.1:8000
```

`--strict` turns warnings (missing pages, broken links and anchors) into errors.

## Known limits

* One orthophoto at a time (about 60 ha at 10 cm). No tiling, no multi-temporal analysis.
* RGB only. No radiometric calibration; results depend on light. Fly under stable light.
* No KMZ/WPML output; no direct connection to Dronelink, WebODM or QGIS (it exchanges files).
* The Python API is not stable before version 1.0.
* No GUI; QGIS is the GUI.

See the [roadmap](roadmap.md).
