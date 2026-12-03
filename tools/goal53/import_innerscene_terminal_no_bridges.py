"""Import the bridge-free CC0 terminal and reuse its already-imported PBR materials."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "Intermediate/goal53-static-fbx/innerscene-airport-terminal-no-bridges.fbx"
DESTINATION = "/Game/Goal53/Environment"
NAME = "SM_CC0AirportTerminalNoBridges"
ASSET = f"{DESTINATION}/{NAME}"
PROVENANCE = ROOT / "tools/goal53/assets/innerscene-terminal-no-bridges-provenance.json"
MATERIAL_ROOT = "/Game/Goal53/Environment"

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)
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
task = unreal.AssetImportTask()
for key, value in {
    "filename": str(SOURCE), "destination_path": DESTINATION, "destination_name": NAME,
    "automated": True, "replace_existing": True, "save": True, "options": options,
}.items():
    task.set_editor_property(key, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
mesh = unreal.EditorAssetLibrary.load_asset(ASSET)
if mesh is None:
    raise RuntimeError(f"Static terminal variant import failed: {ASSET}")
mapped = []
for index, slot in enumerate(mesh.get_editor_property("static_materials")):
    slot_name = str(slot.get_editor_property("material_slot_name"))
    safe_name = "".join(char if char.isalnum() else "_" for char in slot_name).strip("_")
    candidates = [safe_name, safe_name + "_001"]
    material = next((unreal.EditorAssetLibrary.load_asset(f"{MATERIAL_ROOT}/{candidate}")
                     for candidate in candidates
                     if unreal.EditorAssetLibrary.load_asset(f"{MATERIAL_ROOT}/{candidate}") is not None), None)
    if material is None:
        raise RuntimeError(f"No previously imported GLB PBR material matches slot {slot_name!r}")
    mesh.set_material(index, material)
    mapped.append({"slot": slot_name, "material": f"{MATERIAL_ROOT}/{material.get_name()}"})
unreal.EditorAssetLibrary.save_asset(ASSET, only_if_is_dirty=False)
bounds = mesh.get_bounds()
record = json.loads(PROVENANCE.read_text(encoding="utf-8"))
record["unreal_import"] = {
    "asset": ASSET,
    "source_fbx_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
    "imported_static_mesh": True,
    "lod_count": mesh.get_num_lods(),
    "material_mapping": mapped,
    "bounds_extent_cm": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
}
PROVENANCE.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_CC0_TERMINAL_VARIANT_IMPORTED " + json.dumps(record["unreal_import"]))
