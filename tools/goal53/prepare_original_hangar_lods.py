"""Generate reproducible lower-detail FBX LODs for the original hangar."""

from pathlib import Path
import hashlib
import json

import bpy


ROOT = Path(__file__).resolve().parents[2]
ASSET_DIR = ROOT / "tools/goal53/assets/original-structures"
LOD_DIR = ASSET_DIR / "lods"
LOD_DIR.mkdir(parents=True, exist_ok=True)
NAME = "SM_RampLabMaintenanceHangar"
SOURCE = ASSET_DIR / f"{NAME}.fbx"
OUTPUT = LOD_DIR / f"{NAME}.fbx"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(SOURCE), use_image_search=False)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if len(meshes) != 1:
    raise RuntimeError(f"Expected one joined mesh from {SOURCE}, found {len(meshes)}")

base = meshes[0]
base.name = "LOD0_" + NAME
lod_objects = [base]
counts = [{"lod": 0, "polygons": len(base.data.polygons), "vertices": len(base.data.vertices)}]
for lod_index, ratio in ((1, 0.55), (2, 0.25)):
    lod = base.copy()
    lod.data = base.data.copy()
    lod.name = f"LOD{lod_index}_{NAME}"
    base.users_collection[0].objects.link(lod)
    bpy.context.view_layer.objects.active = lod
    lod.select_set(True)
    modifier = lod.modifiers.new(f"LOD{lod_index} quadric reduction", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    counts.append({"lod": lod_index, "target_triangle_ratio": ratio,
                   "polygons": len(lod.data.polygons), "vertices": len(lod.data.vertices)})
    lod_objects.append(lod)
    bpy.ops.object.select_all(action="DESELECT")

for obj in lod_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.ops.export_scene.fbx(filepath=str(OUTPUT), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, path_mode="AUTO",
    embed_textures=False)

manifest_path = ASSET_DIR / "provenance.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
manifest["lod_pipeline"] = {
    "generator": "tools/goal53/prepare_original_hangar_lods.py",
    "engine_import": "FBX Static Mesh import with Import Mesh LODs enabled",
    "file": str(OUTPUT.relative_to(ROOT)),
    "bytes": OUTPUT.stat().st_size,
    "sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
    "lods": counts,
}
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_HANGAR_LODS_EXPORTED", json.dumps(manifest["lod_pipeline"]))
