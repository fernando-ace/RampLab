"""Import the original FBO terminal FBX and LODs as an Unreal static mesh."""

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-structures/lods/SM_RampLabFboTerminal.fbx"
DESTINATION = "/Game/Goal53/Environment"
ASSET_NAME = "SM_RampLabFboTerminal"
MANIFEST = ROOT / "tools/goal53/assets/original-structures/terminal-provenance.json"

if not SOURCE.is_file():
    raise FileNotFoundError(str(SOURCE))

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
    raise RuntimeError(f"Static terminal import failed: {asset_path}")

bounds = mesh.get_bounds()
manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
manifest["unreal_import"] = {
    "asset": asset_path,
    "source": str(SOURCE.relative_to(ROOT)),
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "lod_count": mesh.get_num_lods(),
    "material_slots": len(mesh.get_editor_property("static_materials")),
    "bounds_extent_cm": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
}
if mesh.get_num_lods() != 3:
    raise RuntimeError(f"Expected three imported LODs, got {mesh.get_num_lods()}")
unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_ORIGINAL_TERMINAL_IMPORTED " + json.dumps(manifest["unreal_import"]))
