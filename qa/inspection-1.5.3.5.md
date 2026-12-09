# Pig Feed Production · Field test 1.5.3.5

The previous silo catwalk had rails passing through capped posts. On both ladders, three square-ended pieces formed each upper handhold. This build gives the rails continuous bends and welded joints with clean exterior surfaces. The renders come from the exported near mesh, using the previous field build at the same camera position and lighting for comparison.

## Individual changes

Each image opens at full size. It shows the revised part, the previous part and a closer view of the new connection.

| Location | Fabrication change | Image |
| --- | --- | --- |
| Silo catwalk guardrails | At the hatch end the top rail bends down into the footplate. The middle rail is welded into the post. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/silo-catwalk-1535.jpg) |
| Grain elevator ladder exit | Each stile tapers into a round grip. Its continuous return lands on the bolted deck edge. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/elevator-exit-1535.jpg) |
| Ingredient silo ladder exit | Round handholds flare around the last rung and return to separate bolted feet beside the opening. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/silo-exit-1535.jpg) |
| Elevator landing guardrails | The top and middle rails follow the four deck corners. Each upright is welded beneath the handrail. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/elevator-guard-1535.jpg) |
| Elevator ladder stand-offs | Each support ends squarely on a welded rail cleat and a bolted casing plate. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/elevator-standoffs-1535.jpg) |
| Elevator ladder cage | The rolled hoop ends turn onto the outside faces of the stiles. Flanged hex bolts secure the two ears. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/elevator-cage-1535.jpg) |
| Silo ladder cage | The protection hoops wrap around the climb. Formed mounting ears and outside straps tie the bands to the ladder. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/silo-cage-1535.jpg) |
| Elevator landing grating | Shallow cross-rods meet the bearing bars at tread height. The grating is banded around the elevator legs. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/elevator-deck-1535.jpg) |
| Silo walkway grating | Flat bearing bars and welded cross-rods make a level tread between the edge beams. | [Open image](../concepts/front-mixer-overhead-loadout/field-test/silo-deck-1535.jpg) |

## Model and collision checks

- The 48.3 mm round grips use a 119 mm centreline bend radius at the crown. The ladder stiles transition from rectangular to round below the flared grips. A shoe with two M10 flanged hex bolts secures each return to the deck edge.
- The native-geometry test probes both ends of all 83 near-model rungs. It also probes both handholds on each ladder, the rail corners and tees, all 16 elevator stand-off end plates, the cage ears and the walking surfaces. The previous build fails at the first rung. A ray travelling through its weld hits an internal wall after 34 mm. The repaired weld reaches the outer face of the stile at 86 mm. At the middle post on the silo walkway, the same upward ray hit internal steel at 64.4 mm in the previous model. It reaches the outside of the revised handrail at 104.2 mm. Across both detail levels, 3,075 local measurements passed.
- The near and distant models contain 73,776 and 31,383 triangles, respectively. The previous figures were 48,776 and 26,972. The added geometry forms the bent tube silhouettes, fitted connections, rolled cages and individual grating openings visible at walking distance. At the distant level, the deck uses a single tread surface in each panel, and the small cage fixings drop out.
- The cooked model has 534 solid bodies, 29 tipping blockers and 83 solid rungs. The shoulder sweep uses a 600 mm envelope over both dismounts. The dedicated collision probes check both sides of each rolled grab, the decks, manway and elevator head. The thin cage bands use visual geometry around the native climbing paths.
- All 2,468 near-model mesh islands and 1,124 distant-model islands connect to the foundations within 1 mm. Neither detail level contains a coplanar overlap larger than 1 mm². A second physics solver tested the exported collision at the decks, open bin, silo hatch, elevator head and control cabinet.
- The loadout, receiver, animation, sound and storage references resolve. All three Lua files match 1.5.3.4 byte for byte. The placeable gameplay settings match after excluding the two mesh memory estimates and resolving each I3D mapping to the actual node.
- The texture and shader definitions match the 1.4.2.0 material reference. The shop and mod-list DDS images were generated from the new model and decoded after packaging.

## FS25 field check

Climb and descend both ladders on an existing placement, lean into the top rails and walk each landing. Sight along a post and its knee rail at arm’s length. Check the distant model from the yard and compare the frame rate on the same save and graphics preset. Live FS25 movement, rendering and performance are pending field testing.

[Reusable inspection checklist](model-iteration-checklist.md) · [Inspection workbook](model-iteration-checklist.xlsx?raw=true) · [Earlier field build](inspection-1.5.3.4.md)

## Test article

The installable archive is 10,404,066 bytes. Its SHA-256 is `183064359711792db0dfab40c2fa0d6ca6549ff4922c1864e7c6444e7d54de58`.
