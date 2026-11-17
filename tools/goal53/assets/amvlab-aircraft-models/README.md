# AMVLab logo-free A320 asset

- Upstream collection: https://github.com/amvlab/aircraft-models
- Source file: `A320_nologo.glb`, downloaded from the public repository without account interaction.
- License: Creative Commons Attribution 4.0 International; see `LICENSE`.
- Required credit: **A320_nologo by amvlab**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), source [amvlab/aircraft-models](https://github.com/amvlab/aircraft-models). Changes: axis/origin normalized, helper cube removed, source livery texture extracted, and detailed landing gear from 3DAssets.dev's CC0 narrow-body aircraft incorporated.
- SHA-256: `08CC60CAAFE3D0937F3E12E72C28BCB96DFDB39763AC124BCD4DA8ADAEA11AB9`.
- The added gear comes from `tools/goal53/assets/3dassets-narrow-body-twinjet-airliner.glb` (CC0 1.0; SHA-256 `851AD9ABD103B77EA9FA8F0D0BE9B21403C00C9966DB8EC7C8EFE0FC2275A929`).
- Blender 5.2.3 produced an Unreal static FBX with a ground pivot and embedded livery image. The FBX is a build intermediate; generated Unreal assets preserve the source livery as a separate material and texture.
- Two unbranded texture-only liveries are derived reproducibly from the same source texture by `tools/goal53/generate_aircraft_livery_variants.py`. They retain the source geometry and surface detail, recolor only the cyan/navy paint, and remain CC BY 4.0 adaptations. Their palette, source hash, and output hashes are in `tools/goal53/assets/amvlab-aircraft-models/liveries/provenance.json`; `tools/goal53/import_aircraft_livery_variants.py` imports the PNGs and builds the matching Unreal materials.
- Source render and import/build evidence: `evidence/goal53/amvlab-a320-asset-review.json`, `evidence/goal53/candidates/amvlab-a320-cc0-gear-fbx-review.png`, and `evidence/goal53/import-amvlab-a320-cc0-gear-final.log`.
