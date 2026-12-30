# A7 Ground control points (GCPs)

## Do you need them?

| Situation | Recommendation |
|---|---|
| Classification of one site, only **relative** accuracy matters, overlay with other data not critical | **No GCPs needed.** Photos carry GPS; ODM places the map with metre-level absolute error. Say so in the metadata. |
| Overlay with cadastral or habitat boundaries, repeat surveys, area comparisons between dates | **Yes.** Use 5-10 GCPs, plus 3-5 *checkpoints*. |
| Large or hilly sites, long thin strips | Yes (they reduce drift/doming). |

The Mini 5 Pro has **no RTK**: image positions are standard GNSS (several metres), and the camera
position metadata can be noisy. GCPs fix the absolute position; good overlap fixes the relative
accuracy.

## How many and where

* **At least 5 GCPs** (8-10 for larger sites); each must be visible in **at least 3 photos** (5+ is better). ODM needs at least 15 lines in the `gcp_list.txt` after the header.
* **Spread** them across the whole AOI, including **high and low elevations**, about **10-30 m inside the perimeter**. Do not cluster them.
* **Checkpoints** (3-5 extra marked points *not* used in the reconstruction): needed to report the real accuracy. WebODM (version from Dec 2026) can mark GCPs as checkpoints; otherwise measure the residuals in QGIS after processing.
* Put markers on flat, open ground, not under canopy, not in shadow, not on moving surfaces.

## Markers

* **40 x 40 cm** high-contrast chequerboard (black/white or black/yellow), flat on the ground, weighted or pegged. At 100 m the GSD is ~1.8 cm, so 40 cm is ~22 pixels, easy to centre on.
* Alternatively use clearly identifiable **natural points** (paint marks, manhole covers, road marking corners).
* Mark the **centre** on the ground with a nail or spray paint so you measure exactly the same point.

## Measure the coordinates

| Method | Typical accuracy | Notes |
|---|---|---|
| RTK/NTRIP rover (e.g. against the state's correction service) | 1-3 cm | Best; check terms of your state's service. |
| PPK or static GNSS with post-processing | 1-3 cm | Free CORS data in some countries. |
| Phone / handheld GPS | 2-5 m | **Not suitable**: no better than the photo GPS. |
| Coordinates from official orthophoto / cadastre | 20-50 cm | Only for natural points; mention as "derived". |

Record **EPSG code**, **height reference** (ellipsoidal vs orthometric, e.g. DHHN2016), the
**point name** and a **photo** of each marker. Use the same height system as your DTM/DSM.
Template: `gcp_measurements.csv` in [Forms](../../templates/forms.md).

## Produce `gcp_list.txt`

ODM reads a text file in the project root: the first line is the CRS, then one line per
*observation* of a GCP in a photo:

```text
EPSG:25832
geo_x geo_y geo_z im_x im_y image_name gcp_name
```

Real example format (coordinates are illustrative):

```text
EPSG:25832
512345.12 5812345.67 83.41 4012 3105 DJI_0045.JPG GCP01
512345.12 5812345.67 83.41 2733 2988 DJI_0046.JPG GCP01
```

The **pixel positions (`im_x`, `im_y`) are created by marking each GCP in several photos**. Tools:
**GCP Editor Pro** (free web tool linked from the ODM docs) or the GCP interface in **WebODM**
(POSM GCPi). Avoid NaN heights (use 0.0 if you only care about horizontal accuracy).

Check the file:

```powershell
dronemap gcp-check site\gcp_list.txt --images site\photos
```

The checker reports an empty file, a bad header, wrong column counts, non-numeric or NaN values,
images that do not exist, fewer than 5 GCPs, GCPs marked in fewer than 3 photos and fewer than 15
observation lines. It does **not** check that a pixel position really sits on the marker: check
that visually in the GCP tool and, after processing, with the checkpoints. See
[Command line](../../reference/cli.md).

!!! note "Do not overfit"
    More GCPs are not always better: if one GCP is mis-clicked, the whole model bends. Keep a
    few checkpoints and look at their errors ([C3](../office/03-check-products.md)).
