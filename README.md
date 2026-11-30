# Pig Feed Production (Base Game Balanced)

**Lemmiwinkzzzz** · Version **1.5.3.0** · `FS25_PigMixerUABaseGameBalancedRecipe.zip`

A Farming Simulator 25 production site that turns any mix of the accepted crops within each group into balanced pig food. Each cycle uses 1,000 L of ingredients and produces 1,000 L of pig food.

| Group | Used per cycle | Shared storage | Accepted crops |
| --- | ---: | ---: | --- |
| Base | 500 L | 100,000 L | Corn, sorghum |
| Grain | 250 L | 50,000 L | Wheat, barley |
| Protein | 200 L | 40,000 L | Soybeans, canola, sunflowers |
| Roots | 50 L | 10,000 L | Potatoes, sugar beet, carrots, parsnips, red beet |

The mixer costs **$80,000** and has **75,000 L** of finished feed storage. Production is rated at 240 cycles per in-game month with enough ingredients and room for the output.

Use a loader or high-discharge implement to tip crops into the open green bin. To collect finished feed, center the trailer under the raised auger on the left silo and start filling. The left silo's slide gate feeds a rounded screw trough through a flanged adapter. A compact gearmotor drives the transfer screw into the foot of the lift auger. The lift has a separate head drive, a braced saddle, and a flexible discharge sleeve. [Model renders](https://github.com/Lemmiwinkzzzz/FS25_PigMixerUABaseGameBalancedRecipe/tree/downloads/FS25_PigMixerUABaseGameBalancedRecipe/1.5.3.0/renders)

## Download and install

Download the ZIP, leave it zipped, and place it in your FS25 `mods` folder. Enable **Pig Feed Production (Base Game Balanced)** in the save's mod list. [Download the playable ZIP](https://github.com/Lemmiwinkzzzz/FS25_PigMixerUABaseGameBalancedRecipe/raw/refs/heads/downloads/FS25_PigMixerUABaseGameBalancedRecipe/1.5.3.0/FS25_PigMixerUABaseGameBalancedRecipe.zip)

## Credits

Original mod by **Alexander_Tarasenko**. Balanced recipe, shared storage, interface changes, and discharge auger by **Lemmiwinkzzzz**.

## Build from source

Run this from the repository root. The game expects `modDesc.xml` at the root of the ZIP.

```sh
zip -r FS25_PigMixerUABaseGameBalancedRecipe.zip \
  modDesc.xml PigMixerUA.xml PigMixerUA.i3d PigMixerUA.i3d.shapes \
  icon_PigMixerUA.dds store_PigMixerUA.dds augerHardware.dds scripts
```
