"""Create two aligned lower-detail FBX LODs for each generated GSE mesh."""

from pathlib import Path
import hashlib
import os
import bpy
import json

ROOT = Path(__file__).resolve().parents[2]
ASSET_DIR = ROOT / "tools/goal53/assets/original-gse"
LOD_DIR = ASSET_DIR / "lods"
LOD_DIR.mkdir(parents=True, exist_ok=True)
NAMES = ("SM_RampLabBaggageTractor", "SM_RampLabBaggageTrailer",
         "SM_RampLabBaggageTractor_Variant1", "SM_RampLabBaggageTractor_Variant2",
         "SM_RampLabBaggageTractor_Variant3",
         "SM_RampLabBaggageTrailer_Variant1", "SM_RampLabBaggageTrailer_Variant2",
         "SM_RampLabBaggageTrailer_Variant3",
         "SM_RampLabBeltLoader", "SM_RampLabPushbackTractor",
         "SM_RampLabFuelServiceTruck")


def create_lods(name):
    source = ASSET_DIR / f"{name}.fbx"
    temporary = LOD_DIR / f"{name}.fbx"
    if not source.is_file():
        raise FileNotFoundError(source)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.fbx(filepath=str(source), use_image_search=False)
    base_meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(base_meshes) != 1:
        raise RuntimeError(f"{name}: expected one FBX base mesh, got {len(base_meshes)}")
    base = base_meshes[0]
    base.name = "LOD0_" + name
    exported = [base]
    stats = [{"lod": 0, "polygons": len(base.data.polygons),
              "vertices": len(base.data.vertices)}]
    for lod_index, ratio in ((1, .32), (2, .10)):
        lod = base.copy()
        lod.data = base.data.copy()
        lod.name = f"LOD{lod_index}_{name}"
        base.users_collection[0].objects.link(lod)
        bpy.context.view_layer.objects.active = lod
        lod.select_set(True)
        modifier = lod.modifiers.new(f"LOD{lod_index} quadric reduction", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        # Decimation can collapse neighboring UV derivatives even when no
        # individual triangle has zero UV area. Reproject each reduced mesh so
        # its tangent basis remains well-defined at LOD transitions.
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=0.018)
        bpy.ops.object.mode_set(mode="OBJECT")
        exported.append(lod)
        stats.append({"lod": lod_index, "target_triangle_ratio": ratio,
                      "polygons": len(lod.data.polygons),
                      "vertices": len(lod.data.vertices)})
        bpy.ops.object.select_all(action="DESELECT")
    for obj in exported:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.export_scene.fbx(filepath=str(temporary), use_selection=True,
        object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, path_mode="AUTO", embed_textures=False)
    if not temporary.is_file() or temporary.stat().st_size == 0:
        raise RuntimeError(f"{name}: LOD FBX export failed")
    return {"asset": name, "file": str(temporary.relative_to(ROOT)),
            "bytes": temporary.stat().st_size,
            "sha256": hashlib.sha256(temporary.read_bytes()).hexdigest(),
            "lods": stats}


requested = {name.strip() for name in os.environ.get("GOAL53_LOD_ASSETS", "").split(",") if name.strip()}
unknown = requested.difference(NAMES)
if unknown:
    raise ValueError("Unknown GSE LOD asset(s): " + ", ".join(sorted(unknown)))
selected = tuple(name for name in NAMES if not requested or name in requested)
results = [create_lods(name) for name in selected]
manifest_path = ASSET_DIR / "lod-manifest.json"
if requested and manifest_path.is_file():
    previous = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_asset = {item["asset"]: item for item in previous["lods"]}
    by_asset.update({item["asset"]: item for item in results})
    results = [by_asset[name] for name in NAMES if name in by_asset]
manifest_path.write_text(json.dumps({
    "generator": "tools/goal53/prepare_original_gse_lods.py",
    "engine_import": "FBX Static Mesh import with Import Mesh LODs enabled",
    "lods": results,
}, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_GSE_LOD_FBX_EXPORTED", json.dumps(results))
