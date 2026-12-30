# ODM / WebODM options

`dronemap odm-cmd` prints a command or an option list; this page explains what is in it.

!!! note "WebODM, ODM and ODX"
    Since April 2026 WebODM (4.x) runs on **ODX**, a fork of ODM; the classic ODM project continues
    (3.6.2 at the time of writing). The option names below were checked against ODM's `config.py`
    (3.6.x) and are expected to work in both; confirm with `--help` of the version you run
    ([ADR 0003](../development/adr/0003-odm-odx-agnostic.md)).

## Presets

| Preset | When | Options |
|---|---|---|
| `preview` | Office or field laptop: is the coverage complete? | `--fast-orthophoto`, `--feature-quality medium`, `--orthophoto-resolution 8`, `--skip-report` |
| `standard` | **Habitat mapping, default** | `--dsm`, `--dtm`, `--feature-quality high`, `--pc-quality medium`, `--orthophoto-resolution 3`, `--dem-resolution 10` |
| `high` | Small, important site, 32 GB+ RAM, hours | `--dsm`, `--dtm`, `--feature-quality ultra`, `--pc-quality high`, `--orthophoto-resolution 2`, `--dem-resolution 5` |

**Every preset** also gets `--auto-boundary --cog --rolling-shutter` (switch the last off with `--no-rolling-shutter`).

```bash
dronemap odm-cmd C:\data\site1 --preset standard                    # docker run ...
dronemap odm-cmd C:\data\site1 --preset standard --webodm           # option list for WebODM
dronemap odm-cmd C:\data\site1 --extra "--gcp gcp_list.txt"         # add options
dronemap odm-cmd --list                                             # list presets
```

## Option reference

| Option | Effect and our reason |
|---|---|
| `--orthophoto-resolution` | cm/px of the orthophoto. Default 5; ODM never exceeds the GSD. 3 cm is plenty for a ~2 cm GSD and keeps files small |
| `--dsm`, `--dtm` | Surface and terrain model. The DSM minus the DTM is the **nDSM** (canopy/building height), the strongest class separator in the toolkit |
| `--dem-resolution` | cm/px of DSM/DTM. 10 cm matches the 10 cm analysis grid of `dronemap classify` |
| `--feature-quality` | `ultra/high/medium/low/lowest`. Each step is roughly 4× the time |
| `--pc-quality` | Point cloud density; each step roughly 4× the time and memory |
| `--fast-orthophoto` | Skips the dense reconstruction: fast, no DSM/DTM, lower quality |
| `--cog` | Cloud-optimised GeoTIFFs: open fast in QGIS |
| `--auto-boundary` | Trims the reconstruction to the area around the camera positions (fewer distorted edges) |
| `--boundary` | Trim to **your** polygon (GeoJSON). Use when `--auto-boundary` is too generous |
| `--rolling-shutter` | Correct rolling-shutter distortion **if** the camera is in ODM's database; otherwise also pass `--rolling-shutter-readout <ms>`. See below |
| `--gps-accuracy` | Image GPS standard deviation (default 3 m). Raise (e.g. 5-10) if the model bends; lower it only with RTK/PPK |
| `--gcp` | Ground control file; `gcp_list.txt` in the project folder is found automatically |
| `--skip-report` | No PDF report (preview only; **keep the report** for real runs: it is part of the data record) |

!!! unverified "Rolling shutter"
    DJI lists no mechanical shutter for the Mini 5 Pro, so we assume a rolling shutter and
    switch the correction on. Whether ODM has a readout time for this camera, and whether the
    correction improves the result, is **not verified**. Compare a run with and without it, and
    keep the better one ([C2](../cookbook/office/02-photogrammetry.md)).

## Folder layout expected by ODM

```text
my_site/
├─ images/          # all JPGs of all flights of this site
├─ gcp_list.txt     # optional, picked up automatically
└─ (outputs written here)
   ├─ odm_orthophoto/odm_orthophoto.tif
   ├─ odm_dem/dsm.tif, dtm.tif
   ├─ odm_georeferencing/ ...
   └─ odm_report/report.pdf
```

In WebODM the same files are downloaded as *All Assets*. Check the orthophoto CRS: the
classifier needs a **projected** CRS (UTM zone, e.g. EPSG:32632 in Germany).

## Compute needs

| | Minimum (WebODM docs) | Recommended |
|---|---|---|
| RAM | 8 GB | 16 GB+, 32 GB+ for `high` or > 1000 photos |
| Disk | 20 GB | 100 GB |
| Docker | Required for the CLI route | |

!!! unverified "Run times"
    We have no measured run time for a Mini 5 Pro data set on a typical office PC. Run a
    `preview` first to get an estimate before starting `standard` overnight.
