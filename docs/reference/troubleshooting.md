# Troubleshooting

Find the symptom, try the first fix. Items marked *(documented)* come from the vendors' or ODM's
documentation; the rest is general photogrammetry practice or follows from the toolkit's code. Where we have
not reproduced a problem ourselves we say so ([Validation status](../development/validation-status.md)).

## Flight preparation (Dronelink, DJI Fly)

| Symptom | Likely cause | What to do |
|---|---|---|
| Dronelink offers no KMZ export | Plan tier without KMZ export | KMZ export is included in Elite, Starter, Growth, Enterprise and Education plans, not in Basic or Premium *(documented, check your plan)*. Alternatives: Litchi Hub or Mini5Planner ([A6](../cookbook/prepare/06-dronelink-mission.md)) |
| Mission does not appear in DJI Fly | KMZ not in the right place or wrong file name | DJI Fly has no KMZ import: replace the `<UUID>.kmz` of a saved mission in `/Android/data/dji.go.v5/files/waypoint/` on the RC 2 (not in `kmzTemp`), or send it with the Dronelink Bridge *(documented)* |
| "RC signal weak" on start | Flight direction exactly 0° | Change the flight direction from 0 to 1° *(documented)* |
| Mission is slow or fails with many waypoints | Too many waypoints | Split the area into several shorter missions: more than 50 waypoints perform poorly *(documented)* |
| Mission worked last month, not now | DJI Fly / firmware update changed the file handling | Do not update before a campaign; test the whole chain a week before *(documented risk)* |
| Photos are not taken during the mission | Timed shooting not started | Start timed shooting in DJI Fly before or at the start; verify with a short test mission ([B3](../cookbook/field/03-on-site.md)) |
| Photo count much lower than planned | Interval shorter than the camera allows, card full or slow | Use 5 s at 50 MP; empty the card; use a fast microSD card |

## Photo QA (`dronemap check-images`)

| Finding | Meaning | What to do |
|---|---|---|
| `COUNT` warn/error | Far fewer photos than planned | Look at `qa_positions.geojson`; re-fly the missing part |
| `MISSED_SHOTS` | Time gaps larger than 1.5× the interval | A few are fine at 80 % front overlap; many gaps in one line: re-fly the line |
| `COVERAGE` error | Part of the AOI is seen by fewer than 3 images | Open `qa_weak_coverage.geojson`; re-fly the lines there |
| `NOT_NADIR` | More than 5° off −90° for part of the photos | Set the gimbal to −90° and re-fly |
| `NO_XMP` / `NO_AGL` | No flight metadata (height) in the photos | Pass `--agl` and check the camera settings; the plan is still valid |
| `SIZE_MISMATCH` / `FOCAL_MISMATCH` | Image size or focal length differs from the profile | Check the photo size (50 MP vs 12 MP) and `--camera`. The 8.67 mm focal length is third-party data: confirm with your EXIF |
| `ALT_SPREAD` (info) | Height above take-off varies a lot between photos | Sloping terrain or a mission that does not follow the terrain: GSD and overlap vary across the site; plan separate blocks or check the low/high parts |
| `NO_GPS` | Photos without position (error if none has one) | ODM can still run, but without georeferencing: use GCPs or re-fly |
| `UNREADABLE` | Broken file | Copy the card again; do not use the file |
| Exit code 1 | At least one `ERROR` finding | Fix before leaving the site |

## Photogrammetry (ODM / WebODM)

| Symptom | Likely cause | What to do |
|---|---|---|
| Run stops or the container is killed | Out of memory | Use `--pc-quality` / `--feature-quality` one step lower, fewer photos per run, or more RAM. Test with the `preview` preset first |
| "Not enough images / cannot reconstruct" | Too little overlap or textureless surface | Check `check-images`; fly again with 85 / 75 % overlap over uniform vegetation |
| Holes or garbage over water | Water has no stable texture | Expected. Mask water by hand in QGIS ([C3](../cookbook/office/03-check-products.md)) |
| Bowl-shaped or domed surface | Camera self-calibration drift in single-altitude nadir flights | Add GCPs ([A7](../cookbook/prepare/07-gcps.md)); a cross-hatch flight or a few oblique photos can help (not tested here) |
| Waves along flight lines in the orthophoto | Rolling-shutter distortion | Compare `--rolling-shutter` on and off; slower flight or faster shutter helps. Unverified for this camera |
| Blurry vegetation, ghost trees | Wind, moving canopy | Fly in calm weather; accept limits; do not over-interpret edge pixels |
| Orthophoto is dark/bright in patches | Changing sun or cloud during the flight | Fix exposure; fly under uniform overcast or clear sky; split blocks by flight |
| GCPs ignored | `gcp_list.txt` name/location wrong or format invalid | Name `gcp_list.txt`, in the project root next to `images/`; run `dronemap gcp-check` *(documented)* |
| GCP errors of many metres | Wrong CRS line, swapped x/y, wrong height reference | Check the header line and that elevation uses the same datum as the other columns; see [A7](../cookbook/prepare/07-gcps.md) |
| Orthophoto too large for QGIS to be fast | Full-resolution GeoTIFF | Use `--cog`, build overviews, or work on a downsampled copy for browsing |

