# Development process

This page records **how this cookbook and toolkit were developed**, so that readers can judge what
to trust and contributors can continue the work. It is part of the documentation on purpose: the
requirement was that the development process is documented with MkDocs as well.

## Brief

The starting point was one request:

> A full workflow for drone mapping with open-source tools (OpenDroneMap, Python, QGIS, ...), possibly
> including inexpensive commercial software such as Dronelink (an account is available). Drone: DJI
> Mini 5 Pro with DJI RC 2. Final products: land use / land cover **vector** geodata for environmental
> studies and species-habitat characterisation. A **human in the loop** should be able to assist the
> classification, especially at the end. A simple, practical **cookbook** for field preparation,
> data collection and office processing. All documentation, including the development process, with **MkDocs**.

## How we worked

```mermaid
flowchart TD
    R[1 Desk research<br/>vendor docs, ODM, law] --> D[2 Decisions<br/>ADRs 0001-0006]
    D --> T[3 Toolkit<br/>dronemap, small, tested]
    T --> S[4 Synthetic data<br/>end-to-end demo]
    S --> W[5 Write cookbook<br/>A prepare, B field, C office]
    W --> V[6 Build and check<br/>pytest, mkdocs --strict]
    V --> F[7 Field test<br/>NOT DONE YET]
    F -.-> R
```

1. **Desk research** (2026-12-30): public documentation of DJI, Dronelink, OpenDroneMap/WebODM, German and EU
   drone rules. Every fact that shapes a decision is in the [research log](research-log.md) with its source.
2. **Decisions** are written down as short [ADRs](adr/index.md) *before* the matching code or text.
3. **Toolkit first, small:** `dronemap` automates only the steps where a script is better than a click path:
   numbers (flight maths), checks (photo QA, GCP file), the first classification and the bookkeeping around the
   human review, and the accuracy statistics. Everything else is done in OpenDroneMap, QGIS and Dronelink.
4. **Synthetic end-to-end test:** a generated 200 × 150 m site with a known truth makes it possible to run the *whole*
   chain in 30 seconds without a drone and to test the statistics against the worked example of the method paper.
5. **Cookbook:** pages are written for the person standing in the field or sitting at the desk: short steps,
   checklists, the *why* in one sentence, and **explicit warnings where a step is not verified**.
6. **Build and check:** `pytest` for the toolkit; `mkdocs build --strict` for the site (broken links and
   anchors fail the build); the demo as a smoke test. The CI workflow runs all three.
7. **Field test:** *not done.* This is the largest open item; see [Validation status](validation-status.md).

## Principles

| Principle | What it means in practice |
|---|---|
| **Open first** | OpenDroneMap, QGIS, Python, GeoPackage. Dronelink is used only for the part that open tools cannot do for this aircraft |
| **Honest about verification** | Three kinds of statements are separated: *tested* (automated, synthetic), *documented* (from vendor docs, read on a date) and *unverified* (nobody tried it). The `unverified` admonition marks the third kind |
| **Human decides** | The automatic classification is a draft that makes review fast. The final class is always `class_final`; the review state is stored per polygon; accuracy is measured on a blind sample, not claimed |
| **Small and legible** | Nine classes, one GeoPackage, plain CSV templates, a CLI that fits on one page |
| **No hidden numbers** | Every number in the cookbook (GSD, line spacing, speed, photos, batteries) can be recomputed with `dronemap plan` |
| **Reproducible** | Seeds, versions and the settings of every classification run are stored next to the output |
| **No git/network side effects** | The toolkit never uploads anything; the demo uses only generated data |

## What was built

| Part | Where | Tested by |
|---|---|---|
| Flight maths and planner | `camera.py`, `planner.py` | `tests/test_planning.py` |
| Photo and GCP QA | `images.py`, `gcp.py` | `tests/test_qa.py` |
| ODM presets and commands | `odm.py` | `tests/test_planning.py` |
| Class scheme, QGIS style | `schema.py`, `data/classes.yaml` | `tests/test_validate_schema.py` |
| Classification, review, finalise | `classify.py`, `review.py` | `tests/test_pipeline.py` |
| Sampling and accuracy | `validate.py` | `tests/test_validate_schema.py`, `tests/test_pipeline.py` |
| Synthetic scene | `synthetic.py` | Fixture for the photo, classification, review and validation tests |
| Demo | `demo.py` | Run in CI as a smoke test (`dronemap demo`), not in `pytest` |
| CLI | `cli.py` | `tests/test_pipeline.py` (`test_cli_end_to_end`, error handling) |
| This documentation | `docs/`, `mkdocs.yml` | `mkdocs build --strict` |

Details: [Toolkit and tests](toolkit.md).

## Problems found while building (and what we did)

These are real defects found by the tests or by reading the code, kept here because they explain several design choices.

| Finding | Consequence |
|---|---|
| A skipped *outer* flight line leaves **no time gap** in the photo timestamps, so time-gap checks cannot see it | `check-images` takes the AOI and computes the coverage inside it; the cookbook always passes `--aoi`. Without it, missing edge lines cannot be found |
| The first coverage grid covered only the photo footprints, so uncovered AOI parts outside the footprints were not counted | The grid is now the union of footprint and AOI bounds, with a cell-size guard |
| Cross-validated accuracy on training segments was near 100 % because neighbouring segments are alike | Spatial-block cross-validation is used, and the output says the figure is optimistic and points to `validate` |
| Review edits could silently invalidate the file (empty class, wrong id, unknown state) | `review-stats` and `finalize` check and refuse; `finalize` recomputes areas from the geometry |
| GeoPackage rtree triggers make plain SQL `UPDATE` fail | Documented: edit in QGIS or via GDAL |
| Rare classes got too few validation points | Allocation guarantees a minimum per class; the total may exceed `--n` |

## How this page was produced

The development was assisted by an AI coding assistant (GitHub Copilot) working from the brief above,
under the supervision of the project owner. This is stated on purpose: nobody should read this
documentation as the result of years of field experience with this aircraft. It is a **well-researched
starting point that must be field-tested** ([roadmap](roadmap.md)).
