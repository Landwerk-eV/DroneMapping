# A5 Flight design

**Goal**: choose height, overlap and speed so the photos give the GSD you need, in the number of
batteries you have. `dronemap plan` does the arithmetic; you then **enter the numbers in Dronelink**
([A6](06-dronelink-mission.md)).

## Defaults for LULC mapping with the Mini 5 Pro

| Parameter | Default | Change when |
|---|---|---|
| Camera mode | 50 MP (8192 x 6144), JPEG, **nadir (−90°)** | 12 MP only if you must fly fast (interval 2 s) and can accept 2x coarser GSD |
| Height AGL | **80-100 m** | 60 m for small sites with fine patch structure; **100-120 m** in protected areas ([A2](02-legal.md)) or large sites |
| Overlap front / side | **80 % / 70 %** | 85 % / 75 % over uniform grass, reed, forest, water; 75 % / 65 % only for quick previews |
| Interval | **5 s** (shortest at 50 MP) | 7 s only for slower speeds |
| Speed | = photo spacing / interval (derived) | never faster than the interval allows, or shots are skipped |
| Flight direction | Along the longest side of the AOI | Perpendicular to wind if gusty; keep the sun off the lens |
| Buffer | One line spacing around the AOI | Larger at the borders if edges matter |

!!! note "Why the speed is so low at 50 MP"
    At 50 MP the camera needs at least **5 s** between photos (DJI specification; the aircraft
    needs about 5 s to save a 50 MP photo). With 80 % front overlap at 60 m the photo spacing is
    13.6 m, so ground speed = 13.6 / 5 = **2.7 m/s**. Faster routes silently skip shots. Flying
    higher lets you fly faster: 100 m → 4.5 m/s.

## Compare heights quickly

```text
> dronemap plan --table --area-ha 10 --agl 60,80,100,120
mini5pro-50mp: 10 ha square area, overlap 80 % front / 70 % side (rough estimate)
AGL m | GSD cm/px | line sp. m | photo sp. m | interval s | speed m/s | photos | time min | batteries
------+-----------+------------+-------------+------------+-----------+--------+----------+----------
   60 |      1.11 |       27.2 |        13.6 |          5 |       2.7 |    392 |       35 |         3
   80 |      1.47 |       36.2 |        18.1 |          5 |       3.6 |    242 |       23 |         2
  100 |      1.84 |       45.3 |        22.6 |          5 |       4.5 |    162 |       16 |         2
  120 |      2.21 |       54.4 |        27.2 |          5 |       5.4 |    128 |       13 |         1
```

Assumptions behind *time* and *batteries*: maximum speed 8 m/s, 6 s per turn, 120 s overhead,
**15 min usable per battery**. These are planning assumptions that you should replace with your own
measurements (`--vmax`, `--battery-min`). The GSD and spacing columns are pure geometry.

## Plan a real area

```powershell
dronemap plan --aoi site\aoi.geojson --agl 80 --out site\plan
```

Example output for the synthetic 3 ha demo site at 60 m (the output of a real call):

```text
Camera mode          : mini5pro-50mp
Area (flown AOI)     : 3.00 ha (+27 m buffer for flight lines)

--- Enter in Dronelink (Mapping plan) --------------------------------
Altitude AGL         : 60 m  -> GSD 1.11 cm/px
Front / side overlap : 80 % / 70 %
Flight direction     : 90 deg (compass bearing of the flight lines)
Speed                : 2.7 m/s  (= photo spacing 13.6 m / interval 5 s)
Line spacing         : 27.2 m   Footprint 91 x 68 m

--- Set in DJI Fly ---------------------------------------------------
Timed shooting       : 5 s interval, photo size from profile (mini5pro-50mp)
Shutter speed        : 1/500 s or faster (motion blur ~0.49 px at 2.7 m/s)

--- Expected ---------------------------------------------------------
Flight legs          : 8   Line length 2.03 km
Photos               : ~152
Flight time          : ~15 min -> 2 battery(ies) at 15 min usable each (assumption)
```

The command also writes `flight_lines.geojson`, `photo_points.geojson` and `aoi_buffered.geojson`
to `--out`. Open them over the AOI in QGIS: they show where the aircraft *should* be and are what
[C1](../office/01-ingest-qa.md) compares the real photos with.

!!! warning "These files are for checking, not for flying"
    The `dronemap` plan is not a mission file. The mission you fly is the one built in Dronelink
    (or another planner). Compare its photo count and flight time with `dronemap plan`; they
    should agree within ~10-15 %. If they differ a lot, one of them is set up wrong.

## Terrain and height reference

* DJI Fly waypoint heights are **relative to the take-off point**. Take off at the **lowest** point of the AOI ([A4](04-site-and-timing.md)). Then the real height above ground is **≤ the planned height everywhere**, so you cannot exceed 120 m by terrain effects, but the footprint shrinks over higher ground: if the highest ground is 15 m above take-off, a "100 m" route is only 85 m AGL there (footprint ~15 % smaller, so the overlap drops by roughly the same relative amount). Plan overlap with that margin.
* Over a flat site this is trivial. Over hilly sites **split into blocks per elevation band** and take off at the lowest point of each block, or accept GSD variation (the QA step reports `agl_spread_m`).
* **Never exceed 120 m above the ground below the aircraft** in the open category. If you take off *above* part of the AOI (e.g. on a hill), the route is higher than planned over the lower ground: check the lowest terrain against the flight height.

## How many batteries and blocks?

* `batteries = ceil(flight time / 15 min)`; always allow **20-30 % reserve** and a return-to-home margin.
* Split a large AOI into blocks that each fit **one battery** (typically 5-10 ha at 80 m), with at least one line spacing of overlap between blocks. DJI/Dronelink missions with more than ~50 waypoints are reported to perform poorly on the RC 2 ([A6](06-dronelink-mission.md)), another reason for small blocks.
* Use the same take-off point for all blocks of one site so that relative heights stay consistent.
