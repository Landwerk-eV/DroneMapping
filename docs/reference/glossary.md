# Glossary

| Term | Meaning |
|---|---|
| **AGL** | Above ground level: height above the terrain under the aircraft. The legal 120 m limit and our GSD formulas refer to AGL |
| **AOI** | Area of interest: the polygon you want mapped |
| **BNatSchG** | Bundesnaturschutzgesetz, the German federal nature-conservation act |
| **COG** | Cloud-optimised GeoTIFF: a GeoTIFF with tiling and overviews, fast to display |
| **CORINE (CLC)** | Land-cover nomenclature of the EU Copernicus programme; we give indicative codes |
| **CRS** | Coordinate reference system. Use a projected CRS in metres (UTM, e.g. EPSG:32632 or 25832) |
| **DSM / DTM / nDSM** | Digital surface model (top of canopy and buildings) / terrain model (bare ground) / DSM − DTM = object height |
| **Dronelink** | Commercial mission-planning service; we use it only to build the waypoint mission for the Mini 5 Pro |
| **EASA open category** | EU category for low-risk drone flights, up to 120 m, no authorisation but with rules |
| **EUNIS** | European Nature Information System habitat classification |
| **ExG, VARI, GLI** | RGB vegetation indices used as classifier features |
| **GCP** | Ground control point: a marker with accurate coordinates, visible in the photos |
| **GNSS / RTK / PPK** | Satellite positioning; RTK/PPK add correction data for centimetre accuracy. The Mini 5 Pro has no RTK |
| **GPKG (GeoPackage)** | Open single-file geodata format (SQLite-based) |
| **GSD** | Ground sampling distance: the ground size of one image pixel |
| **HITL** | Human in the loop: a person reviews and corrects automatic results |
| **KMZ / WPML** | Zipped waypoint mission format used by DJI Fly (WPML = waypoint mission markup language) |
| **LULC** | Land use / land cover |
| **LuftVO** | German air traffic regulation (the rules for drone flights in Germany) |
| **MMU** | Minimum mapping unit: the smallest area mapped as its own polygon (default 25 m²) |
| **Natura 2000, FFH, NSG** | EU protected-area network, its habitats-directive sites, and nature reserves |
| **Nadir** | Camera pointing straight down (gimbal −90°) |
| **OBIA** | Object-based image analysis: classify segments (objects) instead of pixels |
| **ODM / ODX / WebODM** | OpenDroneMap photogrammetry engine, its fork used by WebODM 4, and the web interface |
| **Olofsson et al. (2014)** | Good-practice paper for area-weighted accuracy assessment and area estimation |
| **Orthophoto** | Geometrically corrected photo mosaic with map geometry |
| **Overlap (front/side)** | Share of an image shared with the next image along and across the flight line |
| **Producer's / user's accuracy** | Share of reference class X mapped correctly / share of map class X that is correct on the ground |
| **QField** | Open-source mobile QGIS app for field data collection |
| **RC 2** | DJI RC 2 controller with its own screen, running DJI Fly |
| **Random Forest** | Machine-learning classifier: many decision trees vote |
| **RTH** | Return to home |
| **Rolling shutter** | Sensor read out line by line, so a moving camera produces skew |
| **SLIC** | Superpixel segmentation algorithm used to build image objects |
| **Stratified sample** | Validation points drawn separately per map class |
| **Take-off point / home point** | Reference for DJI waypoint heights (relative altitude) |
| **VLOS** | Visual line of sight: you must see the aircraft |
