# C1 Ingest and photo QA

**Goal**: a safe, organised copy of the data and a documented quality check, before spending hours
on photogrammetry.

## Steps

1. **Create the project folder** (one per campaign/site):

    ```text
    site_2026-06-12/
      images/          <- ODM project layout: all JPEGs here (originals, read-only copy elsewhere)
      gcp_list.txt     <- optional, in the project root
      aoi.geojson
      plan/            <- from dronemap plan
      qa/              <- from dronemap check-images
      field/           <- flight log, samples, marker photos
    ```

2. **Copy the photos** into `images/` (all flights of the same camera settings; never mix 12 MP and 50 MP in one reconstruction).
3. **Back up** the originals to a second disk.
4. **Run the QA** (same command as in the field, see [B4](../field/04-post-flight.md)):

    ```powershell
    dronemap check-images site\images --aoi site\aoi.geojson --expected 152 --out site\qa
    ```

5. **Open the QA products in QGIS**: `qa_positions.geojson`, `qa_footprints.geojson`, `qa_coverage.tif` (images per point) and `qa_weak_coverage.geojson` over your AOI. Compare with the planned lines in `plan/flight_lines.geojson`.
6. **Remove unusable photos** (take-off/landing shots, photos at the wrong height, blurry ones, photos pointing at the horizon). Keep a list in `field/` of what you removed and why.
7. **Decide**: process, or ask for a re-flight.

## What the QA writes (`--out`)

| File | Content |
|---|---|
| `qa_images.csv` | One row per photo: time, lon/lat, altitude, gimbal pitch, interval to previous, flight id |
| `qa_positions.geojson` | Photo positions |
| `qa_footprints.geojson` | Estimated ground footprints (needs height info or `--agl`) |
| `qa_coverage.tif` | Number of photos covering each cell (grid over AOI ∪ footprints) |
| `qa_weak_coverage.geojson` | Polygons of the AOI seen in < 3 photos |

## How the checks work (so you can judge them)

* **Flights** are split where the time gap between photos exceeds `--gap` (default 120 s).
* **Missed shots** are estimated from time gaps larger than 1.5 × the median interval. At 80 % front overlap, a single missing shot still leaves ~60 % overlap.
* **Coverage** is computed from footprints on a grid that includes the whole AOI, so missing edge lines count as uncovered area. ODM needs each ground point seen in ≥ 3 photos for a reliable reconstruction; 5+ is better.
* **Metadata** comes from EXIF and the DJI XMP block (relative altitude, gimbal angle). If the XMP is missing (`NO_XMP`), pass `--agl`.

!!! note "Limits"
    The QA reads image metadata only: it cannot see motion blur, exposure jumps or sun glint on
    water. Browse a sample of photos at 100 % zoom as well.
