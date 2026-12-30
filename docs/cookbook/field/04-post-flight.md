# B4 Post-flight checks

**Goal**: know *before leaving the site* whether the data is good enough. Re-flying later costs a
trip; re-flying now costs a battery.

## 1. Copy the photos

1. Copy all JPEGs from the card to the laptop **before** the next flight (flight 1 → `flight01`, etc.).
2. **Do not rename files**; ODM reads the metadata inside, and numbers stay unique per card.
3. Make a **second copy** to a different disk (SSD or cloud) before you reformat the card.

```text
site_2026-06-12/
  photos/            <- all JPEGs of the campaign (can be sub-folders per flight)
  field/             <- flight log, GCP list, reference samples, photos of markers
  plan/              <- dronemap plan output (flight_lines.geojson, ...)
```

## 2. Run the photo check

```powershell
dronemap check-images site\photos --aoi site\aoi.geojson --expected 152 --agl 60 --out site\qa
```

(`--expected` is the planned photo count from `dronemap plan`; `--aoi` enables the coverage check
over the area you wanted; without it, missing edge lines cannot be seen.)

Here is the output of a real run on the synthetic demo photos with three shots deliberately missing:

```text
Summary:
  n_images                  149
  n_flights                 1
  n_without_gps             0
  expected_photos           152
  pct_not_nadir             0.0
  median_interval_s         5.0
  missed_shots_est          3
  median_spacing_m          13.59
  agl_m                     60.0
  gsd_cm                    1.11
  agl_spread_m              0.0
  front_overlap_est         0.8
  coverage_min              12
  coverage_median           15.0
  pct_aoi_below_3_images    0.0
  pct_aoi_below_5_images    0.0

Findings:
  [OK   ] COUNT          149 images vs 152 planned (98 %).
  [INFO ] MISSED_SHOTS   About 3 missing shots (2 %) inferred from time gaps > 1.5x the median interval of 5.0 s.
  [OK   ] COVERAGE       0.0 % of the area is seen in fewer than 3 images (median 15 images/point).
```

(The demo photos are 80 x 60 px stand-ins, so the tool also prints a `SIZE_MISMATCH` warning
against the 8192 px profile. Real Mini 5 Pro photos do not trigger it.)

### How to read the findings

| Finding | Meaning | What to do |
|---|---|---|
| `COUNT` WARN/ERROR | Fewer photos than planned | Check missed shots, flights not copied |
| `MISSED_SHOTS` | Time gaps longer than 1.5 × the median interval | A few isolated gaps are tolerated at 80/70 % overlap; many gaps or gaps in a row = **re-fly** that part |
| `COVERAGE` WARN/ERROR | Parts of the AOI seen in < 3 photos, e.g. an unflown line | **Re-fly the missing area now** (the tool writes `qa_weak_coverage.geojson` to `--out`) |
| `NO_GPS` | Photos without a position | Photos are unusable for positioning; check the camera's location setting |
| `NOT_NADIR` | Gimbal not within 5° of −90° | Fix the gimbal, re-fly |
| `ALT_SPREAD` | Strong height variation above take-off | Check terrain/take-off, maybe re-plan blocks |
| `SIZE_MISMATCH`, `MIXED_SIZES`, `FOCAL_MISMATCH` | Photos are not the size/lens the profile expects | Check the photo size setting; do not mix 12 MP and 50 MP in one ODM project |
| `NO_XMP`, `NO_AGL` | No DJI metadata for height / gimbal | Pass `--agl`, or check that photos are the original JPEGs, not re-saved |

**Tolerance rule of thumb (tested on the synthetic scene):** one skipped *middle* line at 70 % side
overlap is still covered by ≥ 3 photos; two skipped *edge* lines are flagged as a coverage error.
Leading missing lines produce **no time gap**, so only the AOI-based coverage check can see them,
which is why `--aoi` matters.

## 3. Quick visual check

* Open `qa_positions.geojson` and `qa_footprints.geojson` (from `--out`) in QGIS over the AOI to see
  where photos were taken.
* Look at 10 random photos at 100 %: sharp? Over/under-exposed? Lens clean? Any water/sun glint?

## 4. Decide: enough or re-fly?

| Situation | Decision |
|---|---|
| Coverage OK, few isolated misses, photos sharp | **Go home.** |
| Missing line(s), blurred batches, wrong gimbal | **Re-fly the part now.** |
| Systematic problem (skipped shots, interval too long) | Reduce speed or increase height, re-fly, update the template. |

Write the decision and the reason in the flight log.
