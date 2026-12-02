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

The lower store ladder bolts to crossmembers between the columns. Each diagonal laps a gusset with accessible fasteners. The control conduits enter the mixer end wall through glands. Inside the mixer, the sheet lining continues from the pan to the enclosed conveyor and the elevator boot. [Hardware close-ups](concepts/front-mixer-overhead-loadout/field-test/hardware.jpg) · [Loadout frame](concepts/front-mixer-overhead-loadout/field-test/equipment.jpg) · [Slide and spout](concepts/front-mixer-overhead-loadout/field-test/gear.jpg)

The near model has 43,826 triangles. The active feed stream brings the total to 44,850. The distant model has 22,452 triangles. Offline checks found a path to a footing for every separate mesh piece at both detail levels using a 1 mm contact tolerance. At each level, 313 sightlines from inside the feeder hit its inner sheet metal, and 153 sightlines from below the closed trailer spout hit the sleeve or slide. The slide cleared its fixed guides in 33 positions along its 640 mm stroke.

The Blender renders show the packaged geometry. Their reference colors and silo corrugation come from the 1.4.2.0 shop image. The straight-feeder detail hides foreground equipment to show both connections. FS25 supplies the textures, lighting, animation, sounds and discharge effects during the in-game field test.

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
