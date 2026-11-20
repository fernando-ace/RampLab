"""Import CC0 Poly Haven cladding maps and build an FBO facade material in UE 5.8."""

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-structures/concrete_wall_009"
CONTENT = "/Game/Goal53/Materials/FboFacade"
PROVENANCE = SOURCE / "provenance.json"
MAPS = {
    "BaseColorTexture": ("concrete_wall_009_diff_2k.jpg", True, None,
                         "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/concrete_wall_009/concrete_wall_009_diff_2k.jpg"),
    "NormalTexture": ("concrete_wall_009_nor_gl_2k.jpg", False, unreal.TextureCompressionSettings.TC_NORMALMAP,
                      "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/concrete_wall_009/concrete_wall_009_nor_gl_2k.jpg"),
    "RoughnessTexture": ("concrete_wall_009_rough_2k.jpg", False, unreal.TextureCompressionSettings.TC_MASKS,
                         "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/concrete_wall_009/concrete_wall_009_rough_2k.jpg"),
}


def import_texture(parameter, filename, srgb, compression):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(SOURCE / filename))
    task.set_editor_property("destination_path", CONTENT)
    task.set_editor_property("destination_name", filename.removesuffix(".jpg"))
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    path = f"{CONTENT}/{filename.removesuffix('.jpg')}"
    texture = unreal.EditorAssetLibrary.load_asset(path)
    if not texture:
        raise RuntimeError(f"Failed to import {parameter}: {path}")
    texture.set_editor_property("srgb", srgb)
    if compression is not None:
        texture.set_editor_property("compression_settings", compression)
    unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
    return texture, path


manifest = {
    "asset": "concrete_wall_009",
    "source_page": "https://polyhaven.com/a/concrete_wall_009",
    "api": "https://api.polyhaven.com/files/concrete_wall_009",
    "license": "CC0 1.0 Universal",
    "maps": {},
    "unreal": {},
}
textures = {}
for parameter, (filename, srgb, compression, download_url) in MAPS.items():
    source = SOURCE / filename
    if not source.is_file():
        raise FileNotFoundError(source)
    textures[parameter], asset_path = import_texture(parameter, filename, srgb, compression)
    manifest["maps"][parameter] = {
        "file": str(source.relative_to(ROOT)),
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "download_url": download_url,
        "imported_asset": asset_path,
        "srgb": srgb,
        "compression": str(compression) if compression is not None else "default",
    }

material_path = f"{CONTENT}/M_RampLabFboFacadeConcrete"
if unreal.EditorAssetLibrary.does_asset_exist(material_path):
    if not unreal.EditorAssetLibrary.delete_asset(material_path):
        raise RuntimeError(f"Could not replace generated material: {material_path}")
material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    "M_RampLabFboFacadeConcrete", CONTENT, unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError("Could not create facade material")


def expr(kind, x, y):
    node = unreal.MaterialEditingLibrary.create_material_expression(material, kind, x, y)
    if not node:
        raise RuntimeError(f"Could not create {kind.__name__}")
    return node


uv = expr(unreal.MaterialExpressionTextureCoordinate, -1100, 0)
uv.set_editor_property("coordinate_index", 0)


