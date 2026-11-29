# Male Pig Models for RLRM

**Lemmiwinkzzzz** · Candidate **0.2.0.2** · `FS25_MalePigModelsRLRM.zip`

A native Animal Pack for Ritter's Realistic Livestock 1.4.2.0. It fits paired boar and sow models to the existing German Landrace, Berkshire, and Bentheim Black Pied subtypes at 0, 3, and 6 months. The two Black Pied patterns are fitted to the same pig geometry. The pack uses RLRM's existing tags and activity monitor on the donor rigs.

The pack changes pig visuals. RLRM supplies the animal definitions and save data. German Landrace and Berkshire each retain one saved coat choice and Black Pied retains two. The pack uses the donor model and locomotion assets together and keeps the baseline husbandry row settings, state timers, and sounds. Cow Breeds and Sheep Breeds can be used independently alongside this pig config.

## Credits

- **BavarianRedneck and Chissel** created [Animal Package Vanilla Edition](https://www.farming-simulator.com/mod.php?mod_id=333997&title=fs2025), the source of the pig models.
- **Chissel** created [Enhanced Animal System](https://www.farming-simulator.com/mod.php?mod_id=259964&title=fs2022), the source of the Black Pied coat patterns.
- **Ritter** maintains [Realistic Livestock RM](https://github.com/rittermod/FS25_RealisticLivestockRM), which supplies the Animal Pack loader, pig definitions, and accessories.

## Build with the original archives

Use Python 3.11 or newer with NumPy, SciPy, and Pillow with DXT1 DDS support, plus Blender 4.3. Generating the Black Pied textures also requires a checkout of [I3DShapesToolPython](https://github.com/AChorostian/I3DShapesToolPython/tree/1df3b00af630bd2c9c82e82522602b6ad1725ccc). The build reads the input archives and verifies their SHA-256 and versions.

| Original archive | Version | SHA-256 |
| --- | --- | --- |
| `FS25_RealisticLivestockRM.zip` | 1.4.2.0 | `73645c892fc37049d9d97840a55c8c78ce1627defd50fd85360ce19b27fcf15f` |
| `FS25_AnimalPackage_vanillaEdition.zip` | 1.0.2.1 | `3edd84a8d0c187180c3462f9055c20d1e7385566dbb0a27913f5e426b8a1d217` |
| `FS22_EnhancedAnimalSystem.zip` | 2.2.1.2 | `cde3e5b686ea2b758e1b317fa668e83f9855a5194afdf99cc346c8be8b428869` |

From this mod directory, set `inputs`, `work`, and `shape_tools` to your private archive directory, build directory, and shape tool checkout. The coat output directory and ZIP filename must be new.

```sh
PYTHONPATH="$shape_tools" python tools/make_black_pied.py \
  "$inputs/FS25_AnimalPackage_vanillaEdition.zip" \
  "$inputs/FS22_EnhancedAnimalSystem.zip" "$work/black-pied"

python tools/build.py "$inputs/FS25_RealisticLivestockRM.zip" \
  "$inputs/FS25_AnimalPackage_vanillaEdition.zip" \
  "$work/FS25_MalePigModelsRLRM.zip" --black-pied-atlases "$work/black-pied"
```

The source folder contains the mod descriptors and build tools. The resulting ZIP contains the root descriptors, generated pig XML, icon, accessory Lua, and required models and textures. Use the original archives for private assembly while asset redistribution permissions are unresolved.

## Candidate verification

Version 0.2.0.2 packages the six external `.i3d.anim` files referenced by the moving rigs. It also includes the three locomotion animation XML files restored in 0.2.0.1. All 132 local file references resolved in the packaged XML and I3D files, and the animation binaries match the donor archive byte for byte.

The staged ZIP passed CRC, model index, and local I3D reference checks. All 18 breed, sex, and age assignments fit in 17 pig model slots. The comparison with RLRM verified the stock row settings, state timers, sounds, and saved coat counts for those assignments. All 16 packaged shape files match their input archives byte for byte. The Black Pied diffuse atlases retain the donor alpha channel and the six occupied texture tiles. Blender previews confirmed that both coats map onto the juvenile, sow, and boar meshes.

Two assembly runs using the same inputs produced a byte-identical `FS25_MalePigModelsRLRM.zip` of 58,341,913 bytes. SHA-256 `5d12a3448f03fc8adba0c896c64b8643b336e64c7704cf72bb7ba93ce9eb94e4`.

## In-game check

Install the built ZIP alongside RLRM on a copy of a save. Enable the pack in the mod list. Check both sexes of each breed, all three visual ages, both Black Pied coats, movement, tags, monitors, and save/reload. Removing the pack from a copy should restore the RLRM visuals for the same subtype and saved coat choice. Multiplayer and use in the FS25 engine are pending verification.
