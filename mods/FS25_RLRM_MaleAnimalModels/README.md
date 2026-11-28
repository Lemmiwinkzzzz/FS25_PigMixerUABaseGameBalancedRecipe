# RLRM Visual Animal Pack

CO-01 development by **Lemmiwinkzzzz** for Ritter's Realistic Livestock 1.4.2.0. The target is `FS25_RLRM_MaleAnimalModels.zip`, version 0.1.0.0. This source checkpoint stages model definitions and assets for inspection. An installable pack still needs the Black Pied pig textures and compatible RLRM accessory attachments.

## Source archives

The staging script verifies the SHA-256, declared version and ZIP integrity of each input. The upload service could not import the five attachments because each exceeded its 32 MiB limit. The checkpoint was developed against the exact versions obtained from the authors' releases and GIANTS ModHub. The submitted copies were unavailable for a byte comparison.

| Archive | Version | Author | Source | SHA-256 |
| --- | --- | --- | --- | --- |
| `FS25_RealisticLivestockRM.zip` | 1.4.2.0 | Ritter | [Author release](https://github.com/rittermod/FS25_RealisticLivestockRM/releases/tag/v1.4.2.0) | `73645c892fc37049d9d97840a55c8c78ce1627defd50fd85360ce19b27fcf15f` |
| `FS25_AnimalPackage_vanillaEdition.zip` | 1.0.2.1 | BavarianRedneck, Chissel | [ModHub](https://www.farming-simulator.com/mod.php?mod_id=333997&title=fs2025) | `3edd84a8d0c187180c3462f9055c20d1e7385566dbb0a27913f5e426b8a1d217` |
| `FS25_CowBreedsRLRM.zip` | 1.2.0.0 | Con_Gan | [Author release](https://github.com/ConGan98/FS25_CowBreedsRLRM/releases/tag/v1.2.0.0) | `dd19772975e6af741e35271b1ac80773db2c71fe1505deb369efc8bb25853c92` |
| `FS25_SheepBreedsRLRM.zip` | 0.2.0.0 | Con_Gan | [Author release](https://github.com/ConGan98/FS25_SheepBreedsRLRM/releases/tag/v0.2.0.0) | `6a0749bb2210e8353e5af90427ef73157c9580076574ecc2752b422fa197ce07` |
| `FS22_EnhancedAnimalSystem.zip` | 2.2.1.2 | Chissel | [ModHub](https://www.farming-simulator.com/mod.php?mod_id=259964&title=fs2022) | `cde3e5b686ea2b758e1b317fa668e83f9855a5194afdf99cc346c8be8b428869` |

RLRM and Cow Breeds contain GPL-3 license text. The other three ZIPs lack a license file. Redistribution of the third-party models and textures remains unverified. Keep the copied assets in private local staging.

## Reproduce the checkpoint

Run with Python 3.11 or newer from this mod's directory. Use a new output directory outside the repository. Omit `--stage-assets` to generate only the XML and coverage data.

```sh
python tools/stage_visuals.py /path/to/source-zips /path/to/private-staging --stage-assets
texlua tools/check_visual_variants.lua scripts/VisualVariants.lua
```

The first command successfully staged 106 overrides and 289 asset files with Python 3.12.14. The staged data includes the complete original cow, pig and sheep model lists plus appended donor slots. The overlay has existing subtype IDs, existing age thresholds, new visual indices and texture selections. The script checks that the original model slots match after path rebasing and that every assignment points to an appended model slot for an existing age. The overrides do not introduce subtype definitions or DLC gates. RLRM's Highland and Brahman rules stay in the baseline definitions.

The Lua mock ran under LuaTeX 1.18.0. It exercised Hereford body selection, castration refresh, ram anatomy, atlas parameter copying and scope isolation from other mods' models. The hook delegates to RLRM's original functions and reads animal state to set scene-node visibility and shader parameters. FS25, GIANTS Editor, the owner's save and the DLCs were unavailable for runtime testing.

See [visual stages](evidence/visual-stages.tsv) for model, sex, coat, age and DLC coverage, and the [staged asset inventory](evidence/staged-assets.txt) for archive member paths. The goat candidate uses the Animal Package's Thuringian visuals for the existing RLRM goat pair. The donor uses shared juvenile designs for sheep, and the existing chicken configuration uses a shared chick model and distinct adult hen and rooster models.

## Open work

| Requirement | Status | Evidence |
| --- | --- | --- |
| Pin and verify all five sources | Passed | Version, SHA-256 and ZIP integrity verified from release archives. |
| Preserve baseline subtype definitions and unaffected model slots | Passed for staged XML | All original model slots match after path rebasing. Six Black Pied stages, four chicken stages and sixteen horse stages have their original indices. No alpaca override exists. |
| Switch male and female cattle and sheep appearances | Partially verified | Donor body and anatomy nodes are present. The pack-scoped hook passes focused Lua mocks. Engine rendering and animations are pending. |
| Adapt both Black Pied patterns to FS25 | Blocked for integration | Read-only mesh comparison found matching juvenile UV coordinates and a near-exact match on the female model. The male UV layouts differ. See the notes below. |
| Preserve RLRM tags, monitors and IDs | Blocked for integration | A static scene-tree probe found donor paths that point to different nodes or do not resolve. Engine attachment behavior remains untested. |
| Assemble and validate the installable ZIP | Pending | Asset staging and a Lua hook exist. Final descriptors, texture processing, accessory mapping, packaging and game acceptance remain open. |

In the pig mesh probe, all 4,557 FS25 juvenile UV vertices matched a donor piglet UV vertex within 0.000001 UV units. The FS25 female stage-3 model matched 5,362 of 5,363 vertices against the FS22 fattening pig. The FS25 male stage-3 model matched zero of 5,954 coordinates against the FS22 boar at the same tolerance. These are UV-vertex proximity checks. Anatomical projection and preview checks are still required for the male model. The FS25 diffuse atlases are DXT1 with a 2-by-4 grid and an unused row. The source atlases remained unchanged during staging.

The RLRM accessory probe traced each retained numeric path through the XML scene tree where both I3Ds were available. Of the 286 paths that resolved to a named baseline node, 162 either resolved to a differently named donor node or had no donor node at that index. For example, the adult Brown Swiss baseline `bumId` path reaches `hoof_f_Helper.R` in the staged donor. Same-name paths also require compatibility checks for hierarchy and placement. Sixteen DLC-related stages used external game assets and were skipped in this probe.
