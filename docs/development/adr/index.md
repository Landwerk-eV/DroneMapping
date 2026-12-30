# Architecture decision records (ADRs)

Short records of decisions that shape the workflow. Format: **Context → Decision → Consequences**,
with a status (*accepted*, *superseded*, *proposed*). Change a decision by adding a new ADR that
supersedes the old one, not by rewriting history.

| No. | Title | Status |
|---|---|---|
| [0001](0001-mkdocs.md) | Documentation with MkDocs (Material) | Accepted |
| [0002](0002-dronelink-onboard.md) | Dronelink web planner and onboard KMZ missions | Accepted, needs field verification |
| [0003](0003-odm-odx-agnostic.md) | Engine-agnostic photogrammetry (ODM or WebODM/ODX) | Accepted |
| [0004](0004-obia-rf-gpkg.md) | Object-based Random Forest, GeoPackage, review in QGIS | Accepted |
| [0005](0005-class-scheme.md) | Small class scheme and minimum mapping unit | Accepted |
| [0006](0006-accuracy-and-gcps.md) | Accuracy: blind sample for the map, GCPs optional | Accepted |

## Template

```markdown
# 000N Title

Status: proposed | accepted | superseded by 000M
Date: YYYY-MM-DD

## Context
What forces are at play? Facts with sources (link to the research log).

## Decision
What we do.

## Consequences
What gets easier, what gets harder, what we must verify.
```
