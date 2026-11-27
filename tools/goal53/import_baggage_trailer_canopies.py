"""Safely reimport only the four original baggage trailer static meshes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE_DIR = ROOT / "tools/goal53/assets/original-gse/lods"
DESTINATION = "/Game/Goal53/GSE"
NAMES = (
    "SM_RampLabBaggageTrailer",
    "SM_RampLabBaggageTrailer_Variant1",
    "SM_RampLabBaggageTrailer_Variant2",
    "SM_RampLabBaggageTrailer_Variant3",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


results = []
for name in NAMES:
    asset_path = f"{DESTINATION}/{name}"
    old_mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    source = SOURCE_DIR / f"{name}.fbx"
    if not old_mesh or not source.is_file():
        raise FileNotFoundError(f"Expected existing asset and LOD FBX: {asset_path}, {source}")

    old_slots = list(old_mesh.get_editor_property("static_materials"))
    preserved = {}
    for slot in old_slots:
        slot_name = str(slot.get_editor_property("material_slot_name"))
        material = slot.get_editor_property("material_interface")
        if not material:
            raise RuntimeError(f"Refusing import; {asset_path} has an empty material slot {slot_name}")
        if slot_name in preserved:
            raise RuntimeError(f"Refusing ambiguous material slot name {slot_name} on {asset_path}")
        preserved[slot_name] = material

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
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", DESTINATION)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not mesh or not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"FBX did not import as the expected static mesh: {asset_path}")
    new_slots = list(mesh.get_editor_property("static_materials"))
    new_names = [str(slot.get_editor_property("material_slot_name")) for slot in new_slots]
    if set(new_names) != set(preserved) or len(new_names) != len(preserved):
        raise RuntimeError(f"Material slot shape changed for {asset_path}: {new_names}")
    for slot in new_slots:
        slot_name = str(slot.get_editor_property("material_slot_name"))
        slot.set_editor_property("material_interface", preserved[slot_name])
    mesh.set_editor_property("static_materials", new_slots)
    if mesh.get_num_lods() != 3:
        raise RuntimeError(f"Expected 3 LODs for {asset_path}; got {mesh.get_num_lods()}")
    if not unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save reimported trailer mesh: {asset_path}")

    bounds = mesh.get_bounds()
    record = {
        "mesh": asset_path,
        "source_fbx": str(source.relative_to(ROOT)).replace("\\", "/"),
        "source_fbx_sha256": sha256(source),
        "lod_count": mesh.get_num_lods(),
        "lod0_triangles": mesh.get_num_triangles(0),
        "material_slots_preserved_by_name": [
            {"slot": name, "asset": material.get_path_name()}
            for name, material in preserved.items()
        ],
        "bounds_cm": str(bounds.box_extent),
    }
    results.append(record)
    unreal.log("GOAL53_BAGGAGE_TRAILER_CANOPY_REIMPORT " + json.dumps(record))

output = ROOT / "evidence/goal53/runtime/baggage-trailer-canopy-import-20261127.json"
output.write_text(json.dumps({"static_mesh_only": True, "imported": results}, indent=2) + "\n", encoding="utf-8")
unreal.log(f"GOAL53_BAGGAGE_TRAILER_CANOPY_IMPORT_EVIDENCE {output}")
