# Pig feed station field test 1.5.3.3

The comparison uses the 1.5.3.2 ZIP as the reference. Both sets of pictures use the exported game geometry, matching cameras and the same preview lighting. [Before and after](../concepts/front-mixer-overhead-loadout/field-test/motor-and-conduit-comparison.jpg) · [Station overview](../concepts/front-mixer-overhead-loadout/field-test/loader-side.jpg)

| Reported area | Repair | Check on the installable model |
| --- | --- | --- |
| Daylight through the motor grille | All eight fan-cooled motors have an inward-facing shroud, a recessed fan with a backplate, and separate open louvres. The coarse model also has a slotted guard. | 33 viewing directions per motor include straight ahead and angles up to 74°. Both versions of every motor were sampled at 743 points per direction. In 1.5.3.2, 53,581 near-model sightlines escaped the chamber. In 1.5.3.3 all 392,304 sightlines hit a front-facing part inside that motor. Straight views hit both guard and recessed metal at both detail levels. |
| Two conduit spans at the elevator boot | The 32 mm supply follows the boot wall into a cast-in sleeve. The 22 mm branch descends beside it, crosses below the lid on the fixed crossmember, and runs along the conveyor side to its junction box. Welded tabs extend the web behind the two lower fixings. The boot box has a fitted screw-on cover and the nearby hatch has a continuous formed pull. | Checked all six saddle seats, their twelve hex fixings, the sleeve-to-concrete contact and the height of the crossing. All 34 detailed routes and both distant routes passed the pipe-presence and outside-diameter clearance tests. All 60 equipment gland seats connect to the modeled electrical network. |
| Streaked removable conveyor cover | The lid uses the 1.4.2.0 galvanized sheet finish. Its seams and securing flanges remain visible. | The old lid sampled a strip from the steel-column texture with about a 25-to-1 difference in UV scale between directions. The new sheet has equal scale along both plan axes and continuous mapping across the full 0.50 × 2.01 m straight lid at both detail levels. |

[Motor close-up](../concepts/front-mixer-overhead-loadout/field-test/motor-grille-1533.jpg) · [Conduit close-up](../concepts/front-mixer-overhead-loadout/field-test/elevator-wiring-1533.jpg)

## Whole-station checks

- The exported meshes have 48,745 near triangles and 26,449 distant triangles. The near station plus both material streams totals 49,969. To stay within the budget the build uses simpler compression fittings, concealed fan guides and circumferential geometry on the fixed outer trailer sleeve.
- All 330 entries in the support register were reviewed by the existing measurement routine. At a 1 mm contact tolerance, all 2,516 near and 1,142 distant mesh islands have a path to ground. Neither detail level had overlapping, equally oriented face pairs above 1 mm². The hardware check found 677 regular hex heads and nuts across seven duty sizes.
- The package check covered 269 solid collision bodies, 29 tipping blockers and all 83 ladder rungs. Six contact simulations exercised the cooked geometry. The loadout slide cleared its fixed neighbors through 129 tested positions at each detail level. The equipment sweep used a 19.0 × 3.50 × 4.20 m vehicle envelope.
- The crop recipe, buffers, controls, sound assignments, return pulse and loading functions were compared with 1.5.3.2. The I3D scene definition, scripts and nonvisual or effect shape records match the prior build byte for byte. The Lua exercise covered raw withdrawals, shared-capacity limits, production, partial loads, start and stop, and flow events.
- The ZIP contains nine files with its manifest at the root. Its size is 7,677,582 bytes and its SHA-256 is `987eb9cb9ea821bae8a875cc8cdc5cf89db4904feb932201b8faa461b6978f57`.

## In-game retest

View the reclaim motor with a sunlit field behind it, then walk sideways past the grille. At the elevator boot, follow one conduit to the footing and the other under the conveyor to the feeder box. Check the lid in sun and shade. The final test on an FS25 save is pending. [Reusable inspection steps](model-iteration-checklist.md) · [Fillable inspection workbook](model-iteration-checklist.xlsx?raw=true)
