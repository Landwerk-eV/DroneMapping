# Roadmap

Ordered by value for a first real user. Items marked **(verify)** are about closing gaps listed on
[Validation status](validation-status.md); they come before new features.

## Next: prove it in the field

| # | Item | Why | Done when |
|---|---|---|---|
| 1 | **(verify)** Field test of the whole chain on one small site | Nothing has been flown yet | The plan in [Validation status](validation-status.md) is done and every deviation fixed in the pages |
| 2 | **(verify)** Open the GeoPackage, style and value maps in QGIS | Never opened in QGIS | Screenshots added to [C6](../cookbook/office/06-human-review.md) |
| 3 | **(verify)** Check the Dronelink plan and KMZ export | Phase A depends on it | Plan tier and steps confirmed on [A6](../cookbook/prepare/06-dronelink-mission.md) |
| 4 | Measure real processing and review times | The time estimates are guesses | Table of real times with hardware |
| 5 | Decide the licence (code and documentation) | Not decided; see [ADR 0001](adr/0001-mkdocs.md) for the tooling context | `LICENSE` file and a note on the home page |

## Soon

| Item | Notes |
|---|---|
| **Migrate off Material for MkDocs before 2027-05-05** | End of life of the theme; successors are MkDocs NG Material, Sumi and Zensical. The site uses only standard features and no third-party plugins to keep this easy ([ADR 0001](adr/0001-mkdocs.md)) |
| KMZ/WPML writer | Would remove the Dronelink step for simple surveys. Needs the DJI format documented and tested on the aircraft; do not start before item 1 is done |
| QGIS Processing scripts | The review loop (`review-stats`, `retrain`, `finalize`) as buttons in QGIS |
| PDF export of the cookbook | Field printout. Needs a tested route that does not add plugins to the standard build |
| Worked example with a real data set | Replace the synthetic demo as the main tutorial |

## Later

| Item | Notes |
|---|---|
| Tiling for large sites | Today: one orthophoto up to about 60 ha at 10 cm |
| Multi-temporal change detection | Needs repeat flights with the same GCPs or checkpoints |
| Vegetation indices | Needs a multispectral sensor, which the Mini 5 Pro does not have; RGB indices are weak |
| Deep-learning segmentation option | Only if a pre-trained model is clearly better on real data and still reviewable |
| RTK/PPK and independent checkpoints | For projects with accuracy requirements better than a few decimetres |
| Other aircraft | New camera profile in `camera.py` and a page for the aircraft |

## Not planned

* A web application or a proprietary cloud service.
* Automatic classification without human review of the result.
* Flight control from our own code.
