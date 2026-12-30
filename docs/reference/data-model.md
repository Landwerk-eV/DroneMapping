# Data model

All vector products are **GeoPackage** (OGC GPKG; one file, any GIS opens it). Everything is in a
projected CRS (the CRS of the orthophoto; a UTM zone such as **EPSG:32632** in most of Germany).
Never edit a GeoPackage with plain SQL (see [Troubleshooting](troubleshooting.md)).

## Working layer: `lulc_v1.gpkg` (layer `lulc`)

Created by `dronemap classify` / `dronemap retrain`. This is the file the human reviewer edits in QGIS.

| Field | Type | Meaning | Edit? |
|---|---|---|---|
| `poly_id` | int | Running number, sorted by review priority | no |
| `class_auto` | int | Class predicted by the model | **never** |
| `class_final` | int | Class used in the product. Starts equal to `class_auto` | **yes**, this is the correction field |
| `conf` | real | Random Forest **vote share** of the predicted class (0-1), averaged over the polygon's pixels. *Not* a calibrated probability | no |
| `margin` | real | Same average for the vote share of the best class minus the second-best class | no |
| `review` | text | `auto`, `todo`, `ok`, `changed`, `skip` (see below) | **yes** |
| `reviewer` | text | Initials of the reviewer | yes |
| `note` | text | Free comment | yes |
| `prio` | int | Review order: rank of `(1 − conf) × area` among unlocked polygons; **0** for locked polygons | no |
| `area_m2` | real | Area at creation time. Stale after geometry edits; `finalize` recomputes it | no |
| `h_mean`, `h_p95` | real | Mean and 95th percentile of the nDSM (m) inside the polygon; present only if DSM and DTM were given | no |

### Review states

| `review` | Set by | Meaning |
|---|---|---|
| `auto` | classifier | Confident and not yet looked at |
| `todo` | classifier | Confidence below `--review-conf` (0.7): **look at this one** |
| `ok` | human | Checked, the class is right |
| `changed` | human | Checked, `class_final` was corrected |
| `skip` | human | Cannot decide from the imagery; needs a field visit. It is **not** locked, so `retrain` may still change the polygon unless you set `class_final` |

A polygon is **locked** if `review` is `ok` or `changed`, or if `class_final` differs from
`class_auto`. Locked polygons are kept by `retrain` (geometry may shift by at most one 10 cm work
pixel) and become additional training data, at most 30 segments per polygon.

`dronemap review-stats` checks for editing mistakes: class ids that are not in the scheme, an empty
`class_final`, unknown `review` values, polygons still class 99, invalid or empty geometry.

## Final layer: `lulc_final.gpkg` (layer `lulc_final`)

Created by `dronemap finalize`: neighbours of the same class are merged, polygons below the MMU
are absorbed into a neighbour with `--enforce-mmu`, areas recomputed from the geometry.

| Field | Meaning |
|---|---|
| `id` | Running polygon number |
| `class_id` | Integer class id (see [Class scheme](class-scheme.md)) |
| `class_key` | Stable text key (e.g. `tree_canopy`) |
| `class_name` | Display name |
| `clc` | Indicative CORINE code(s) |
| `eunis` | Indicative EUNIS level-1 code |
| `area_m2`, `area_ha` | Area from the geometry |
| `conf` | Area-weighted mean of the source polygons' vote share |
| `human_pct` | Share (%) of the polygon's area that came from human-reviewed source polygons (`ok`, `changed`, or a `class_final` that differs from `class_auto`) |
| `n_src` | Number of working polygons merged into this one |
| `survey`, `date` | Free text from `--survey` and `--date` |

The file also contains an embedded QGIS layer style on `class_id`. Sidecar files:

| File | Content |
|---|---|
| `lulc_final_class_areas.csv` | Area and polygon count per class |
| `lulc_final_meta.json` | Output path, polygon counts in and out, area, human-reviewed area %, polygons below the MMU before and after, the MMU, per-class areas |

`.geojson` and `.shp` are possible with `--out`, but they limit field names and lose the style; deliver the
GeoPackage and export other formats from it.

## Training layer: `training.gpkg`

You create this in QGIS ([C4](../cookbook/office/04-training-data.md)).

| Field | Type | Meaning |
|---|---|---|
| `class_id` | int | **Required.** A class id from the scheme. Class 99 is *not* trainable |
| (other) | any | Ignored |

Training polygons may be in any CRS; the classifier reprojects them. Draw **inside** objects, away
from edges: a segment is used only if at least `min_purity` (0.7) of it lies inside one training class.

## Validation files

| File | Created by | Content |
|---|---|---|
| `validation_points.gpkg` (layer `points`) | `sample` | `point_id`, `ref_class` (empty, **to be filled by the interpreter**), `ref_note`. The **map class is not included**, so labelling is blind |
| `validation_points_wgs84.csv` | `sample` | `point_id`, `lon`, `lat`, empty `ref_class`, `ref_note`: for a GPS, a phone, or a spreadsheet |
| `validation_key.csv` | `sample` | `point_id`, `map_class`, `x`, `y`. **Keep away from the interpreter** |
| `validation_design.json` | `sample` | Strata, mapped areas, sample sizes, the seed, the scheme |
| `error_matrix.csv` | `validate` | Counts, rows = map, columns = reference |
| `accuracy_by_class.csv` | `validate` | User's and producer's accuracy with 95 % CI, mapped and adjusted area |
| `accuracy_summary.json` | `validate` | Overall accuracy (area-weighted and unweighted), counts, the excluded points |

A reference label of 99 counts as a real class (a certain error for the map, because the map has no
99 polygons); unlabelled points are excluded and reported. Method: Olofsson et al. (2014),
see [Resources](resources.md).

## Photo QA files (`check-images --out`)

| File | Content |
|---|---|
| `qa_images.csv` | One row per photo: file, size, camera model, time, focal length, exposure, ISO, lat/lon, altitudes, gimbal pitch and yaw, flight number, time gap and spacing to the previous photo |
| `qa_summary.json` | The summary numbers and all findings |
| `qa_positions.geojson` | Photo points (with the same attributes) |
| `qa_footprints.geojson` | Approximate footprints |
| `qa_coverage.tif` | Number of images covering each cell (written when an AOI or positions allow it) |
| `qa_weak_coverage.geojson` | Areas seen in fewer than 3 images (written only if there are any) |

## Mission plan files (`plan --aoi ... --out`)

| File | Content |
|---|---|
| `flight_lines.geojson` | Flight lines (WGS84) with `leg`, `length_m`, `bearing_deg` |
| `photo_points.geojson` | Planned exposure points with `leg`, `seq`, `dist_m`, `photo_no` |
| `aoi_buffered.geojson` | The area extended by the buffer |
