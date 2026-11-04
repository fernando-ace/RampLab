"""Import a generated facade tile and build its Unreal base-color material."""

from pathlib import Path

import unreal


TEXTURE_NAME = "T_HangarMetalFacade"
TEXTURE_PATH = "/Game/RampLab/Textures/" + TEXTURE_NAME
MATERIAL_NAME = "M_DemoAirportHangarFacade"
MATERIAL_PATH = "/Game/RampLab/Materials/" + MATERIAL_NAME
SOURCE = str((Path(unreal.Paths.project_content_dir()) / "RampLab/Textures/" / (TEXTURE_NAME + ".png")).resolve())

task = unreal.AssetImportTask()
if unreal.EditorAssetLibrary.does_asset_exist(TEXTURE_PATH):
    texture = unreal.EditorAssetLibrary.load_asset(TEXTURE_PATH)
else:
    task.set_editor_property("filename", SOURCE)
    task.set_editor_property("destination_path", "/Game/RampLab/Textures")
    task.set_editor_property("destination_name", TEXTURE_NAME)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", False)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(TEXTURE_PATH)
if not texture:
    raise RuntimeError("Unable to import generated hangar facade texture")
texture.set_editor_property("srgb", True)
texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
unreal.EditorAssetLibrary.save_asset(TEXTURE_PATH, only_if_is_dirty=False)

assets = unreal.AssetToolsHelpers.get_asset_tools()
if unreal.EditorAssetLibrary.does_asset_exist(MATERIAL_PATH):
    raise RuntimeError("Hangar facade material already exists; refusing to replace it")
material = assets.create_asset(
    MATERIAL_NAME, "/Game/RampLab/Materials", unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError("Unable to create hangar facade material")

uv = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionTextureCoordinate, -500, 0)
uv.set_editor_property("u_tiling", 10.0)
uv.set_editor_property("v_tiling", 2.0)
sample = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionTextureSampleParameter2D, -250, 0)
sample.set_editor_property("parameter_name", "FacadeBaseColor")
sample.set_editor_property("texture", texture)
unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", sample, "Coordinates")
unreal.MaterialEditingLibrary.connect_material_property(
    sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

roughness = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionConstant, -100, 220)
roughness.set_editor_property("r", 0.82)
unreal.MaterialEditingLibrary.connect_material_property(
    roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

unreal.MaterialEditingLibrary.recompile_material(material)
unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
unreal.log("GOAL52_HANGAR_FACADE_MATERIAL_READY texture={} material={} uv_tiling=10x2 roughness=0.82".format(
    TEXTURE_PATH, MATERIAL_PATH))
