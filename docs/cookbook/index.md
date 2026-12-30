# How to use the cookbook

The cookbook has **three parts**. Work through them in order for a first campaign; later you will
mostly use the [checklists](../templates/checklists.md).

| Part | When | Pages |
|---|---|---|
| **A Prepare** | Office, days to weeks before | [A1 Brief](prepare/01-brief.md), [A2 Legal](prepare/02-legal.md), [A3 Equipment](prepare/03-equipment.md), [A4 Site and timing](prepare/04-site-and-timing.md), [A5 Flight design](prepare/05-flight-design.md), [A6 Dronelink mission](prepare/06-dronelink-mission.md), [A7 GCPs](prepare/07-gcps.md) |
| **B Field** | On site | [B1 Packing](field/01-packing.md), [B2 Camera settings](field/02-camera-settings.md), [B3 On-site routine](field/03-on-site.md), [B4 Post-flight checks](field/04-post-flight.md), [B5 Reference data](field/05-reference-data.md) |
| **C Office** | After the trip | [C1 Ingest](office/01-ingest-qa.md), [C2 Photogrammetry](office/02-photogrammetry.md), [C3 Check products](office/03-check-products.md), [C4 Training data](office/04-training-data.md), [C5 Classify](office/05-auto-classify.md), [C6 Human review](office/06-human-review.md), [C7 Validation](office/07-validation.md), [C8 Deliver](office/08-deliver.md) |

## One-page summary (the "if you read nothing else" recipe)

1. Decide **what question the map answers** and which of the 9 classes you need (A1). Write down the minimum mapping unit (default 25 m2).
2. Check **registration, insurance, area rules** (Natura 2000 / Naturschutzgebiet need consent or a height above 100 m, see A2).
3. Pick **height 80-100 m**, **overlap 80 % front / 70 % side**, nadir camera (A5). Run `dronemap plan` for GSD, speed, photo count and batteries.
4. Build the **Mapping mission in the Dronelink web planner**, convert to DJI waypoints, export KMZ, copy it to the RC 2 (A6). Fly it in **DJI Fly**; start the timed photo shooting by hand.
5. In the field: **take-off from the lowest point**, 5 s timed shooting, 50 MP JPEG, fixed exposure with fast shutter (B2); GCPs if you need absolute accuracy (A7); log everything (B3). Photograph and record **reference samples** (B5).
6. Before leaving: **count photos, look for gaps** (B4). Re-fly now, not later.
7. Office: back up, run `dronemap check-images` (C1), run ODM with the `standard` preset (C2), check the orthophoto (C3).
8. Draw **training polygons**, run `dronemap classify` (C4-C5), **review in QGIS** least-certain-first, `retrain`, repeat (C6).
9. **Validate** with a blind stratified sample, labelled by someone else (C7). Report the area-weighted accuracy, not the training accuracy.
10. `dronemap finalize` and deliver GeoPackage + accuracy table + metadata (C8).

## Conventions on these pages

* `code font` is something you type or a file / field name.
* A **cookbook step** is a numbered list; **checklists** use tick boxes (`- [ ]`) and are collected in [Templates](../templates/checklists.md).
* Admonitions: **warning** = risk to safety, legality or data; **note** = background; **unverified** = we have not tested this on real hardware / software (also tracked in [Validation status](../development/validation-status.md)).
* Commands use the repository's `dronemap` CLI. Install it once:

```powershell
git clone https://github.com/Landwerk-eV/DroneMapping.git
cd DroneMapping
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\dronemap.exe --version
```

(Linux/macOS: `python3 -m venv .venv && .venv/bin/pip install -e .`)
