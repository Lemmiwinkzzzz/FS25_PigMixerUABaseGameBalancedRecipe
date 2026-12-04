# Pig Feed Production (Base Game Balanced)

**Lemmiwinkzzzz · FS25 field-test build 1.5.3.2**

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

This build repairs the elevator hood and handles, both roof vents, the pressed corners of the green mixer and the two green front braces. The fixed wiring clears the ladder brackets, elevator drive bed and mixer gate. The two roof elbows now enclose their wear liners. [Inspection close-ups](concepts/front-mixer-overhead-loadout/field-test/seams-and-services.jpg) · [Brace joints and wiring](concepts/front-mixer-overhead-loadout/field-test/brace-and-conduit-detail.jpg)

The straight loadout measures **5.66 m between footings** with **4.70 m of clearance** under the sleeve on level ground. A modeled 19.0 × 3.50 × 4.20 m tractor-and-trailer envelope cleared the exported geometry. The two ladders have 83 individually tested rungs between them. The near model has 48,744 triangles, or 49,968 including both material streams. The distant model has 25,817 triangles.

Use a fresh inspection workbook for every model update. It covers each support's foot, midpoint and head, each electrical route, both model detail levels and the in-game retest. The package checks also test closed metal surfaces, intentional openings and the full diameter of each routed cable. The renders use the packaged near mesh and a palette sampled from the 1.4.2.0 shop image. [12-step checklist](qa/model-iteration-checklist.md) · [Fillable inspection workbook](qa/model-iteration-checklist.xlsx?raw=true) · [Results for 1.5.3.2](qa/inspection-1.5.3.2.md)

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
