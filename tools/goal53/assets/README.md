# Goal 53 external asset source

- Asset: Narrow Body Twinjet Airliner, Aircraft Fleet and Airfield pack, 3DAssets.dev.
- Direct model: https://cdn.3dassets.dev/assets/32591/v1/model.glb
- Source listing: https://3dassets.dev/assets/narrow-body-twinjet-airliner-aircraft-fleet-and-airfield
- License: CC0 1.0 Universal, as stated by the publisher.
- Publisher-reported geometry: 68,780 triangles; dimensions 34.561 m x 10.123 m x 39.386 m.
- AI disclosure: publisher reports AI used in all pack files (Claude Opus 5).
- SHA-256: 851AD9ABD103B77EA9FA8F0D0BE9B21403C00C9966DB8EC7C8EFE0FC2275A929
- This generic model has no manufacturer or airline identity. It has not been imported into RampLabViewer or accepted as clearing the visual gate.
- Asset: Airport Terminal, Innerscene 3D Parts Library.
- Source listing: https://www.innerscene.com/tools/library/3d-parts/airport-terminal-dac2ab00
- Source download: https://files.innerscene.com/library/airport-terminal-dac2ab00/d22cf33afb433ed6a155/airport-terminal.glb
- License: the source page states CC0 / public domain, commercial use allowed, no attribution.
- Publisher-measured dimensions: 128.0 x 114.7 x 25.1 m; terminal hall, glazed facade, curved roof, and three passenger boarding bridges.
- Blender inspection: 18 mesh objects; observed full-model bounds match the published dimensions.
- SHA-256: B30A9C4499AF68E317A79D390E5D3747AA76E318D2389E0076416B2530CE7D80
- The candidate preview is `evidence/goal53/candidates/innerscene-terminal-preview.png`; it is a Blender render, not target-project or runtime evidence. This candidate does not include the wider airport prop/foliage environment and has not been integrated into RampLabViewer.
- Asset: Aviation Fuel Bowser, Aircraft Fleet and Airfield pack, 3DAssets.dev.
- Direct model: https://cdn.3dassets.dev/assets/32825/v1/model.glb
- Source listing: https://3dassets.dev/assets/aircraft-fleet-and-airfield-fuel-bowser-c6655fc8
- License: CC0 1.0 Universal, no account or license acceptance required.
- Publisher reports 5,730 triangles, 9 materials, 2.57 x 2.425 x 6.201 m, no texture maps, and AI generation with Claude Opus 5.
- SHA-256: D9EA120F55B31E1D56F52FB0178F3F8D295E8EF7A7BEFABB4492B4A8E3890637
- Rejected for Goal 53 GSE quality after Blender review; preview at `evidence/goal53/candidates/aviation-fuel-bowser-rejected.png`. Do not confuse this with target-runtime evidence.
- Candidate: Regional Jet Airliner (Vehicle Collection HD: Cars, Planes and Boats), 3DAssets.dev. Direct source: `https://cdn.3dassets.dev/assets/18702/v1/model.glb`; listing: `https://3dassets.dev/assets/transport-collection-hd-regional-airliner-835b9681`; CC0 1.0. SHA-256: `AB646AFEE822F10CB09FC9275AFCEA3C8AE133BC2BE694F053DDDC465BAF32B8`. Blender measured 11,528 triangles and 22.87 × 26.73 × 6.69 m. Review image: `evidence/goal53/candidates/cc0-new-regional-airliner.png`. Rejected for integration because it is less detailed than the 68,780-triangle airliner already in the packaged scene and does not improve its close presentation.
- Candidate: Business Jet, Innerscene 3D Parts Library. Direct source: `https://files.innerscene.com/library/business-jet-c2aaa000/ab1ae44f50bd8c2588dc/business-jet.glb`; listing: `https://www.innerscene.com/tools/library/3d-parts/business-jet-c2aaa000`; original CC0. SHA-256: `34615D7D44BC4679A847985BAF5B96F17B06F55E6665337675BD7D0B7DC3C034`. Blender measured 72,612 triangles, 12 mesh objects, and 21.05 × 20.75 × 5.66 m. Review image: `evidence/goal53/candidates/cc0-innerscene-business-jet.png`. It is a coherent generic business jet, but its 20.75 m fuselage is substantially shorter than the simulator's already integrated regional airliner, and it does not supply the missing airfield/GSE set; retained as an evaluated alternative, not imported.
- The 3,898-triangle CC0 Aircraft Tug With Tow Bar (3DAssets.dev) was fetched again during the resumed search. Its SHA-256 exactly matches the already-acquired `tools/goal53/assets/3dassets-airfield/aircraft-tug-with-tow-bar.glb`, so the duplicate was removed and no new asset was added. Its existing flat-color review remains applicable.
- Candidate only, not downloaded: Rikhi Studio's [Airport Ground Support Equipment - 30 Vehicles & Props](https://www.fab.com/listings/d0d64637-7511-4e6b-be1d-0d448491a918). License selection required; AI-assisted, no rating shown. Details are recorded in the manifest.
- Candidate only, not downloaded: AIPRINTGEN's [Airport Baggage Tug](https://aiprintgen.com/3d-models/realistic-airport-baggage-tug-3d-model-03f628). Usage terms and technical facts are unverified; full quality requires registration and one credit.

- AMVLab logo-free A320: CC BY 4.0 asset source and attribution are retained in `tools/goal53/assets/amvlab-aircraft-models/`. The model is combined with detailed landing gear from the existing CC0 airliner; review measurements, source hashes and import evidence are in `evidence/goal53/amvlab-a320-asset-review.json`. A packaged capture is required before judging whether this variant improves Goal 53.

- Candidate: Airport Terminal, Grab3D Cozy Buildings Kit. Listing and direct download: `https://grab3d.com/models/buildings/airport-terminal/` and `https://grab3d.com/dl/airport-terminal/airport-terminal.glb`. The listing states CC0 1.0, no login, 11,268 triangles, 2K base color/roughness/metallic/normal maps, dimensions 39.90 × 33.18 × 27.20 m, and includes terminal, control tower, and jet bridge. Download SHA-256: `56F6CC1B1500A4FA8F4ADECD78DBA81B6A9C2B245AA958267726E2BC5EDDB025`; source retained under `tools/goal53/assets/grab3d-airport-terminal-review/`. Focused Blender inspection/render is `evidence/goal53/asset-research-review/grab3d-airport-terminal-review.png` with metrics in the matching JSON. Rejected for integration: the stylized color bands and simplified form do not fit the existing grounded airport architecture and would add another competing art direction. This is candidate-render evidence only, not packaged-runtime proof.

- Candidate set: Polyfork [Airport kit](https://polyfork.dev/kit/airport-43b137), public catalog API checked 2026-11-12. It is filling up (31/101 planned parts published); individual free GLBs are directly downloadable without an account, while the whole-kit ZIP requires a free account. The publisher states commercial use and CC BY 4.0 for redistribution of mesh files with attribution. Current parts include airport props, signs/lights, aircraft, and a 2,510-triangle [Container Dolly](https://polyfork.dev/asset/container-dolly-0e4b32), but no baggage tractor, tug, baggage-cart train, terminal, or hangar. The dolly was directly downloaded and rendered; source, attribution, dimensions, and SHA-256 are in `evidence/goal53/asset-research-review/polyfork-container-dolly-review.json`; render is the matching PNG. It is a flat-bed ULD dolly with side guides and modest low-poly detail, not a luggage-cart train. Rejected for replacing the active GSE set; no paid HD edition or account-only kit contents were used. The compact live catalog review is `evidence/goal53/polyfork-airport-kit-public-review.json`.
