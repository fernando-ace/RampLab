"""Import the original stand-wear mask and its translucent surface material."""
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/pavement/service-wear/service_wear.png"
DEST = "/Game/Goal53/Materials/Pavement/service-wear"
TEXTURE = "T_RampLabServiceWear"
MATERIAL = "M_RampLabServiceWear"
task = unreal.AssetImportTask()
for key, value in (("filename", str(SOURCE)), ("destination_path", DEST),
                   ("destination_name", TEXTURE), ("automated", True),
                   ("replace_existing", True), ("save", True)):
    task.set_editor_property(key, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(f"{DEST}/{TEXTURE}")
if not texture:
    raise RuntimeError("Service wear texture import failed")
path = f"{DEST}/{MATERIAL}"
material = unreal.EditorAssetLibrary.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
if not material:
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        MATERIAL, DEST, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError("Service wear material creation failed")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    for output, prop in (("RGB", unreal.MaterialProperty.MP_BASE_COLOR),
                         ("A", unreal.MaterialProperty.MP_OPACITY)):
        if not unreal.MaterialEditingLibrary.connect_material_property(sample, output, prop):
            raise RuntimeError(f"Could not connect {prop}")
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 220)
    roughness.set_editor_property("r", 0.87)
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    errors = unreal.MaterialEditingLibrary.recompile_material(material)
    if errors:
        raise RuntimeError(str(errors))
if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
    raise RuntimeError("Service wear material save failed")
unreal.log("GOAL53_SERVICE_WEAR_IMPORTED " + path)
