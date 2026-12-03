# Pig Feed Production (Base Game Balanced)

**Lemmiwinkzzzz** · In-game test build **1.5.3.0** · `FS25_PigMixerUABaseGameBalancedRecipe.zip`

A Farming Simulator 25 production site that turns any mix of the accepted crops within each group into balanced pig food. Each cycle uses 1,000 L of ingredients and produces 1,000 L of pig food.

| Group | Used per cycle | Shared storage | Accepted crops |
| --- | ---: | ---: | --- |
| Base | 500 L | 100,000 L | Corn, sorghum |
| Grain | 250 L | 50,000 L | Wheat, barley |
| Protein | 200 L | 40,000 L | Soybeans, canola, sunflowers |
| Roots | 50 L | 10,000 L | Potatoes, sugar beet, carrots, parsnips, red beet |

The mixer costs **$80,000** and has **75,000 L** of finished feed storage. Production is rated at 240 cycles per in-game month with enough ingredients and room for the output.

Tip the loader bucket over the rim of the green mixer. A straight enclosed feeder connects the mixer’s rear outlet to the facing wall of the elevator boot. The storage return enters the mixer separately. The physical loose-crop receiver and pallet trigger are inside the tub. The production controls drive the three mixer screws and the mixing loop while the recipe is running.

Drive a trailer under the left-hand overhead bin and start filling. The powered slide opens at the start of loading. A feed stream and unloading particles share the outlet at the bottom of the flexible sleeve. The slide closes when loading stops.

The equipment stands on individual footings. The yard and the 36 m trailer approach use the map’s terrain. The loadout measures 5.66 m between footings and 4.70 m from level ground to the sleeve. A 19.0 × 3.50 × 4.20 m tractor-and-trailer envelope cleared the exported mesh and collision shapes. [Straight feeder detail](concepts/front-mixer-overhead-loadout/field-test/straight-feeder.jpg)

## Download and install

Put the ZIP directly in your FS25 mods folder, replacing the older ZIP with the same filename. Enable **Pig Feed Production (Base Game Balanced)** in the save’s mod list. For a field test, place the station on dirt with a straight approach at both ends of the trailer bay. [Download the installable 1.5.3.0 test mod](https://github.com/Lemmiwinkzzzz/FS25_PigMixerUABaseGameBalancedRecipe/raw/refs/heads/concept-front-mixer-overhead-loadout/FS25_PigMixerUABaseGameBalancedRecipe.zip)

![Current station seen from the loader approach](concepts/front-mixer-overhead-loadout/field-test/loader-side.jpg)

The steel on the columns, gussets, ladder brackets and motor guards comes from the original 1.4.2.0 silo leg material. The painted enclosures use the original mixer finish. The model uses the base game’s material files. Both texture-coordinate sets on the silo steel follow the same faces on the original model, including the material mask.

Rigid conduit follows the mixer skid and elevator casing. Short flexible leads enter all eight drive terminal boxes through glands. The silo feet have projecting anchor studs and nuts, and each diagonal bolts to a gusset. Two round steel stays carry the inclined auger up to the store beam. The lower end of each tube is pressed flat and pierced for a spacer bushing. An M16 pivot bolt passes through both ears of the green support band and the bushing inside the stay. The silver band next to it joins the auger casing sections. The conveyor head feet share the elevator plinth. All eight drive motors have slotted guards and recessed fans. Each roof spout enters a flanged socket through a formed elbow. A pair of flat-bar stays shares one pin on each spout’s mounting collar. Inside the mixer, the sheet lining continues from the pan through the enclosed conveyor to the elevator boot. [Mechanical close-ups](concepts/front-mixer-overhead-loadout/field-test/services.jpg) · [Drives and conduit](concepts/front-mixer-overhead-loadout/field-test/electrical.jpg) · [Mixer and brace details](concepts/front-mixer-overhead-loadout/field-test/hardware.jpg) · [Loadout frame](concepts/front-mixer-overhead-loadout/field-test/equipment.jpg) · [Slide and spout](concepts/front-mixer-overhead-loadout/field-test/gear.jpg)

The stay end and bushing arrangement draws on the pressed tubular arms illustrated in AGI's Westfield W130 grain-auger manual, page 26. The overhead stays and their beam mounts are specific to this station. [Manufacturer drawing and photo](https://www.aggrowth.com/globalassets/brands-section/westfield/support-resources/manuals/westfield_472_w130_augers_51_61_71ft_pto_sd_assembly_operation_30262_r0_rebrand1.pdf#page=26) · [Installed support](concepts/front-mixer-overhead-loadout/field-test/support-explained.jpg) · [Previous and revised brace end](concepts/front-mixer-overhead-loadout/field-test/brace-comparison.jpg)

The barrel and coupling share a circular profile. The visible edge of the coupling varies by less than 0.01 mm around the pipe. The earlier 16-sided coupling varied by 9.87 mm. A comparison from 353 camera positions included the open trailer spout, the inside of the mixer, and close views around both stays. All 9,758,644 sampled surface depths matched the untrimmed model within 2 mm, with a tighter 0.45 mm tolerance for the support detail views. [Previous and revised clamp](concepts/front-mixer-overhead-loadout/field-test/clamp-comparison.jpg) · [Roof elbow, sleeve, boot and motor](concepts/front-mixer-overhead-loadout/field-test/equipment-details.jpg)

The near model has 48,927 triangles. The active feed stream brings the total to 49,951. The distant model has 23,172 triangles. The exported model contains 622 regular hex heads and nuts in seven metric sizes. Offline checks traced 32 electrical runs to their endpoints, including 57 equipment gland seats. Offline checks found a path to a footing for every separate mesh piece at both detail levels using a 1 mm contact tolerance. At each level, 313 sightlines from inside the feeder hit its inner sheet metal, and 153 sightlines from below the closed trailer spout hit the sleeve or slide. The outboard rack, blade, mounting lugs and switch tab cleared the fixed frame in 129 positions over the slide’s 640 mm stroke. The trip tab contacted the two limit-switch rollers. The handwheel shaft clears the column flange by 197 mm. An overlap scan of both detail levels found zero pairs of same-facing triangles sharing more than 1 mm² in a common plane.

The updated station render and labeled support close-up show the geometry in the test ZIP. Their reference colors and silo corrugation come from the 1.4.2.0 shop image. The straight-feeder detail hides foreground equipment to show both connections. FS25 supplies the textures, lighting, animation, sounds and discharge effects during the in-game field test.

## Credits

Original mod by **Alexander_Tarasenko**. Redesigned station, balanced recipe, shared storage, interface and loadout integration by **Lemmiwinkzzzz**.

## Build from source

Each updated test ZIP is paired with a fresh render from that build. The mod version advances when a release candidate is prepared.

Run this from the repository root. The game expects `modDesc.xml` at the root of the ZIP.

```sh
python -m zipfile -c FS25_PigMixerUABaseGameBalancedRecipe.zip \
  modDesc.xml PigMixerUA.xml PigMixerUA.i3d PigMixerUA.i3d.shapes \
  icon_PigMixerUA.dds store_PigMixerUA.dds scripts
```
