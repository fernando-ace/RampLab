"""Import the documented CC0 Tree Small 02 FBX LODs into the project."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/polyhaven-tree-small-02/SM_PolyHavenTreeSmall02.fbx"
DESTINATION = "/Game/Goal53/Environment/TreeSmall02Runtime"
ASSET_NAME = "SM_PolyHavenTreeSmall02Runtime"
MANIFEST = ROOT / "tools/goal53/assets/polyhaven-tree-small-02/runtime-import.json"
if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)
if unreal.EditorAssetLibrary.does_directory_exist(DESTINATION):
    raise RuntimeError(f"Refusing to overwrite existing asset directory: {DESTINATION}")

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", True)
options.set_editor_property("import_textures", True)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
mesh_options = options.get_editor_property("static_mesh_import_data")
mesh_options.set_editor_property("combine_meshes", True)
mesh_options.set_editor_property("auto_generate_collision", False)
mesh_options.set_editor_property("generate_lightmap_u_vs", True)
mesh_options.set_editor_property("import_mesh_lods", True)

task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", DESTINATION)
task.set_editor_property("destination_name", ASSET_NAME)
task.set_editor_property("automated", True)
task.set_editor_property("save", True)
task.set_editor_property("replace_existing", False)
task.set_editor_property("options", options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
asset_path = f"{DESTINATION}/{ASSET_NAME}"
mesh = unreal.load_asset(asset_path)
if not mesh:
    raise RuntimeError(f"Unreal failed to import {asset_path}: {task.get_editor_property('imported_object_paths')}")
materials = []
for slot in mesh.get_editor_property("static_materials"):
    material = slot.get_editor_property("material_interface")
    materials.append({
        "slot": str(slot.get_editor_property("material_slot_name")),
        "material": material.get_path_name() if material else None,
    })
lods = [{"lod": lod, "triangles": mesh.get_num_triangles(lod)} for lod in range(mesh.get_num_lods())]
bounds = mesh.get_bounds()
manifest = {
    "asset": asset_path,
    "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
    "license": "CC0 1.0 Universal; source provenance in acquisition-provenance.json",
    "lods": lods,
    "material_slots": materials,
    "bounds_cm": [bounds.box_extent.x * 2, bounds.box_extent.y * 2, bounds.box_extent.z * 2],
    "collision": "disabled for runtime foliage components",
}
if mesh.get_num_lods() < 2:
    raise RuntimeError(f"Expected imported static-mesh LODs, got {lods}")
unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_POLYHAVEN_TREE_RUNTIME_IMPORTED " + json.dumps(manifest))
