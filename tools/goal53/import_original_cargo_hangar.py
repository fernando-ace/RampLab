"""Import the original cargo hall through Unreal's static FBX LOD pipeline."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-structures/cargo-hangar/lods/SM_RampLabCargoHangar.fbx"
DESTINATION = "/Game/Goal53/Environment"
ASSET_NAME = "SM_RampLabCargoHangar"
if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", True)
options.set_editor_property("import_textures", False)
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
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("options", options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

asset_path = f"{DESTINATION}/{ASSET_NAME}"
mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
if mesh is None:
    raise RuntimeError(f"Static cargo-hall import failed: {asset_path}")
material_names = [str(entry.get_editor_property("material_slot_name"))
                  for entry in mesh.get_editor_property("static_materials")]
bounds = mesh.get_bounds()
manifest_path = ROOT / "tools/goal53/assets/original-structures/cargo-hangar/provenance.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
manifest["unreal_import"] = {
    "asset": asset_path,
    "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "lod_count": mesh.get_num_lods(),
    "material_slots": material_names,
    "bounds_extent_cm": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
    "collision": "disabled on runtime component",
}
if mesh.get_num_lods() != 3:
    raise RuntimeError(f"Expected three imported LODs, got {mesh.get_num_lods()}")
if len(material_names) != 11:
    raise RuntimeError(f"Expected eleven authored material slots, got {len(material_names)}")
unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_ORIGINAL_CARGO_HANGAR_IMPORTED " + json.dumps(manifest["unreal_import"]))
