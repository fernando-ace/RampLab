"""Derive a region-scale synthetic field material for the fixed airport Overview."""
from __future__ import annotations

import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = "/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV5"
DEST = "/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV6"
OUTPUT = ROOT / "tools/goal53/assets/pavement/terrain-fields-v6/unreal-import.json"
TARGET_SCALES = (0.000007, 0.00003)

if unreal.EditorAssetLibrary.does_asset_exist(DEST):
    material = unreal.EditorAssetLibrary.load_asset(DEST)
else:
    material = unreal.EditorAssetLibrary.duplicate_asset(SOURCE, DEST)
if not material:
    raise RuntimeError(f"Unable to load/duplicate terrain material: {DEST}")

noise_nodes = [expression for expression in unreal.MaterialEditingLibrary.get_material_expressions(material)
               if type(expression).__name__ == "MaterialExpressionNoise"]
if len(noise_nodes) != 2:
    raise RuntimeError(f"Expected exactly two broad field-noise nodes, found {len(noise_nodes)}")

old_scales = []
for expression, target_scale in zip(
        sorted(noise_nodes, key=lambda item: float(item.get_editor_property("scale"))), TARGET_SCALES):
    old_scale = float(expression.get_editor_property("scale"))
    known_source_scales = (0.000015, 0.00006)
    if abs(old_scale - target_scale) > 1e-9 and not any(
            abs(old_scale - source_scale) <= 1e-8 for source_scale in known_source_scales):
        raise RuntimeError(f"Unexpected terrain noise scale {old_scale}; refusing to overwrite material tuning")
    old_scales.append(old_scale)
    expression.set_editor_property("scale", target_scale)

errors = unreal.MaterialEditingLibrary.recompile_material(material)
if errors:
    raise RuntimeError("Terrain material compile failed: " + "; ".join(str(item) for item in errors))
if not unreal.EditorAssetLibrary.save_asset(DEST, only_if_is_dirty=False):
    raise RuntimeError(f"Unable to save terrain material: {DEST}")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
result = {
    "source_material": SOURCE,
    "material": DEST,
    "source_field_noise_scales": old_scales,
    "field_noise_scales": list(TARGET_SCALES),
    "field_wavelengths_m": [round(1.0 / value / 100.0, 1) for value in TARGET_SCALES],
    "texture_samples_added": 0,
    "inherited_pbr": "Poly Haven Sparse Grass CC0 base-color, normal and roughness inputs from V5",
    "license": "Existing CC0 material inputs and original RampLab material graph",
    "purpose": "Test more legible regional grass variation at the unchanged fixed Overview distance"
}
OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_TERRAIN_FIELDS_V6_READY " + json.dumps(result))
