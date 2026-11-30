# Pig feed mixing station

Detailed visual model by **Lemmiwinkzzzz** for FS25. The front mixer follows the green, straight-sided tub of Alexander_Tarasenko’s original mod. The loader tips into the open tub, and the trailer enters the bay on the left.

![The detailed station seen from the loader side](installation.jpg)

[Open the model asset download](PigFeedStation_Model.zip) · [View the GLB file](station.glb) · [Compare the two proposals](comparison.jpg)

### Equipment

The three mixer screws have formed flights, replaceable lower scraper shoes and polished contact edges. Segmented liners protect the lower walls. The controls sit on the right end where the loader can approach along the full front edge. A geared drive and a short return elbow sit above the rear rim. The open tub and stationary drive draw on the SILOKING StaticLine family. [SILOKING stationary mixers](https://www.siloking.com/en/product-lines/staticline)

![Looking into the mixer from the loader side](mixer.jpg)

The elevator has a rounded split head, an external geared motor, bolted trunk sections and screw take-ups at the boot. The distribution pipes leave behind the grated landing so a person can reach the head. The finished-feed gate uses a shaft running back to a handwheel on the outside of the left post. Brackets take its weight into the gantry. The flexible sleeve ends 4.70 m above the trailer lane. [GSI bucket elevators](https://www.grainsystems.com/na/en/products/material-handling/bucket-elevators/gsi-bucket-elevators/) · [Grain Belt elevator construction and options](https://grainbeltsupply.com/bucket-elevators.php) · [FCS overhead feed bin and gate](https://fcsmfg.com/product/advantage-overhead-feeds-bin/)

![Mechanism details at the elevator head and trailer spout](mechanisms.jpg)

The ingredient store has formed sheet panels, bolted stays, inspection covers, a displacement-air vent and a roof hatch reached from a short walkway. The external ladder and cage bring the equipment width to approximately 18.2 m. The equipment is approximately 9.6 m deep and 16.0 m tall above the apron.

![End-mounted control panel and the ingredient store roof access](maintenance.jpg)

### Geometry and materials

| Asset | Visible triangles |
| --- | ---: |
| Playable v1.5.3.0, nearest LOD | 35,809 |
| Previous straight-sided proposal | 6,302 |
| Detailed station, nearest LOD | 30,392 |
| Detailed station, distant LOD | 12,780 |

The playable count comes from the v1.5.3.0 ZIP. It includes each visible instance, decal geometry and both silos at their nearest LOD. The detailed-station count includes the concrete apron and lane markings. The native asset switches to the lower-detail model at 75 m. At that distance the screw flights simplify and the grated decks use solid silhouettes. Each screw has its own pivot.

The placeable uses one shared opaque material. The **2,048 × 2,048** colour, tangent-space normal and specular atlases provide green enamel, galvanized sheet, cast metal, exposed wear steel, concrete and rubber. The green coating has low metalness. The zinc and uncovered screw edges reflect as metal. Smoothness is stored in red, ambient occlusion in green and metalness in blue in the native specular map. Colour uses sRGB. Normal and mask data use linear sampling. The native diffuse and specular maps use BC1, and the three-channel normal uses BC7. All have mipmaps through 1 × 1. [GIANTS FS25 Building Shader tutorial](https://gdn.giants-software.com/videoTutorials2.php?LANGUAGE=en&c=14&p=0&s=1) · [GIANTS engine developer’s atlas and compression notes](https://forum.giants-software.com/viewtopic.php?p=1404628) · [Building specular channel layout](https://gdn.giants-software.com/thread.php?categoryId=4&threadId=11020)

The I3D references the FS25 building shader and includes tangents and a second UV set on both LODs. The 256 × 256 building mask stores local ray-sampled occlusion and a light dirt gradient. Upper exposed faces and sheltered machinery use separate snow coordinates. The GLB embeds its own colour, normal, roughness/metalness and occlusion textures for viewing outside GIANTS Editor.

### Files and verification

Extract the model ZIP and open **PigFeedStation.i3d** with GIANTS Editor 10 configured for FS25. Keep its shapes file and textures folder beside it. This is a visual asset for design review. The playable v1.5.3.0 release remains available separately. [Playable baseline](https://github.com/Lemmiwinkzzzz/FS25_PigMixerUABaseGameBalancedRecipe/tree/fallback-before-redesign-1.5.3.0)

The Khronos glTF Validator reported zero errors or warnings. The near geometry in the GLB and native shapes was checked for matching positions and triangle indices. Both native LODs, screw pivots, material paths, UVs, tangents, texture dimensions and mip chains were verified from the exported files. The gallery uses Blender renders of the GLB. The lighting, seasonal shader response and LOD transition still need a visual check in GIANTS Editor and FS25.
