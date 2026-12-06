# Pig Feed Production (Base Game Balanced)

**Lemmiwinkzzzz · FS25 field-test build 1.5.3.4**

Tip crops into the green mixer. To collect pig food or take an unused ingredient back out, park a compatible trailer directly under the raised spout and select what to load. Withdrawing a crop frees space in its storage group.

[Download the installable mod ZIP](https://github.com/Lemmiwinkzzzz/FS25_PigMixerUABaseGameBalancedRecipe/raw/refs/heads/concept-front-mixer-overhead-loadout/FS25_PigMixerUABaseGameBalancedRecipe.zip)

Place the ZIP directly in your FS25 mods folder and enable **Pig Feed Production (Base Game Balanced)** in your save. An existing installation uses the same filename and placeable identity.

![Station viewed from the green mixer and overhead trailer loadout](concepts/front-mixer-overhead-loadout/field-test/loader-side.jpg)

## Recipe and storage

Each cycle makes **1,000 L of pig food**. The station costs **$80,000**, runs up to **240 cycles per in-game month** and holds **75,000 L** of finished feed.

| Input | Per cycle | Shared capacity | Crops |
| --- | ---: | ---: | --- |
| Base | 500 L | 100,000 L | Corn, sorghum |
| Grain | 250 L | 50,000 L | Wheat, barley |
| Protein | 200 L | 40,000 L | Soybeans, canola, sunflowers |
| Roots | 50 L | 10,000 L | Potatoes, sugar beet, carrots, parsnips, red beet |

## How material moves

1. Tip one crop at a time into the green bin. A straight conveyor takes it to the elevator, which routes it to ingredient storage.
2. The metering gates select crops from each group. The inclined return auger drops the portions back into the green bin, where three powered screws mix them. The elevator carries the finished batch to the overhead bin.
3. Finished feed drops from the overhead bin through the trailer spout. For a raw withdrawal, a covered reclaim conveyor takes the selected crop to the elevator. A sealed bypass carries it through the finished-feed bin to the same spout.

The wrench interaction is in front of the control boxes on the short end. The green bin has a continuous wear pan around the three shafts. The station animates the mixer screws, mixer knife gate, elevator selector linkage and loadout slide. The return spout pulses with the crops used for production and adjusts its drop to the local fill surface.

## Field test

Both ladders now open onto guarded service decks. The silo walkway ends beside a 760 × 960 mm maintenance hatch. The elevator head junction box mounts to two rails on the fixed casing. The wiring follows the equipment frames, with flexible final connections at the drives. [Current model render](concepts/front-mixer-overhead-loadout/field-test/access-wiring-1534.jpg) · [Before and after](concepts/front-mixer-overhead-loadout/field-test/access-comparison-1534.jpg) · [Full inspection and circuit register](qa/inspection-1.5.3.4.md)

The straight loadout measures **5.66 m between footings** with **4.70 m of clearance** under the sleeve on level ground. A 19.0 × 3.50 × 4.20 m vehicle envelope cleared the exported geometry. The two ladders have 83 individually tested rungs. The near model has **48,776 triangles**, or **50,000** with both material streams. The distant model has 26,972 triangles.

The inspection workbook has one row for each of the 33 exposed wiring runs and 58 clip seats. It also covers both ladder dismounts, the hatch and the head equipment. The renders use the packaged near mesh and reference colors from the 1.4.2.0 shop image. [12-step checklist](qa/model-iteration-checklist.md) · [Fillable workbook](qa/model-iteration-checklist.xlsx?raw=true) · [1.5.3.3 inspection](qa/inspection-1.5.3.3.md)

## Credits

Original mod by **Alexander_Tarasenko**. Modified by **Lemmiwinkzzzz**. The inclined return support draws on a pressed tubular stay in AGI’s Westfield W130 assembly manual. [Manufacturer reference, page 26](https://www.aggrowth.com/globalassets/brands-section/westfield/support-resources/manuals/westfield_472_w130_augers_51_61_71ft_pto_sd_assembly_operation_30262_r0_rebrand1.pdf#page=26)

## Build from source

From the repository root, create the ZIP with the game files at its top level.

```sh
python -m zipfile -c FS25_PigMixerUABaseGameBalancedRecipe.zip \
  modDesc.xml PigMixerUA.xml PigMixerUA.i3d PigMixerUA.i3d.shapes \
  icon_PigMixerUA.dds store_PigMixerUA.dds \
  scripts/BalancedPigFeed.lua scripts/PigMixerSlideGate.lua scripts/PigMixerMaterialFlow.lua
```
