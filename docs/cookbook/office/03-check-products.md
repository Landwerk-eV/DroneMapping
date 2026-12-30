# C3 Check the products

**Goal**: decide *go / re-process / re-fly* before any classification effort. Open everything in QGIS.

## 1. Load and look

1. Add `odm_orthophoto.tif`, `dsm.tif`, `dtm.tif` and your AOI.
2. Add an **independent basemap** (state orthophoto WMS/WMTS) to check **registration**.
3. Check the **CRS** (should be a UTM zone, e.g. EPSG:32632). If not projected in metres, reproject: `gdalwarp -t_srs EPSG:25832 in.tif out.tif`.

## 2. Orthophoto checklist

| Check | How | Problem → action |
|---|---|---|
| **Absolute position** | Swipe against the basemap at roads, buildings, field corners | Offset of several metres without GCPs is normal for the Mini 5 Pro (no RTK). Fine for classification; not fine for overlay with cadastral data → use GCPs. |
| **Relative accuracy / shape** | Straight roads, rectangular buildings, field edges | Curved roads, "bowl" or "dome" → missing overlap or camera calibration; re-process with more features or add GCPs |
| **Seams and ghosting** | Zoom to 1:200 along mosaic seams | Moving objects (people, vehicles, tall grass in wind) are expected; large smears over many metres = bad matching |
| **Holes and blur** | Look at water, reed beds, uniform grass, shadows | Expected over water and very uniform vegetation. Plan manual digitising for those areas, or re-fly with 85/75 % overlap |
| **Colour balance** | Compare patches of the same class in different parts of the mosaic | Large differences → exposure changes (check [B2](../field/02-camera-settings.md)) |
| **Edges** | Look at the border | Cropped by `--auto-boundary`; do not classify poorly reconstructed margins |
| **Sun glint, shadows** | Dark shadows hide classes; glint on water | Note them; they become review work |

## 3. Elevation checklist

| Check | How | Problem → action |
|---|---|---|
| **DSM sanity** | Style by colour ramp; look for spikes/holes | Spikes over water and moving objects; fill or ignore |
| **DTM under trees** | Profile over a forest edge | Photogrammetry sees only the canopy; the DTM there is *interpolated*. Use an external LiDAR DGM if available |
| **nDSM = DSM − DTM** | Raster calculator, style 0-30 m | Trees ≈ 10-30 m, shrubs 0.5-3 m, grass ≈ 0-0.5 m. Large negative values = DTM errors |

## 4. Accuracy check with checkpoints (optional but recommended)

With GCPs, keep 3-5 *checkpoints* out of the reconstruction. Load their coordinates in QGIS
and measure the horizontal offset to the same marker in the orthophoto. Record RMSE (x, y) in the
metadata. A good result is **1-3 pixels** (a few cm); without GCPs expect **metres**.

## 5. Go / no-go

| Result | Decision |
|---|---|
| Registration OK, no large holes, DSM plausible | **Go to training** ([C4](04-training-data.md)) |
| Local holes (water, uniform vegetation) | Go; mark those areas as "digitise manually" in review |
| Mosaic broken, large parts missing or distorted | Re-process (higher quality, fix GCPs, remove bad photos); if still bad, **re-fly** |
| Strong colour mismatch between flights | Re-fly in uniform light or process flights separately and classify each |

Write the decision and any caveats into the project notes. They go into the final metadata
([C8](08-deliver.md)).
