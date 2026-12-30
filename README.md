# DroneMapping

An open-source workflow for **drone mapping with a DJI Mini 5 Pro + DJI RC 2**, from field preparation to
**land use / land cover (LULC) vector geodata** for environmental studies and species-habitat characterisation,
with a **human in the loop** at the end of the classification.

* **Cookbook** (MkDocs site, `docs/`): *A Prepare* (office) → *B Field* (flying, data collection) → *C Office* (processing, classification, review, validation, delivery), with checklists and forms.
* **Toolkit** (`dronemap`, `src/`): flight-planning maths, photo QA, ODM presets, GCP file check, first-pass classification (segments + Random Forest), review loop with retraining, final product and accuracy validation.
* **Tools used:** OpenDroneMap / WebODM, QGIS, Python (geopandas, rasterio, scikit-learn, ...), Dronelink (web planner, paid plan) and DJI Fly.

Published site: <https://landwerk-ev.github.io/DroneMapping/> (once GitHub Pages is enabled for the repository).

## Status: read this first

The toolkit is tested on **synthetic data** (32 automated tests and a no-drone demo). **No real flight has been
made yet.** The Dronelink plan tier, the KMZ transfer, the camera interval in waypoint missions, the rolling-shutter option, the time and battery estimates and
the QGIS style loading are **unverified**. Accuracy figures in the demo are synthetic and mean nothing for real sites.
See [docs/development/validation-status.md](docs/development/validation-status.md).

The licence is not decided yet; see the roadmap.

## Quick start

Python 3.10 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,docs]"

# the whole workflow on synthetic data, no drone needed (about 30 s)
.\.venv\Scripts\dronemap.exe demo --out demo_out

# tests
.\.venv\Scripts\python.exe -m pytest

# the documentation site
.\.venv\Scripts\python.exe -m mkdocs serve        # http://127.0.0.1:8000
.\.venv\Scripts\python.exe -m mkdocs build --strict
```

On Linux or macOS use `python -m venv .venv`, `.venv/bin/...` and `/` in paths.

Plan a flight over an area (flight height 60 m, default overlap 80 % / 70 %):

```powershell
.\.venv\Scripts\dronemap.exe plan --aoi site\aoi.geojson --agl 60 --out site\plan
.\.venv\Scripts\dronemap.exe plan --table --area-ha 10 --agl 40,60,80,100   # compare heights
```

All commands: `dronemap --help` and the [CLI reference](docs/reference/cli.md).

## Repository layout

| Path | Content |
|---|---|
| `docs/` | The documentation (MkDocs): cookbook, reference, templates, development |
| `mkdocs.yml` | Site configuration and navigation |
| `src/dronemap/` | The Python toolkit |
| `tests/` | Automated tests (pytest) |
| `.github/workflows/docs.yml` | CI: tests, demo smoke test, strict docs build, deploy to GitHub Pages |

## Contributing

Field reports are the most valuable contribution. See [docs/development/contributing.md](docs/development/contributing.md).
