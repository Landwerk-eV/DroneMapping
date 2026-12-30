# DroneMapping Cookbook

A practical, open-source workflow that turns a **DJI Mini 5 Pro + DJI RC 2** flight into
**land use / land cover (LULC) vector geodata** for environmental studies and species-habitat
characterisation, with a **human in the loop** at the end.

!!! warning "Read this first: what is verified and what is not"
    This cookbook was developed *desk-based*. The Python toolkit and the data flow are tested on
    **synthetic** data; the hardware and field steps (Dronelink to DJI Fly transfer, camera
    behaviour, battery times, QGIS style loading) are built from vendor documentation and have
    **not yet been flown or clicked through**. Every such item is listed on the
    [Validation status](development/validation-status.md) page. Fly a short test mission and run
    the checks in [B4](cookbook/field/04-post-flight.md) before relying on a plan.

## The workflow in one picture

```mermaid
flowchart LR
    A[A Prepare<br/>brief, law, plan,<br/>Dronelink mission] --> B[B Field<br/>GCPs, fly, photos,<br/>reference samples]
    B --> C1[C1-C3 Office<br/>photo QA, ODM,<br/>check products]
    C1 --> C2[C4-C5 Office<br/>training data,<br/>auto classification]
    C2 --> H{{C6 Human review<br/>QGIS}}
    H -->|corrections become<br/>training data| C2
    H --> V[C7 Validate<br/>blind sample,<br/>area-weighted accuracy]
    V --> D[C8 Deliver<br/>LULC GeoPackage<br/>+ accuracy report]
```

## Where to start

| You want to... | Go to |
|---|---|
| Understand the whole chain and what comes out | [Workflow overview](workflow/overview.md) |
| Know what this cookbook assumes (country, drone, software) | [Scope and assumptions](workflow/scope.md) |
| Plan a field campaign | [Cookbook: Prepare](cookbook/index.md) |
| Print a checklist for the field | [Checklists](templates/checklists.md) |
| Try the software without a drone | [Synthetic demo](reference/cli.md#try-it-without-a-drone) |
| See why things are done this way (or contribute) | [Development](development/process.md) |

## What you get

* **Field**: a repeatable flight design for the Mini 5 Pro (50 MP, nadir, 80 % / 70 % overlap), ground control, reference samples, checklists.
* **Office**: orthophoto + surface/terrain models with [OpenDroneMap](https://www.opendronemap.org/) (or WebODM), object-based classification in Python, review and correction in [QGIS](https://qgis.org/).
* **Product**: a styled **GeoPackage of land-cover polygons** with class, confidence, share of human-reviewed area and an **area-weighted accuracy assessment** (Olofsson et al. 2014), ready for habitat analysis.
* **Toolkit**: the `dronemap` command line (flight maths, photo QA, ODM presets, classification, review statistics, validation) so that every number in the cookbook can be recomputed.

## Tools used

| Task | Tool | Cost |
|---|---|---|
| Mission planning | Dronelink *web* planner (account available) | Paid plan, see [A6](cookbook/prepare/06-dronelink-mission.md) |
| Flying | DJI Fly on DJI RC 2 | Included with the drone |
| Photogrammetry | OpenDroneMap (docker) or WebODM | Free, open source |
| GIS, review | QGIS (+ optional QField for field samples) | Free, open source |
| Classification, QA, validation | `dronemap` (Python, scikit-learn, rasterio, geopandas) | Free, open source |
| Documentation | MkDocs Material | Free, open source |
