"""Import the attributed pearl A320 livery as new Unreal assets."""
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries/T_AmvlabA320Livery_SmoothPearl.png"
DESTINATION = "/Game/Goal53/Aircraft"
TEXTURE = "T_AmvlabA320Livery_SmoothPearl"
MATERIAL = "M_AmvlabA320Livery_SmoothPearl"

task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", DESTINATION)
task.set_editor_property("destination_name", TEXTURE)
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(f"{DESTINATION}/{TEXTURE}")
if not texture:
    raise RuntimeError("Pearl texture import failed")
# Keep the close-up livery at full resolution during the first camera cut.
texture.set_editor_property("never_stream", True)
if not unreal.EditorAssetLibrary.save_loaded_asset(texture, only_if_is_dirty=False):
    raise RuntimeError("Could not save resident pearl texture")

material_path = f"{DESTINATION}/{MATERIAL}"
material = (unreal.EditorAssetLibrary.load_asset(material_path)
            if unreal.EditorAssetLibrary.does_asset_exist(material_path) else None)
if not material:
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        MATERIAL, DESTINATION, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError("Pearl material creation failed")
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 200)
    roughness.set_editor_property("r", 0.48)
    for expression, output, prop in (
        (sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR),
        (roughness, "", unreal.MaterialProperty.MP_ROUGHNESS),
    ):
        if not unreal.MaterialEditingLibrary.connect_material_property(expression, output, prop):
            raise RuntimeError(f"Could not connect {prop}")
    errors = unreal.MaterialEditingLibrary.recompile_material(material)
    if errors:
        raise RuntimeError(str(errors))
if not unreal.EditorAssetLibrary.save_asset(material_path, only_if_is_dirty=False):
    raise RuntimeError("Could not save pearl material")
unreal.log("GOAL53_SMOOTH_PEARL_LIVERY_IMPORTED " + material_path)
