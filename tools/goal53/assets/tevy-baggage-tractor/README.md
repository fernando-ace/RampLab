# Tevy baggage tractor and cart train

Source: [Tevy Baggage Tractor and Carts](https://tevy.dev/models/baggage-tractor), v1 LOD0 GLB, downloaded directly from `https://tevy.dev/models/baggage-tractor/v1/lod0.glb`.

The publisher labels this model CC0 1.0 Universal. No account, payment, trial, or terms acceptance was used. The model is generic and has no manufacturer branding. The original GLB and the four decoded PNG texture maps are retained here; `provenance.json` pins their SHA-256 hashes.

## Rebuild

1. Run `download_source.ps1` to fetch and hash-check the three pinned original GLBs.
2. For each LOD 0, 1, and 2, decode meshopt/quantization with `npx --yes @gltf-transform/cli dequantize baggage-tractor-train-lodN.glb Intermediate/baggage-tractor-train-lodN-dequantized.glb`.
3. For each LOD, run `python prepare_uncompressed_glb_for_blender.py Intermediate/baggage-tractor-train-lodN-dequantized.glb Intermediate/baggage-tractor-train-lodN-textured-blender.glb PATH_TO_BASISU_EXE`. It uses Basis Universal 1.16.3 to expand KTX2 images while rebuilding a Blender-readable GLB.
4. Run `export_static_parts.py` with Blender 5.2.3 for LOD0 to extract the four independently placed static meshes and source PBR maps. For native Unreal LOD groups, run `export_unreal_lod_groups.py`; it joins the same named parts at their original pivots per LOD, normalizes material-slot names across levels, and writes one FBX LODGroup per vehicle/cart.
5. Run `tools/goal53/import_public_airfield_assets.py` with `-Goal53Assets=TevyBaggageTractor,TevyBaggageCart1,TevyBaggageCart2,TevyBaggageCart3` in Unreal's Python Script commandlet. It imports each FBX as a static mesh with three source LODs, explicitly imports textures, and binds project PBR materials. The FBX SDK translator does not recover Blender's extensionless embedded-PNG references, so maps are imported separately.

Each imported asset is one static mesh per tractor or cart. The source wheel, fitting, drawbar, and cart-pivot transforms are baked into each mesh's local frame; the four carts remain independently positioned and heading-driven by the viewer. Wheels and other sub-parts are not individually animated. The Unreal viewer selects this set only for synthetic Demo Airport baggage vehicles; placement, heading, and articulation sample deterministic C++ simulator snapshots/path history. It adds no simulator-side operational decisions or movement authority. KAUO remains `DATA_BLOCKED`.

Unreal import evidence is recorded in `evidence/goal53/runtime/goal53-tevy-gse-lod-groups-import-20261128.log`; it reports three LODs for each of the four meshes and stable nine/six material-slot sets. The source LOD triangle counts are documented in `provenance.json`. This asset is an incremental baggage-equipment improvement, not evidence that the Goal 53 visual or performance acceptance gates pass. See the Goal 53 report and packaged-runtime evidence for disposition.
