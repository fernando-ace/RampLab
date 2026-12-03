"""Render an offline, labeled review sheet for publicly licensed FlightGear vehicle meshes."""
import bpy
from mathutils import Vector
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "tools/goal53/assets/flightgear-vehicle-review"
OUTPUT = ROOT / "evidence/goal53/flightgear-vehicle-candidates.png"
items = [
    ("Douglas pushback", ASSETS / "Pushback-Douglas.glb"),
    ("Forklift pushback", ASSETS / "Pushback-Forklift.glb"),
    ("Military pushback", ASSETS / "Pushback-Military.glb"),
    ("Hoskosh TI-1500", ASSETS / "Vehicle-Hoskosh.glb"),
]

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for index, (label, path) in enumerate(items):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [obj for obj in bpy.context.scene.objects if obj not in before]
    meshes = [obj for obj in new if obj.type == "MESH"]
    if not meshes:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = label
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
    dims = hi - lo
    print(f"CANDIDATE {label}: triangles={sum(len(p.vertices)-2 for p in obj.data.polygons)} dimensions_m={tuple(round(v, 3) for v in dims)}")
    obj.location.x += (index % 2) * 15.0 - (lo.x + hi.x) / 2
    obj.location.y += (index // 2) * 13.0 - (lo.y + hi.y) / 2
    text = bpy.data.curves.new(f"{label} label", "FONT")
    text.body = label
    text.size = 0.8
    label_obj = bpy.data.objects.new(label + " label", text)
    bpy.context.collection.objects.link(label_obj)
    label_obj.location = (obj.location.x - 3.0, obj.location.y - 4.2, 0.1)

mat = bpy.data.materials.new("Review ground")
mat.diffuse_color = (0.19, 0.22, 0.25, 1)
bpy.ops.mesh.primitive_plane_add(size=80, location=(7.5, 6.5, -0.1))
bpy.context.object.data.materials.append(mat)

def point(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.camera_add(location=(27, -45, 37))
camera = bpy.context.object
point(camera, (7.5, 6.5, 0))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 47
bpy.context.scene.camera = camera
bpy.ops.object.light_add(type="AREA", location=(4, -10, 32))
bpy.context.object.data.energy = 4000
bpy.context.object.data.shape = "DISK"
bpy.context.object.data.size = 25
bpy.context.object.rotation_euler = (0, 0, 0)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(OUTPUT)
scene.world.color = (0.18, 0.18, 0.18)
scene.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print(f"REVIEW_IMAGE={OUTPUT}")
