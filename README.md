# Farming Simulator 25 Mods

Each mod lives in its own folder under `mods/`. Keep its `modDesc.xml`, scripts, models, textures, and any other files it needs in that folder. The folder name is the mod's unique ID and the filename of its ZIP.

```text
mods/
  FS25_ExampleMod/
    modDesc.xml
    scripts/
  FS25_AnotherMod/
    modDesc.xml
    textures/
```

## Mods

- [Balanced Pig Mixer](mods/FS25_PigMixerUABaseGameBalancedRecipe) makes pig feed from any combination of the 12 base-game pig-feed crops in the vanilla ratios. Original mod by Alexander_Tarasenko. Modified by Lemmiwinkzzzz.
- [Male Pig Models for RLRM](mods/FS25_MalePigModelsRLRM) fits paired boar and sow visuals for the three RLRM pig breeds. Pig models by BavarianRedneck and Chissel. Adapted by Lemmiwinkzzzz.

## Add a mod

1. Create a folder under `mods/` with a unique name such as `FS25_ExampleMod`.
2. Put `modDesc.xml` at the top of that folder and preserve the mod's internal file paths.
3. Set the mod's version in its own `modDesc.xml` so it can be updated independently.

Use `Lemmiwinkzzzz` for the `<author>` field on new and modified mod entries. For a modified mod, name the original creator and credit Lemmiwinkzzzz as the modifier in each localized description.

## Package a mod

ZIP the contents of a single mod folder so `modDesc.xml` is at the root of the archive. Name the archive after the folder, for example `FS25_ExampleMod.zip`, and put it in the Farming Simulator 25 mods folder.
