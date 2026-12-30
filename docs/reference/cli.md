# Command line (`dronemap`)

`dronemap` is a small Python toolkit that backs the cookbook. It does **not** replace
OpenDroneMap, QGIS or Dronelink; it fills the gaps between them (planning numbers, photo QA, a
reviewable first classification, review bookkeeping, validation statistics).

## Install

```powershell
git clone https://github.com/Landwerk-eV/DroneMapping.git
cd DroneMapping
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,docs]"
.\.venv\Scripts\dronemap.exe --version
```

Python 3.10 or newer. Dependencies (geopandas, rasterio, scikit-image, scikit-learn, pillow,
pyyaml and others) install from PyPI wheels on Windows, Linux and macOS. For *this* documentation
only `.[docs]` is needed.

Exit codes: `0` success; `1` a check found a problem (`check-images` and `gcp-check` with an `ERROR` finding, `finalize` refusing a
faulty file); `2` bad input or usage, printed as `error: ...` without a stack trace (set the environment variable
`DRONEMAP_DEBUG=1` to see the traceback).

## Commands at a glance

| Command | Used in | Purpose |
|---|---|---|
| `plan` | [A5](../cookbook/prepare/05-flight-design.md) | GSD, speed, interval, flight lines, photos, batteries |
| `check-images` | [B4](../cookbook/field/04-post-flight.md), [C1](../cookbook/office/01-ingest-qa.md) | Photo QA: count, GPS, gimbal, missed shots, coverage |
| `gcp-check` | [A7](../cookbook/prepare/07-gcps.md) | Validate an ODM `gcp_list.txt` |
| `odm-cmd` | [C2](../cookbook/office/02-photogrammetry.md) | Docker command or WebODM options for a preset |
| `classes` | [A1](../cookbook/prepare/01-brief.md) | Print the class scheme, export a QGIS style |
| `classify` | [C5](../cookbook/office/05-auto-classify.md) | Automatic OBIA + Random Forest classification |
| `review-stats` | [C6](../cookbook/office/06-human-review.md) | Review progress and mistakes |
| `retrain` | [C6](../cookbook/office/06-human-review.md) | Re-classify, keeping reviewed polygons |
| `finalize` | [C8](../cookbook/office/08-deliver.md) | Final LULC product |
| `sample` | [C7](../cookbook/office/07-validation.md) | Blind stratified validation sample |
| `validate` | [C7](../cookbook/office/07-validation.md) | Area-weighted accuracy |
| `demo` | below | Whole workflow on synthetic data |

`dronemap <command> --help` shows all options. Options that appear in several commands behave the
same way everywhere; `--classes my_classes.yaml` replaces the built-in [class scheme](class-scheme.md).

## `plan`

```powershell
dronemap plan --table --area-ha 10 --agl 60,80,100,120
dronemap plan --aoi site.geojson --agl 100 --front 80 --side 70 --out plan_out
```

| Option | Default | Meaning |
|---|---|---|
| `--aoi` | | Area of interest polygon (GeoJSON, GPKG, SHP; any CRS) |
| `--table` | | Print a comparison table for a square area (`--area-ha`, `--agl` list) |
| `--area-ha` | 10 | Area for `--table` |
| `--agl` | 60 | Height above ground in m. A comma list works with `--table` |
| `--camera` | `mini5pro-50mp` | `mini5pro-50mp` or `mini5pro-12mp` |
| `--front`, `--side` | 0.80, 0.70 | Overlaps; `80` and `0.8` are both accepted |
| `--heading` | along the longest side | Flight line bearing in degrees |
| `--buffer` | one line spacing | Extend the area by this many metres |
| `--vmax` | 8 | Maximum ground speed (m/s) |
| `--interval` | shortest allowed | Force an interval; below the camera minimum is refused |
| `--battery-min` | 15 | Usable flight minutes per battery (**assumption**) |
| `--out` | `plan_out` | Folder for `flight_lines.geojson`, `photo_points.geojson`, `aoi_buffered.geojson` |

The 10 ha table:

```text
mini5pro-50mp: 10 ha square area, overlap 80 % front / 70 % side (rough estimate)
AGL m | GSD cm/px | line sp. m | photo sp. m | interval s | speed m/s | photos | time min | batteries
------+-----------+------------+-------------+------------+-----------+--------+----------+----------
   60 |      1.11 |       27.2 |        13.6 |          5 |       2.7 |    392 |       35 |         3
   80 |      1.47 |       36.2 |        18.1 |          5 |       3.6 |    242 |       23 |         2
  100 |      1.84 |       45.3 |        22.6 |          5 |       4.5 |    162 |       16 |         2
  120 |      2.21 |       54.4 |        27.2 |          5 |       5.4 |    128 |       13 |         1
```

