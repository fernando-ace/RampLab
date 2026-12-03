"""Render directly convertible public FlightGear GroundServices vehicle candidates."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
if len(args) != 3:
    raise SystemExit("Usage: blender -b --python review_flightgear_groundservices_candidates.py -- <fuel.glb> <catering.glb> <out.png>")
fuel_path, catering_path, output = map(lambda value: Path(value).resolve(), args)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def import_candidate(label, path, x):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [obj for obj in bpy.context.scene.objects if obj not in before and obj.type == "MESH"]
    for obj in meshes:
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in meshes:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
    obj = meshes[0] if len(meshes) == 1 else bpy.context.view_layer.objects.active
    obj.name = label
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = Vector(tuple(min(point[i] for point in corners) for i in range(3)))
    hi = Vector(tuple(max(point[i] for point in corners) for i in range(3)))
    dimensions = hi - lo
    obj.location += Vector((x - (lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    triangles = sum(len(poly.vertices) - 2 for poly in obj.data.polygons)
    print(f"CANDIDATE {label}: triangles={triangles}, dimensions={tuple(round(v, 3) for v in dimensions)}")
    text = bpy.data.curves.new(label + " label", "FONT")
    text.body = label
    text.size = 0.75
    label_obj = bpy.data.objects.new(label + " label", text)
    bpy.context.collection.objects.link(label_obj)
    label_obj.location = (x - dimensions.x * 0.5, -dimensions.y * 0.5 - 1.3, 0.05)
    return obj

import_candidate("Volvo airport fuel truck", fuel_path, -7.0)
import_candidate("LSG catering truck", catering_path, 7.0)
ground = bpy.data.materials.new("Review ground")
ground.diffuse_color = (0.13, 0.15, 0.17, 1.0)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.04))
bpy.context.object.data.materials.append(ground)

def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.camera_add(location=(26, -38, 25))
camera = bpy.context.object
look_at(camera, (0, 0, 2.5))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 38
bpy.context.scene.camera = camera
bpy.ops.object.light_add(type="AREA", location=(0, -12, 24))
light = bpy.context.object
light.data.energy = 6500
light.data.shape = "DISK"
light.data.size = 18
look_at(light, (0, 0, 0))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(output)
scene.world.color = (0.18, 0.18, 0.18)
scene.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print(f"REVIEW_IMAGE={output}")
