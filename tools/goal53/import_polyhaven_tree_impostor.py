"""Import the Poly Haven CC0 tree impostor and create masked PBR instances."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
ASSET = ROOT / "tools/goal53/assets/polyhaven-tree-small-02"
DEST = "/Game/Goal53/Environment"
MESH_NAME = "SM_PolyHavenTreeSmall02Impostor"
TEXTURE_NAME = "T_PolyHavenTreeSmall02_Impostor"
MATERIAL_NAME = "M_PolyHavenTreeImpostor"
INSTANCE_NAMES = ("MI_PolyHavenTreeCanopy_A", "MI_PolyHavenTreeCanopy_B",
                  "MI_PolyHavenTreeCanopy_C")


def import_asset(source: Path, destination: str, name: str, options=None):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", destination)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    if options is not None:
        task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset = unreal.EditorAssetLibrary.load_asset(f"{destination}/{name}")
    if not asset:
        raise RuntimeError(f"Import failed: {destination}/{name}")
    return asset


texture = import_asset(ASSET / "T_PolyHavenTreeSmall02_Impostor.png", DEST, TEXTURE_NAME)
texture.set_editor_property("srgb", True)
texture_path = f"{DEST}/{TEXTURE_NAME}"
if not unreal.EditorAssetLibrary.save_asset(texture_path, only_if_is_dirty=False):
    raise RuntimeError("Could not save the atlas texture")

material_path = f"{DEST}/{MATERIAL_NAME}"
if unreal.EditorAssetLibrary.does_asset_exist(material_path):
    if not unreal.EditorAssetLibrary.delete_asset(material_path):
        raise RuntimeError(f"Could not replace {material_path}")
material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    MATERIAL_NAME, DEST, unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError("Could not create masked tree material")
material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
material.set_editor_property("two_sided", True)
material.set_editor_property("opacity_mask_clip_value", 0.12)
material.set_editor_property("used_with_instanced_static_meshes", True)
editing = unreal.MaterialEditingLibrary


def expression(kind, x, y):
    value = editing.create_material_expression(material, kind, x, y)
    if value is None:
        raise RuntimeError(f"Could not create material expression {kind.__name__}")
    return value


uv = expression(unreal.MaterialExpressionTextureCoordinate, -700, 0)
sample = expression(unreal.MaterialExpressionTextureSampleParameter2D, -470, 0)
sample.set_editor_property("parameter_name", "TreeImpostorAtlas")
sample.set_editor_property("texture", texture)
editing.connect_material_expressions(uv, "", sample, "Coordinates")
tint = expression(unreal.MaterialExpressionVectorParameter, -450, 310)
tint.set_editor_property("parameter_name", "TreeTint")
tint.set_editor_property("default_value", unreal.LinearColor(0.62, 0.80, 0.52, 1.0))
color = expression(unreal.MaterialExpressionMultiply, -160, 0)
editing.connect_material_expressions(sample, "RGB", color, "A")
editing.connect_material_expressions(tint, "", color, "B")
editing.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
editing.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
roughness = expression(unreal.MaterialExpressionConstant, -140, 300)
roughness.set_editor_property("r", 0.9)
editing.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
if not unreal.EditorAssetLibrary.save_asset(material_path, only_if_is_dirty=False):
    raise RuntimeError("Could not save tree material")

colors = (unreal.LinearColor(0.72, 0.88, 0.65, 1.0),
          unreal.LinearColor(0.62, 0.80, 0.52, 1.0),
          unreal.LinearColor(0.52, 0.72, 0.43, 1.0))
instances = []
for name, color_value in zip(INSTANCE_NAMES, colors):
    path = f"{DEST}/{name}"
    instance = unreal.EditorAssetLibrary.load_asset(path)
    if not instance:
        instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, DEST, unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew())
    if not instance:
        raise RuntimeError(f"Could not create {path}")
    instance.set_editor_property("parent", material)
    editing.set_material_instance_vector_parameter_value(instance, "TreeTint", color_value)
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {path}")
    instances.append(instance)

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", False)
options.set_editor_property("import_textures", False)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
mesh_options = options.get_editor_property("static_mesh_import_data")
mesh_options.set_editor_property("combine_meshes", True)
mesh_options.set_editor_property("auto_generate_collision", False)
mesh_options.set_editor_property("generate_lightmap_u_vs", True)
mesh = import_asset(ASSET / "SM_PolyHavenTreeSmall02Impostor.fbx", DEST,
                    MESH_NAME, options)
slots = list(mesh.get_editor_property("static_materials"))
if len(slots) != 1:
    raise RuntimeError(f"Expected exactly one impostor material slot; got {len(slots)}")
mesh.set_material(0, instances[1])
mesh_path = f"{DEST}/{MESH_NAME}"
if not unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False):
    raise RuntimeError("Could not save imported tree mesh")

manifest = {
    "mesh": mesh_path,
    "triangles_lod0": mesh.get_num_triangles(0),
    "material_slots": [{"name": str(slot.get_editor_property("material_slot_name")),
                        "material": slot.get_editor_property("material_interface").get_path_name()}
                       for slot in mesh.get_editor_property("static_materials")],
    "texture": texture.get_path_name(),
    "instances": [asset.get_path_name() for asset in instances],
    "source_fbx_sha256": hashlib.sha256((ASSET / "SM_PolyHavenTreeSmall02Impostor.fbx").read_bytes()).hexdigest().upper(),
}
(ASSET / "unreal-import.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_POLYHAVEN_TREE_IMPORTED " + json.dumps(manifest))
