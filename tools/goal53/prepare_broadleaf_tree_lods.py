"""Build distance-based FBX LODs from the project-owned broadleaf tree mesh.

The source tree is unchanged for near views. Two progressively decimated copies
are exported using Unreal's standard LOD0_<mesh> naming convention so instanced
airport vegetation can reduce vertex work at overview distances.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal52/assets/SM_BroadleafTreeLOD.fbx"
OUTPUT = ROOT / "tools/goal53/assets/SM_BroadleafTree_LODs.fbx"
MANIFEST = ROOT / "tools/goal53/assets/SM_BroadleafTree_LODs.json"
NAME = "SM_BroadleafTreeLOD"


def export() -> dict:
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.fbx(filepath=str(SOURCE), use_image_search=False)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError("Tree FBX contained no meshes")

    # Join in world space, then pin the pivot at the source's origin to preserve
    # the placement transform used by the current simulator-derived instancer.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    base = meshes[0]
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.join()
    base.name = f"LOD0_{NAME}"
    base.data.name = NAME + "_Geometry_LOD0"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    base.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    lods = [base]
    counts = [{"lod": 0, "faces": len(base.data.polygons),
               "vertices": len(base.data.vertices)}]
    # The card-based canopy has more authored leaf faces than the former
    # smoothed mass. Keep medium/far instance cost close to the prior tree.
    for index, ratio in ((1, 0.18), (2, 0.08)):
        lod = base.copy()
        lod.data = base.data.copy()
        lod.name = f"LOD{index}_{NAME}"
        bpy.context.collection.objects.link(lod)
        bpy.context.view_layer.objects.active = lod
        bpy.ops.object.select_all(action="DESELECT")
        lod.select_set(True)
        modifier = lod.modifiers.new(f"Airport vegetation LOD{index}", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        lods.append(lod)
        counts.append({"lod": index, "target_face_ratio": ratio,
                       "faces": len(lod.data.polygons),
                       "vertices": len(lod.data.vertices)})

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for lod in lods:
        lod.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.export_scene.fbx(
        filepath=str(OUTPUT), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        use_tspace=True, add_leaf_bones=False, path_mode="AUTO",
        embed_textures=False)
    if not OUTPUT.is_file() or OUTPUT.stat().st_size == 0:
        raise RuntimeError("Tree LOD FBX export failed")
    result = {
        "generator": "tools/goal53/prepare_broadleaf_tree_lods.py",
        "provenance": {
            "asset_type": "original procedural project asset",
            "authoring_generator": "tools/goal52/create_broadleaf_tree.py",
            "license": "Original RampLab project-generated geometry; no third-party mesh, texture, or branding inputs.",
            "blender_version": bpy.app.version_string,
        },
        "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
        "engine_import": "FBX Static Mesh import with Import Mesh LODs enabled",
        "asset_name": NAME,
        "file": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
        "bytes": OUTPUT.stat().st_size,
        "sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest().upper(),
        "lods": counts,
        "pivot": "source origin (0,0,0)",
    }
    MANIFEST.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("GOAL53_BROADLEAF_TREE_LODS_EXPORTED", json.dumps(result))
    return result


export()
