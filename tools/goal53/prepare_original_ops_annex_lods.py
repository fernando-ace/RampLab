"""Create aligned medium/far LODs for the original ops annex FBX."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[2]
ASSET = ROOT / "tools/goal53/assets/original-structures/ops-annex"
SOURCE = ASSET / "SM_RampLabAirsideOpsAnnex.fbx"
DEST = ASSET / "lods/SM_RampLabAirsideOpsAnnex.fbx"
DEST.parent.mkdir(parents=True, exist_ok=True)

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(SOURCE), use_image_search=False)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if len(meshes) != 1:
    raise RuntimeError(f"Expected one combined ops annex mesh; got {len(meshes)}")
base = meshes[0]
base.name = "LOD0_SM_RampLabAirsideOpsAnnex"
lods = [base]
stats = [{"lod": 0, "polygons": len(base.data.polygons), "vertices": len(base.data.vertices)}]
for index, ratio in ((1, 0.44), (2, 0.18)):
    lod = base.copy()
    lod.data = base.data.copy()
    lod.name = f"LOD{index}_SM_RampLabAirsideOpsAnnex"
    base.users_collection[0].objects.link(lod)
    bpy.ops.object.select_all(action="DESELECT")
    lod.select_set(True)
    bpy.context.view_layer.objects.active = lod
    modifier = lod.modifiers.new(f"LOD{index} quadric reduction", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.012)
    bpy.ops.object.mode_set(mode="OBJECT")
    lods.append(lod)
    stats.append({"lod": index, "target_polygon_ratio": ratio,
                  "polygons": len(lod.data.polygons), "vertices": len(lod.data.vertices)})

bpy.ops.object.select_all(action="DESELECT")
for lod in lods:
    lod.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.ops.export_scene.fbx(filepath=str(DEST), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, path_mode="AUTO", embed_textures=False)
if not DEST.is_file() or DEST.stat().st_size == 0:
    raise RuntimeError("LODs did not export")

manifest_path = ASSET / "provenance.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
manifest["lod_pipeline"] = {
    "generator": "tools/goal53/prepare_original_ops_annex_lods.py",
    "engine_import": "FBX Static Mesh import with Import Mesh LODs enabled",
    "file": str(DEST.relative_to(ROOT)).replace("\\", "/"),
    "bytes": DEST.stat().st_size,
    "sha256": hashlib.sha256(DEST.read_bytes()).hexdigest(),
    "lods": stats,
}
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_OPS_ANNEX_LODS_EXPORTED", json.dumps(manifest["lod_pipeline"]))
