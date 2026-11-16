"""Import project-owned broadleaf LOD FBX into the viewer as a static mesh."""
from pathlib import Path
import json

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/SM_BroadleafTree_LODs.fbx"
if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", False)
options.set_editor_property("import_textures", False)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
static_data = options.get_editor_property("static_mesh_import_data")
static_data.set_editor_property("combine_meshes", True)
static_data.set_editor_property("auto_generate_collision", False)
static_data.set_editor_property("generate_lightmap_u_vs", True)
static_data.set_editor_property("import_mesh_lods", True)

task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", "/Game/RampLab/Environment")
task.set_editor_property("destination_name", "SM_BroadleafTreeLOD")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("options", options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

asset_path = "/Game/RampLab/Environment/SM_BroadleafTreeLOD"
mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
if not mesh:
    raise RuntimeError("Broadleaf tree LOD import failed: " + asset_path)
lod_count = mesh.get_num_lods()
if lod_count != 3:
    raise RuntimeError(f"Expected 3 static mesh LODs, imported {lod_count}")
report = json.loads((ROOT / "tools/goal53/assets/SM_BroadleafTree_LODs.json").read_text())
unreal.log("GOAL53_BROADLEAF_TREE_LODS_READY path={} lods={} materials={} bounds={} source_sha256={}".format(
    asset_path, lod_count, len(mesh.get_editor_property("static_materials")),
    mesh.get_bounds(), report["sha256"]))
unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
