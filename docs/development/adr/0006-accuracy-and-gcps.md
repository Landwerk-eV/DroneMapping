# 0006 Accuracy: blind sample for the map, GCPs optional

Status: accepted
Date: 2026-12-30

## Context

* The aircraft has no RTK: absolute positions from the photos are metre-level (relative geometry is much better).
* LULC studies need **area estimates** and honest **thematic accuracy**, not only a nice map.
* Cross-validation on training segments is optimistic because neighbouring segments are alike.
* Overall accuracy without area weighting is misleading when classes differ in size.
* ODM's documentation recommends at least 5 GCPs, each seen in at least 3 photos, spread over the site.

## Decision

**Thematic accuracy**

* Draw a **blind stratified random sample** from the **final** map, with at least 30 points per class (`dronemap sample`).
  The labelling file does not contain the map class.
* The reference labels come from a **different person** than the editor, if possible, from imagery and field knowledge.
* Compute **area-weighted** overall, user's and producer's accuracy with 95 % intervals, and **adjusted area** per class, following
  Olofsson et al. (2014) (`dronemap validate`). The estimators are tested against the paper's worked example.
* The map is **frozen** before sampling. If it is edited afterwards, the sample is void.

**Positional accuracy**

* GCPs are **optional** and recommended when absolute positions matter (overlay with other datasets, monitoring). 5 to 10 points, markers visible in the photos, coordinates from a survey-grade or corrected GNSS, in a *known* CRS and height reference.
* Without GCPs the report states "absolute accuracy not verified, expect metres".
* Independent **checkpoints** (not used in the adjustment) are the only honest measure of positional accuracy.

## Consequences

* A validation round costs about 300 points of interpretation; it is required for any claim about accuracy.
* A positional accuracy claim needs a survey-grade GNSS receiver or a service that provides one; this is not part of the baseline kit ([roadmap](../roadmap.md)).
* Accuracy numbers shown in this documentation come from synthetic data and are **not** results.
