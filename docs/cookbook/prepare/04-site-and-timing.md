# A4 Site and timing

## Pick the date and the hour

| Factor | Recommendation | Why |
|---|---|---|
| **Season** | Peak growing season for the classes you must separate (usually late spring to summer). Add a leaf-off flight only if you need a photogrammetric terrain model. | Vegetation types are most different in full leaf; leaf-off improves ground visibility for the DTM. |
| **Time of day** | Within ±2 h of solar noon, or at least with the sun > 30° above the horizon. | Short shadows, even light, fewer shadow classes. |
| **Sky** | Uniform thin overcast is best; full sun is acceptable; avoid broken cloud (changing exposure between photos). | Consistent radiometry across the mosaic. |
| **Wind** | Mini 5 Pro is rated for up to 12 m/s; for mapping **stay below ~8 m/s at flight height**, less near turbulence. | Wind drifts the footprint, tilts the camera and shortens the flight. |
| **Rain / dew / fog** | No. Wet grass and dew change colour. | Radiometry and safety. |
| **Temperature** | −10 to 40 °C operating range (DJI); cold reduces battery capacity, so plan fewer minutes per battery. | |
| **Water bodies** | Avoid strong sun glint; a slightly overcast sky or sun high but oblique to the flight direction helps. | Glint makes water unmappable and unreconstructable. |
| **Agricultural land** | Check crop stage and mowing/grazing schedules. | Class meaning depends on management date. |
| **Wildlife** | Avoid breeding season of sensitive species; ask the authority/ranger. | Legal and ethical, see [A2](02-legal.md). |

## Recce (desktop, 30 min)

1. Open the AOI in QGIS with an online basemap (aerial imagery) and the terrain model of your state if available.
2. Mark: **take-off/landing site** (open, lowest point, away from people), **obstacles** (power lines, masts, tall trees), **no-fly features** (roads, houses, livestock), **GCP candidate spots**, **line of sight problems** (hills, hedges).
3. **Take-off at the lowest point of the AOI.** DJI Fly waypoint heights are relative to take-off, so every metre of terrain *below* take-off raises your real AGL height; every metre *above* lowers it ([A5](05-flight-design.md)).
4. Check the **height range** of the AOI. If the terrain varies by more than about 15-20 % of flight height, plan **separate blocks** or terrain-following (not supported by the plain DJI Fly route workflow), otherwise GSD and overlap vary.
5. Plan **mobile coverage / offline basemaps** for the RC 2 if the area has none.
6. Note alternative dates; wind and rain forecasts rule more often than the plan.

## Go / no-go before leaving

- [ ] Permit/consent in writing
- [ ] Forecast OK (wind, rain, sun angle, no thunderstorm)
- [ ] Batteries charged
- [ ] Mission transferred and checked on RC 2
- [ ] Card empty
- [ ] Checklists printed
- [ ] Landowner informed

More forms: [Checklists](../../templates/checklists.md).
