# Pig feed station with drive-through loadout

This design revision by **Lemmiwinkzzzz** widens the trailer bay, puts the dispensing sleeve over the middle of the trailer bed and rebuilds the material connections from the mixer to both storage bins. Alexander_Tarasenko’s original green tub remains the reference for the mixer profile.

![The station with a tractor and open three-axle trailer in loading position](installation.jpg)

[Download the GIANTS Editor model ZIP](PigFeedStation_Model.zip) · [Download the textured GLB](station.glb) · [Previous detailed model](../detailed/README.md)

## Tractor and trailer clearance

The design vehicle is a single-tyre John Deere 7R with a Krampe RamBody 900 tridem push-off trailer. Deere lists a 2.925 m wheelbase, up to 5.966 m reference tractor length and 3.494 m cab height in the cited configuration. Krampe lists a 12.0 m overall trailer length and a 9.56 m internal body length. Its 300 mm extensions put the body rim around 3.9–4.0 m, depending on tyres. The fit check uses a larger 19.0 × 3.50 × 4.20 m rectangular envelope, including the tractor, mirrors and trailer. The render shows an original dimensioned vehicle proxy. [John Deere 7R brochure, dimensions](https://www.deere.be/assets/pdfs/region-2/products/tractors/yy2314125-7r-series-brochure-rev-nl.pdf#page=26) · [Krampe RamBody brochure, model 900 dimensions](https://www.krampe.de/fileadmin/documents/Prospekte/en/RamBody-2026_EN.pdf#page=11)

| Measurement | Result |
| --- | ---: |
| Straight concrete driving lane | 36.00 m long × 7.54 m wide |
| Narrowest opening between concrete footings | 5.66 m |
| Slab to lowest point of dispensing sleeve | 4.70 m |
| Clearance per side for a centered 3.50 m rig | 1.08 m |
| Overhead margin for a 4.20 m rig | 0.50 m |
| Overhead margin at a 4.00 m trailer rim | 0.70 m |

![Dimensioned end elevation and site plan](clearance.png)

The vehicle can approach straight from either end. The test swept the rig cross-section along the full lane and one complete rig length beyond each end against the exported geometry and the native loadout collision shapes. It cleared with the centerline shifted 1.0 m either way. At the illustrated stop, the sleeve is over the center of the open trailer. The full 19.0 m envelope sits on the concrete with 4.4 m ahead of the tractor and 12.6 m behind the trailer. The checked condition is level ground, transport height, body down, rear gate closed and cover open. Turning space outside the pad depends on placement. The model has yet to be driven in FS25.

## Feed connections

- **Mixer to elevator.** A gate at the rear of the tub feeds a short enclosed screw. Its powered head discharges through a drop pocket and a flanged opening in the side of the elevator boot. The bearing covers and cleanout door remain accessible.
- **Elevator to storage.** Both leg casings pass through open flange frames into the head. A formed neck joins the head to a two-way distributor. Steep gravity spouts have bolted support collars and turn downward through separate flashed roof openings.
- **Ingredient store to mixer.** The collection trough has a side takeoff into the inclined metering screw. Paired posts straddle the screw where it passes under the store. A geared drive sits above a downward-facing boot inside the green tub.
- **Finished feed to trailer.** The overhead cone opens into a rack-operated slide gate. The blade parks clear of the outlet. A square-to-round transition feeds a clamped flexible sleeve, and the operating handwheel sits outside the wheel path.

![Actual model details at the distributor, roof inlet, mixer return and elevator boot](connections.jpg)

![The slide gate, transition and sleeve viewed from the trailer lane](outlet.jpg)

## Model files and checks

The ZIP contains the native I3D, its binary shapes file and four DDS textures for GIANTS Editor. The GLB contains the textured near-detail station. Both downloads contain the station alone. The tractor and trailer were added to the render for scale. This revision is a model proposal. The playable pig-feed release remains available in the mod repository.

The visible model uses **35,336 triangles** near and **18,726** at the 75 m LOD switch, within the playable model’s 35,809-triangle near-detail budget. The equipment reaches 18.72 m at the elevator hood. The native file has a persistent loadout collision group and separate reference nodes for the roof inlets, the mixer return and the trailer outlet. The mesh and cooked collision extents were checked after export. A further 160 segment probes traced the material openings through the assembled model, including the elevator legs and both gravity branches. These checks cover geometry. Production and fill-trigger behavior belong to in-game integration.
