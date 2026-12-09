# Pig Feed Production · model iteration checklist

Start a fresh copy of the workbook for each test build. It includes individual rows for structural members, 33 electrical runs and each registered conduit clip. The upper-access sheet covers both ladder exits. Add rows when the model gains components. [Download the fillable workbook](./model-iteration-checklist.xlsx?raw=true)

Record the mod version, Git commit, ZIP SHA-256, FS25 version, map, graphics settings and tester. Include the reference build and the parts changed. Use the same camera positions on the previous and proposed builds. Every row starts **Unchecked** or **Pending in FS25**. Use **Pass** with evidence, **Fail** with a location, or **N/A** with a reason. Record the assembly, side, height, camera direction and a screenshot for each failure. Keep separate results for the near model and the distant model.

## Inspection order

| Step | What to do | What qualifies as a pass |
| --- | --- | --- |
| 1. Verify the test article | Open the actual ZIP. Match the version in the game mod list to the manifest. Extract and decode the shipped I3D and its external shapes. Record which save and instance were tested. | Runtime file references resolve, the archive has its manifest at the root, and captures and measurements come from that build. |
| 2. Mark intentional openings | Trace the receiving mouth, three shaft penetrations, takeaway mouth, both elevator legs, distributor throats, air vents and trailer spout. Identify the positions of every moving gate. Sight into each motor grille from straight ahead and obliquely against bright ground. Look for the fan and the inside of the shroud through the slots at both detail levels. | Each opening has a documented purpose, a bounded perimeter and a receiving cavity, pipe, air path or working part behind it. |
| 3. Sweep the silhouette | Orbit the whole station at ground, mixer-rim, ladder-landing and roof heights. Repeat facing a bright sky, then facing sunlit ground. Walk a second orbit close to the walls. Sweep both detail levels and cross the switch distance. | Sky or ground appears only through the marked openings or open framework. Fine points of daylight at grazing angles count as failures. |
| 4. Inspect the closed sheetwork | Start under the mixer and move upward. Follow every pan edge, pressed rib end, bulkhead corner, cover, horizontal seam, hopper transition, trunk flange and roof flashing. Sight nearly parallel to each seam from both ends. Test with back-face culling enabled. | The exterior closes at every corner and bend. The opposite skin is present wherever an opening lets the player see the inside. The same seam stays closed as the camera crosses it. |
| 5. Check each support end to end | Follow each member in the component matrix below from its foot, through every bend or splice, to its head. Sight along both lips of each channel. Check the front and back across the full width of its web at the foot, bend and head. Sight along the inside of ladder stiles, rolled returns, post junctions and grating intersections. Check the rung ends and both faces of each mounting ear. Where two braces cross, check their separate planes. Follow the load through the seat to its supporting frame or footing. | There is continuous steel and a plausible welded, pinned or bolted joint. Cut ends meet their mating faces. The faces keep their intended separation through a bend. Load-bearing members have a reinforced seat and room for tool access. Compare member size and connection type with working equipment sized for a similar span and load. |
| 6. Inspect the hardware | Zoom in on footing anchors, flange pairs, gussets, hatch pulls, hinges, pipe clamps, motor feet, and ladder stand-offs. Inspect in silhouette and along the bolt axis. | The head, washer or nut bears on the plate. Fasteners cross both mating parts with space for a wrench. Welded joints have a common contact edge. Both sides of a pin have support. Bolt heads have the same hex profile with sizes appropriate to their duty. Handles meet both feet and provide finger clearance. |
| 7. Trace services and access | Follow every rigid conduit from its gland to its destination. Check the full outside diameter through bends and at ladder brackets, casing flanges, baseplates and motor beds. Trace each ground entry into its sleeve. Follow each circuit from its supply to a named load. Identify the fixed wall or gland plate at each entry. Inspect the carrier, fixing and crown of every clip. Check the twelve short actuator connections along the metering bus. Check access with the lid removed, rigid-to-flex transitions, bend radius, cabinet-door swing, ladder entry, hoops, landing and dismount. Approach the wrench on foot at the control boxes. | Fixed wiring is supported. Short motor leads terminate at glands. The whole tube clears steel and moving parts except at a designed clip, sleeve or entry. A player has room to use the ladder and controls. |
| 8. Inspect finishes in game | In diffuse light and in direct sun, inspect sheet, cap, sleeve, soffit, trim and fastener at arm’s length. Rotate the camera. Examine both UV channels, face normals, tangent direction, material IDs and texture format if an artifact appears. | Paint and metal match the 1.4.2.0 reference palette. Check for unrelated hardware graphics, diagonal smears, holes in opaque metal and flicker from overlapping faces. Each is a failure. The grain of each galvanized sheet follows the formed part. Check a wide lid for stretched strips from a frame or control-box texture. |
| 9. Exercise moving parts | Inspect both travel limits and intermediate positions of the trailer slide, mixer gate and selector linkage. Observe all three mixing screws, their starts and stops, the run sound and metered crop pulse. Observe the outlet open, fill and close. | A moving part clears the surrounding steel and cables throughout its travel. External linkages reach their pins, both detail levels agree, and effects start and stop with the operation that drives them. |
| 10. Retest collision on this export | Run the repository collision test. In FS25 walk the bin floor and both sides of the walls, climb and descend both ladders, step onto each landing, and approach both faces of representative braces. Drive the 7R and a large three-axle trailer through on level ground. | The player contacts occupied steel and can pass through the intended openings. Step forward and back over each top rung. Check shoulder clearance at the gate opening, footing beside the silo hatch and contact with the elevator hood, branches and mounted cabinet. The receiver is inside the mixer and the load trigger is under the spout. The rig clears feet, braces and sleeve. |
| 11. Run one material cycle | Tip one crop from each of the four groups, start production, and check the 500 / 250 / 200 / 50 recipe. Withdraw a partial raw load and collect finished feed. Try a missing-input state. Check the wrench at the actual controls and listen at the station. | Material falls into the receiving bin, stock and free space change by the accepted amounts, and the output is 1,000 L per full cycle. Record the tractor, trailer and accepted fill type for each transfer. |
| 12. Compare and record | Repeat the reported failure cameras plus front, rear, both ends, underside, roof and loadout views. Check the FS25 log for new mod errors. Record the change in near and distant triangle counts and the total with both streams visible and test a new placement plus an existing save after a node or trigger changes. | Each individual visual change has its own image file and link, captured from the packaged mesh. For a repair, show the previous and revised part from the same camera. Inspect adjacent components in place. State which checks ran on exported data and which ran in FS25, and carry outstanding rows into the next field test. |