!!! note "No KMZ"
    `plan` does not write a DJI waypoint file. You enter the numbers in Dronelink
    ([A6](../cookbook/prepare/06-dronelink-mission.md)). A KMZ writer is on the [roadmap](../development/roadmap.md).

## `check-images`

```powershell
dronemap check-images D:\DCIM\100MEDIA --aoi site.geojson --expected 162 --out qa
```

| Option | Default | Meaning |
|---|---|---|
| `folder` | | Photo folder (searched recursively for JPG / JPEG) |
| `--camera` | `mini5pro-50mp` | Profile used for footprints |
| `--aoi` | | Find coverage gaps **inside** the area, including missing outer lines |
| `--expected` | | Photo count from `plan` |
| `--agl` | from metadata | Height above ground if the photos do not contain `RelativeAltitude` |
| `--gap` | 120 | Seconds without photos that start a new flight |
| `--out` | | Folder for the QA files ([Data model](data-model.md#photo-qa-files-check-images-out)) |

Finding codes: `UNREADABLE`, `NO_IMAGES`, `MIXED_SIZES`, `SIZE_MISMATCH`, `FOCAL_MISMATCH`, `NO_GPS`, `COUNT`,
`NOT_NADIR`, `NO_XMP`, `MISSED_SHOTS`, `ALT_SPREAD`, `NO_AGL`, `COVERAGE`, `ALL_CLEAR`. Levels are `OK`, `INFO`, `WARN`,
`ERROR`; exit code 1 if any `ERROR`.

## `gcp-check`

```powershell
dronemap gcp-check gcp_list.txt --images images
```

Checks the header (EPSG / PROJ / `WGS84 UTM 32N`), the column count, non-numeric values, NaN, the number of
GCPs (≥ 5), observations per GCP (≥ 3), the total number of lines (≥ 15) and, with `--images`, that every
referenced photo exists. It does **not** check that the pixel position really shows the marker: check that in
the GCP editor.

## `odm-cmd`

See [ODM / WebODM options](odm-options.md). `dronemap odm-cmd <project> --preset standard [--image ...] [--extra "..."] [--no-rolling-shutter] [--webodm] [--list]`.

## `classes`

```powershell
dronemap classes                       # text table
dronemap classes --markdown            # Markdown (used for the Class scheme page)
dronemap classes --qml classes.qml     # QGIS style file
```

## `classify` and `retrain`

```powershell
dronemap classify --ortho odm_orthophoto.tif --dsm dsm.tif --dtm dtm.tif --training training.gpkg --out work
dronemap retrain  --ortho odm_orthophoto.tif --dsm dsm.tif --dtm dtm.tif --training training.gpkg --previous work\lulc_v1.gpkg --out work
```

| Option | Default | Meaning |
|---|---|---|
| `--ortho` | required | Orthophoto GeoTIFF in a **projected** CRS |
| `--training` | required | Polygons with an integer `class_id` |
| `--out` | required | Output folder (created) |
| `--dsm`, `--dtm` | | Enable height features (both needed for the nDSM) |
| `--output` | `<out>/lulc_v1.gpkg`; `retrain`: next version | Output GeoPackage |
| `--previous` | `retrain` only | The reviewed GeoPackage. **Never overwritten** |
| `--work-res` | 0.10 | Analysis resolution (m/px) |
| `--segment-m2` | 3 | Target segment size |
| `--compactness` | 10 | SLIC compactness (higher is more regular) |
| `--mmu` | 25 | Minimum mapping unit (m²) for automatic polygons |
| `--min-purity` | 0.7 | Minimum share of a segment inside one training class |
| `--review-conf` | 0.7 | Polygons below this vote share are flagged `todo` |
| `--trees` | 300 | Random Forest trees |
| `--seed` | 0 | Random seed (same inputs and seed ⇒ same result) |

Sidecar files: `<name>.meta.json` (inputs, settings, class areas, training report),
`<name>.model.joblib` (the model) and `segments.npz` (segmentation cache, reused by `retrain` while
inputs and settings are unchanged). `classify` refuses scenes larger than 6 × 10⁷ work pixels
(≈ 60 ha at 10 cm) and prints the `--work-res` to use instead; or tile the site.

## `review-stats`, `finalize`

```powershell
dronemap review-stats work\lulc_v1.gpkg
dronemap finalize work\lulc_v2.gpkg --out lulc_final.gpkg --enforce-mmu --survey "Site A 2027" --date 2027-05-14
```

| `finalize` option | Default | Meaning |
|---|---|---|
| `--out` | required | `.gpkg` (recommended), `.geojson` or `.shp` |
| `--mmu` | 25 | Minimum mapping unit (m²) |
| `--enforce-mmu` | off | Give polygons below the MMU the class of the neighbour with the longest shared border, then merge |
| `--allow-unknown` | off | Accept class 99 polygons (not recommended) |
| `--survey`, `--date` | empty | Written to the attribute table |

`finalize` stops with a list of problems when the working file has mistakes (see
[Data model](data-model.md#working-layer-lulc_v1gpkg-layer-lulc)).

## `sample`, `validate`

```powershell
dronemap sample lulc_final.gpkg --out validation --n 300 --min-per-class 30 --edge-buffer 2
dronemap validate --key validation\validation_key.csv --reference validation\labelled.gpkg --design validation\validation_design.json --out validation\result
```

`--min-per-class` is a **floor**: with many classes the total can exceed `--n`.
`--edge-buffer` keeps points a few metres away from polygon edges; use it if your reference
interpretation is not accurate at boundaries, but note that it changes what the accuracy means
(accuracy for the polygon interiors).

## Try it without a drone

`dronemap demo` runs the **whole** workflow on computer-generated data: a 200 × 150 m
synthetic site (orthophoto, DSM, DTM, hidden truth, training polygons), the flight plan, the photo QA
(with three shots deliberately missing), classification, a *simulated* reviewer, retraining,
finalising and validation.

```powershell
dronemap demo --out demo_out          # about 30 seconds
```

!!! warning "Synthetic data"
    The accuracy figures printed by the demo are about a simple computer-generated scene.
    They say **nothing** about real drone data, and the simulated reviewer is a script, not a person.
    Use the demo to learn the commands and to look at the output files in QGIS.

Abridged output (full text is printed by the command; this run is deterministic with seed 42):

```text
SYNTHETIC DEMO: all data below is computer-generated. It shows what each step does and how the outputs look;
the accuracy figures say nothing about real drone data.

==============================================================================
2. Plan the flight (Mini 5 Pro, 50 MP, 60 m AGL, 80 % / 70 % overlap)
==============================================================================
Altitude AGL         : 60 m  -> GSD 1.11 cm/px
Speed                : 2.7 m/s  (= photo spacing 13.6 m / interval 5 s)
Photos               : ~152
Flight time          : ~15 min -> 2 battery(ies) at 15 min usable each (assumption)

==============================================================================
3. Check the photos after the flight (fake photos; 3 shots deliberately missing)
==============================================================================
  [OK   ] COUNT          149 images vs 152 planned (98 %).
  [INFO ] MISSED_SHOTS   About 3 missing shots (2 %) inferred from time gaps > 1.5x the median interval of 5.0 s.
  [OK   ] COVERAGE       0.0 % of the area is seen in fewer than 3 images (median 15 images/point).

==============================================================================
4. Classify automatically (object-based, Random Forest) -> reviewable GeoPackage
==============================================================================
  347 labelled segments in 9 classes
  cross-validated overall accuracy on training segments: 99.7 % (optimistic; use `dronemap validate` for the real figure)
73 polygons, 2 flagged 'todo' for review (confidence < 0.7).
Pixel agreement with the hidden truth (only possible on synthetic data): 90.6 %

==============================================================================
5. Human review (simulated): work through the polygons in priority order
==============================================================================
simulated reviewer looked at the 'todo' polygons and the highest-priority ones: 16 polygons, 14 confirmed, 2 corrected
Area reviewed by a human (ok + changed): 56.7 %

==============================================================================
6. Retrain: reviewed polygons stay fixed and become extra training data
==============================================================================
16 reviewed polygons kept; 77 polygons, 7 flagged 'todo'.
Pixel agreement with the hidden truth: 90.6 % (v1 before review) -> 91.3 % (v2)

==============================================================================
8. Validate: blind stratified sample, reference labels, area-weighted accuracy
==============================================================================
300 points drawn; points per map class: 1: 53, 2: 30, 3: 37, 4: 30, 5: 30, 6: 30, 7: 30, 8: 30, 9: 30
(reference labels here = truth with 3 % random interpretation errors)
Overall accuracy (area-weighted): 91.4 % +/- 3.7 (95 % CI)
Overall accuracy (unweighted, for comparison only): 91.0 %
```

Read the numbers with care: the *cross-validated* 99.7 % is optimistic because neighbouring
segments of the same object are alike; the 91 % is the honest figure, and it comes from the
validation sample. Both are about a simple synthetic scene.

Everything is written to `demo_out/`; open `classify\lulc_v1.gpkg` and `lulc_final.gpkg` in QGIS.

## Python use

The modules can be used from Python and Jupyter, for example `dronemap.camera.get_profile("mini5pro-50mp").gsd_m(100)`.
See [Toolkit and tests](../development/toolkit.md). The Python API is **not** a stable interface before version 1.0.
