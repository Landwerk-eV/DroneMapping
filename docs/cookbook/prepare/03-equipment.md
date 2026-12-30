# A3 Equipment

## Aircraft and controller

| Item | Notes |
|---|---|
| DJI Mini 5 Pro | 249.9 g class; **check the C0 / C1 marking** (Fly More Combo and Plus battery variants differ; a C0-marked aircraft with the Intelligent Flight Battery Plus exceeds the C0 mass limit, see DJI's regional notice). |
| DJI RC 2 | Built-in screen, DJI Fly pre-installed. Needs charging; USB-C data cable for file transfer (MTP). |
| Intelligent Flight Batteries | At least **3** for a day (typical flight time quoted by DJI is 21 min minimum / 36 min maximum; plan **15 min usable** per battery until you measure yours). |
| microSD card | Fast U3/V30 or better, exFAT. The aircraft also has 42 GB internal storage. A 50 MP JPEG is several MB; DNG much more. |
| Propeller guards / spare propellers | Spare propellers in the case. |
| Charger / car adapter | For batteries and the RC 2 between flights. |

## Planning and processing

| Item | Notes |
|---|---|
| Laptop | Windows 10/11, ≥ 16 GB RAM (32 GB for large or `high` preset), 100 GB free disk. |
| Docker Desktop **or** WebODM for Windows | ODM runs from `opendronemap/odm` docker image; WebODM has a free Windows installer. |
| QGIS (LTR) | Review, training data, GCP check. |
| Python + `dronemap` | See [How to use the cookbook](../index.md#conventions-on-these-pages). |
| Dronelink web account | Mission planner and KMZ export ([A6](06-dronelink-mission.md)). |

## Field extras

| Item | Notes |
|---|---|
| Phone with QField (or Mergin Maps) | Optional, collects reference points with photos offline ([B5](../field/05-reference-data.md)). |
| GCP markers | 5-10 markers ([A7](07-gcps.md)); chequerboard 40 x 40 cm or similar. |
| GNSS receiver | Optional for GCPs (RTK/NTRIP-capable). A phone's GPS is **not** good enough for GCPs (several metres). |
| Windbreak, sun shade for the RC 2 screen, landing pad | The Mini 5 Pro is light; take-off from a pad avoids dust on the lens. |
| Lens cloth, blower | Clean the lens before each flight. |
| Printed checklists, flight log, pencil | [Checklists](../../templates/checklists.md). |
| Hi-vis vest, first-aid, fire blanket for batteries | Battery safety. |

!!! warning "Do not use third-party firmware tricks or unofficial apps for DJI Fly"
    Install DJI Fly on the RC 2 only from official DJI sources. The KMZ transfer in [A6](06-dronelink-mission.md) replaces a *mission file* only; it does not modify the app.

## Software versions to record

Write down the DJI Fly version, aircraft firmware, Dronelink plan, ODM version/image tag and QGIS
version in the flight log. Behaviour of mission import and photo interval changes with firmware
(see [Validation status](../../development/validation-status.md)).
