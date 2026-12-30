# C5 Automatic classification

**Goal**: a first, complete land-cover map as **polygons with a confidence**, ready for human review.
The classifier is an *object-based* image analysis (OBIA) followed by a Random Forest; it is a
helper that makes the review fast, not the final authority ([ADR 0004](../../development/adr/0004-obia-rf-gpkg.md)).

## Run it

```powershell
dronemap classify `
  --ortho site\odm\odm_orthophoto\odm_orthophoto.tif `
  --dsm   site\odm\odm_dem\dsm.tif `
  --dtm   site\odm\odm_dem\dtm.tif `
  --training site\training.gpkg `
  --out site\classify
```

* `--dtm` can be an **external LiDAR DTM** (any GeoTIFF; it is resampled onto the work grid). Without `--dtm` a crude ground estimate from the DSM is used and a note says so.
* No `--dsm`? The classifier then uses colour and texture only (RGB). Heights help a lot for shrub vs grass vs trees, and for buildings vs paved.
* Result: `site\classify\lulc_v1.gpkg` (layer `lulc`), `lulc_v1.meta.json`, `lulc_v1.model.joblib`, `cache\segments.npz`.

Output of a real run on the synthetic demo (3 ha site, 9 classes; **synthetic data**):

```text
[1/5] segmenting and computing features
  work grid 2000x1500 px at 0.100 m (3.00 ha valid)
  10384 segments (~2.9 m2 each)
[2/5] preparing training labels
  347 labelled segments in 9 classes
[3/5] training Random Forest (spatial-block cross-validation)
  cross-validated overall accuracy on training segments: 99.7 % (optimistic; use `dronemap validate` for the real figure)
[4/5] predicting and building polygons
[5/5] writing results
 id  class                                 area ha   share
  1  Tree canopy                              0.84   28.1%
  ...
73 polygons, 2 flagged 'todo' for review (confidence < 0.7).
```

## What happens inside

1. **Work grid**: the orthophoto is resampled to `--work-res` (default **0.10 m**). Up to 60 Mpx (≈ 60 ha at 10 cm) are processed; larger sites stop with advice (coarser `--work-res` or tiling).
2. **Segmentation** (SLIC superpixels on colour, plus height if available) into **objects of about 3 m2** (`--segment-m2`). Objects follow colour edges; `--compactness` trades regular shape against edge fit.
3. **Features per object**: mean colour (R, G, B), **ExG, VARI, GLI** (greenness indices), saturation, texture (standard deviation), and with heights **mean / standard deviation / 95th percentile / max of the nDSM** (DSM − DTM).
4. **Training labels** from your polygons: an object is used only if ≥ 70 % of its labelled pixels agree (`--min-purity`) and at least half of it lies inside labelled polygons.
5. **Random Forest** (300 trees) with **spatial-block cross-validation** (30 m blocks) to reduce over-optimism from neighbouring objects. The accuracy printed is still **optimistic**; the honest number comes from [C7](07-validation.md).
6. **Prediction** gives each object a class, a **confidence** (`conf`, the share of tree votes for the winning class) and a **margin** (winning share minus the runner-up).
7. **Polygons**: objects of the same class are merged, tiny polygons below `--mmu` (default 25 m2) are absorbed into neighbours. Each polygon gets `class_auto`, `class_final` (initially equal), `conf`, `margin`, `review` (`auto` or `todo` if `conf` < `--review-conf`, default **0.7**), and `prio`.

!!! note "`conf` is a vote share, not a probability"
    A polygon with `conf` 0.9 is *not* 90 % likely to be right. Random Forest votes are not
    calibrated. Use `conf` to **order** the review, never to claim accuracy.

## Parameters worth changing

| Option | Default | Change when |
|---|---|---|
| `--work-res` | 0.10 m | Large site → 0.15-0.2; fine detail at small sites → 0.05 |
| `--segment-m2` | 3 | Larger objects (5-8) for homogeneous landscapes; smaller (1-2) for fine mosaics |
| `--compactness` | 10 | Lower → objects follow edges more tightly |
| `--mmu` | 25 m2 | Match the brief ([A1](../prepare/01-brief.md)) |
| `--review-conf` | 0.7 | Lower to review fewer polygons, higher for more |
| `--min-purity` | 0.7 | Lower if your training polygons are small |
| `--classes` | built-in 9 classes | Your own scheme YAML |

## Known limitations

* **RGB only**: no near-infrared. Green vegetation classes confuse easily (shrub / tall grass / young trees; grassland / wetland vegetation / cropland).
* **Shadows** and **sun glint** (water) produce mislabelled objects.
* **Water**: photogrammetry yields holes or artefacts. Consider digitising water by hand.
* **DTM under canopy** is interpolated; nDSM there is the canopy above an estimated ground.
* **One date**: crop vs grassland can depend on management date; use field notes.
* **Training bias**: if your training polygons represent only the typical case, ambiguous cases will be mapped as the nearest typical class. The review catches these.

Next: open `lulc_v1.gpkg` in QGIS and [review](06-human-review.md).