def sample(parameter, texture, x, y, normal=False):
    node = expr(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    node.set_editor_property("parameter_name", parameter)
    node.set_editor_property("texture", texture)
    if normal:
        node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", node, "Coordinates")
    return node


albedo = sample("BaseColorTexture", textures["BaseColorTexture"], -820, 0)
normal = sample("NormalTexture", textures["NormalTexture"], -820, 450, normal=True)
roughness_tex = sample("RoughnessTexture", textures["RoughnessTexture"], -820, 900)
tint = expr(unreal.MaterialExpressionVectorParameter, -600, 300)
tint.set_editor_property("parameter_name", "FacadeWarmTint")
tint.set_editor_property("default_value", unreal.LinearColor(0.83, 0.80, 0.72, 1.0))
base = expr(unreal.MaterialExpressionMultiply, -250, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(albedo, "RGB", base, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(tint, "", base, "B")
color_strength = expr(unreal.MaterialExpressionScalarParameter, -250, 260)
color_strength.set_editor_property("parameter_name", "FacadeColorTextureStrength")
# Reduce the CC0 source-map contribution after packaged distance review. This
# softens the facade detail but does not remove the separate checker artifact.
color_strength.set_editor_property("default_value", 0.07)
color_blend = expr(unreal.MaterialExpressionLinearInterpolate, 80, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(tint, "", color_blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(base, "", color_blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(color_strength, "", color_blend, "Alpha")
unreal.MaterialEditingLibrary.connect_material_property(color_blend, "", unreal.MaterialProperty.MP_BASE_COLOR)

flat_normal = expr(unreal.MaterialExpressionConstant3Vector, -250, 560)
flat_normal.set_editor_property("constant", unreal.LinearColor(0.5, 0.5, 1.0, 1.0))
normal_strength = expr(unreal.MaterialExpressionScalarParameter, -250, 720)
normal_strength.set_editor_property("parameter_name", "FacadeNormalStrength")
normal_strength.set_editor_property("default_value", 0.04)
normal_blend = expr(unreal.MaterialExpressionLinearInterpolate, 80, 500)
unreal.MaterialEditingLibrary.connect_material_expressions(flat_normal, "", normal_blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(normal, "RGB", normal_blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(normal_strength, "", normal_blend, "Alpha")
unreal.MaterialEditingLibrary.connect_material_property(normal_blend, "", unreal.MaterialProperty.MP_NORMAL)
mask = expr(unreal.MaterialExpressionComponentMask, -200, 1050)
mask.set_editor_property("r", True)
mask.set_editor_property("g", False)
mask.set_editor_property("b", False)
mask.set_editor_property("a", False)
unreal.MaterialEditingLibrary.connect_material_expressions(roughness_tex, "R", mask, "Input")
flat_roughness = expr(unreal.MaterialExpressionConstant, 60, 1050)
flat_roughness.set_editor_property("r", 0.62)
roughness_strength = expr(unreal.MaterialExpressionScalarParameter, 60, 1200)
roughness_strength.set_editor_property("parameter_name", "FacadeRoughnessTextureStrength")
roughness_strength.set_editor_property("default_value", 0.08)
roughness_blend = expr(unreal.MaterialExpressionLinearInterpolate, 340, 1000)
unreal.MaterialEditingLibrary.connect_material_expressions(flat_roughness, "", roughness_blend, "A")
unreal.MaterialEditingLibrary.connect_material_expressions(mask, "", roughness_blend, "B")
unreal.MaterialEditingLibrary.connect_material_expressions(roughness_strength, "", roughness_blend, "Alpha")
unreal.MaterialEditingLibrary.connect_material_property(roughness_blend, "", unreal.MaterialProperty.MP_ROUGHNESS)

unreal.MaterialEditingLibrary.recompile_material(material)
if not unreal.EditorAssetLibrary.save_asset(material_path, only_if_is_dirty=False):
    raise RuntimeError(f"Could not save facade material: {material_path}")

mesh_path = "/Game/Goal53/Environment/SM_RampLabFboTerminal"
mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
if not mesh:
    raise RuntimeError(f"Missing imported original terminal mesh: {mesh_path}")
slots = mesh.get_editor_property("static_materials")
slot_names = [str(slot.get_editor_property("material_slot_name")) for slot in slots]
if not any("mineral_composite_cladding" in name.lower() for name in slot_names):
    raise RuntimeError(f"Could not identify mineral cladding slot: {slot_names}")
manifest["unreal"] = {
    "material": material_path,
    "terminal_mesh": mesh_path,
    "material_slots": slot_names,
    "binding": "viewer adapter replaces only the mineral composite cladding slot",
}
PROVENANCE.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_FBO_CC0_FACADE_READY " + json.dumps(manifest["unreal"]))
