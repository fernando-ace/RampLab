# Airport Terminal and Ground Operations CC0 models

Source pack: https://3dassets.dev/packs/airport-terminal-and-ground-operations
License: CC0 1.0 Universal, https://creativecommons.org/publicdomain/zero/1.0/
Pack manifest: https://3dassets.dev/api/v1/packs/airport-terminal-and-ground-operations

The public catalog describes 62 individual GLBs in metre units with +Y up. It states that all are CC0, may be commercially used, modified, and redistributed, and do not require attribution. The source pack identifies its models as AI-made with Claude Fable 5.1. Sixteen airport-relevant GLBs were acquired directly from the public CDN; individual URLs and SHA-256 hashes are in `provenance.json`.

## Integrated viewer meshes

- **Baggage Tug**: 1,016 triangles; 1.76 × 2.36 × 3.14 m. It has a canopy, seat, beacon, wheels, tow hitch, and named steering/wheel nodes. Imported as a static mesh. The simulator remains authoritative for entity identity, position, heading, and service state.
- **Baggage Cart**: 948 triangles; about 2.50 × 2.02 × 3.07 m in imported bounds. It has a curtain-sided body, roof, turntable, four wheels, and drawbar. Three static instances follow each simulator-driven baggage tug in the viewer; there is no collision or cart simulation.

## Other downloaded candidates

The source folder also retains an apron bus, a support compound assembly, an air-start unit, catering truck, control tower, fuel bowser, GSE store, hangar frontage, GPU, lavatory/water trucks, passenger stairs, a fence run, and a pushback tug. Representative renders show the airport-specific shapes but a deliberately flat, low-poly palette. They have not been integrated into the scene. The selected baggage meshes improve airport-specific silhouette over the previous placeholder-like GSE, but are not a production realism set and do not pass Goal 53's visual gate alone.