## Classification (`dronemap classify`, `retrain`)

| Symptom | Cause | What to do |
|---|---|---|
| `error: The orthophoto must be in a projected CRS` | ODM output in a geographic CRS, or a reprojected file | Reproject, e.g. `gdalwarp -t_srs EPSG:25832 in.tif out.tif` |
| `error: ... exceeds the limit of 60 Mpx` | Scene too large for the in-memory classifier | Use the suggested `--work-res`, or tile the site ([CLI](cli.md#classify-and-retrain)) |
| `error: Training polygons need an integer class id field` | The training layer lacks `class_id` | Fix the field; class 99 cannot be trained; ids must be in the scheme |
| `error: Only N segments could be labelled ...` | Training polygons too small, impure or on a shifted orthophoto | Draw larger, purer polygons inside homogeneous objects; check the CRS; lower `--min-purity` to 0.6 with care |
| One class has few training segments | Small polygons for this class | Add polygons in several places and in different light; see [C4](../cookbook/office/04-training-data.md) |
| 99 % cross-validated accuracy | Spatial autocorrelation: training/test segments are neighbours | Ignore that number; judge by [validation](../cookbook/office/07-validation.md) only |
| Tree shadows classified as water or paved | Shadows have low brightness | Fly in diffuse light; correct in review; add shadow-area training polygons per class |
| Wetland vegetation vs grassland confusion | Weak spectral difference in RGB | Use field samples; review on site knowledge |
| Many `todo` polygons | Low confidence | Review the highest `prio` first; add training polygons; more samples |
| All polygons `todo` | Bad training data or a mis-aligned orthophoto and training set | Check CRS, the polygons and the class ids |

## Review in QGIS

| Symptom | Cause | What to do |
|---|---|---|
| The layer style (colours) does not load | The embedded style was never tested in QGIS | `dronemap classes --qml classes.qml`, then *Layer Properties → Style → Load Style*; if that fails, set colours by hand from [Class scheme](class-scheme.md) |
| Drop-down for `class_final` missing | Value map not applied | Set the *Attribute form → Value Map* by hand, or type the numeric id |
| Editing the GeoPackage with plain SQL breaks it | GDAL's spatial-index triggers need the GDAL/OGR library | Edit **only** in QGIS or with geopandas/GDAL |
| `review-stats` shows stale areas after geometry edits | `area_m2` is not recalculated | Expected; `finalize` recomputes from the geometry |
| Two reviewers, two copies | Merge conflicts | One person edits a file at a time; or split by area and merge with QGIS *Merge Vector Layers* before `finalize` |
| `finalize` refuses the file | Invalid ids, empty `class_final`, unknown `review`, class 99 left | Run `review-stats`; fix the listed items |

## Validation

| Symptom | Cause | What to do |
|---|---|---|
| Producer's accuracy has a huge interval for a rare class | Few mapped samples in a small class | Increase `--min-per-class` for that class, or report the class as uncertain |
| `validate` reports unlabelled points | Interpreter skipped points | Label or accept that they are excluded; the count is in the output |
| Overall accuracy lower than expected | Honest result | Inspect the error matrix; improve training data or merge confused classes; re-validate with a **new** sample |
| Reference label 99 | The interpreter could not decide | Counts as an error for the map. Get more information (field visit, better imagery) rather than dropping the point: excluding hard points flatters the map |

## Still stuck?

Open an issue in the [repository](https://github.com/Landwerk-eV/DroneMapping/issues) with the command you ran, the full output and (for
photogrammetry) the ODM log. Do not post coordinates of protected-species sites.
