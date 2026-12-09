# Pig feed station field test 1.5.3.4

This pass traces the wiring on the 1.5.3.3 station and checks how a player gets from each top rung to the equipment. The two highest-priority defects were a fixed rail across the elevator ladder exit and solid roof sheet beneath the old silo hatch. [Revised model](../concepts/front-mixer-overhead-loadout/field-test/access-wiring-1534.jpg) · [Matched views before and after](../concepts/front-mixer-overhead-loadout/field-test/access-comparison-1534.jpg)

## Electrical routes

The station has 33 exposed conduit runs and flexible leads. The numbers below refer to rows on the **Conduits** sheet. Every prior run is accounted for, including the four short pipes replaced by a common cable chase. The five underground feeders terminate at visible sleeves. Their connection back to the motor control center is represented in the circuit register. [Route coordinates and gland locations](conduit-routes.json) · [Inspection workbook](model-iteration-checklist.xlsx?raw=true)

| Assembly | Runs in 1.5.3.3 | Runs in 1.5.3.4 | Route and mounting |
| --- | --- | --- | --- |
| Main cabinet at the ingredient store | 1–4 | Common chase | A rectangular sheet-metal chase enters the underside of the cabinet and meets a footing sleeve. The cabinet and chase have their own supports on the fixed steel. |
| Green mixer and three drives | 5–11 | 1–7 | The supply rises at the short-end control panel. A rigid trunk follows the skid and serves three pull boxes. One flexible lead runs from each box to its motor. Lowered drive rails leave the terminals and leads accessible. |
| Cross-reclaim drive | 12–13 | 8–9 | A rigid lateral reaches the disconnect. The flexible final connection enters the drive’s terminal housing. |
| Two bin level senders | 14–16 | 10–12 | One vertical run follows the bin frame. A tee at the lower sender provides the local tap and carries the upper sender circuit up the same wall. |
| Inclined return auger | 17–18 | 13–14 | The rigid line follows the fixed end frame, the longitudinal beam and then lugs beside the auger casing. Only the final motor connection is flexible. |
| Elevator supply and head | 19–22 | 15–20 | The boot supply enters its concrete sleeve. A riser follows the trunk to the head box. Separate rigid branches follow their supports to the head drive and distributor actuator, with short flexible tails. |
| Straight conveyor and mixer knife gate | 23–26 | 21–24 | The feeder branch crosses on the fixed boot crossmember below the removable lid. A flexible tail serves the conveyor motor. A supported control run reaches the mixer knife actuator. |
| Loadout drive and travel switches | 27–32 | 25–30 | The isolator feeds a box on the portal. A motor lead and a separate switch circuit leave through fixed sides of the box. The switch circuit follows the stationary side and rear guides, clear of the sliding blade. |
| Ingredient recovery drive | 33–34 | 31–32 | The feeder rises at the support pier and follows the rear of the drag conveyor. A flexible tail joins its head drive. |
| Twelve crop-metering gates | — | 33 | One rigid riser feeds an enclosed control bus. Twelve short bulkhead connections serve the twelve gate actuators along the trough. |

The packaged geometry passed checks for 66 unique endpoints, 61 equipment gland seats, 58 conduit supports and all twelve metering connections. Each run was checked at its outside diameter against the machine, neighboring electrical steel, enclosures and other runs. The checks also verify that each pipe exists between its glands and that its supports land on the exported steel. On the loadout slide, 129 positions at each detail level cleared the fixed wiring. The trip dog made contact with its two limit-switch rollers.

## Both ladder exits

| Location | Change | Check on the packaged model |
| --- | --- | --- |
| Ingredient silo | The ladder opens between flared handholds onto an 860 mm-wide service walkway. A 760 × 960 mm clear obround manway sits beside the walkway, with a welded coaming, weather-lapped lid, two hinges on the far side and a handle within reach from the deck. The lid is closed in this build. | Tested the opening in the roof sheet, the underside of the lid, the roof outside the coaming and the gap between the lid and the grating at both detail levels. The closed lid has a separate collision surface. |
| Grain elevator | The crossing rails at the top rung were removed. Flared grabs lead onto a wider deck with perimeter guards and an open entrance. The head junction box sits on two formed mounting rails fixed to the stationary casing, with four M8 hex fixings. | Checked the dismount and turn toward the cabinet. Sampled the case, both mounting rails, the housing, curved hood, motor bed, gearbox, distributor and adjacent chutes. Separate collision surfaces follow the deck and fixed equipment. |

A 600 mm-wide shoulder envelope passed through both ladder routes at 13,260 sampled positions. The check also looked for continuous footing past each threshold and for guardrails across the entrance. Separate physical contact tests used the exported collision triangles at the elevator deck, curved hood, head box and silo lid. [Ladder and hatch regression](../tools/check_upper_access.py) · [Wiring and gate regression](../tools/check_service_routes.py)

## Whole-station checks

The near station has 48,776 triangles. With both crop streams it has **50,000 triangles**. The distant station has 26,972. The ZIP contains 398 solid collision bodies, 29 tipping blockers and 83 individual ladder rungs. The enclosure checks recorded 242,380 sightlines across 29 locations at each detail level with zero misses. A further 392,304 sightlines through the eight motor grilles hit the guard or the recessed motor surfaces. The finish check compared the steel, painted mixer, silo and fittings with their 1.4.2.0 material definitions.

Three chute fittings needed local mesh detail restored at their bearing faces. The final connectivity test found a path to the foundations for all 2,691 near-model mesh islands and all 1,203 distant-model islands at a 1 mm contact tolerance. The coplanar-face test found zero overlapping face pairs larger than 1 mm² at either detail level. All 716 inspected hex heads and nuts retained their six regular flats. The loadout kept its 5.66 m lane width and 4.70 m under-spout clearance.

The installable ZIP is 8,161,157 bytes. Its SHA-256 is `70b0df1c6e38516293b1d68f50a8d8d0fba561c5222999e9463f263e7267449f`.

The FS25 field check is to climb and descend both ladders, walk the length of each landing, and approach the head box and manway. The automated tests exercise exported surfaces and collision. Player movement and shader appearance still need an FS25 session. The renders show the exported model under Blender inspection lighting. [Reusable checklist](model-iteration-checklist.md)
