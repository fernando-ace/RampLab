# FlightGear Boeing 777 baggage cart train

- Upstream: https://github.com/franck-vmd/Boeing-777-Flightgear
- Source revision: `cfa61378d1210a33e0520d4459d0baf1cf1511f5`
- Upstream path: `777-VMD/Models/Ground/Services/Baggage/cargo_ramp_1.ac` and its accompanying XML and texture files
- License: GNU GPL version 2.0; see the retained `LICENSE` file.
- Contributors: see the retained upstream `AUTHORS` file.
- Whitespace normalization: trailing whitespace and excess final blank lines were removed from `AUTHORS` and `cargo_ramp_1.xml` only; original and normalized hashes are recorded in the provenance JSON.
- Selection: baggage-trailer objects named `bagagge*` extracted from the full animated service assembly; tractor and unrelated cargo-ramp objects are excluded.
- Conversion: AC3D extraction exported to GLB, reimported through Blender's glTF importer to apply the source axis metadata, centered at the ground-level footprint, then exported as a textured static FBX; texture assignments follow the upstream `cargo_ramp_1.xml` material animations. Source geometry and texture pixels are retained. Unreal's packaged orientation still needs visual verification.
- Use: parked, non-colliding viewer scenery only. The simulator remains authoritative for actual baggage service state, entities, positions, routes, and events.
- Limitations: this is a seven-cart baggage dolly train, not a complete tractor-and-train set. The matching upstream tractor is visibly low-detail, so it is not included in this asset.
