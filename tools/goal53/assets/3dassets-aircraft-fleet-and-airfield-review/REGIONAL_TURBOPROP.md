# CC0 regional turboprop evaluation

- Asset: Regional Turboprop Airliner, Aircraft Fleet and Airfield pack.
- Source listing: https://3dassets.dev/assets/aircraft-fleet-and-airfield-regional-turboprop-357cfb0a
- Direct GLB: https://cdn.3dassets.dev/assets/32586/v1/model.glb
- License: CC0 1.0 Universal; publisher metadata records no attribution requirement. The pack metadata is retained in `tools/goal53/aircraft-fleet-manifest-temp.json`.
- SHA-256 of downloaded GLB: `467237DE973CEC4862DCFE5DDC07A645E25B1A26D485CF7C6A8FBDE29D642F16`.
- Publisher metadata: 76,212 triangles, 32 meshes, 10 color materials, 27.16 x 26.90 x 6.92 m, with named animation clips for doors, propellers, control surfaces, and landing gear. The publisher reports AI generation (Claude Opus 5); this is disclosed as provenance, not treated as a quality guarantee.
- Blender 5.2.3 review: `evidence/goal53/candidates/cc0-regional-turboprop-airliner-review.png`; measured dimensions match the publisher data. The review is candidate evidence only, not Unreal runtime proof.
- Reproducible FBX flattening: `tools/goal53/convert_cc0_regional_turboprop_to_fbx.py`; output is an ignored build intermediate at `Intermediate/goal53-static-fbx/regional-turboprop-airliner.fbx`.
- The viewer may select this mesh as a non-authoritative synthetic-airport visual variant. The simulator snapshot remains the sole source of aircraft identity, position, heading, state, and movement; no aircraft type is inferred into simulator data.

- Runtime status: imported through FBX as a static mesh with two reduced LODs and captured in the packaged Win64 Development runtime as the synthetic AX101 visual variant. See `evidence/goal53/runtime/goal53-regional-turboprop-active-20261116-capture-index.json` and the adjacent evaluation JSON. The package views show the variant, but the overall visual and 45 FPS acceptance gates still fail.
