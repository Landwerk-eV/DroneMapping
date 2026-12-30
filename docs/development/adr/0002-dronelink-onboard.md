# 0002 Dronelink web planner and onboard KMZ missions

Status: accepted, **needs field verification**
Date: 2026-12-30

## Context

* The brief allows an inexpensive commercial tool and a Dronelink account is available.
* The DJI Mini 5 Pro with the RC 2 is an **"Onboard Only"** aircraft in Dronelink: the Dronelink app cannot fly it
  live. Dronelink's route is: plan in the **web planner**, *Convert to DJI Waypoints (Single Component)*, export a
  **DJI KMZ**, and fly it as a waypoint mission in DJI Fly (support articles 41301837718291 and 4410621290387).
* KMZ export is part of the Elite, Starter, Growth, Enterprise and Education plans, not of Basic or Premium
  (article 4410621290387, updated Dec 2026). We do not know the plan of the account that is available.
* DJI Fly has no KMZ import. Dronelink describes two transfer routes: copy the KMZ over the file of a saved mission
  in `/Android/data/dji.go.v5/files/waypoint/` on the RC 2 (not `kmzTemp`), or *Send to Controller* with the Dronelink Bridge
  (Chrome or Edge on Windows). Missions of more than 50 waypoints perform poorly; a DJI update may break the file replacement.
* No DJI Mobile SDK exists for the Mini 5 Pro, so third-party apps are limited to KMZ-style routes
  (Litchi Hub in beta, Mini5Planner), according to a third-party article (anleggtech.no, Nov 2026).
* At 50 MP the shortest timed-shooting interval is 5 s (DJI specification). Interval shooting inside a waypoint mission may need
  to be started by hand.

## Decision

1. **Use the Dronelink web planner** to build a mapping mission and export a KMZ; fly it in DJI Fly on the RC 2.
2. Keep the **numbers** (height, overlap, speed, interval, photos, batteries) independent of Dronelink with `dronemap plan`, so
   the plan can be checked, reproduced and entered in another tool.
3. Document the fallbacks (Litchi Hub, Mini5Planner, manual lines with timed shooting) in [A6](../../cookbook/prepare/06-dronelink-mission.md).
4. Use **5 s interval** and a speed derived from it, not the aggressive intervals third parties report.
5. Always do a **short test mission and open the mission in DJI Fly** before a campaign, and do not update DJI Fly or firmware between test and campaign.

## Consequences

* Dronelink is the only non-open component, and only for flight planning. Everything downstream works with photos from any source.
* The transfer chain is the **most fragile** part of the workflow and is **not verified** by us.
* The toolkit does not write KMZ/WPML files. A writer would remove the Dronelink dependency, but needs an aircraft to test against ([roadmap](../roadmap.md)).
* If the plan tier lacks KMZ export, either upgrade the plan or use a fallback.
