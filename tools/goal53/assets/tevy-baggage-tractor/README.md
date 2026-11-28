# Tevy baggage tractor and cart train

Source: [Tevy Baggage Tractor and Carts](https://tevy.dev/models/baggage-tractor), v1 LOD0 GLB, downloaded directly from `https://tevy.dev/models/baggage-tractor/v1/lod0.glb`.

The publisher labels this model CC0 1.0 Universal. No account, payment, trial, or terms acceptance was used. The model is generic and has no manufacturer branding. The original GLB and the four decoded PNG texture maps are retained here; `provenance.json` pins their SHA-256 hashes.

## Rebuild

1. Run `download_source.ps1` to fetch and hash-check the exact original GLB.
2. Decode meshopt/quantization with `npx --yes @gltf-transform/cli dequantize baggage-tractor-train-lod0.glb Intermediate/baggage-tractor-train-lod0-dequantized.glb`.
3. Use Basis Universal 1.16.3 `basisu.exe` to unpack the three source KTX2 images to the ETC1 RGB base mip as PNG. Run `python prepare_uncompressed_glb_for_blender.py Intermediate/baggage-tractor-train-lod0-dequantized.glb Intermediate/baggage-tractor-train-textured-blender.glb PATH_TO_BASISU_EXE` to reconstruct a Blender-readable GLB while retaining PBR images.
4. Run `export_static_parts.py` with Blender 5.2.3. It bakes the named tractor/cart pivots into four independent FBX static meshes, rotates local forward to Unreal +X, and copies decoded base color, normal, roughness, and tire maps into `textures/`.
5. Run `tools/goal53/import_public_airfield_assets.py` with `-Goal53Assets=TevyBaggageTractor,TevyBaggageCart1,TevyBaggageCart2,TevyBaggageCart3` in Unreal Editor's Python commandlet. It explicitly imports textures and binds PBR material slots because the FBX SDK translator does not recover Blender's extensionless embedded-PNG references.

Meshes retain the source's named wheels, fittings, drawbars, and cart pivots as separated static components per vehicle. The Unreal viewer selects this set only for synthetic Demo Airport baggage vehicles; placement, heading, and articulation sample deterministic C++ simulator snapshots/path history. It adds no simulator-side operational decisions or movement authority. KAUO remains `DATA_BLOCKED`.

This asset is an incremental baggage-equipment improvement, not evidence that the Goal 53 visual or performance acceptance gates pass. See the Goal 53 report and packaged-runtime evidence for disposition.
