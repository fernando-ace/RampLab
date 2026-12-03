"""Render a FlightGear AC3D model through the dedicated Blender AC3D importer."""
import bpy
import importlib.util
import sys
from mathutils import Vector
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1:]
if len(args) != 3:
    raise SystemExit("Usage: blender -b --python review_flightgear_followme_native.py -- <addon-dir> <model.ac> <output.png>")
addon_dir, model, output = (Path(value).resolve() for value in args)
sys.path.insert(0, str(addon_dir.parent))
spec = importlib.util.spec_from_file_location(
    "io_scene_ac3d", addon_dir / "__init__.py", submodule_search_locations=[str(addon_dir)])
addon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = addon
spec.loader.exec_module(addon)
addon.register()

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.import_ac3d(filepath=str(model), axis_forward="-Z", axis_up="Y")
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
for obj in meshes:
    if obj.name in {"Cone", "Cone-texture"}:
        obj.hide_render = True
    for mat in obj.data.materials:
        if mat is None or "followmeoutside" not in mat.name.lower() or not mat.use_nodes:
            continue
        principled = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
        if principled is not None:
            socket = principled.inputs.get("Base Color")
            for link in list(mat.node_tree.links):
                if link.to_socket == socket:
                    mat.node_tree.links.remove(link)
            socket.default_value = (0.76, 0.79, 0.82, 1.0)
visible_meshes = [obj for obj in meshes if not obj.hide_render]
points = [obj.matrix_world @ Vector(corner) for obj in visible_meshes for corner in obj.bound_box]
lo = Vector(tuple(min(point[i] for point in points) for i in range(3)))
hi = Vector(tuple(max(point[i] for point in points) for i in range(3)))
center = (lo + hi) * 0.5
dimensions = hi - lo
triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in meshes)
print(f"NATIVE_AC3D meshes={len(meshes)} triangles={triangles} bounds_m={tuple(round(value,3) for value in dimensions)}")
for mat in sorted({mat for obj in meshes for mat in obj.data.materials if mat is not None}, key=lambda item: item.name):
    print(f"MATERIAL name={mat.name} base={tuple(round(value,3) for value in mat.diffuse_color)}")
for obj in meshes:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    part_lo = Vector(tuple(min(point[i] for point in corners) for i in range(3)))
    part_hi = Vector(tuple(max(point[i] for point in corners) for i in range(3)))
    part_size = part_hi - part_lo
    if max(part_size) > 2.5:
        print(f"LARGE_PART name={obj.name} size={tuple(round(value,3) for value in part_size)} center={tuple(round(value,3) for value in (part_lo+part_hi)*0.5)}")

# Translate the imported top-level objects together so original group transforms
# and their relative placements stay intact while the model is framed at origin.
for obj in bpy.context.scene.objects:
    if obj.parent is None and obj.type not in {"CAMERA", "LIGHT"}:
        obj.location -= center
ground = bpy.data.materials.new("Review ground")
ground.diffuse_color = (0.16, 0.18, 0.20, 1)
bpy.ops.mesh.primitive_plane_add(size=max(24.0, dimensions.x * 3.0), location=(0, 0, lo.z-center.z-0.05))
bpy.context.object.data.materials.append(ground)

def point(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

scale = max(dimensions)
target = (0.0, 0.0, (lo.z - center.z) + dimensions.z * 0.43)
bpy.ops.object.camera_add(location=(scale * 1.4, -scale * 2.0, scale * 1.2))
camera = bpy.context.object
point(camera, target)
camera.data.type = "ORTHO"
camera.data.ortho_scale = max(dimensions.x, dimensions.y) * 1.65
bpy.context.scene.camera = camera
bpy.ops.object.light_add(type="AREA", location=(scale, -scale, scale * 1.9))
light = bpy.context.object
light.data.energy = 2400
light.data.shape = "DISK"
light.data.size = scale
point(light, target)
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
