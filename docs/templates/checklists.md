# Checklists

Print or copy. Each box is a tick-box; the page prints cleanly from the browser (use the print
dialog; the navigation is hidden by the theme).

## 1. Office: before the trip (A)

- [ ] Brief filled in ([A1](../cookbook/prepare/01-brief.md)): question, AOI, classes, MMU
- [ ] Registration, competence, insurance valid ([A2](../cookbook/prepare/02-legal.md))
- [ ] Geo-zones checked; protected-area status checked; **written consent** where needed
- [ ] Landowner informed; take-off/landing site agreed
- [ ] Date window and forecast checked (wind < ~8 m/s, no rain, sun angle) ([A4](../cookbook/prepare/04-site-and-timing.md))
- [ ] Flight design done: height, overlap, speed, photos, batteries (`dronemap plan`) ([A5](../cookbook/prepare/05-flight-design.md))
- [ ] Dronelink mission built, KMZ exported, transferred to the RC 2, **opened and checked** ([A6](../cookbook/prepare/06-dronelink-mission.md))
- [ ] GCP plan (if used): markers, positions, GNSS ([A7](../cookbook/prepare/07-gcps.md))
- [ ] Batteries ×3+ charged, RC 2 charged, card empty, spare card, spare propellers
- [ ] Offline map, forms and field-sample template on the phone
- [ ] Printed checklists, flight log, permits

## 2. Field: at the site (B)

**Arrival**

- [ ] Contact informed
- [ ] Area walked (obstacles, people, animals)
- [ ] Take-off site at the lowest point, landing pad down
- [ ] GCPs placed, measured, photographed
- [ ] Reference samples collected
- [ ] Wind and sky OK

**Before every flight**

- [ ] Propellers OK, lens clean, gimbal cover off, battery locked, card in
- [ ] GPS lock, home point set, no warnings
- [ ] Photo size 50 MP, JPEG, interval 5 s, gimbal −90°, exposure fixed, test shot checked
- [ ] Mission is the right block/height; RTH height set (< 120 m AGL)
- [ ] Area clear of people; visual line of sight secured
- [ ] Mission started; timed shooting started (if not automatic)

**After every flight**

- [ ] Last photo taken, shooting stopped, landed
- [ ] Battery % and times noted
- [ ] Photos counted (vs plan)
- [ ] 3-5 photos viewed at 100 %
- [ ] Lens cleaned, battery swapped

**Before leaving**

- [ ] Card copied **twice**
- [ ] `dronemap check-images` run ([B4](../cookbook/field/04-post-flight.md))
- [ ] Coverage OK, no missing lines, sharp photos, **or re-fly now**
- [ ] GCP markers collected, litter removed, contact informed

## 3. Office: processing (C)

- [ ] Originals backed up; project folder created ([C1](../cookbook/office/01-ingest-qa.md))
- [ ] QA report archived; unusable photos listed
- [ ] ODM `preview` OK, then `standard` run ([C2](../cookbook/office/02-photogrammetry.md)); report read
- [ ] Orthophoto checked against basemap (holes, seams, colour); DSM/DTM plausible ([C3](../cookbook/office/03-check-products.md))
- [ ] Training polygons drawn from field samples and image ([C4](../cookbook/office/04-training-data.md))
- [ ] `dronemap classify` run; `lulc_v1.gpkg` opened in QGIS ([C5](../cookbook/office/05-auto-classify.md))
- [ ] Review: all `todo` plus top `prio` polygons; `dronemap review-stats` shows no issues ([C6](../cookbook/office/06-human-review.md))
- [ ] `dronemap retrain` (1-2 rounds) with a new file name
- [ ] **Map frozen**; `dronemap finalize` run ([C8](../cookbook/office/08-deliver.md))
- [ ] Blind sample drawn; **another person** labelled it; `dronemap validate` run ([C7](../cookbook/office/07-validation.md))
- [ ] Metadata, accuracy report, class-area table and limits written; data backed up

## 4. Emergency and incidents

- [ ] Lost link / low battery: follow the DJI Fly prompts; RTH altitude already set
- [ ] Incident with persons, animals or damage: land, secure, record, report to the authority as required
- [ ] Battery swollen, smoking or damaged: do not charge; fire-safe bag; dispose properly
