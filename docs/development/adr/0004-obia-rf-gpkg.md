# 0004 Object-based Random Forest, GeoPackage, review in QGIS

Status: accepted
Date: 2026-12-30

## Context

The product is LULC **vector** data with a **human in the loop, especially at the end**. Options considered:

| Option | For | Against |
|---|---|---|
| Pixel-wise classification in QGIS plugins | Familiar | Salt-and-pepper maps; vector conversion needed anyway |
| Deep-learning segmentation (U-Net etc.) | High potential | Needs labelled data, GPUs and MLOps; hard to explain; not "simple and practical" |
| Fully manual digitising | Most control | Slow, inconsistent between people |
| **Object-based image analysis (OBIA) + Random Forest** | Works from a few polygons; objects match what an interpreter edits; fast; explainable features | Limited to what RGB + height can separate; needs good segmentation |

## Decision

* **SLIC segments** (about 3 m² at 10 cm analysis resolution) with features: RGB, ExG, VARI, GLI, saturation, local texture, and the nDSM statistics (mean, std, 95th percentile, max) if DSM and DTM exist.
* **Random Forest** (300 trees) trained on the user's polygons; **spatial-block cross-validation** (30 m blocks) to report an honest-ish training score.
* Output as **GeoPackage**: one polygon layer `lulc` with `class_auto` (never edited), `class_final` (edited by the human), `conf`, `margin`, `review`, `prio`, `area_m2`, `h_mean`, `h_p95`.
* **Human review in QGIS** with a value-map drop-down; the reviewer works through polygons in the order of `prio` = rank of (1 − confidence) × area, so that effort goes where uncertainty and size are largest.
* **Retrain** keeps reviewed polygons fixed and adds them as training data. The reviewed file is never overwritten; versions are `_v1`, `_v2`, ...
* **Finalise**: merge same-class neighbours, enforce the minimum mapping unit, recompute areas from the geometry, write a product with `human_pct`.
* **Confidence is a vote share** and is **not calibrated**. It orders the review; it is not a probability of being right.

## Consequences

* Humans edit geometry and class in the tool they already know. There is no web service and no database.
* The review process is quantified (`review-stats`), but the reviewer is **not** a substitute for validation: the accuracy figure comes from a separate blind sample ([ADR 0006](0006-accuracy-and-gcps.md)).
* The classifier works in memory: about 60 ha at 10 cm per run; larger areas need tiling.
* Classes that need more than RGB and height (species, mown vs unmown, conifer vs broadleaf, wet vs dry grassland) are outside the product and handled by human knowledge.
* Deep learning could replace the Random Forest later without changing the files or the review process ([roadmap](../roadmap.md)).
