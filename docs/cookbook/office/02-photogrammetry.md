# C2 Photogrammetry (ODM / WebODM)

**Goal**: orthophoto (`odm_orthophoto.tif`), surface model (DSM) and terrain model (DTM) from the
photos. The rest of the workflow only needs these three rasters, so any photogrammetry engine that
produces them works ([ADR 0003](../../development/adr/0003-odm-odx-agnostic.md)).

## Which engine?

| Engine | When | Notes |
|---|---|---|
| **ODM in docker** (`opendronemap/odm`) | You like the command line; scripting; headless | The tag used in this cookbook is `3.6.2` (current release at the time of research). |
| **WebODM** (Windows installer) | You want a GUI, task management, GCP editor | WebODM was decoupled from ODM in April 2026 and now runs its own engine (ODX); options are almost identical. Version at the time: 4.1.2. |

Hardware: **≥ 16 GB RAM** for a few hundred 50 MP photos with the `standard` preset (WebODM
recommends ≥ 8 GB minimum, 16 GB+ and 100 GB+ disk); 32 GB+ for the `high` preset.

## Presets

```text
> dronemap odm-cmd --list
preview   Quick orthophoto from the sparse reconstruction (no DSM/DTM). Use in the office to test coverage, or on a laptop in the field.
          --auto-boundary --cog --rolling-shutter --fast-orthophoto --feature-quality medium --orthophoto-resolution 8 --skip-report
standard  Recommended for habitat mapping: orthophoto 3 cm/px, DSM and DTM at 10 cm/px.
          --auto-boundary --cog --rolling-shutter --dsm --dtm --feature-quality high --pc-quality medium --orthophoto-resolution 3 --dem-resolution 10
high      Ultra-quality features and dense cloud. Needs lots of RAM (32 GB+) and hours; only for small, important sites.
          --auto-boundary --cog --rolling-shutter --dsm --dtm --feature-quality ultra --pc-quality high --orthophoto-resolution 2 --dem-resolution 5
```

* **preview** first (minutes): tells you if the photos stitch at all.
* **standard** for the product.
* **high** only if `standard` is not good enough and you have the RAM; each quality step costs roughly 4× the time.
* Orthophoto resolution is capped by the real GSD. At 80 m AGL the GSD is 1.5 cm; a 3 cm orthophoto is a deliberate trade for file size and speed.

## Run it

=== "docker (command line)"

    ```text
    > dronemap odm-cmd C:\datasets\site1 --preset standard --extra "--gcp gcp_list.txt"
    docker run --rm -v C:\datasets:/datasets opendronemap/odm:3.6.2 --project-path /datasets site1 --auto-boundary --cog --rolling-shutter --dsm --dtm --feature-quality high --pc-quality medium --orthophoto-resolution 3 --dem-resolution 10 --gcp gcp_list.txt
    ```

    Copy the printed line into PowerShell. The project folder must contain `images/`; a file named
    `gcp_list.txt` in the project root is picked up automatically (the `--gcp` option is redundant but harmless).

=== "WebODM (GUI)"

    ```text
    > dronemap odm-cmd --webodm --preset standard
    WebODM task options for preset 'standard':
      auto-boundary = True
      cog = True
      rolling-shutter = True
      dsm = True
      dtm = True
      feature-quality = high
      pc-quality = medium
      orthophoto-resolution = 3
      dem-resolution = 10
    ```

    Create a *New task*, add the photos (and `gcp_list.txt` via the GCP interface), choose *Add
    options* and enter the above.

!!! unverified "Rolling shutter option"
    All presets pass `--rolling-shutter` ("only for cameras in ODM's database" per its docs). If
    the Mini 5 Pro is not in the database, ODM ignores the correction. Use `--no-rolling-shutter` to
    remove it, and compare results; see [Validation status](../../development/validation-status.md).

## Outputs you need

| File (ODM project) | Use |
|---|---|
| `odm_orthophoto/odm_orthophoto.tif` | The orthophoto for training and classification (COG when `--cog`) |
| `odm_dem/dsm.tif` | Surface model (heights of canopy, roofs) |
| `odm_dem/dtm.tif` | Terrain model (ground). **Unreliable under dense canopy.** |
| `odm_report/report.pdf` | Quality report: processing stats, GCP/GPS errors, cameras. Read it. |
| `cameras.json`, `opensfm/` | Camera calibration, sparse model (keep for the record) |

If you have an external **LiDAR DTM** (state survey data in Germany is often open), use it
instead of the photogrammetric DTM under trees: pass it as `--dtm` to `dronemap classify` ([C5](05-auto-classify.md)).

## Options that matter for habitat mapping

* `--auto-boundary` crops the poorly reconstructed margin. Alternatively pass `--boundary <geojson>` for your AOI.
* `--dsm`/`--dtm` build the models; add `--dem-gapfill-steps` if there are holes.
* `--gps-accuracy 3`: the default photo GPS accuracy (m). Raise to 5-10 if the aircraft GPS is bad; lower if you use RTK.
* More options: [ODM options](../../reference/odm-options.md).

## Check that it worked

Open `odm_report/report.pdf` and verify:

- [ ] **All (or almost all) photos reconstructed** (≥ 95 %)
- [ ] No obvious "doming" or tilting in the DSM
- [ ] With GCPs: **GCP errors in the report** are a few cm / px, not metres
- [ ] The orthophoto covers the AOI and the edges are cropped

Then go to [C3](03-check-products.md).
