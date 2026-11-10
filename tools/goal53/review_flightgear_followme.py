"""Render the public FlightGear follow-me vehicle for Goal 53 asset review."""
import bpy
import sys
from mathutils import Vector
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1:]
if len(args) != 2:
    raise SystemExit("Usage: blender -b --python review_flightgear_followme.py -- <model.glb> <output.png>")
model, output = (Path(value).resolve() for value in args)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(model))
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
for obj in meshes:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = Vector(tuple(min(point[i] for point in corners) for i in range(3)))
    hi = Vector(tuple(max(point[i] for point in corners) for i in range(3)))
    print(f"MESH {obj.name} tris={sum(len(p.vertices)-2 for p in obj.data.polygons)} bounds={tuple(round(v,3) for v in hi-lo)}")
    obj.location.z -= lo.z

ground = bpy.data.materials.new("Review ground")
ground.diffuse_color = (0.16, 0.18, 0.20, 1)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.05))
bpy.context.object.data.materials.append(ground)

def point(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.camera_add(location=(9, -12, 8))
camera = bpy.context.object
point(camera, (0, 0, 1.0))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 12
bpy.context.scene.camera = camera
bpy.ops.object.light_add(type="AREA", location=(2, -5, 10))
light = bpy.context.object
light.data.energy = 1300
light.data.shape = "DISK"
light.data.size = 7
point(light, (0, 0, 0))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(output)
scene.world.color = (0.18, 0.18, 0.18)
scene.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print(f"REVIEW_IMAGE={output}")
