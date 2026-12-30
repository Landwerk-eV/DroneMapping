# B5 Reference data and data handling

Two *different* kinds of reference data are collected. Never mix them.

| Purpose | Used for | When | Rule |
|---|---|---|---|
| **Training samples** | Teach the classifier (and guide the interpreter) | Field day, hard classes first | May be used in the map |
| **Validation samples** | Measure accuracy of the final map | **After** the map exists, from the blind sample ([C7](../office/07-validation.md)) | **Never** used to train or edit. Collected by a different person where possible |

!!! warning "Why you cannot validate with the same points you trained on"
    The classifier remembers its training points, so accuracy measured there is too high. In the
    synthetic demo the cross-validated accuracy on training segments was **99.7 %** while the map's
    real agreement with the truth was **90.6 %**. Only an independent blind sample tells the truth.

## Training samples in the field

Aim for **5-10 well-spread samples per class**, more for confusing classes (grassland, shrub,
wetland vegetation). Each is a **point** with a class and a photo; the polygon is drawn later on the
orthophoto around the point ([C4](../office/04-training-data.md)).

| Field | Content |
|---|---|
| `id` | Running number (`S001`...) |
| `lon`, `lat` | From the phone/GNSS (accuracy a few metres is fine here) |
| `class_id` | From the [class scheme](../../reference/class-scheme.md) (use the 99 "unknown" code if unsure) |
| `homogeneous_m` | Radius (m) of the homogeneous patch around the point: only draw the polygon within this |
| `photo` | File name of a close-up and a wide photo |
| `notes` | Species (if known), height of vegetation, wetness, management (mown, grazed, ploughed) |
| `observer`, `date` | Who, when |

Tips:

* Sample **inside** the patch (5 m from the edge), not at the boundary.
* Prefer **large, pure** patches; note mixtures instead of forcing a class.
* Collect samples **on the same day** (or within a few days) as the flight. Vegetation changes.
* For "shrub vs tall grass", note the **height** (tape or pole): the nDSM separates them.
* If you use QField/Mergin Maps, create a QGIS project with a point layer `field_samples` and a value-map for `class_id`; use the offline basemap. A paper form works too ([Forms](../../templates/forms.md)).

## GCP and marker records

Photograph every marker, note the **point name**, the method and accuracy, and the EPSG code
([A7](../prepare/07-gcps.md)).

## Data handling and backup

* **Two copies** before the card is reused; keep the original, unmodified photos read-only.
* Use a **project folder per campaign** with a README (who, when, settings, firmware, mission file).
* **Do not edit** originals; processing outputs go into separate folders.
* **Retention**: keep raw photos at least until the product is accepted. Plan for 50 MP JPEGs: ~150 photos ≈ 1-2 GB; budget 100 GB per large campaign including ODM outputs.
* **Privacy**: if people are recognisable in photos (rare from 80-120 m), delete or blur before sharing. Store the raw data under your organisation's data-protection rules.
* **Metadata**: record campaign date, pilot, aircraft, camera settings, software versions and the licence for the final data ([C8](../office/08-deliver.md)).
