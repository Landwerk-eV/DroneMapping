# Forms and CSV files

Downloadable, empty templates (open in Excel, LibreOffice or QGIS as *delimited text*):

| File | Use | Where in the cookbook |
|---|---|---|
| [flight_log.csv](flight_log.csv) | One row per flight (battery) | [B3](../cookbook/field/03-on-site.md), [B4](../cookbook/field/04-post-flight.md) |
| [gcp_measurements.csv](gcp_measurements.csv) | Ground control points and checkpoints, with coordinates and method | [A7](../cookbook/prepare/07-gcps.md) |
| [field_samples.csv](field_samples.csv) | Training samples with class, photo and notes (import as points in QGIS) | [B5](../cookbook/field/05-reference-data.md) |
| [permissions.csv](permissions.csv) | Who you asked, what they answered | [A2](../cookbook/prepare/02-legal.md) |

## Project brief (copy and fill in)

```text
Project / site name:
Contact, client:
Question the map answers:
AOI file (projected CRS):                      Area (ha):
Classes needed (ids from class scheme):
Minimum mapping unit (m2):                      Target accuracy:
Survey window (season / dates / constraints):
Existing data (LiDAR DTM, aerial photos, habitat maps, species records):
Field reference data planned (what, how many, who):
Deliverables (formats, CRS, deadline):
Data licence / sharing rules:
```

## Flight-planning sheet

```text
Block:                     Take-off point (lat/lon, height):
Height AGL (m):            GSD (cm/px):
Overlap front/side (%):    Interval (s):         Speed (m/s):
Photos (plan):             Flight time (plan, min):        Batteries:
Mission file name:         Dronelink plan:      DJI Fly version:
Notes (wind direction, obstacles, landing site):
```

## Field-sample sketch (paper)

```text
Sample no.      Class id       Photo nos.
Patch description (species, height, wetness, management):
Homogeneous radius (m):        Sketch:
```

## Review log (optional, for an audit trail)

```text
Reviewer:         Date:          File:
Polygons reviewed (ok/changed/skip):         Comments:
Systematic confusion seen (e.g. shrub vs tall grass):
Retrain run? file:
```

## Validation log

```text
Reference source (field / imagery / interpretation):
Labeller (not the map editor?):
Date:          Points labelled:       Points left empty (reason):
File names (points, key, design):
```
