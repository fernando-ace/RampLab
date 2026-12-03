# Goldhofer pushback tug source review

This is a public FlightGear model reviewed as a possible visual-only tug asset for Goal 53.

- Upstream source: [FGDATA/fgdata](https://github.com/FGDATA/fgdata/tree/e41d83b90f80b88b28a2027aa9caa6e02ae0d64a/Models/Airport/Pushback)
- Source revision: `e41d83b90f80b88b28a2027aa9caa6e02ae0d64a`
- Upstream license: GPL-2.0; the upstream `COPYING` text is retained beside the files.
- Model attribution from `Goldhofert.xml`: “Trucks models and artworks courtesy of XPGoodWay Team”.
- The direct mesh is 21,932 triangles after triangulation and has bounds of approximately 9.092 x 3.567 x 2.294 m.
- Blender 5.2.3 converted the AC3D mesh and texture to `Goldhofert.glb` for the review render.
- A second Blender 5.2.3 conversion produces `Goldhofert-static.fbx` for Unreal's static-mesh importer. The FBX SHA-256 is `F8A6C21D6A94820BF08CBC855C97DB936C073C61C4DD461D529BCDE84FAC1701`; the imported Unreal mesh half-extents are 454.6 x 114.7 x 178.4 cm.
- The AC3D model is Y-up. Unreal's FBX static import keeps its source vertical axis on local Y, so the viewer applies a 90-degree roll with a 90-degree yaw and computes the ground offset from the eight transformed mesh-bound corners. The resulting world half-extents are 178.4 x 454.6 x 114.7 cm, and the runtime places the tire contact bounds about 3.8 cm above the synthetic depot surface.
- The FlightGear XML's separate animated warning-light submodels are retained as source files but are not part of this static GLB conversion.
- The correctly oriented packaged static tug is captured in `evidence/goal53/after/goldhofer-yup-adapter-20261118-gse-focused.png`; the complete 12-view package set and hashes are in `evidence/goal53/runtime/goal53-goldhofer-yup-adapter-full-capture-index.json`. The tug remains parked static dressing; it does not create a simulator vehicle or replace the baggage tractor/cart train.

Do not remove the source, attribution, or GPL-2.0 notice if the converted mesh is carried into Unreal. The model is appropriate only as parked/visual tug dressing unless a simulator-authoritative entity mapping is separately established. It is not a baggage tractor or cart train.\n
