# 0003 Engine-agnostic photogrammetry (ODM or WebODM/ODX)

Status: accepted
Date: 2026-12-30

## Context

* OpenDroneMap (ODM) is the established open-source photogrammetry engine (3.6.2, docker image `opendronemap/odm:3.6.2`).
* On 6 April 2026 WebODM was decoupled from ODM: WebODM 4.x now runs on **ODX**, a fork of ODM. Both are maintained.
* The option names we use were checked in ODM's `config.py` (3.6.x). ODX is expected to accept the same names for the
  options we use, but we did not run it.
* WebODM has a friendlier interface (GCP tools, task management); the ODM docker command is scriptable and reproducible.
* Photogrammetry needs RAM and time; many users do not have a workstation.

## Decision

* The cookbook describes **both** routes (docker command and WebODM) with the same three presets (`preview`, `standard`, `high`).
* `dronemap odm-cmd` generates either form from a single definition, so they cannot drift apart.
* The classifier needs only three files from any engine: **orthophoto** (projected CRS), **DSM** and **DTM** (optional but strongly recommended).
* We do **not** depend on a specific engine version; the docker image tag is a parameter.
* We avoid options that are specific to one engine.

## Consequences

* Another engine (Metashape, Pix4D, ...) is possible: give the toolkit the same three rasters.
* Option names must be re-checked against `--help` of the version in use; the research log records what we checked.
* The effect of `--rolling-shutter` for this camera is unverified ([Validation status](../validation-status.md)).
