# C6 Human review

**Goal**: a person confirms or corrects the automatic polygons, **least certain and largest first**,
so that the review effort goes where it improves the map most. Corrections are locked and
feed the next classification round.

## The review fields

The working file `lulc_v1.gpkg` (layer `lulc`) has these fields (see [Data model](../../reference/data-model.md)):

| Field | Meaning | You edit? |
|---|---|---|
| `class_auto` | Class predicted by the classifier | No, never |
| `class_final` | The class that counts. Starts equal to `class_auto` | **Yes** |
| `review` | `auto` (not looked at), `todo` (flagged low confidence), `ok` (confirmed), `changed` (corrected), `skip` (could not decide) | **Yes** |
| `reviewer`, `note` | Your initials, a free comment (e.g. "reed, see field photo S014") | Yes |
| `conf`, `margin` | Random Forest confidence and margin | No |
| `prio` | Review order: **1 = look at it first**; 0 = already locked | No |
| `area_m2`, `h_mean`, `h_p95` | Area and height statistics | No |

## Set up QGIS

1. Open `lulc_v1.gpkg`, layer `lulc`, plus the orthophoto (below) and the nDSM or hillshade of the DSM (optional).
2. The GeoPackage carries an embedded **layer style** coloured by `class_final` (it is stored in the `layer_styles` table and QGIS loads it as the default style). If it does not load, create it with `dronemap classes --qml classes.qml` and use *Layer Properties → Style → Load Style*. **The style has not been opened in QGIS by the authors yet** ([Validation status](../../development/validation-status.md)).
3. Set the polygon layer **transparency / outline only** so that you can see the image underneath.
4. Open the attribute table and **sort by `prio` ascending**. Filter with *Select by Expression*: `"review" = 'todo'` first, then `"prio" > 0 AND "prio" <= 50`.
5. **Toggle editing** (pencil).

!!! tip "Use the attribute form for speed"
    The generated style also defines drop-down (value map) widgets for `class_final` and
    `review`, so the attribute form should offer the 9 class names and the 5 review states. If
    the dropdowns are missing, set them up by hand in *Layer Properties → Attributes Form*
    (`class_final` as *Value Map* with the class ids, `review` as *Value Map* with `auto`,
    `todo`, `ok`, `changed`, `skip`).

## Review loop (per polygon)

1. In the attribute table select the polygon, press *Zoom to selection* (Ctrl+J).
2. Look at the orthophoto (and the nDSM). Use the class hints in [Class scheme](../../reference/class-scheme.md) and your **field samples/photos**.
3. Decide:
    * **Correct** → set `review = ok`.
    * **Wrong class** → set `class_final` to the right class and `review = changed`.
    * **Mixed polygon** → **split** it with *Split Features* (edit → Split Features tool), then set class and `review` for each part.
    * **Wrong boundary** → reshape (*Reshape Features*) or merge (*Merge Selected Features*); then set class/`review` (the attributes of the largest part survive a merge; check them).
    * **Cannot decide** (shadow, glint, ambiguous) → `review = skip` and a `note`. Finalising rejects nothing for `skip`, but the polygon is not "human-checked".
4. Write your initials in `reviewer`.
5. **Save edits regularly** (Ctrl+S in the edit toolbar).

!!! warning "Do not change `class_auto`; do not use ids that are not in the scheme"
    `class_auto` documents what the machine said; it is the basis of the correction statistics.
    `dronemap review-stats` stops on class ids that are not in the scheme and on unknown `review` values.

!!! note "Changing the geometry"
    After you split, merge or reshape, `area_m2` is stale. Update it in the field calculator with
    `$area` (in the projected CRS) before running `review-stats`; `finalize` recomputes areas from the
    geometry itself. Splitting copies the attributes to both parts.

### How much to review

Plan **at least all `todo` polygons**, then continue down the `prio` list until you run out of time
or the corrections stop. The `review-stats` command tells you where you are:

```powershell
dronemap review-stats site\classify\lulc_v1.gpkg
```

Output of a real run (synthetic demo, simulated reviewer; **synthetic data**):

```text
review state   polygons   area ha   area %
auto                 57      1.30   43.3%
todo                  0      0.00    0.0%
ok                   14      1.67   55.6%
changed               2      0.03    1.0%
skip                  0      0.00    0.0%

Area reviewed by a human (ok + changed): 56.7 %
Area whose class was corrected         : 1.0 %
Corrected share of reviewed polygons   : 12 % (biased: reviewers start with the least certain polygons)

Corrections (auto -> final):
  Shrub and scrub -> Wetland vegetation: 2 polygons, 0.03 ha
```

The tool also lists **issues** to fix before finalising (unknown class ids, empty `class_final`, class 99 left in the map, invalid geometries).

!!! note "Read the statistics correctly"
    The correction rate is **biased high** because you start with the least certain polygons.
    It is *not* an estimate of the map's error; use [C7](07-validation.md) for that.

## Retrain: let the machine learn from your corrections

After a first review round (say, all `todo` plus the top of the `prio` list) re-run the classifier
**with the reviewed file as input**. The reviewed polygons stay **fixed** and the rest is
re-classified with the corrections as extra training data:

```powershell
dronemap retrain `
  --ortho site\odm\...\odm_orthophoto.tif --dsm ... --dtm ... `
  --training site\training.gpkg --out site\classify `
  --previous site\classify\lulc_v1.gpkg --output site\classify\lulc_v2.gpkg
```

`retrain` **never overwrites** the reviewed file; give a new output name. What it does (verified on
the synthetic demo):

```text
[1/5] segmenting and computing features
  using cached segmentation (segments.npz)
[2/5] preparing training labels
  16 human-reviewed polygons will be kept
  471 extra training segments taken from reviewed polygons (at most 30 per polygon)
  818 labelled segments in 9 classes
...
16 reviewed polygons kept; 77 polygons, 7 flagged 'todo'.
Pixel agreement with the hidden truth: 90.6 % (v1 before review) -> 91.3 % (v2)
```

Details:

* Reviewed polygons (`review` ∈ {`ok`, `changed`} or `class_final ≠ class_auto`) are **locked**: their class cannot be overwritten by the retrain.
* Their objects become extra training data (at most **30 per polygon**, so one huge reviewed polygon does not swamp your expert training polygons). Where a human correction disagrees with the training polygons, the **human correction wins**.
* Locked polygon *geometry* may move by up to one work-grid pixel (re-polygonising). Area stays within ~3 % in tests.
* The new `todo` list is for the polygons that are *not* locked.

Repeat **review → retrain** until the corrections become rare or time is up (typically 2 rounds).
Then go to [C7](07-validation.md) *without changing the map any more*.

!!! warning "Freeze the map before validating"
    Validation points are drawn from the **final** map. If you edit the map after drawing the sample, the sample no longer reflects it. If you must change it, draw a new sample.
