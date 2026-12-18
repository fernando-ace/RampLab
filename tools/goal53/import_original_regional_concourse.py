"""Import the project-owned terminal concourse FBX as a static mesh with LODs."""
import hashlib
import json
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/original-regional-concourse/SM_RampLabRegionalConcourse.fbx"
DEST = "/Game/Goal53/Environment"
NAME = "SM_RampLabRegionalConcourse"
if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", True)
options.set_editor_property("import_textures", False)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
settings = options.get_editor_property("static_mesh_import_data")
settings.set_editor_property("combine_meshes", True)
settings.set_editor_property("auto_generate_collision", False)
settings.set_editor_property("generate_lightmap_u_vs", True)
settings.set_editor_property("import_mesh_lods", True)
task = unreal.AssetImportTask()
for key, value in (("filename", str(SOURCE)), ("destination_path", DEST),
                   ("destination_name", NAME), ("automated", True),
                   ("replace_existing", True), ("save", True), ("options", options)):
    task.set_editor_property(key, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
mesh = unreal.EditorAssetLibrary.load_asset(f"{DEST}/{NAME}")
if not mesh or mesh.get_num_lods() != 3:
    raise RuntimeError(f"Expected static mesh with three LODs: {NAME}")
bounds = mesh.get_bounds()
result = {
    "asset": f"{DEST}/{NAME}", "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
    "lods": mesh.get_num_lods(), "material_slots": len(mesh.get_editor_property("static_materials")),
    "bounds_extent_cm": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
    "collision": "disabled", "license": "Original project-owned",
}
unreal.EditorAssetLibrary.save_asset(f"{DEST}/{NAME}", only_if_is_dirty=False)
(SOURCE.parent / "unreal-import.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_REGIONAL_CONCOURSE_IMPORTED " + json.dumps(result))
