# Goldhofer pushback tug source review

This is a public FlightGear model reviewed as a possible visual-only tug asset for Goal 53.

- Upstream source: [FGDATA/fgdata](https://github.com/FGDATA/fgdata/tree/e41d83b90f80b88b28a2027aa9caa6e02ae0d64a/Models/Airport/Pushback)
- Source revision: `e41d83b90f80b88b28a2027aa9caa6e02ae0d64a`
- Upstream license: GPL-2.0; the upstream `COPYING` text is retained beside the files.
- Model attribution from `Goldhofert.xml`: “Trucks models and artworks courtesy of XPGoodWay Team”.
- The direct mesh is 21,932 triangles after triangulation and has bounds of approximately 9.092 x 3.567 x 2.294 m.
- Blender 5.2.3 converted the AC3D mesh and texture to `Goldhofert.glb` for the review render.
- A second Blender 5.2.3 conversion produces `Goldhofert-static.fbx` for Unreal's static-mesh importer. The FBX SHA-256 is `F8A6C21D6A94820BF08CBC855C97DB936C073C61C4DD461D529BCDE84FAC1701`; the imported Unreal mesh half-extents are 454.6 x 114.7 x 178.4 cm.
- The FlightGear XML's separate animated warning-light submodels are retained as source files but are not part of this static GLB conversion.
- A viewer-only static placement is captured in `evidence/goal53/after/goal53-gpl2-upright-final2-gse-focused.png`. It does not create a simulator vehicle or replace the baggage tractor/cart train; the wider Goal 53 visual gate remains unmet.

Do not remove the source, attribution, or GPL-2.0 notice if the converted mesh is carried into Unreal. The model is appropriate only as parked/visual tug dressing unless a simulator-authoritative entity mapping is separately established. It is not a baggage tractor or cart train.\n