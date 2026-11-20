"""Create the reproducible CC0 PBR master used by synthetic apron slabs."""
from __future__ import annotations

import unreal
from pathlib import Path

MATERIAL_PATH = "/Game/Goal53/Materials/M_RampLabApronConcretePBR"
macro_source = Path(__file__).resolve().parents[2] / "tools/goal53/assets/pavement/apron_macro/apron_macro_variation.png"
macro_task = unreal.AssetImportTask()
macro_task.set_editor_property("filename", str(macro_source))
macro_task.set_editor_property("destination_path", "/Game/Goal53/Materials/Pavement/apron_macro")
macro_task.set_editor_property("destination_name", "T_ApronMacroVariation")
macro_task.set_editor_property("automated", True)
macro_task.set_editor_property("replace_existing", True)
macro_task.set_editor_property("save", True)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([macro_task])
macro_texture = unreal.EditorAssetLibrary.load_asset(
    "/Game/Goal53/Materials/Pavement/apron_macro/T_ApronMacroVariation")
if not macro_texture:
    raise RuntimeError(f"Could not import project-authored apron macro texture: {macro_source}")
macro_texture.set_editor_property("srgb", False)
unreal.EditorAssetLibrary.save_asset("/Game/Goal53/Materials/Pavement/apron_macro/T_ApronMacroVariation", only_if_is_dirty=False)
original_pbr_root = Path(__file__).resolve().parents[2] / "tools/goal53/assets/pavement/original-ramp-lab-concrete"
original_pbr_textures = {
    "SurfaceNormal": (original_pbr_root / "normal.png", "T_RampLabConcreteNormal",
                      unreal.TextureCompressionSettings.TC_NORMALMAP, False),
    "SurfaceRoughnessTexture": (original_pbr_root / "roughness.png", "T_RampLabConcreteRoughness",
                                unreal.TextureCompressionSettings.TC_GRAYSCALE, False),
}
texture_root = "/Game/Goal53/Materials/Pavement/original-ramp-lab-concrete"
for parameter, (source, asset_name, compression, srgb) in original_pbr_textures.items():
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", texture_root)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(f"{texture_root}/{asset_name}")
    if not texture:
        raise RuntimeError(f"Could not import project-authored PBR map: {source}")
    texture.set_editor_property("srgb", srgb)
    texture.set_editor_property("compression_settings", compression)
    unreal.EditorAssetLibrary.save_asset(f"{texture_root}/{asset_name}", only_if_is_dirty=False)

textures = {
    "SurfaceTexture": unreal.EditorAssetLibrary.load_asset(
        f"{texture_root}/T_RampLabConcreteAlbedo"),
    "SurfaceNormal": unreal.EditorAssetLibrary.load_asset(
        f"{texture_root}/T_RampLabConcreteNormal"),
    "SurfaceRoughnessTexture": unreal.EditorAssetLibrary.load_asset(
        f"{texture_root}/T_RampLabConcreteRoughness"),
}
if any(texture is None for texture in textures.values()):
    raise RuntimeError("Missing project-authored apron concrete albedo/normal/roughness texture")

if unreal.EditorAssetLibrary.does_asset_exist(MATERIAL_PATH):
    if not unreal.EditorAssetLibrary.delete_asset(MATERIAL_PATH):
        raise RuntimeError(f"Could not replace generated material: {MATERIAL_PATH}")
material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    "M_RampLabApronConcretePBR", "/Game/Goal53/Materials",
    unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError("Could not create the apron PBR material")

def expression(kind, x, y):
    node = unreal.MaterialEditingLibrary.create_material_expression(material, kind, x, y)
    if not node:
        raise RuntimeError(f"Could not create material expression: {kind.__name__}")
    return node