## Component matrix

Give each row a near-model result, a distant-model result and an FS25 result. Expand a row into individual members or runs if their two ends differ.

| Assembly | Follow these parts in order | Critical sightlines or working clearances |
| --- | --- | --- |
| Foundations and drive lane | Dirt, individual sleepers, feet, shims, anchors, skids, girders | Ground contact at all supports, open truck lane, no hidden collision across the approach |
| Green mixer body | Floor, shaft seals, shoulders, pressed sides, both bulkheads, rim and rear opening | Four outer corners, both sides of each pressing, underside of the pan, daylight along a rib |
| Green mixer supports | Both front diagonals, central upright, remaining hats and crossmembers | Photograph each foot, shoulder bend and upper mount from face and edge |
| Intake and raw recovery | Mixer gate, straight conveyor, rear recovery conveyor, saddles, motor feet and elevator boot | Open feed bores, enclosed opposite wall, seated inspection covers and separate material paths |
| Elevator tower | Boot access, both trunk legs, intermediate flanges, ties, head housing and split seam | Flange corners, top and bottom of the hood, both service handles, discharge throat, motor and coupling |
| Overhead distributor | Drop box, selector lever, pins, rod, both gravity spouts, elbows, stays and roof inlets | Uninterrupted chute walls around real bores, rolled collars, both ends of every stay |
| Ingredient storage | Hopper, meter pockets, vertical walls, gables, roof slopes, vent and manway | Wall-to-roof returns, weather flange, vent lip, cap underside and deliberate air passage |
| Return auger | Takeoff shoe, barrel, pressed stays, collar, head, crossrail and outlet | Both barrel connections, saddle contact, gearbox mounting, clear flight sweep and return into bin |
| Finished-feed storage and loadout | Raised bin, roof vent, hopper, four columns, header knees, X-braces, raw bypass, slide and sleeve | Eave, cut edges, all braces and feet, moving slide, open and closed spout |
| Player access and electrical | Both ladders, every stand-off, decks, guardrails, cabinets, conduit runs, flexible leads and level senders | Rung gaps, dismount, rail elbows, terminal entries and crossings at brackets |

## Repeat this for every support, conduit run and access assembly

Assign an ID to each physical member or run. Use a separate row for its mirrored partner. Include the upper and lower portions of a bent member under the same ID so the joint between them gets checked. After a fix, repeat the failed view and inspect the parts on either side of the change.

- [ ] **First end** — identify the parent part, mating faces and joint. Check for a visible gap, clipping, a floating fastener, or an opening beneath the mounting plate.
- [ ] **Middle** — follow the whole member or conduit. Check each mitre, splice, bend, clamp, brace crossing and nearby moving part. Look along the member from both ends. A thin black strip on painted steel calls for a thickness and face-direction check at that spot.
- [ ] **Second end** — establish where load, electrical power, material or the player goes next. Inspect the reverse face for backing, a welded seat, a cable gland or an accessible landing, as applicable.
- [ ] **In use** — move the gate or blade through its travel, operate the controls, walk the ladder or drive the lane. Check collision again after any geometry change.
- [ ] **Evidence** — capture one context view and one close-up on the exact build. Retake the same views on the repaired build. Publish one independently viewable image per change with the ZIP.

## Images for each change

1. Enter each visible repair in the **Change images** sheet. Split separate repairs on the same assembly onto their own rows.
2. Render the actual exported mesh in place. Use the same camera, field of view and light for both versions of a repair. Include a close view that shows the contact, bend, surface or clearance at issue.
3. Give each row its own image file and direct link. Verify the image and ZIP against the published commit.
4. Record triangle counts for both detail levels, the change from the previous build and the reason for the added geometry. Use measured in-game performance when available.

## Evidence to retain

| Build and ZIP checksum | Assembly and side | Step | Near / distant | Offline result | FS25 result | Evidence or defect | Retest result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |

For a material or gap report, include one close-up showing the defect and one wider view that locates it. A model can pass an overall grounding or collision check while still having an open elbow, an unseated bolt, or a cable passing through a bracket. Record the specific local test alongside the global checks.

An unresolved failure stays open on the iteration record. A check that needs FS25 stays **Pending in FS25** until someone tests the packaged build in game.

The repository runs seven repeatable checks on the installable ZIP. When a defect recurs, keep its previous failing view and add a test for that location where practical. [Package and collision](../tools/check_station.py) · [Seams, finishes and openings](../tools/check_model_surfaces.py) · [Electrical routing and mounts](../tools/check_conduits.py) · [Motor fan housings](../tools/check_drive_covers.py) · [Circuit endpoints, clip seating and gate travel](../tools/check_service_routes.py) · [Ladder exits, hatch and head collision](../tools/check_upper_access.py) · [Rail bends, welds and deck joints](../tools/check_rail_joints.py)
