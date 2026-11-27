"""Replace the static A320 FBX while retaining existing project material assets.

Run with UnrealEditor-Cmd.exe -ExecutePythonScript.  This narrow importer avoids
the broad public-asset importer, which also regenerates the user's livery files.
"""
from __future__ import annotations

import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "Intermediate/goal53-static-fbx/amvlab-a320-with-cc0-gear.fbx"
ASSET_PATH = "/Game/Goal53/Aircraft/SM_AmvlabA320WithCC0Gear"

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

mesh = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
if not mesh:
    raise RuntimeError(f"Expected existing aircraft mesh for safe replacement: {ASSET_PATH}")

old_slots = list(mesh.get_editor_property("static_materials"))
materials = [slot.get_editor_property("material_interface") for slot in old_slots]
slot_names = [str(slot.get_editor_property("material_slot_name")) for slot in old_slots]
if len(materials) != 4 or any(material is None for material in materials):
    raise RuntimeError(f"Refusing import: expected four bound existing aircraft materials, got {len(materials)}")

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", False)
options.set_editor_property("import_textures", False)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
mesh_options = options.get_editor_property("static_mesh_import_data")
mesh_options.set_editor_property("combine_meshes", True)
mesh_options.set_editor_property("import_mesh_lods", True)
mesh_options.set_editor_property("auto_generate_collision", False)
mesh_options.set_editor_property("generate_lightmap_u_vs", True)
mesh_options.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS)
mesh_options.set_editor_property("normal_generation_method", unreal.FBXNormalGenerationMethod.BUILT_IN)

task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", "/Game/Goal53/Aircraft")
task.set_editor_property("destination_name", "SM_AmvlabA320WithCC0Gear")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("options", options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

mesh = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
if not mesh:
    raise RuntimeError(f"Static aircraft FBX import failed: {ASSET_PATH}")
new_slots = list(mesh.get_editor_property("static_materials"))
if len(new_slots) != len(materials):
    raise RuntimeError(f"Material-slot count changed from {len(materials)} to {len(new_slots)}")
for slot, material, name in zip(new_slots, materials, slot_names, strict=True):
    slot.set_editor_property("material_interface", material)
    slot.set_editor_property("material_slot_name", name)
mesh.set_editor_property("static_materials", new_slots)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError(f"Could not save imported aircraft mesh: {ASSET_PATH}")

bounds = mesh.get_bounds()
result = {
    "source": str(SOURCE),
    "source_bytes": SOURCE.stat().st_size,
    "asset": ASSET_PATH,
    "mesh_bounds_cm": str(bounds.box_extent),
    "lod_count": mesh.get_num_lods(),
    "lod_triangle_counts": [mesh.get_num_triangles(index) for index in range(mesh.get_num_lods())],
    "materials_preserved_by_index": [
        {"index": index, "slot": slot_names[index], "asset": material.get_path_name()}
        for index, material in enumerate(materials)
    ],
    "import_materials": False,
    "import_textures": False,
    "static_mesh": True,
}
unreal.log("GOAL53_AMV_A320_GEAR_SAFE_REIMPORT " + json.dumps(result))
