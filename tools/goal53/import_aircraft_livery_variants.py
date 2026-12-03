"""Import generated A320 livery textures and create their Unreal materials."""
from __future__ import annotations

import json
from pathlib import Path

import unreal


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries"
DESTINATION = "/Game/Goal53/Aircraft"
VARIANTS = (
    ("Amber", "T_AmvlabA320Livery_Amber.png"),
    ("Forest", "T_AmvlabA320Livery_Forest.png"),
)


def import_texture(filename: str, asset_name: str):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(SOURCE_DIR / filename))
    task.set_editor_property("destination_path", DESTINATION)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset = unreal.EditorAssetLibrary.load_asset(f"{DESTINATION}/{asset_name}")
    if not asset:
        raise RuntimeError(f"Failed to import {filename}")
    return asset


def build_material(variant: str, texture):
    asset_name = f"M_AmvlabA320Livery_{variant}"
    asset_path = f"{DESTINATION}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        if not unreal.EditorAssetLibrary.delete_asset(asset_path):
            raise RuntimeError(f"Failed to replace generated material {asset_path}")
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, DESTINATION, unreal.Material, unreal.MaterialFactoryNew()
    )
    if not material:
        raise RuntimeError(f"Could not create {asset_path}")
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -360, 0
    )
    sample.set_editor_property("texture", texture)
    if not unreal.MaterialEditingLibrary.connect_material_property(
        sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR
    ):
        raise RuntimeError(f"Could not connect base color for {asset_path}")
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -360, 180
    )
    roughness.set_editor_property("r", 0.43)
    if not unreal.MaterialEditingLibrary.connect_material_property(
        roughness, "", unreal.MaterialProperty.MP_ROUGHNESS
    ):
        raise RuntimeError(f"Could not connect roughness for {asset_path}")
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
    return asset_path


results = []
for variant, filename in VARIANTS:
    texture_name = filename.removesuffix(".png")
    texture = import_texture(filename, texture_name)
    material_path = build_material(variant, texture)
    results.append({"variant": variant, "texture": texture.get_path_name(), "material": material_path})

unreal.log("GOAL53_AIRCRAFT_LIVERIES_IMPORTED " + json.dumps(results))
