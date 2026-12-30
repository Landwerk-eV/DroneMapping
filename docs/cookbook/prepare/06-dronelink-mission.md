# A6 Dronelink mission

!!! warning "The Dronelink *app* does not fly the Mini 5 Pro with the RC 2"
    According to Dronelink's support pages (checked 2026-12-30), the Mini 5 Pro + RC 2 combination
    is supported as **"Onboard Only"**: the Dronelink app cannot connect to the aircraft. You plan in
    the **Dronelink web planner**, convert the mission to **DJI waypoints**, export a **KMZ** file,
    and fly it with **DJI Fly**. This needs a Dronelink **plan that includes onboard-DJI-waypoint
    export** (listed: Elite, Starter, Growth, Enterprise, Education; *not* Basic or Premium).
    **Check your own account's plan before you rely on this.** Dronelink changes; read their
    current article ["Onboard DJI Waypoint Missions - Convert and Export to KMZ"](https://support.dronelink.com/hc/en-us/articles/4410621290387) first.

!!! unverified "Unverified in our setup"
    We have not run this chain with our aircraft yet. Everything below is built from the Dronelink
    support articles and community reports. Treat the first mission as a test over open ground
    (see [Validation status](../../development/validation-status.md)).

## Plan in the Dronelink web planner

1. Log in at the Dronelink web app and create a **Plan**: *Mapping* (area). Draw the polygon of your **AOI**; add the buffer from `dronemap plan` or let the planner extend lines.
2. Set the numbers from `dronemap plan`:
    * **Altitude** (AGL as designed in [A5](05-flight-design.md)),
    * **Front and side overlap** (80 % / 70 %),
    * **Direction/bearing** of the lines,
    * **Camera: nadir** (−90°), photo capture by distance or time as available.
3. Compare the planner's **photo count** and **flight time** with `dronemap plan`. Large differences mean a wrong setting.
4. Keep the mission **small** (reports say more than ~50 waypoints perform poorly on the RC 2; split the AOI into blocks that fit one battery).
5. Choose **Convert to DJI Waypoints** and the **Single Component** option (recommended for DJI Fly), then **Export → DJI** to get the KMZ.

!!! info "What Dronelink supports in this mode"
    Mapping, Waypoints and Orbit with automatic photo capture are listed as supported; linear
    mapping, vertical facades, panoramas and certain photo actions are not fully supported. With
    DJI Fly, **interval/timed photo or video may need to be started by hand** after take-off.
    The plan page says whether automatic capture is carried by the KMZ; if not, you start timed
    shooting yourself ([B2](../field/02-camera-settings.md)).

## Get the KMZ onto the RC 2

DJI Fly has no "import KMZ" button. Two routes are described by Dronelink:

=== "Replace a saved mission (USB)"
    1. On the RC 2 create a temporary **waypoint mission** in DJI Fly (at least 2 waypoints) and **save** it.
    2. Connect the RC 2 to the laptop by USB-C; use **file transfer (MTP)**.
    3. Open `Android/data/dji.go.v5/files/waypoint/` and find the folder or `<UUID>.kmz` of the saved mission (**not** `kmzTemp`).
    4. **Replace the `.kmz`** inside with the exported file, keeping the original file name.
    5. Close and **restart DJI Fly** and open the mission in the mission list.
=== "Send to controller (Dronelink Bridge)"
    Dronelink offers a "Send to Controller" option through its Bridge in a Chrome/Edge browser on Windows. Follow Dronelink's current instructions.

Then **open the mission on the RC 2** and check:

- [ ] It shows the **right area and lines** (compare with QGIS `flight_lines.geojson`)
- [ ] Height is what you designed
- [ ] Speed and number of waypoints are sensible
- [ ] The camera action is nadir

!!! tip "If DJI Fly says 'RC signal weak. Unable to load flight waypoint'"
    Dronelink's article suggests changing the flight direction from 0° to 1° in the planner and exporting again.

!!! warning "Replacing a file is not a DJI-supported feature"
    A DJI Fly update may break the path or the format. Keep your last working DJI Fly/firmware combination
    documented and **do not update just before a campaign**. Install DJI Fly only from DJI sources.
    Do not let any automated agent press GO or start the mission; the pilot decides.

## Fallback planners (third-party; not tested here)

| Option | Note |
|---|---|
| **Litchi Hub** (web) | Area mapping → DJI KMZ (open beta at the time of research). |
| **Mini5Planner** (free, Windows/Mac) | Community tool for Mini 5 Pro mapping missions. |
| **Manual flight** | For small areas: fly lines by hand at a constant height with 5 s timed shooting. Poorer overlap control; check by `dronemap check-images`. |

There is **no DJI Mobile SDK** for the Mini 5 Pro, so third-party apps cannot control it directly. The
KMZ route uses DJI's own waypoint format (WPML) and DJI Fly.

## Test mission (do this once, early)

1. Create a **small block (≈ 1 ha)** over open ground close to your office with 3-4 lines.
2. Transfer it, fly it, and on return run `dronemap check-images` ([C1](../office/01-ingest-qa.md)).
3. Write the findings in the [flight log](../../templates/forms.md) and into your project's validation notes:
   * Did DJI Fly load the mission? Did it **take photos automatically**, or did you start timed shooting by hand?
   * Real interval, speed, height and photo count vs plan.
   * Did shots get skipped at the planned speed?
