"""Render the public Polyfork Airport kit container dolly for Goal 53 review."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "tools/goal53/assets/polyfork-airport-review/container-dolly-0e4b32.glb"
OUT = ROOT / "evidence/goal53/asset-research-review"
OUT.mkdir(parents=True, exist_ok=True)
IMAGE = OUT / "polyfork-container-dolly-review.png"
REPORT = OUT / "polyfork-container-dolly-review.json"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
bpy.context.view_layer.update()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector(tuple(min(p[k] for p in points) for k in range(3)))
hi = Vector(tuple(max(p[k] for p in points) for k in range(3)))
dims = hi - lo
center = (lo + hi) * 0.5
for obj in bpy.context.scene.objects:
    obj.matrix_world.translation -= center
extent = max(dims)

ground = bpy.data.materials.new("Review ground")
ground.diffuse_color = (0.055, 0.068, 0.078, 1)
bpy.ops.mesh.primitive_plane_add(size=max(dims.x, dims.y) * 3.0, location=(0, 0, -dims.z * 0.5 - 0.02))
bpy.context.object.data.materials.append(ground)
light_scale = (extent / 40.0) ** 2
for loc, power, size in [((-extent, -extent * 1.2, extent * 1.6), 52000 * light_scale, extent), ((extent * 1.1, extent * 0.8, extent * 1.2), 38000 * light_scale, extent * 0.8), ((extent * 0.2, -extent * 0.1, extent * 2.1), 26000 * light_scale, extent)]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    light = bpy.context.object
    light.data.energy = power
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector((0, 0, 0.15)) - light.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.camera_add(location=(extent * 1.8, -extent * 2.7, extent * 1.55))
camera = bpy.context.object
camera.data.type = "ORTHO"
camera.data.ortho_scale = max(dims.x, dims.z) * 1.7
camera.rotation_euler = (Vector((0, 0, 0.12)) - camera.location).to_track_quat("-Z", "Y").to_euler()
scene = bpy.context.scene
scene.camera = camera
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 64
scene.render.resolution_x = 1800
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(IMAGE)
scene.world.color = (0.15, 0.17, 0.2)
scene.view_settings.view_transform = "AgX"
bpy.ops.render.render(write_still=True)
triangles = sum(sum(max(0, len(poly.vertices) - 2) for poly in obj.data.polygons) for obj in meshes)
REPORT.write_text(json.dumps({"source": "https://polyfork.dev/asset/container-dolly-0e4b32", "download_url": "https://polyfork.dev/cdn/container-dolly-0e4b32.glb", "license": "CC BY 4.0", "attribution": "Container Dolly by Polyfork, https://polyfork.dev/asset/container-dolly-0e4b32, CC BY 4.0", "dimensions_m": [round(v, 3) for v in dims], "triangles": triangles, "mesh_objects": len(meshes), "sha256": "1E0717E284EF59BEC152AEF6CB24ABC43D7144D974EEA418AC3EC24E420AC8CA", "disposition": "REVIEWED_NOT_INTEGRATED: a flat-bed ULD dolly with side guides, not a baggage cart train; modest low-poly detail would not address the close GSE quality gap."}, indent=2) + "\n", encoding="utf-8")
print("POLYFORK_DOLLY_REVIEW", REPORT.read_text(encoding="utf-8"))
