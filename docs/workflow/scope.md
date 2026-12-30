# Scope and assumptions

## What this cookbook covers

* **Platform**: DJI Mini 5 Pro with DJI RC 2 (the RC 2 has its own screen and runs DJI Fly; no phone needed).
* **Sensor**: the built-in RGB camera only (1" CMOS, 50 MP, 24 mm equivalent). No multispectral, thermal or LiDAR.
* **Area**: small to medium sites, roughly 1-50 ha per flight campaign, open terrain to mixed landscape.
* **Product**: LULC **vector** polygons (GeoPackage) with a small class scheme that can be separated by eye on a 2-3 cm orthophoto plus a height model. Habitat types (EUNIS level 2-3, Natura 2000 types) need botanical field knowledge and are a *second* step on top of this product.
* **Season**: single-date mapping. Multi-temporal change detection is on the [roadmap](../development/roadmap.md).

## Assumptions (change them if they do not fit)

!!! info "Assumptions made by the authors"
    1. **The operator is in Germany / the EU** (organisation: Landwerk e.V.). Legal pages describe the EU open category and the German rules (LuftVO, BNatSchG). For other countries replace [A2](../cookbook/prepare/02-legal.md).
    2. **The Dronelink plan includes DJI waypoint export ("onboard" missions).** The Dronelink app cannot connect to the Mini 5 Pro with RC 2; only the *web* planner and a KMZ export to DJI Fly work, and only on some plans. **Check your plan** ([A6](../cookbook/prepare/06-dronelink-mission.md)).
    3. **No RTK / no survey GNSS is assumed.** The Mini 5 Pro has no RTK module. Without ground control the absolute position accuracy is metre-level; relative accuracy (shapes, areas) is still good. GCPs are optional and described in [A7](../cookbook/prepare/07-gcps.md).
    4. **A Windows (or Linux) laptop with 16 GB RAM** and docker (for ODM) or the WebODM installer. A GPU is not required.
    5. **Class scheme**: the 9-class default in [Class scheme](../reference/class-scheme.md). You can replace it with your own YAML file; keep class ids stable.

## What is deliberately *not* promised

| Topic | Statement |
|---|---|
| Accuracy numbers | The accuracy figures printed in this documentation come from a **synthetic** demo. They say nothing about real data. Measure your own with [C7](../cookbook/office/07-validation.md). |
| Species | RGB at 2-3 cm separates structure and cover types, not species. Use the product to *stratify* field survey and to characterise habitat structure (cover, height, patch size). |
| Under canopy | A photogrammetric terrain model (DTM) is unreliable under dense tree cover. Use an external LiDAR DTM where available (in Germany often open data from the state survey agencies). |
| Legal advice | The legal pages summarise public rules as of **2026-12-30** and tell you whom to ask. Verify locally before every flight. |
| Third-party facts | Facts about Dronelink, DJI and ODM are taken from their public documentation on **2026-12-30** and are listed with sources in the [research log](../development/research-log.md). They change; re-check before a campaign. |

## Who does what

| Role | Responsibility |
|---|---|
| **Remote pilot** | Registration, insurance, permits, flying, post-flight checks, safety. Nothing in this cookbook overrides the pilot's responsibility. |
| **Ecologist / interpreter** | Class scheme, training polygons, human review, validation labelling. |
| **Data processor** | Photo QA, ODM, classification runs, delivery. |
| **Independent labeller** (preferably another person) | Validation reference labels in C7. |

One person can wear all hats, but *validation labels should not come from the person who edited the map* if you can avoid it.