world_position = expression(unreal.MaterialExpressionWorldPosition, -1220, 0)
world_position_xy = expression(unreal.MaterialExpressionComponentMask, -1020, 0)
world_position_xy.set_editor_property("r", True)
world_position_xy.set_editor_property("g", True)
world_position_xy.set_editor_property("b", False)
world_position_xy.set_editor_property("a", False)
unreal.MaterialEditingLibrary.connect_material_expressions(world_position, "", world_position_xy, "Input")
world_uv_scale = expression(unreal.MaterialExpressionScalarParameter, -1020, 180)
world_uv_scale.set_editor_property("parameter_name", "WorldUvPerCentimeter")
world_uv_scale.set_editor_property("default_value", 0.0012)
world_uv = expression(unreal.MaterialExpressionMultiply, -800, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(world_position_xy, "", world_uv, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(world_uv_scale, "", world_uv, "B")
albedo = expression(unreal.MaterialExpressionTextureSampleParameter2D, -760, 0)
albedo.set_editor_property("parameter_name", "SurfaceTexture")
albedo.set_editor_property("texture", textures["SurfaceTexture"])
unreal.MaterialEditingLibrary.connect_material_expressions(world_uv, "", albedo, "Coordinates")
tint = expression(unreal.MaterialExpressionVectorParameter, -760, 250)
tint.set_editor_property("parameter_name", "ColorTint")
tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
color = expression(unreal.MaterialExpressionMultiply, -500, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(albedo, "RGB", color, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(tint, "", color, "B")
flat = expression(unreal.MaterialExpressionVectorParameter, -500, 260)
flat.set_editor_property("parameter_name", "SurfaceFlatColor")
flat.set_editor_property("default_value", unreal.LinearColor(0.43, 0.44, 0.45, 1.0))
strength = expression(unreal.MaterialExpressionScalarParameter, -500, 480)
strength.set_editor_property("parameter_name", "SurfaceTextureStrength")
strength.set_editor_property("default_value", 0.12)
blend = expression(unreal.MaterialExpressionLinearInterpolate, -220, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(flat, "", blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(color, "", blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(strength, "", blend, "Alpha")
macro_world_scale = expression(unreal.MaterialExpressionScalarParameter, -1000, 320)
macro_world_scale.set_editor_property("parameter_name", "ApronMacroWorldUvPerCentimeter")
macro_world_scale.set_editor_property("default_value", 1.0 / 204800.0)
macro_world = expression(unreal.MaterialExpressionWorldPosition, -1000, 520)
macro_world_xy = expression(unreal.MaterialExpressionComponentMask, -820, 520)
macro_world_xy.set_editor_property("r", True)
macro_world_xy.set_editor_property("g", True)
macro_world_xy.set_editor_property("b", False)
macro_world_xy.set_editor_property("a", False)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_world, "", macro_world_xy, "Input")
macro_uv = expression(unreal.MaterialExpressionMultiply, -760, 340)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_world_xy, "", macro_uv, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(macro_world_scale, "", macro_uv, "B")
macro = expression(unreal.MaterialExpressionTextureSampleParameter2D, -500, 700)
macro.set_editor_property("parameter_name", "ApronMacroVariation")
macro.set_editor_property("texture", macro_texture)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_uv, "", macro, "Coordinates")
macro_center = expression(unreal.MaterialExpressionConstant, -260, 700)
macro_center.set_editor_property("r", 0.5)
macro_delta = expression(unreal.MaterialExpressionSubtract, -40, 620)
unreal.MaterialEditingLibrary.connect_material_expressions(macro, "R", macro_delta, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(macro_center, "", macro_delta, "B")
macro_amplitude = expression(unreal.MaterialExpressionScalarParameter, -40, 820)
macro_amplitude.set_editor_property("parameter_name", "ApronMacroColorAmplitude")
macro_amplitude.set_editor_property("default_value", 1.1)
macro_scaled = expression(unreal.MaterialExpressionMultiply, 180, 650)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_delta, "", macro_scaled, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(macro_amplitude, "", macro_scaled, "B")
macro_one = expression(unreal.MaterialExpressionConstant, 180, 840)
macro_one.set_editor_property("r", 1.0)
macro_multiplier = expression(unreal.MaterialExpressionAdd, 400, 660)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_scaled, "", macro_multiplier, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(macro_one, "", macro_multiplier, "B")
macro_color = expression(unreal.MaterialExpressionMultiply, 620, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(blend, "", macro_color, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(macro_multiplier, "", macro_color, "B")
unreal.MaterialEditingLibrary.connect_material_property(macro_color, "", unreal.MaterialProperty.MP_BASE_COLOR)

normal = expression(unreal.MaterialExpressionTextureSampleParameter2D, -760, 650)
normal.set_editor_property("parameter_name", "SurfaceNormal")
normal.set_editor_property("texture", textures["SurfaceNormal"])
normal.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
unreal.MaterialEditingLibrary.connect_material_expressions(world_uv, "", normal, "Coordinates")
flat_normal = expression(unreal.MaterialExpressionConstant3Vector, -500, 1050)
flat_normal.set_editor_property("constant", unreal.LinearColor(0.5, 0.5, 1.0, 1.0))
normal_strength = expression(unreal.MaterialExpressionScalarParameter, -500, 1250)
normal_strength.set_editor_property("parameter_name", "SurfaceNormalStrength")
normal_strength.set_editor_property("default_value", 0.12)
normal_blend = expression(unreal.MaterialExpressionLinearInterpolate, -220, 1000)
unreal.MaterialEditingLibrary.connect_material_expressions(flat_normal, "", normal_blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(normal, "RGB", normal_blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(normal_strength, "", normal_blend, "Alpha")
unreal.MaterialEditingLibrary.connect_material_property(normal_blend, "", unreal.MaterialProperty.MP_NORMAL)
roughness = expression(unreal.MaterialExpressionTextureSampleParameter2D, -760, 900)
roughness.set_editor_property("parameter_name", "SurfaceRoughnessTexture")
roughness.set_editor_property("texture", textures["SurfaceRoughnessTexture"])
unreal.MaterialEditingLibrary.connect_material_expressions(world_uv, "", roughness, "Coordinates")
roughness_flat = expression(unreal.MaterialExpressionConstant, -500, 1500)
roughness_flat.set_editor_property("r", 0.92)
roughness_strength = expression(unreal.MaterialExpressionScalarParameter, -500, 1700)
roughness_strength.set_editor_property("parameter_name", "SurfaceRoughnessTextureStrength")
roughness_strength.set_editor_property("default_value", 0.12)
roughness_blend = expression(unreal.MaterialExpressionLinearInterpolate, -220, 1450)
unreal.MaterialEditingLibrary.connect_material_expressions(roughness_flat, "", roughness_blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(roughness, "R", roughness_blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(roughness_strength, "", roughness_blend, "Alpha")
unreal.MaterialEditingLibrary.connect_material_property(roughness_blend, "", unreal.MaterialProperty.MP_ROUGHNESS)
unreal.MaterialEditingLibrary.recompile_material(material)
if not unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False):
    raise RuntimeError(f"Could not save apron material: {MATERIAL_PATH}")
unreal.log("GOAL53_APRON_PBR_READY " + str({
    "material": MATERIAL_PATH, "texture_license": "Original RampLab project-authored seamless PBR maps",
    "texture_repeat_m": 8.333,
    "macro_variation": "/Game/Goal53/Materials/Pavement/apron_macro/T_ApronMacroVariation",
    "macro_texture_scale_m": 2048.0,
    "macro_color_amplitude": 1.1,
    "channels": ["base_color", "restrained tangent-space normal", "restrained roughness variation", "macro base-color modulation"],
    "normal_strength_default": 0.12, "roughness_texture_strength_default": 0.12}))
