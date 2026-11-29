# RLRM Visual Animal Pack

CO-01 development by **Lemmiwinkzzzz** for Ritter's Realistic Livestock 1.4.2.0. The installable candidate is `FS25_RLRM_MaleAnimalModels.zip`, version 0.1.0.0. It includes 112 visual overrides and loads through RLRM's animal pack bridge.

Put the ZIP directly in the FS25 `mods` directory and enable it alongside `FS25_RealisticLivestockRM` 1.4.2.0. Leave the donor mods disabled on the test save. They contain their own breed and model overrides. Highland and Brahman retain the original DLC requirements.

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

The first command stages 106 overrides and 289 asset files with Python 3.12.14. The full command below stages all 112 overrides. The staged data includes the complete original cow, pig and sheep model lists plus appended donor slots. The overlay has existing subtype IDs, existing age thresholds, new visual indices and texture selections. The script checks that the original model slots match after path rebasing and that every assignment points to an appended model slot for an existing age. RLRM's Highland and Brahman rules stay in the baseline definitions.

The Lua mock ran under LuaTeX 1.18.0. It exercised Hereford body selection, castration refresh, ram anatomy, atlas parameter copying and scope isolation from other mods' models. The hook delegates to RLRM's original functions and reads animal state to set scene-node visibility and shader parameters. FS25, GIANTS Editor, the owner's save and the DLCs were unavailable for runtime testing.

See [visual stages](evidence/visual-stages.tsv) for model, sex, coat, age and DLC coverage, and the [staged asset inventory](evidence/staged-assets.txt) for archive member paths. The goat candidate uses the Animal Package's Thuringian visuals for the existing RLRM goat pair. The donor uses shared juvenile designs for sheep, and the existing chicken configuration uses a shared chick model and distinct adult hen and rooster models.

## Black Pied coat candidates

Use the local `.i3d.shapes` reader modules `i3d_shapes_reader` and `i3d_shapes_models` to export the two boar body meshes. Those modules are an external input to the audit and are absent from this branch. Any exporter that writes equivalent `positions`, `uv` and zero-based `triangles` arrays in NumPy NPZ format can supply the same inputs to the projection. Run with Blender 4.3 and Python with NumPy, SciPy and Pillow with DXT1 support.

```sh
PYTHONPATH=/path/to/local-shape-reader python tools/export_boar_meshes.py /path/to/source-zips /path/to/private-meshes
blender --background --factory-startup --python-exit-code 1 --python tools/project_boar_uv.py -- \
    /path/to/private-meshes/fs22-boar.npz /path/to/private-meshes/fs25-boar.npz /path/to/projection.npz
python tools/black_pied_atlases.py /path/to/source-zips /path/to/projection.npz /path/to/private-atlases
python tools/stage_visuals.py /path/to/source-zips /path/to/private-full-staging --stage-assets \
    --black-pied-atlases /path/to/private-atlases
python tools/audit_accessories.py /path/to/source-zips /path/to/private-full-staging /path/to/accessory-report.csv
python tools/assemble_pack.py /path/to/private-full-staging \
    /path/to/source-zips/FS25_RealisticLivestockRM.zip /path/to/FS25_RLRM_MaleAnimalModels.zip
```

All 4,557 FS25 juvenile UV vertices matched a donor piglet UV vertex within 0.000001 UV units. The FS25 female stage-3 model matched 5,362 of 5,363 vertices against the FS22 fattening pig. The two boar layouts differ. Blender projected 677,303 occupied FS25 boar UV pixels onto the scaled FS22 surface. The median separation was 0.89 mm and the 95th percentile was 4.04 mm. The transfer applies the two FS22 pigmentation maps to the existing FS25 diffuse detail. The female uses the FS22 fattening pig's pattern on the matching female layout. Juveniles use the donor piglet patterns.

The command creates six local previews and three candidate DXT1 atlases. Two runs produced byte-identical atlases and previews. An independent comparison confirmed the original DDS headers, base alpha and occupied mip blocks. The atlas resolutions remain 2048 × 4096 for juveniles and 4096 × 8192 for each adult sex. The 9 juvenile and 10 adult mips whose blocks align with the empty row were updated. Shared blocks at the smallest mip sizes retain their original bytes. The staged Black Pied entries select tiles 7 and 8 at the three original RLRM ages for each sex. Engine sampling and appearance are pending.

## Open work

| Requirement | Status | Evidence |
| --- | --- | --- |
| Pin and verify all five sources | Passed | Version, SHA-256 and ZIP integrity verified from release archives. |
| Preserve baseline subtype definitions and unaffected model slots | Passed for staged XML | All original model slots match after path rebasing. Four chicken stages and sixteen horse stages have their original indices. No alpaca override exists. |
| Switch male and female cattle and sheep appearances | Partially verified | Donor body and anatomy nodes are present. The pack-scoped hook passes focused Lua mocks. Engine rendering and animations are pending. |
| Adapt both Black Pied patterns to FS25 | Passed static checks | Three atlases and six previews generated privately. Both texture variants are staged for each sex and age. |
| Preserve RLRM tags, monitors and IDs | Passed static checks | The pack uses 448 RLRM template placements on verified donor node names. Engine placement and text rendering remain untested. |
| Assemble and validate the installable ZIP | Passed static checks | ZIP CRC, root descriptors, model and texture indices, asset closure and packaged Lua syntax passed. Game acceptance is pending. |

The [initial accessory probe](evidence/accessory-paths.csv) found 180 inherited paths that failed to match the donor scene tree. The pack now supplies its own placements for every replacement stage using RLRM's runtime attachment API. Cow Breeds and Sheep Breeds reuse their existing accessory positions. Animal Package fittings combine donor tag positions and named bones with scaled offsets from the RLRM originals. Goat right-ear positions mirror the donor left ear. The new fittings still need an in-game visual check, especially adult cattle nose rings, rump IDs and spray marks. The vanilla ears and selected donor reference nodes are hidden in the packaged I3D scene, while the mesh and skin binding files are unchanged.
