# Research log

Facts from outside this repository that shaped decisions. **Read on 2026-12-30** unless stated otherwise.
Vendor and legal pages change: re-check anything that matters before a campaign, and add a new row (do not overwrite) when you do.

Reliability: **A** = primary source (vendor documentation, law, specification); **B** = secondary or third-party
(blog, forum) that has not been confirmed independently.

## Aircraft and camera

| Fact | Source | Rel. | Used in |
|---|---|---|---|
| Mini 5 Pro: 249.9 g; C0/C1 class variants; with the Intelligent Flight Battery Plus the C0 variant exceeds the C0 mass limit | [dji.com/mini-5-pro](https://www.dji.com/mini-5-pro) (specs) | A | [A2](../cookbook/prepare/02-legal.md), [A3](../cookbook/prepare/03-equipment.md) |
| 1" CMOS, 50 MP (8192 × 6144), 24 mm equivalent, f/1.8, 84° field of view | same | A | [Camera and GSD](../reference/camera-and-gsd.md) |
| Timed-shooting intervals: 50 MP: 5, 7, 10, 15, 20, 30, 60 s; 12 MP: 2, 3, 5, 7, 10, 15, 20, 30, 60 s | same | A | `camera.py` |
| ISO 100-3200 at 50 MP; gimbal −90° to 55°; flight time up to 36 min (typical minimum 21 min); wind resistance 12 m/s; −10 to 40 °C; 42 GB internal storage; exFAT; no RTK | same | A | [B2](../cookbook/field/02-camera-settings.md), [A4](../cookbook/prepare/04-site-and-timing.md) |
| No mechanical shutter is listed, so we **assume** a rolling shutter | inferred from the spec sheet | **assumption** | [ODM options](../reference/odm-options.md) |
| Focal length 8.67 mm and image width 13.09 mm reproduce the 8192 px size | Altamira Drones (third-party), Oct 2026 | B | `camera.py`: confirm with your own EXIF |

## Mission planning (Dronelink, DJI Fly)

| Fact | Source | Rel. | Used in |
|---|---|---|---|
| Mini 5 Pro + RC 2 is "Onboard Only" in Dronelink; route: web planner → *Convert to DJI Waypoints (Single Component)* → *Export → DJI KMZ* → fly in DJI Fly | Dronelink support, articles [41301837718291](https://support.dronelink.com/hc/en-us/articles/41301837718291) and [4410621290387](https://support.dronelink.com/hc/en-us/articles/4410621290387) | A | [ADR 0002](adr/0002-dronelink-onboard.md), [A6](../cookbook/prepare/06-dronelink-mission.md) |
| Article 4410621290387 ("Onboard DJI Waypoint Missions - Convert and Export to KMZ", updated Dec 2026): Elite, Starter, Growth, Enterprise and Education plans include KMZ export; Basic and Premium do not | same | A | [A6](../cookbook/prepare/06-dronelink-mission.md) |
| DJI Fly has no KMZ import. Replace the saved mission's `<UUID>.kmz` in `/Android/data/dji.go.v5/files/waypoint/` (not `kmzTemp`), or use *Send to Controller* via the Dronelink Bridge (Chrome/Edge, Windows) | same | A | [A6](../cookbook/prepare/06-dronelink-mission.md) |
| "RC signal weak": change the flight direction from 0 to 1°. Missions with more than 50 waypoints perform poorly. A DJI update may break the file replacement. Install DJI Fly only from dji.com | same | A | [A6](../cookbook/prepare/06-dronelink-mission.md), [Troubleshooting](../reference/troubleshooting.md) |
| Interval photos may need a manual start in DJI Fly | same | A (needs test) | [B3](../cookbook/field/03-on-site.md) |
| No DJI Mobile SDK for the Mini 5 Pro; alternatives: Litchi Hub (web, Area Mapping → DJI KMZ, open beta) and Mini5Planner (free) | anleggtech.no article, Nov 2026 | B | [A6](../cookbook/prepare/06-dronelink-mission.md) |
| WPML KMZ details: namespace `http://www.uav.com/wpmz/1.0.2`, droneEnumValue 68, one waypoint per photo, heights relative to take-off, minimum 2 m | Altamira Drones / same article | B | [Roadmap](roadmap.md) (KMZ writer) |
| That source also reports a ~2 s interval at 50 MP; DJI's specification says 5 s. We use **5 s** | same vs dji.com | B vs A | [A5](../cookbook/prepare/05-flight-design.md) |

## Photogrammetry

| Fact | Source | Rel. | Used in |
|---|---|---|---|
| WebODM was decoupled from ODM on 6 April 2026; WebODM 4.1.2 uses ODX. ODM 3.6.2 (docker `opendronemap/odm:3.6.2`, 2026-08-12) | OpenDroneMap / WebODM release notes on GitHub | A | [ADR 0003](adr/0003-odm-odx-agnostic.md) |
| Options `--rolling-shutter`, `--dsm`, `--dtm`, `--cog`, `--auto-boundary`, `--boundary`, `--orthophoto-resolution` (default 5, capped by the GSD), `--dem-resolution`, `--feature-quality`, `--pc-quality`, `--gps-accuracy` (3 m), `--gcp`, `--fast-orthophoto`, `--skip-report` | [ODM `opendm/config.py`](https://github.com/OpenDroneMap/ODM/blob/master/opendm/config.py) | A | [ODM options](../reference/odm-options.md) |
| Each quality step costs about 4× the time | ODM option help | A | same |
| WebODM minimum 8 GB RAM and 20 GB disk; 16 GB+ and 100 GB recommended | WebODM README | A | same |
| GCP rules: at least 5 GCPs, each in at least 3 photos (5+ better), at least 15 lines after the header, spread over high and low ground, 10-30 m inside the perimeter; header = EPSG, PROJ or `WGS84 UTM 32N`; columns `geo_x geo_y geo_z im_x im_y image_name [gcp_name]`; avoid NaN; `gcp_list.txt` in the project root is found automatically | [docs.opendronemap.org/gcp](https://docs.opendronemap.org/gcp/) | A | [A7](../cookbook/prepare/07-gcps.md), `gcp.py` |
| Tools: GCP Editor Pro, the POSM GCPi interface in WebODM. WebODM supports checkpoints from Dec 2026 | ODM / WebODM docs | A | [A7](../cookbook/prepare/07-gcps.md) |

## Law and permission (Germany / EU)

!!! warning "Not legal advice"
    Summaries of public rules. Ask the competent authority (*Untere Naturschutzbehörde*, aviation authority) before flying.

| Fact | Source | Rel. | Used in |
|---|---|---|---|
| LuftVO §21h para. 3 no. 6: flights over nature reserves (NSG), national parks and Natura 2000 sites need the **explicit consent of the nature-protection authority**. Exceptions (not in national parks) apply only if *all* of: not sport or leisure; height above 100 m; the pilot knows the protection purpose; overflight is unavoidable | [LuftVO](https://www.gesetze-im-internet.de/luftvo_2015/) | A | [A2](../cookbook/prepare/02-legal.md) |
| Nr. 7: flights over residential property need the owner's consent (with exceptions) | same | A | [A2](../cookbook/prepare/02-legal.md) |
| EU open category: maximum 120 m above the ground | Regulation (EU) 2019/947, [EUR-Lex](https://eur-lex.europa.eu/eli/reg_impl/2019/947/oj) | A | [A2](../cookbook/prepare/02-legal.md) |
| OVG Lüneburg, 27 Feb 2025 (4 KN 65/20): a drone ban in an FFH area was upheld | court decision as reported in the press; read the decision text before citing it | B | [A2](../cookbook/prepare/02-legal.md) |
| The disturbance prohibition of the BNatSchG applies everywhere, not only in protected areas | [BNatSchG](https://www.gesetze-im-internet.de/bnatschg_2009/) | A | [A2](../cookbook/prepare/02-legal.md) |
| Registration with a camera, liability insurance, GDPR (DSGVO) when people can be identified | [dipul.de](https://dipul.de/), general | A | [A2](../cookbook/prepare/02-legal.md) |

## Method

| Fact | Source | Rel. | Used in |
|---|---|---|---|
| Area-weighted accuracy, user's and producer's accuracy and adjusted area with confidence intervals | Olofsson et al. (2014), Remote Sensing of Environment 148, [doi:10.1016/j.rse.2014.02.015](https://doi.org/10.1016/j.rse.2014.02.015) | A | `validate.py`, [ADR 0006](adr/0006-accuracy-and-gcps.md) |
| The worked example of the paper is reproduced by a unit test | `tests/test_validate_schema.py` | tested | [Toolkit](toolkit.md) |
| CORINE and EUNIS codes are used as indicative references only | Copernicus CLC, EEA EUNIS | A | [Class scheme](../reference/class-scheme.md) |

## Documentation tooling

| Fact | Source | Rel. | Used in |
|---|---|---|---|
| Material for MkDocs is in maintenance mode, end of life on **2027-05-05**; successors: MkDocs NG Material, Sumi, Zensical | [mkdocs-ng.org/user-guide/material-end-of-life](https://mkdocs-ng.org/user-guide/material-end-of-life/) | B (fork project's own guide) | [ADR 0001](adr/0001-mkdocs.md), [Roadmap](roadmap.md) |

## Machine and tools used for development

Windows, Python 3.14 (`py` launcher), no docker and no QGIS installed. This is why ODM and QGIS steps are *documented, not run*.

## Update routine

Before each campaign: re-read the Dronelink articles above, the DJI Fly release notes and your local authority's page; then add a row here with the date and what changed.
