"""Export the CC0 terminal hall without unattached passenger bridges."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/innerscene-airport-terminal.glb"
OUTPUT = ROOT / "Intermediate/goal53-static-fbx/innerscene-airport-terminal-no-bridges.fbx"
REMOVED = {"Boarding bridges", "Boarding bridge glass"}

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
scene_objects = list(bpy.context.scene.objects)
removed = sorted(obj.name for obj in scene_objects if obj.name in REMOVED)
if set(removed) != REMOVED:
    raise RuntimeError(f"Expected to remove only bridge meshes {sorted(REMOVED)}, got {removed}")
for obj in scene_objects:
    if obj.name in REMOVED:
        bpy.data.objects.remove(obj, do_unlink=True)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if not meshes:
    raise RuntimeError("Terminal variant has no mesh geometry")
bpy.ops.object.select_all(action="DESELECT")
for obj in meshes:
    obj.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
terminal = bpy.context.view_layer.objects.active
terminal.name = "SM_CC0AirportTerminalNoBridges"
for polygon in terminal.data.polygons:
    polygon.use_smooth = True
bpy.context.view_layer.update()
corners = [terminal.matrix_world @ Vector(corner) for corner in terminal.bound_box]
dimensions = [max(point[i] for point in corners) - min(point[i] for point in corners) for i in range(3)]
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
terminal.select_set(True)
bpy.context.view_layer.objects.active = terminal
bpy.ops.export_scene.fbx(
    filepath=str(OUTPUT), use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False,
    path_mode="COPY", embed_textures=False,
)
record = {
    "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
    "license": "CC0 1.0; source publisher states public domain and commercial use allowed",
    "removed_objects": removed,
    "retained_objects_joined": len(meshes),
    "material_slots": [material.name if material else None for material in terminal.data.materials],
    "dimensions_m": [round(value, 5) for value in dimensions],
    "export": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
    "export_sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest().upper(),
    "purpose": "Fit a coherent passenger hall to the synthetic terminal pad without implying gates at unsupported stands.",
}
manifest = ROOT / "tools/goal53/assets/innerscene-terminal-no-bridges-provenance.json"
manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
print("GOAL53_TERMINAL_VARIANT " + json.dumps(record))
