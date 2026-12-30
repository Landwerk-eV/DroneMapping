# Validation status

What has been **tested**, what is only **documented** (read in vendor documentation), and what is
**unverified** (nobody has tried it). This is the most important page for deciding how far to trust the cookbook.

!!! warning "Summary"
    The toolkit and the data flow are tested on **synthetic** data. **Nothing in the field has been tested.** The chain
    Dronelink → DJI Fly → photos → ODM → classification → QGIS review → validation has not yet been run with a real aircraft,
    a real Dronelink account or a real QGIS.

## 1. Tested (automated, synthetic data)

Run `pytest` (32 tests, about 20 seconds) and `dronemap demo`.

| Area | What is checked | Test |
|---|---|---|
| Flight maths | GSD and footprint scale with height; overlap, spacing, speed and interval agree; intervals below the camera minimum are refused; invalid overlaps are refused | `test_planning.py` |
| Planner | Flight lines cover the area; GeoJSON files are written; the table trades height against time | `test_planning.py`, `test_qa.py` |
| ODM presets | Docker commands and WebODM option lists are generated from the presets | `test_planning.py` |
| Photo QA | A complete survey is clean; 3 missed shots are found; unflown **edge** legs are a coverage ERROR; one missing middle leg is tolerated at 70 % side overlap; a tilted camera is flagged; missing GPS is reported; outputs are written | `test_qa.py` |
| GCP file check | Header, columns, counts, missing images | `test_qa.py` |
| Classification | First pass is well above chance on a synthetic scene; retraining keeps reviewed polygons; the reviewed file is not overwritten | `test_pipeline.py` |
| Review and finalise | Statistics; invalid class ids are rejected; areas are recomputed | `test_pipeline.py` |
| Validation | Estimators reproduce the hand-calculated worked example of Olofsson et al. (2014); unweighted ≠ area-weighted; every mapped class needs samples; allocation over-samples rare classes; unlabelled points are reported | `test_validate_schema.py`, `test_pipeline.py` |
| Class scheme | Consistency; custom schemes are validated | `test_validate_schema.py` |
| CLI | End to end; errors are messages, not stack traces | `test_pipeline.py` |
| Whole workflow | Demo runs in about 30 s without a drone | `dronemap demo` (CI smoke test) |

**Limits of this evidence.** The synthetic scene is simple (uniform colours per class with noise, clean geometry). Accuracy figures from it
(for example 91 % area-weighted overall accuracy in the demo) have **no meaning for real data**. The tests prove that the code does what it says,
not that it works on your site.

## 2. Documented but not verified by us

| Item | Source | What could go wrong |
|---|---|---|
| Dronelink route for the Mini 5 Pro (web planner → KMZ → DJI Fly) | Dronelink support articles | Articles change; the DJI file layout can change with updates |
| KMZ export is in the plan of **our** account | Dronelink plan table | Unknown tier: check before relying on it |
| File replacement in `/Android/data/dji.go.v5/files/waypoint/` or the Dronelink Bridge | Dronelink support | Android access restrictions, app updates |
| Camera intervals 5 s at 50 MP | DJI specification | Real behaviour inside a waypoint mission (timed shooting may need a manual start) |
| ODM option names and defaults | `config.py` 3.6.x | ODX in WebODM 4 may differ in details |
| Legal summaries | LuftVO, BNatSchG, EU 2019/947 | Law and local rules change; case-by-case authority decisions |
| CI workflow (`.github/workflows/docs.yml`) | Written from the GitHub Actions documentation | **Has not run yet**: first push may need fixes (Python versions, GitHub Pages setting) |

## 3. Unverified assumptions (to test first)

| # | Assumption | How to test | Page |
|---|---|---|---|
| 1 | The Dronelink account can export DJI KMZ | Log in, open the planner, try *Export → DJI KMZ* | [A6](../cookbook/prepare/06-dronelink-mission.md) |
| 2 | The KMZ reaches the RC 2 and runs; photos are taken at the intended interval | Short test mission over a field; count the photos with `dronemap check-images --expected` | [A6](../cookbook/prepare/06-dronelink-mission.md), [B3](../cookbook/field/03-on-site.md) |
| 3 | Focal length 8.67 mm and image width 13.09 mm are right | Compare with the EXIF of your photos (`FOCAL_MISMATCH` warns) and the measured GSD of a known object | [Camera and GSD](../reference/camera-and-gsd.md) |
| 4 | The camera has a rolling shutter, ODM has a readout time for it, and `--rolling-shutter` helps | Process one data set with and without the option; compare the orthophoto along edges | [ODM options](../reference/odm-options.md) |
| 5 | 15 minutes of usable flight time per battery | Fly and record the real minutes at landing with a reserve | [A5](../cookbook/prepare/05-flight-design.md) |
| 6 | Camera settings (manual exposure, lens correction, JPEG) are as described | Check the DJI Fly menus on your firmware | [B2](../cookbook/field/02-camera-settings.md) |
| 7 | The embedded layer style and value maps load in QGIS | Open `lulc_v1.gpkg` and `classes.qml` in QGIS 3.34 or newer | [C6](../cookbook/office/06-human-review.md) |
| 8 | Processing and review time estimates | Time one real site | [C2](../cookbook/office/02-photogrammetry.md), [C6](../cookbook/office/06-human-review.md) |
| 9 | The classification quality on real RGB drone data is useful | Run on one site, validate with a blind sample | [C7](../cookbook/office/07-validation.md) |
| 10 | The training-polygon, review and retrain routine is practical for a real reviewer | One session with a real reviewer; record time and problems | [C6](../cookbook/office/06-human-review.md) |
| 11 | Water and shadow handling | Check a site with ponds and tree shadows | [Troubleshooting](../reference/troubleshooting.md) |

## 4. How to promote an item

1. Do the test; keep the evidence (photos of the screen, log files, the data set if shareable).
2. Change the page: remove the `unverified` admonition, state the date, version and what you saw.
3. Move the row on this page to a new section "Verified in the field" with date, person, software and aircraft versions.
4. Add a line to the [changelog](changelog.md).

## 5. Field-test plan (suggested)

1. **Day 0 (desk):** check the Dronelink plan; build a 1-2 ha mission; transfer it to the RC 2; open it in DJI Fly.
2. **Day 1 (field):** a flat open site, 3 min flight; check the photo count and metadata; run `check-images`.
3. **Day 1 (office):** ODM `preview`, then `standard`; time them; compare with and without `--rolling-shutter`.
4. **Day 2:** a real small site with 5 GCP markers and 15-20 reference samples; the full cookbook; one blind validation.
5. **Record** every deviation and fix the page.
