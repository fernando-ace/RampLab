# CC0 aircraft presentation variants

This set uses three publicly downloadable meshes from the 3DAssets.dev **Aircraft Fleet and Airfield** pack. The publisher marks the pack CC0 1.0 Universal and states attribution is not required. The source models are explicitly disclosed as AI-generated in the publisher metadata; this provenance does not imply production quality. Evaluate them against the packaged runtime before retaining them in a final build.

| Source asset | Project static mesh | Publisher triangles | Material slots | License |
|---|---|---:|---:|---|
| Twin Turboprop Commuter | `SM_CC0TwinTurbopropCommuter` | 46,346 | 11 | CC0 1.0 |
| Regional Jet Airliner | `SM_CC0RegionalJetAirliner` | 66,904 | 10 | CC0 1.0 |
| Midsize Business Jet | `SM_CC0MidsizeBusinessJet` | 52,392 | 11 | CC0 1.0 |

Publisher listing: <https://3dassets.dev/packs/aircraft-fleet-and-airfield>.

The assets were fetched directly from the publisher's public CDN without an account. `download_assets.py` verifies each pinned SHA-256 before writing. `provenance.json` records the source pages, exact CDN URLs, CC0 license metadata, model statistics, AI-generation disclosure, source hashes, and conversion hashes.

`tools/goal53/convert_cc0_aircraft_visual_variants_to_fbx.py` flattens each rigid multi-mesh GLB into one static FBX mesh, preserves the source color-material slots, and generates 35% / 12% triangle LODs. No skeletal hierarchy or animation is imported. `tools/goal53/import_public_airfield_assets.py` imports the FBX variants as static meshes with those source LODs.

The synthetic Demo Airport has no authoritative aircraft-type field. Any use of these meshes is a deterministic presentation variant selected by stable simulator entity ID only; it does not infer or add aircraft type, alter simulator decisions, or change the authoritative snapshot position, heading, state, or movement. If close-view runtime inspection shows the simplified geometry weakens the aircraft visual gate, do not retain a variant merely to increase silhouette count.
