# Camera, GSD and flight maths

All numbers in the cookbook come from these formulas, implemented in
[`camera.py`](https://github.com/Landwerk-eV/DroneMapping/blob/main/src/dronemap/camera.py) and
[`planner.py`](https://github.com/Landwerk-eV/DroneMapping/blob/main/src/dronemap/planner.py).

## Camera profiles

| Profile | Image size | Intervals (s) | Note |
|---|---|---|---|
| `mini5pro-50mp` | 8192 × 6144 px | 5, 7, 10, 15, 20, 30, 60 | Default. Shortest interval 5 s |
| `mini5pro-12mp` | 4096 × 3072 px | 2, 3, 5, 7, 10, 15, 20, 30, 60 | 2× coarser GSD, faster flight |

Optics used (third-party measurement of EXIF/optics, Altamira Drones, Oct 2026, reproducing
the 8192 × 6144 px size): **focal length 8.67 mm**, **image width 13.09 mm**. DJI quotes
a 1" sensor, 24 mm equivalent, f/1.8, 84° field of view. *Compare with the EXIF of your own images*:
`dronemap check-images` warns (`FOCAL_MISMATCH`) when the EXIF focal length deviates from the profile.

## Formulas

Let `H` = height above ground, `f` = focal length, `p` = pixel pitch = image width / pixels.

| Quantity | Formula | Mini 5 Pro, 50 MP |
|---|---|---|
| Pixel pitch | `p = 13.09 mm / 8192` | 1.598 µm |
| **GSD** | `GSD = p × H / f` | **≈ 0.0184 cm/px per metre of H** (1.84 cm at 100 m) |
| Footprint, long side | `H × 13.09 / 8.67` | **1.51 × H** |
| Footprint, short side | `H × 9.82 / 8.67` | **1.13 × H** |
| Flight line spacing | `across × (1 − side overlap)` | landscape images: long side across track |
| Photo spacing | `along × (1 − front overlap)` | |
| **Speed** | `photo spacing / interval` | the planner picks the shortest allowed interval whose speed stays ≤ `--vmax` (8 m/s); at 50 MP that is 5 s |
| Motion blur | `speed × shutter / GSD` (pixels) | 0.49 px at 2.7 m/s, 1/500 s, 60 m |

### Reference values (80 % front, 70 % side overlap, 50 MP, 5 s interval)

| H (m) | GSD (cm) | Footprint (m) | Line spacing (m) | Photo spacing (m) | Speed (m/s) |
|---:|---:|---|---:|---:|---:|
| 60 | 1.11 | 91 × 68 | 27.2 | 13.6 | 2.7 |
| 80 | 1.47 | 121 × 91 | 36.2 | 18.1 | 3.6 |
| 100 | 1.84 | 151 × 113 | 45.3 | 22.6 | 4.5 |
| 120 | 2.21 | 181 × 136 | 54.4 | 27.2 | 5.4 |

### Overlap vs ground cover

| Cover | Front / side | Why |
|---|---|---|
| Bare ground, buildings, mixed texture | 75 / 65 % to 80 / 70 % | Many features to match |
| **Default** | **80 / 70 %** | Good compromise |
| Uniform grass, reed, forest canopy, water margin | **85 / 75 %** | Few features; more overlap helps matching |

Missing one shot at 80 % front overlap leaves 60 %; missing a whole line at 70 % side overlap
leaves 40 % side overlap there, which can still reconstruct (tested in the QA unit tests).

## Time and batteries

```text
flight time = line length / speed + (legs − 1) × turn time + overhead
batteries   = ceil(flight time / usable minutes per battery)
```

Planning assumptions (defaults, change with `--vmax`, `--battery-min`): maximum ground speed 8 m/s,
6 s per turn, 120 s overhead (take-off, climb, descent), **15 min usable per battery**.
DJI quotes 36 min maximum and 21 min typical minimum flight time; real mapping flights in wind with
reserve are shorter. **Measure your own** and replace the number.

!!! unverified "Not yet measured"
    The 8.67 mm / 13.09 mm optics, the interval behaviour inside a KMZ waypoint mission, and
    the 15 min usable battery time are unverified on our aircraft ([Validation status](../development/validation-status.md)).

## Heights and legal ceiling

* Open category: max **120 m above the ground**; flight over some protected areas only above **100 m** ([A2](../cookbook/prepare/02-legal.md)).
* DJI Fly waypoint heights are relative to the take-off point ([A5](../cookbook/prepare/05-flight-design.md)).
* The GSD at 100-120 m is 1.84-2.21 cm: sufficient for the default class scheme.
