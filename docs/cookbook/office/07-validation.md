# C7 Accuracy validation

**Goal**: an honest accuracy statement for the *final* map, with **confidence intervals** and
**area-adjusted** class totals, following Olofsson et al. (2014). The sample is **blind** (the
labeller does not see the map class) and **stratified** by map class.

!!! warning "Why not the accuracy printed by the classifier?"
    Training accuracy is optimistic: in the synthetic demo it was 99.7 % while the real
    agreement of the map with the hidden truth was 90.6 %. And a simple count of correct points
    is **not** the map accuracy when strata (map classes) are sampled with unequal effort. The
    toolkit weights each class by its **mapped area**.

## 1. Freeze the map and draw the sample

```powershell
dronemap sample site\lulc_final.gpkg --out site\validation --n 300 --min-per-class 30
```

Output of the demo:

```text
300 points drawn; points per map class: 1: 53, 2: 30, 3: 37, 4: 30, 5: 30, 6: 30, 7: 30, 8: 30, 9: 30
```

* Total sample size `--n` (default 300) is **allocated across the classes**: every class gets at least `--min-per-class` points (default 30); the rest follows area. Rare classes thus get enough points to be assessed at all. With many rare classes the total can exceed `--n`.
* `--edge-buffer` keeps points a given distance from polygon boundaries, which reduces registration noise in the labelling (do not overuse; it biases the estimate towards easy interiors).
* The files written to `--out`:

| File | Use |
|---|---|
| `validation_points.gpkg` (layer `points`) | **The labelling layer.** Fields `point_id`, `ref_class` (empty), `ref_note`. **No map class**, so labelling is blind. |
| `validation_points_wgs84.csv` | The same points as lon/lat for navigation in the field |
| `validation_key.csv` | The map class of every point (do **not** show to the labeller) |
| `validation_design.json` | Class totals/areas for the estimator |

## 2. Label the points (reference classes)

* **By a different person** than the one who reviewed the map, if possible. Best reference sources, in order: field visits to the points (use `validation_points_wgs84.csv` in your phone GIS), existing higher-quality data (very high resolution imagery, field survey), and finally careful photo-interpretation of the orthophoto with field knowledge. Photo-interpretation of the same orthophoto the map came from is the *least* independent option; say so in the report.
* In QGIS open `validation_points.gpkg`, view the orthophoto, and for each point fill `ref_class` with the class id **based only on what you see**, ignoring any map. Use the class scheme definitions.
* **Unsure** → leave `ref_class` empty and write a `ref_note`. Unlabelled points are **excluded** and reported ("N left unlabelled"), which can bias the result, so keep them few. Do **not** use 99 for "unsure": 99 is a valid reference class ("unknown") and counts as a *disagreement* with the map.
* Do not move points or re-use training polygons for labelling.

## 3. Compute the accuracy

```powershell
dronemap validate --key site\validation\validation_key.csv `
                  --reference site\validation\validation_points.gpkg `
                  --design site\validation\validation_design.json --out site\validation
```

Output of the demo (**synthetic reference = truth with 3 % random errors**, so the exact numbers say
nothing about real data):

```text
Reference points: 300 labelled
Overall accuracy (area-weighted): 91.4 % +/- 3.7 (95 % CI)
Overall accuracy (unweighted, for comparison only): 91.0 %

Error matrix (counts; rows = map, columns = reference):
          1    2    3    4    5    6    7    8    9   total
    1    44    1    4    0    0    0    2    1    1      53
    ...
 id class                                   n  user acc. % (95% CI)  producer acc. % (95% CI)   mapped ha    adjusted ha (95% CI)
  1 Tree canopy                            53   83.0 +/-10.2          97.6 +/- 3.4                   0.86           0.73 +/- 0.09
  ...
  8 Buildings and structures               30   83.3 +/-13.6          58.9 +/-47.6                   0.03           0.04 +/- 0.03
```

Files written: `error_matrix.csv`, `accuracy_by_class.csv`, `accuracy_summary.json`.

### How to read it

| Quantity | Meaning |
|---|---|
| **Overall accuracy (OA)** | Area-weighted share of the map that is correct, with 95 % confidence interval |
| **User's accuracy (UA)** | Of the area *mapped* as class X, the share that really is X (commission error = 1 − UA). What a map *user* cares about. |
| **Producer's accuracy (PA)** | Of the area that really is X, the share mapped as X (omission error = 1 − PA). |
| **Adjusted area** | Class area **corrected** for the classification errors, with CI. Use this, not the mapped area, when you report *how much* of a class there is. |
| **Wide CIs for small classes** | Rare classes (buildings 0.9 % of the area) have few points that matter in the area weights, hence PA of 58.9 ± 47.6. State it; do not hide it. |

The estimators are the ones from Olofsson et al. (2014) (stratified random sample, strata =
map classes). They are verified against the hand-computed example of the paper in the unit tests
([Toolkit and tests](../../development/toolkit.md)).

!!! note "Rules for an honest validation"
    1. Validation points are never training points.
    2. The labeller does not see the map class.
    3. The map is frozen before the sample is drawn.
    4. Report OA **and** per-class UA/PA with confidence intervals and **say how the reference was obtained**.
    5. If you edit the map to fix errors you found, draw a **new** sample for the final statement.

## 4. If accuracy is too low

* Look at the error matrix: which pair of classes is confused? Fix it in the *scheme* (merge classes) or the *training data* (more examples), then retrain and validate again with a **new** sample.
* Do not tune the map against the validation points; that makes the sample unusable.
