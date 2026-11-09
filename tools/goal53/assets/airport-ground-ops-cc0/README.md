# Airport Terminal and Ground Operations CC0 models

Source pack: https://3dassets.dev/packs/airport-terminal-and-ground-operations
License: CC0 1.0 Universal, https://creativecommons.org/publicdomain/zero/1.0/
Pack manifest: https://3dassets.dev/api/v1/packs/airport-terminal-and-ground-operations

The source catalog describes 62 self-contained GLB assets in metre units with +Y up. It states that its assets are CC0, require no attribution, and may be used commercially, modified, and redistributed. The source pack marks all models as made with Claude Fable 5.1. Per-asset provenance and SHA-256 hashes are in `provenance.json`.

## Evaluated and integrated

- Baggage Tug (1,016 triangles; 1.76 × 2.36 × 3.14 m). Distinct baggage-tractor silhouette with canopy, seat, beacon, wheels, tow hitch, and named steering/wheel nodes. Imported as a static mesh for viewer presentation; the simulator remains authoritative for entity identity, position, heading, and service state.
- Baggage Cart (948 triangles; 2.50 × 2.02 × 3.07 m per imported static-mesh bounds). Curtain-sided cart with roof, turntable, four wheels, and drawbar. The viewer attaches three static cart instances to the simulator-driven baggage tug; these are presentation meshes, with no collision or cart simulation.

These are low-poly, flat-color models. They improve silhouette and airport-specific detail over the previous placeholder-like GSE, but they do not by themselves meet Goal 53's full production-quality visual gate.
