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

FS25 supplies the mixer, silo, metalwork, vent and footing materials through the same game-file references used in 1.4.2.0. The Blender images show the packaged geometry with colors sampled from the 1.4.2.0 store image. The feeder detail omits foreground equipment to expose the two connections.

The near model has 40,651 visible triangles and the running feed stream adds 1,024. The model has 63 solid collision shapes and 29 dedicated tipping shapes. Package checks cover both detail levels, the clear opening from mixer to elevator, material references, the trailer corridor and the gameplay node mappings. The final field test covers GIANTS collision response, lighting, mixer animation and sound, the trailer stream and save/reload.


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
