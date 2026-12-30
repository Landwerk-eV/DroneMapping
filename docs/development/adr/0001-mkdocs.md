# 0001 Documentation with MkDocs (Material)

Status: accepted
Date: 2026-12-30

## Context

The brief requires that all documentation, **including the development process**, is done with MkDocs.
The audience is mixed: field operators (short, printable, task-oriented) and developers (decisions, tests).

Material for MkDocs, the theme we use, is in maintenance mode: its maintainers announced end of life
for **2027-05-05**, with critical and security fixes until then, and version 9.8.0 prints a notice on every build
(source: the MkDocs NG migration guide, read 2026-12-30; see the [research log](../research-log.md)).
The listed successors are the forks *MkDocs NG* with *MkDocs NG Material*, the *Sumi* theme, and *Zensical*,
a new build tool from the Material team that reads `mkdocs.yml`.

## Decision

* Use **MkDocs** with the **Material** theme; sources are Markdown files in `docs/`, configuration in `mkdocs.yml`.
* Structure by task, not by tool: *Workflow*, *Cookbook* (A Prepare, B Field, C Office), *Templates*, *Reference*, *Development*.
* The development process (this section: process, ADRs, research log, validation status, toolkit, roadmap, changelog) lives **in the same site** as the cookbook.
* `mkdocs build --strict` with `validation:` set to *warn* for links and anchors: any broken link fails the build.
* Use only standard features (admonitions, task lists, Mermaid, tabs, a small CSS file) and **no third-party plugins**, to keep the later move to a successor cheap.
* Dependencies in `requirements-docs.txt` and the `docs` extra of `pyproject.toml`. CI builds the site and deploys it to GitHub Pages from `main`.
* Cookbook command output is copied from real runs, not written by hand.

## Consequences

* One source of truth; pages are versioned with the code and reviewed by pull request.
* Checklists are task lists in the browser and print cleanly; there is **no** built-in PDF export. If a PDF is needed, add one later or print from the browser.
* The documentation licence is undecided ([roadmap](../roadmap.md)); the footer says so.
* **Open task:** before 2027-05-05 move to one of the successors (for a pure theme swap: change the requirement to MkDocs NG Material and re-run the strict build). Tracked in the [roadmap](../roadmap.md).
