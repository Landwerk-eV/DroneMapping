# B2 Camera settings

**Principle**: for a good orthophoto and a classification that works across the whole mosaic,
photos must be **sharp, similarly exposed, and in a fixed format**. Set everything **before take-off**
and do not let the camera change settings during the mission.

## Recommended starting set (Mini 5 Pro, DJI Fly)

| Setting | Value | Reason |
|---|---|---|
| Photo size | **50 MP (8192 x 6144)**, 4:3 | Fine GSD at legal heights. Interval ≥ 5 s. |
| Format | **JPEG** (add DNG only if you will process raw; it multiplies storage and ODM time) | ODM reads JPEG with EXIF/XMP. |
| Shooting mode | **Timed (interval) shooting**, **5 s** | DJI's shortest interval at 50 MP. |
| Gimbal | **−90° (nadir)** | Mapping; oblique images break overlap assumptions. |
| Exposure mode | **Manual (M)** if available, else AE locked | Avoid exposure jumps between photos. |
| **Shutter** | **1/500 s or faster** (the plan shows the blur in pixels at your speed; see below) | Sharpness. |
| ISO | As low as the shutter allows; start with ISO 100-200 in sun, cap ~400 | Noise. |
| Aperture | Fixed f/1.8 as specified for the aircraft | |
| Exposure value | Check the histogram on a test photo: no clipped whites on bright ground, no crushed darks | Highlights on bare soil and water are hard to recover. |
| White balance | **Fixed** (Sunny/Cloudy preset or a manual Kelvin value), not Auto | Same colour over the whole mosaic; critical for the colour-based classes. |
| Style/colour profile | Standard / Natural; no HDR, no filters, no night mode, no beautify | Raw-like, unprocessed colour. |
| Photo format options | Leave lens correction **default** and let ODM self-calibrate | Mixed evidence in the community; change only after testing. |
| Obstacle avoidance | On if it works for your flight; check the manual for the Mini 5 Pro mapping mode | Safety. |
| RTH altitude | Above the highest obstacle but **below 120 m AGL** | Legal height. |
| Home point | Set (GPS lock) before take-off | Safety. |

!!! unverified "Which settings exist on the Mini 5 Pro?"
    Menu names and availability (manual exposure in photo mode, fixed aperture, lens-correction
    toggle, intervals available *during a waypoint mission*) depend on the firmware and have not
    been checked on our aircraft. Treat the table as targets and note what you actually used in the
    [flight log](../../templates/forms.md).

## Check motion blur

Motion blur in pixels = ground speed × shutter time / GSD. The plan printed `~0.49 px at 2.7 m/s`
for 1/500 s at 60 m (GSD 1.11 cm). Keep it **below 0.5-1 px**. If your GSD is bigger the blur in
pixels is smaller, but the **rolling-shutter distortion** of an electronic shutter can also matter at
speed; the Mini 5 Pro lists no mechanical shutter in its specifications, so we treat it as a
rolling-shutter camera (ODM `--rolling-shutter` is in all presets; unverified, see
[Validation status](../../development/validation-status.md)).

## Test shot before the mission

1. Hover at working height over the **brightest and darkest** parts of the AOI.
2. Take 2-3 stills. Look at them at 100 % zoom on the RC 2: sharp? Not clipped? Colour right?
3. Adjust shutter / ISO / exposure value, then **lock** everything.

## Remember

* Taking photos **at the start** of the first line and **stopping after the last line** is a manual action if Dronelink's onboard mission does not trigger the camera ([A6](../prepare/06-dronelink-mission.md)).
* **Format the card in the aircraft** at the start of a campaign, not in the field between flights.
* Keep a record of settings in the flight log.
