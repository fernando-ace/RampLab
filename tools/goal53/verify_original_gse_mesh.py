"""Verify a selected imported original GSE mesh and its project PBR bindings."""
from __future__ import annotations

import json
from pathlib import Path
import unreal
import os


ASSET_NAME = unreal.SystemLibrary.get_command_line().split("-Goal53Mesh=", 1)[1].split()[0]
if not ASSET_NAME.startswith("SM_RampLab"):
    raise RuntimeError(f"Unexpected original GSE mesh name: {ASSET_NAME}")
asset_path = f"/Game/Goal53/GSE/{ASSET_NAME}"
mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
if not mesh:
    raise RuntimeError(f"Could not load imported static mesh: {asset_path}")

lod_count = mesh.get_num_lods()
if lod_count != 3:
    raise RuntimeError(f"Expected three imported LODs for {asset_path}; got {lod_count}")
slots = []
for material_slot in mesh.get_editor_property("static_materials"):
    material = material_slot.get_editor_property("material_interface")
    material_path = material.get_path_name() if material else ""
    if not material_path.startswith("/Game/Goal53/GSE/PBR/MI_"):
        raise RuntimeError(f"Non-project PBR material on {asset_path}: {material_path}")
    slots.append({
        "slot": str(material_slot.get_editor_property("material_slot_name")),
        "material": material_path,
    })

record = {
    "asset": asset_path,
    "lod_count": lod_count,
    "triangles_per_lod": [mesh.get_num_triangles(lod) for lod in range(lod_count)],
    "pbr_slots": slots,
}
unreal.log("GOAL53_ORIGINAL_GSE_MESH_VERIFIED " + json.dumps(record))
print("GOAL53_ORIGINAL_GSE_MESH_VERIFIED " + json.dumps(record))
root = Path(unreal.Paths.project_dir()).resolve().parents[1]
inspection_path = Path(os.environ.get(
    "GOAL53_GSE_INSPECTION_PATH",
    str(root / "evidence/goal53/runtime/goal53-gse-trailer-variant3-ue-inspection-20261128.json"),
))
inspection_path.write_text(
    json.dumps(record, indent=2) + "\n", encoding="utf-8")
