# C8 Finalise and deliver

**Goal**: the deliverable LULC layer — merged polygons, minimum mapping unit enforced, tidy
attributes, a class-area table and metadata — plus the accuracy statement.

## Finalise

```powershell
dronemap finalize site\classify\lulc_v2.gpkg --out site\lulc_final.gpkg `
    --mmu 25 --enforce-mmu --survey "Moorwiese 2026" --date 2026-06-12
```

Output of the synthetic demo:

```text
Wrote ...\lulc_final.gpkg
  77 working polygons merged into 71 final polygons, 3.00 ha
  area covered by human-reviewed polygons: 57 %
  polygons below the 25 m2 minimum mapping unit: 1 before, 0 after

 id  class                                polygons  area ha   share
  1  Tree canopy                                10     0.86   28.5%
  2  Shrub and scrub                            16     0.34   11.2%
  3  Grassland and herbaceous vegetation        14     0.61   20.4%
  ...
```

What it does:

1. **Checks** the working file: class ids in the scheme, no empty `class_final`, review values valid, **no class 99 left** (override with `--allow-unknown`), valid geometry (repaired).
2. **Merges** touching polygons of the same `class_final` (reviewer corrections and automatic polygons form one map).
3. **Minimum mapping unit**: counts polygons below `--mmu`; with `--enforce-mmu` it merges each small polygon into the neighbour with which it shares the longest boundary (up to 6 passes).
4. Writes the layer `lulc_final` with attributes below, an embedded QGIS style, `lulc_final_class_areas.csv` and `lulc_final_meta.json`. `.geojson` (EPSG:4326) and `.shp` outputs are possible with `--out`.

## Attributes of the final layer

| Field | Meaning |
|---|---|
| `id` | Running id |
| `class_id`, `class_key`, `class_name` | Class from the scheme |
| `clc`, `eunis` | Indicative CORINE Land Cover and EUNIS level-1 code(s) of the class (convenience, not a conversion rule) |
| `area_m2`, `area_ha` | Area in the layer CRS |
| `conf` | Area-weighted mean classifier confidence of the merged polygons |
| `human_pct` | Share (%) of the polygon's area that was **checked or corrected by a human** |
| `n_src` | Number of working polygons merged |
| `survey`, `date` | Survey name and date |

`human_pct` and `conf` let a user of the data see how much of each polygon is machine-only. The
meta file reports the overall share of human-reviewed area (57 % in the demo).

## Deliver

| Item | Content |
|---|---|
| `lulc_final.gpkg` | Layer `lulc_final` (+ style) |
| `lulc_final_class_areas.csv` | Class totals (mapped) |
| **Accuracy report** | `accuracy_summary.json`, `accuracy_by_class.csv`, `error_matrix.csv` from [C7](07-validation.md); quote the **area-adjusted** class areas where totals matter |
| **Metadata file** | Template below |
| Orthophoto (optional) | COG GeoTIFF (3 cm), DSM/DTM |
| Training polygons and review file | For reproducibility (`training.gpkg`, `lulc_v1/v2.gpkg`) |

!!! warning "Do not strip the caveats"
    Hand over the product with its limits: RGB only, single date, classes as defined in the
    scheme, absolute accuracy (with/without GCPs), MMU, accuracy numbers, and the share of
    human-checked area. A habitat or species model built on top should use `human_pct` and `conf`
    as quality weights.

## Metadata template

```text
Title / site:                      Survey date(s):
Operator / pilot / interpreter:    Organisation:
Aircraft / camera / firmware:      DJI Mini 5 Pro, 50 MP, 80/70 % overlap, 80 m AGL, GSD ...
Processing: ODM version/preset:    Orthophoto resolution:        CRS (EPSG):
GCPs: n=..., RMSE (x,y,z):         Checkpoints: n=..., RMSE:
Classification: toolkit version, class scheme version, training polygons, review rounds
Human-reviewed area share:         MMU (m2):
Accuracy: OA ... % +/- ..., user's/producer's accuracy table, reference source and who labelled
Known limits:
Licence of data:                   Contact:
```

## Close the project

- [ ] Back up the whole project folder
- [ ] Remove obsolete caches (`cache/segments.npz` can be re-created)
- [ ] Delete or anonymise photos with people
- [ ] Record lessons learnt in the flight log and the [roadmap](../../development/roadmap.md)
