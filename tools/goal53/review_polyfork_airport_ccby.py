"""Render and measure the freely downloadable Polyfork Airport kit candidates."""

import bpy
import json
import math
from pathlib import Path
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "tools/goal53/assets/polyfork-airport-ccby"
OUTPUT = ROOT / "evidence/goal53/candidates/polyfork-airport-ccby-review.png"
RECORD = ROOT / "evidence/goal53/polyfork-airport-asset-review.json"
ASSET_INFO = [
    ("control-tower-c95a65", "Control Tower", "https://polyfork.dev/asset/control-tower-c95a65"),
    ("windsock-d5df79", "Windsock", "https://polyfork.dev/asset/windsock-d5df79"),
    ("runway-guard-light-5a6541", "Runway Guard Light", "https://polyfork.dev/asset/runway-guard-light-5a6541"),
    ("ground-power-unit-326361", "Ground Power Unit", "https://polyfork.dev/asset/ground-power-unit-326361"),
]


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    return low, high


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
records = []
for index, (stem, label, page) in enumerate(ASSET_INFO):
    source = SOURCE_DIR / f"{stem}.glb"
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(source))
    imported = [obj for obj in bpy.context.scene.objects if obj not in before and obj.type == "MESH"]
    if not imported:
        raise RuntimeError(f"No mesh objects imported from {source}")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in imported:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = imported[0]
    bpy.ops.object.join()
    asset = bpy.context.view_layer.objects.active
    imported = [asset]
    low, high = bounds(imported)
    dims = high - low
    center = (low + high) * 0.5
    for obj in imported:
        obj.location -= center
    bpy.context.view_layer.update()
    scale = 3.0 / max(dims)
    asset.scale *= scale
    asset.location *= scale
    col, row = index % 2, index // 2
    offset = Vector(((col - 0.5) * 5.0, (0.5 - row) * 4.0, 0.0))
    for obj in imported:
        obj.location += offset
    bpy.context.view_layer.update()
    curve = bpy.data.curves.new(f"Label_{stem}", "FONT")
    curve.body = label
    curve.size = 0.32
    curve.align_x = "CENTER"
    text = bpy.data.objects.new(f"Label_{stem}", curve)
    bpy.context.collection.objects.link(text)
    text.location = (offset.x, offset.y - 2.0, -0.15)
    records.append({
        "name": label,
        "page": page,
        "file": f"tools/goal53/assets/polyfork-airport-ccby/{stem}.glb",
        "dimensions_m": [round(value, 4) for value in dims],
        "mesh_objects": len(imported),
        "triangles": sum(len(poly.vertices) - 2 for obj in imported for poly in obj.data.polygons),
        "materials": sorted({material.name for obj in imported for material in obj.data.materials if material}),
    })

floor_mat = bpy.data.materials.new("Review Floor")
floor_mat.diffuse_color = (0.11, 0.13, 0.15, 1.0)
floor_mat.use_nodes = True
floor_bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
floor_bsdf.inputs["Base Color"].default_value = (0.11, 0.13, 0.15, 1.0)
floor_bsdf.inputs["Roughness"].default_value = 0.82
bpy.ops.mesh.primitive_plane_add(size=15.0, location=(0.0, 0.0, -0.2))
bpy.context.object.data.materials.append(floor_mat)

bpy.ops.object.camera_add(location=(0.0, -13.0, 9.0))
camera = bpy.context.object
camera.data.type = "ORTHO"
camera.data.ortho_scale = 14.5
aim(camera, (0.0, 0.0, 0.0))
bpy.context.scene.camera = camera
for name, location, energy, size in [
    ("Key", (-6, -7, 11), 4200, 8),
    ("Fill", (7, 3, 8), 2600, 7),
]:
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    aim(light, (0.0, 0.0, 0.0))

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(OUTPUT)
scene.world.color = (0.13, 0.15, 0.18)
scene.view_settings.view_transform = "AgX"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
RECORD.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.render.render(write_still=True)
RECORD.write_text(json.dumps({"assets": records}, indent=2) + "\n", encoding="utf-8")
print("POLYFORK_AIRPORT_ASSET_REVIEW", json.dumps(records))
print("RENDERED", OUTPUT)
