# Class scheme

The default scheme has **9 classes plus one placeholder**. It is deliberately small: every class
can be told apart by eye in a 2-3 cm orthophoto plus a height model. The source of truth is
[`src/dronemap/data/classes.yaml`](https://github.com/Landwerk-eV/DroneMapping/blob/main/src/dronemap/data/classes.yaml);
the table below is the output of `dronemap classes --markdown`.

| ID | Key | Class | Colour | CORINE | EUNIS | Description |
|---:|-----|-------|--------|--------|-------|-------------|
| 1 | `tree_canopy` | Tree canopy | `#1b5e20` | 311, 312, 313 | T | Woody vegetation taller than about 3 m (forest, tree groups, hedgerow trees). |
| 2 | `shrub_scrub` | Shrub and scrub | `#8bc34a` | 324 | S | Woody vegetation about 0.5-3 m tall (scrub, young trees, hedges, heath shrubs). |
| 3 | `grassland_herb` | Grassland and herbaceous vegetation | `#cddc39` | 231, 321 | R | Meadows, pastures, ruderal and tall-herb vegetation without woody layer. |
| 4 | `cropland` | Cropland | `#ffb300` | 211 | V | Arable fields in the survey year (crops, stubble, ploughed or fallow fields with crop rows). |
| 5 | `wetland_veg` | Wetland vegetation | `#00897b` | 411, 412 | Q | Reed, sedge, rush and peatland vegetation on wet ground. |
| 6 | `water` | Open water | `#1e88e5` | 511, 512 | C | Standing and flowing open water (ponds, lakes, ditches wider than the minimum mapping unit). |
| 7 | `bare_soil` | Bare ground | `#a1887f` | 331, 332, 333 | U | Exposed soil, sand, gravel, rock and sparsely vegetated ground (less than about 10 % cover). |
| 8 | `built_up` | Buildings and structures | `#d32f2f` | 111, 112, 121 | J | Roofed buildings and other solid structures. |
| 9 | `paved` | Sealed and paved surfaces | `#757575` | 122 | J | Asphalt, concrete, paving, compacted tracks and yards. |
| 99 | `unknown` | Unknown / needs review | `#ff00ff` | – | – | Segments the classifier could not decide on and areas not covered by a class. |

## Interpreter hints

| Class | German | What to look for | Often confused with |
|---|---|---|---|
| Tree canopy | Baumkronen / Wald | Dark, coarse texture, high nDSM, crown shadows. Conifer vs broadleaf is **not** separated. | Tall shrub |
| Shrub and scrub | Gebüsch / Strauch | Medium nDSM, rounded crowns, mixed with grass. | Tall grassland, young trees |
| Grassland and herbaceous vegetation | Grünland / Staudenflur | Smooth texture, low nDSM. *Mown vs unmown is a seasonal property, not a class.* | Cropland, wetland vegetation |
| Cropland | Acker | Regular rows, field-shaped geometry, tractor tracks. | Grassland, bare ground |
| Wetland vegetation | Röhricht / Feuchtvegetation | Needs field knowledge or a wet-season image. | Grassland |
| Open water | Gewässer | Photogrammetry fails on water, so expect holes and mis-registered patches. Digitise or mask water by hand if needed. | Shadows, dark bare soil |
| Bare ground | Offenboden / Kies / Fels | Bright, smooth, no vegetation signal (low ExG). | Paved, dry crops |
| Buildings and structures | Gebäude / Bauwerke | High nDSM with flat, straight-edged planes. | Paved, tree shadow |
| Sealed and paved surfaces | Versiegelte Flächen / Wege | Grey, smooth, linear, low nDSM. | Bare ground, roofs |
| Unknown | Unbekannt | **Never leave class 99 in a final product.** | |

## The CORINE and EUNIS columns

The codes are **indicative**: the nearest CORINE Land Cover level-3 code(s) and the **EUNIS 2021 level-1** habitat
group (T woodland, S scrub, R grassland, V cropland, Q wetland, C water, U bare, J built). They are for
reporting convenience and **are not a conversion rule**: EUNIS level 2-3 habitat types need botanical
field knowledge. Check the official crosswalks for your reporting needs. We consider the C and J
correspondences the least certain.

## Use your own scheme

1. Copy `classes.yaml`, edit names, colours, `clc`, `eunis`, descriptions and hints. **Keep `id` stable** between projects and surveys.
2. Pass it everywhere with `--classes my_classes.yaml` (`classify`, `retrain`, `review-stats`, `finalize`, `sample`, `validate`, `classes`).
3. Class ids must be unique integers from 1 to 9999. The scheme must contain the `unknown` placeholder (`unknown_id`, default 99) and at least two other classes. `nodata_id` (default 0) marks no-data in rasters. Text containing `: ` must be quoted in YAML.
4. Re-export the QGIS style: `dronemap classes --classes my_classes.yaml --qml classes.qml`.

## Why so few classes, and how to extend

* More classes mean more review work and lower accuracy. A habitat map that separates 25 types from RGB would look better than it is.
* Extend **after** validation: split a class (e.g. grassland → mown / unmown, wet / dry) by editing `class_final` on the polygons of interest using field knowledge, then validate the new map with a new sample.
* Natura 2000 habitat types (EU habitats directive) and EUNIS levels 2-3 are a **field-survey plus expert** task on top of this product.
