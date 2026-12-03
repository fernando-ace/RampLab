"""Import the generated synthetic control tower as an Unreal static mesh."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-structures/SM_RampLabControlTower.fbx"
DESTINATION = "/Game/Goal53/Environment"
NAME = "SM_RampLabControlTower"
MANIFEST = ROOT / "tools/goal53/assets/original-structures/control-tower-provenance.json"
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
mesh_options.set_editor_property("import_mesh_lods", False)

task = unreal.AssetImportTask()
for key, value in {
    "filename": str(SOURCE), "destination_path": DESTINATION, "destination_name": NAME,
    "automated": True, "replace_existing": True, "save": True, "options": options,
}.items():
    task.set_editor_property(key, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

asset_path = f"{DESTINATION}/{NAME}"
mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
if mesh is None:
    raise RuntimeError(f"Static control tower import failed: {asset_path}")
bounds = mesh.get_bounds()
record = json.loads(MANIFEST.read_text(encoding="utf-8"))
record["unreal_import"] = {
    "asset": asset_path,
    "source_fbx_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
    "imported_static_mesh": True,
    "lod_count": mesh.get_num_lods(),
    "bounds_extent_cm": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
    "collision": "disabled; decorative viewer-only scenery",
}
MANIFEST.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_CONTROL_TOWER_IMPORTED " + json.dumps(record["unreal_import"]))
