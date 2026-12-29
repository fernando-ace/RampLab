"""Import the original A320 tire-contact mask and translucent material."""
from pathlib import Path
import unreal

root = Path(unreal.Paths.project_dir()).resolve().parents[1]
source = root / "tools/goal53/assets/aircraft-contact/tire_contact.png"
destination = "/Game/Goal53/Aircraft/Contact"
texture_name = "T_A320TireContact"
material_name = "M_A320TireContact"
if not source.is_file():
    raise FileNotFoundError(source)
task = unreal.AssetImportTask()
for key, value in (("filename", str(source)), ("destination_path", destination),
                   ("destination_name", texture_name), ("automated", True),
                   ("replace_existing", True), ("save", True)):
    task.set_editor_property(key, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(f"{destination}/{texture_name}")
if not texture:
    raise RuntimeError("Contact texture import failed")
path = f"{destination}/{material_name}"
material = unreal.EditorAssetLibrary.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
if not material:
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        material_name, destination, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError("Contact material creation failed")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    for output, prop in (("RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR),
                         ("A", unreal.MaterialProperty.MP_OPACITY)):
        if not unreal.MaterialEditingLibrary.connect_material_property(sample, output, prop):
            raise RuntimeError(f"Could not connect {prop}")
    errors = unreal.MaterialEditingLibrary.recompile_material(material)
    if errors:
        raise RuntimeError(str(errors))
if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
    raise RuntimeError("Contact material save failed")
unreal.log("GOAL53_A320_CONTACT_IMPORTED " + path)
