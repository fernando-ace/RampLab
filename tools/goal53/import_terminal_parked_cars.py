"""Import original parked-car meshes as static FBX assets with their LOD groups."""
from __future__ import annotations

from pathlib import Path
import json

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/airport-dressing/parked-cars"
DESTINATION = "/Game/Goal53/Environment/ParkedCars"
NAMES = ("Silver", "Blue", "Burgundy", "Graphite")
results = []

for name in NAMES:
    asset_name = "SM_RampLabParkedCar" + name
    source = SOURCE / "lods" / (asset_name + ".fbx")
    if not source.is_file():
        raise FileNotFoundError(str(source))
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    mesh_data = options.get_editor_property("static_mesh_import_data")
    mesh_data.set_editor_property("combine_meshes", True)
    mesh_data.set_editor_property("auto_generate_collision", False)
    mesh_data.set_editor_property("generate_lightmap_u_vs", True)
    mesh_data.set_editor_property("import_mesh_lods", True)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", DESTINATION)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    path = DESTINATION + "/" + asset_name
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    if not mesh:
        raise RuntimeError("Static car import failed: " + path)
    bounds = mesh.get_bounds()
    lod_count = mesh.get_num_lods()
    if lod_count != 3:
        raise RuntimeError(f"Expected three imported LODs for {path}, got {lod_count}")
    slots = mesh.get_editor_property("static_materials")
    if not slots or any(slot.get_editor_property("material_interface") is None for slot in slots):
        raise RuntimeError("Imported car has an unbound material slot: " + path)
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Could not save imported car: " + path)
    results.append({"asset": path, "lod_count": lod_count,
                    "bounds_extent_cm": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
                    "material_slots": [str(slot.get_editor_property("material_slot_name")) for slot in slots]})

record = {"assets": results,
          "source": "Blender-generated project-owned FBX, static meshes, three source-authored LODs",
          "collision": "Disabled in import data and runtime scenery adapter",
          "rights": "Original RampLab geometry and PBR material definitions; no third-party source assets."}
unreal.log("GOAL53_ORIGINAL_PARKED_CARS_IMPORTED " + json.dumps(record))
print("GOAL53_ORIGINAL_PARKED_CARS_IMPORTED", json.dumps(record))
