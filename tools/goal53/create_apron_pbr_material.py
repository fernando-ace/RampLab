"""Create the reproducible CC0 PBR master used by synthetic apron slabs."""
from __future__ import annotations

import unreal

MATERIAL_PATH = "/Game/Goal53/Materials/M_RampLabApronConcretePBR"
TEXTURE_ROOT = "/Game/Goal53/Materials/Pavement/concrete_floor_01"
TEXTURE_FILES = {
    "SurfaceTexture": ("concrete_floor_01_diff_2k", unreal.MaterialProperty.MP_BASE_COLOR),
    "SurfaceNormal": ("concrete_floor_01_nor_gl_2k", unreal.MaterialProperty.MP_NORMAL),
    "SurfaceRoughnessTexture": ("concrete_floor_01_rough_2k", unreal.MaterialProperty.MP_ROUGHNESS),
}
textures = {}
for parameter, (name, _) in TEXTURE_FILES.items():
    texture = unreal.EditorAssetLibrary.load_asset(f"{TEXTURE_ROOT}/{name}")
    if not texture:
        raise RuntimeError(f"Missing CC0 concrete texture: {TEXTURE_ROOT}/{name}")
    textures[parameter] = texture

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

uv = expression(unreal.MaterialExpressionTextureCoordinate, -1000, 0)
albedo = expression(unreal.MaterialExpressionTextureSampleParameter2D, -760, 0)
albedo.set_editor_property("parameter_name", "SurfaceTexture")
albedo.set_editor_property("texture", textures["SurfaceTexture"])
unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", albedo, "Coordinates")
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
strength.set_editor_property("default_value", 0.28)
blend = expression(unreal.MaterialExpressionLinearInterpolate, -220, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(flat, "", blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(color, "", blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(strength, "", blend, "Alpha")
unreal.MaterialEditingLibrary.connect_material_property(blend, "", unreal.MaterialProperty.MP_BASE_COLOR)

normal = expression(unreal.MaterialExpressionTextureSampleParameter2D, -760, 650)
normal.set_editor_property("parameter_name", "SurfaceNormal")
normal.set_editor_property("texture", textures["SurfaceNormal"])
normal.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", normal, "Coordinates")
unreal.MaterialEditingLibrary.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
roughness = expression(unreal.MaterialExpressionTextureSampleParameter2D, -760, 900)
roughness.set_editor_property("parameter_name", "SurfaceRoughnessTexture")
roughness.set_editor_property("texture", textures["SurfaceRoughnessTexture"])
unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", roughness, "Coordinates")
unreal.MaterialEditingLibrary.connect_material_property(roughness, "R", unreal.MaterialProperty.MP_ROUGHNESS)
unreal.MaterialEditingLibrary.recompile_material(material)
if not unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False):
    raise RuntimeError(f"Could not save apron material: {MATERIAL_PATH}")
unreal.log("GOAL53_APRON_PBR_READY " + str({
    "material": MATERIAL_PATH, "license": "CC0 1.0 Universal", "texture_scale_m": 2.0,
    "channels": ["base_color", "tangent_space_normal", "roughness"]}))
