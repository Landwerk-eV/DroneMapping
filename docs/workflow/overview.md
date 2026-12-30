# Workflow overview

## Stages, inputs and outputs

| Stage | What happens | Main tools | Output |
|---|---|---|---|
| **A Prepare** | Define the question and class scheme, check the law, choose height and overlap, build the mission, plan ground control | `dronemap plan`, Dronelink web, QGIS | Mission KMZ, flight plan, permits, field forms |
| **B Field** | Place GCPs, fly, take reference samples, check photos on site, back up | DJI Fly, RC 2, phone | Photos, flight log, GCP coordinates, field samples |
| **C1 Ingest, QA** | Copy, back up, check count, GPS, gaps, coverage | `dronemap check-images` | QA report, weak-coverage polygons |
| **C2 Photogrammetry** | Structure from motion to orthophoto, DSM, DTM | ODM / WebODM | `orthophoto.tif`, `dsm.tif`, `dtm.tif` |
| **C3 Check** | Is the orthophoto usable (seams, holes, water, registration)? | QGIS | Go / re-fly decision |
| **C4 Training data** | Polygons of known classes (field + image interpretation) | QGIS | `training.gpkg` |
| **C5 Auto classification** | Segment into objects, features, Random Forest, polygons with confidence | `dronemap classify` | `lulc_v1.gpkg` (reviewable) |
| **C6 Human review** | Check and correct polygons, least certain first; retrain; repeat | QGIS, `dronemap review-stats`, `retrain` | `lulc_v2.gpkg`, reviewed share |
| **C7 Validation** | Blind stratified sample, independent reference labels, area-weighted accuracy | `dronemap sample`, `validate` | Error matrix, user's/producer's accuracy, adjusted areas |
| **C8 Deliver** | Merge, enforce minimum mapping unit, attributes, metadata | `dronemap finalize` | `lulc_final.gpkg`, class-area table |

## Where the human is in the loop

The classifier is a *helper*; the product is the human-confirmed map. Humans act in four places,
and the toolkit supports each one:

```mermaid
flowchart TD
    T[Training polygons<br/>drawn by an interpreter] --> RF[Random Forest on image objects]
    RF --> P[Polygons with class_auto,<br/>conf, margin, prio]
    P --> R{Reviewer in QGIS<br/>works down the prio list}
    R -->|confirm: review=ok| L[Locked polygons]
    R -->|correct: class_final changed| L
    L --> RT[Retrain: locked polygons stay fixed<br/>and become extra training data]
    RT --> P
    L --> F[Finalise]
    F --> S[Blind validation sample]
    S --> J{Independent interpreter<br/>labels points}
    J --> A[Area-weighted accuracy]
```

1. **Training**: a person decides what each class looks like on this site (and uses field knowledge).
2. **Review**: a person confirms or corrects polygons, least certain and largest first (`prio`).
3. **Retraining**: corrections are locked, never overwritten, and feed the next classification.
4. **Validation**: a *different* labelling pass on points the classifier never saw, so the accuracy figure is honest.

!!! note "Why review effort is ranked"
    Automatic confidence (`conf`) is a Random Forest **vote share**, not a calibrated probability.
    It is good for *ordering* review work (`prio` = rank of `(1 - conf) x area`), not for claiming
    "90 % of this polygon is right". Accuracy comes only from [C7](../cookbook/office/07-validation.md).

## Typical effort (planning numbers, not measured)

| Site | Flying | Field day | Processing (laptop, 16 GB) | Review |
|---|---|---|---|---|
| 5 ha at 80 m | 1 battery | half a day | ~1 h | 1-2 h |
| 20 ha at 100 m | 2-3 batteries | 1 day | 2-4 h | half a day |
| 50+ ha | several flights; split into blocks | 1-2 days | overnight / needs 32 GB | 1 day+ |

Flight numbers come from the `dronemap plan` maths ([Camera, GSD and flight maths](../reference/camera-and-gsd.md));
processing and review times are rough experience values and **have not been measured with
Mini 5 Pro data yet**.
