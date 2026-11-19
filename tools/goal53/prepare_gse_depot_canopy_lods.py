"""Generate deterministic three-level FBX LODs for the original depot canopy."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "tools/goal53/assets/original-structures"
SOURCE = ASSETS / "SM_RampLabGseDepotCanopy.fbx"
LOD_DIR = ASSETS / "lods"
LOD_DIR.mkdir(parents=True, exist_ok=True)
NAME = "SM_RampLabGseDepotCanopy"
OUTPUT = LOD_DIR / f"{NAME}.fbx"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(SOURCE), use_image_search=False)
base_meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if len(base_meshes) != 1:
    raise RuntimeError(f"Expected one merged source mesh, got {len(base_meshes)}")
base = base_meshes[0]
base.name = "LOD0_" + NAME
lods = [base]
stats = [{"lod": 0, "polygons": len(base.data.polygons), "vertices": len(base.data.vertices)}]
for index, ratio in ((1, 0.35), (2, 0.12)):
    lod = base.copy()
    lod.data = base.data.copy()
    lod.name = f"LOD{index}_{NAME}"
    base.users_collection[0].objects.link(lod)
    bpy.context.view_layer.objects.active = lod
    lod.select_set(True)
    modifier = lod.modifiers.new(f"LOD{index} quadric reduction", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    lods.append(lod)
    stats.append({"lod": index, "target_triangle_ratio": ratio,
                  "polygons": len(lod.data.polygons), "vertices": len(lod.data.vertices)})
    bpy.ops.object.select_all(action="DESELECT")

for obj in lods:
    obj.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.ops.export_scene.fbx(filepath=str(OUTPUT), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z",
    axis_up="Y", mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False,
    path_mode="AUTO", embed_textures=False)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest().upper()
manifest = {"asset": NAME, "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
    "lod_file": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
    "lod_bytes": OUTPUT.stat().st_size, "lod_sha256": sha(OUTPUT), "lods": stats,
    "generator": "tools/goal53/prepare_gse_depot_canopy_lods.py",
    "generator_sha256": sha(Path(__file__))}
(ASSETS / f"{NAME}.lod-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_GSE_DEPOT_CANOPY_LODS_EXPORTED", json.dumps(manifest))
