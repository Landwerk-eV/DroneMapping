# Changelog

Newest first. Dates are ISO. Versions follow `pyproject.toml`; the documentation is versioned with the code.

## 0.1.0 - 2026-12-30

First complete draft. **Tested on synthetic data only; not flown.** See [Validation status](validation-status.md).

### Documentation

* Cookbook in three phases: **A Prepare** (7 pages), **B Field** (5 pages), **C Office** (8 pages), with checklists and forms.
* Reference: class scheme, camera and GSD, ODM options, data model, CLI, troubleshooting, glossary, resources.
* Development: process, six ADRs, research log, validation status, toolkit, roadmap, contributing.

### Toolkit (`dronemap`)

* Mission planning from overlap, GSD and camera limits (DJI Mini 5 Pro profile); flight lines and photo points as GeoJSON.
* Photo QA from EXIF/XMP: missed shots, coverage gaps, tilted camera, missing GPS.
* ODM presets and a GCP file checker.
* Class scheme (YAML), first-pass classification (segments and Random Forest), review loop with retraining, final product, and validation with Olofsson et al. (2014) estimators.
* `dronemap demo` runs the whole workflow on synthetic data.
* 32 automated tests.

### Known gaps

See [Validation status](validation-status.md) and the [roadmap](roadmap.md).
