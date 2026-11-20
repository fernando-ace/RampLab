"""Import only the generated slate A320 livery without rewriting other variants."""
from __future__ import annotations

import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries/T_AmvlabA320Livery_Slate.png"
DESTINATION = "/Game/Goal53/Aircraft"
TEXTURE_NAME = "T_AmvlabA320Livery_Slate"
MATERIAL_NAME = "M_AmvlabA320Livery_Slate"

task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", DESTINATION)
task.set_editor_property("destination_name", TEXTURE_NAME)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(f"{DESTINATION}/{TEXTURE_NAME}")
if not texture:
    raise RuntimeError(f"Failed to import {SOURCE}")

material_path = f"{DESTINATION}/{MATERIAL_NAME}"
if unreal.EditorAssetLibrary.does_asset_exist(material_path):
    if not unreal.EditorAssetLibrary.delete_asset(material_path):
        raise RuntimeError(f"Failed to replace {material_path}")
material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    MATERIAL_NAME, DESTINATION, unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError(f"Could not create {material_path}")
sample = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionTextureSample, -360, 0)
sample.set_editor_property("texture", texture)
if not unreal.MaterialEditingLibrary.connect_material_property(
    sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR):
    raise RuntimeError(f"Could not connect base color for {material_path}")
roughness = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionConstant, -360, 180)
roughness.set_editor_property("r", 0.34)
if not unreal.MaterialEditingLibrary.connect_material_property(
    roughness, "", unreal.MaterialProperty.MP_ROUGHNESS):
    raise RuntimeError(f"Could not connect roughness for {material_path}")
errors = unreal.MaterialEditingLibrary.recompile_material(material)
if errors:
    raise RuntimeError("Slate livery compile failed: " + "; ".join(map(str, errors)))
if not unreal.EditorAssetLibrary.save_asset(material_path, only_if_is_dirty=False):
    raise RuntimeError(f"Could not save {material_path}")

unreal.log("GOAL53_AIRCRAFT_LIVERY_IMPORTED " + json.dumps({
    "variant": "slate",
    "texture": texture.get_path_name(),
    "material": material_path,
    "roughness": 0.34,
}))
