"""Export the complete CC0 tractor-and-three-cart source as a static LOD group."""

import math
import re
from pathlib import Path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[4]
ASSET_DIR = ROOT / "tools/goal53/assets/tevy-baggage-tractor"
SOURCES = [
    ASSET_DIR / "Intermediate/baggage-tractor-train-textured-blender.glb",
    ASSET_DIR / "Intermediate/baggage-tractor-train-lod1-textured-blender.glb",
    ASSET_DIR / "Intermediate/baggage-tractor-train-lod2-textured-blender.glb",
]
OUTPUT = ROOT / "Intermediate/goal53-static-fbx/TevyStaticBaggageTrain.fbx"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

for source in SOURCES:
    if not source.is_file():
        raise FileNotFoundError(source)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
group = bpy.data.objects.new("TevyStaticBaggageTrain", None)
group.empty_display_type = "PLAIN_AXES"
group["fbx_type"] = "LodGroup"
bpy.context.collection.objects.link(group)
levels = []
rotate_to_forward_x = Matrix.Rotation(math.radians(90), 4, "Z")

for lod, source_path in enumerate(SOURCES):
    existing_objects = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(source_path))
    pieces = []
    for source in [obj for obj in bpy.context.scene.objects if obj not in existing_objects and obj.type == "MESH"]:
        mesh = source.data.copy()
        mesh.transform(rotate_to_forward_x @ source.matrix_world)
        mesh.update()
        obj = bpy.data.objects.new(f"TevyStaticBaggageTrain_LOD{lod}_piece", mesh)
        bpy.context.collection.objects.link(obj)
        pieces.append(obj)
    if not pieces:
        raise RuntimeError(f"No source meshes in {source_path}")
    bpy.ops.object.select_all(action="DESELECT")
    for piece in pieces:
        piece.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    mesh = bpy.context.object
    mesh.name = f"TevyStaticBaggageTrain_LOD{lod}"
    mesh.data.name = mesh.name + "_Geometry"
    for polygon in mesh.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    for index, material in enumerate(list(mesh.data.materials)):
        if material is None:
            continue
        canonical = re.sub(r"\.\d+$", "", material.name)
        canonical = re.sub(r"^baggage-tractor_body\d+$", "body", canonical)
        shared = bpy.data.materials.get(canonical)
        if shared is None:
            material.name = canonical
            shared = material
        mesh.data.materials[index] = shared
    mesh.parent = group
    mesh.matrix_parent_inverse = Matrix.Identity(4)
    mesh.location = (0, 0, 0)
    mesh.rotation_euler = (0, 0, 0)
    mesh.scale = (1, 1, 1)
    levels.append(mesh)
    keep = {group, mesh, *levels}
    for obj in list(bpy.context.scene.objects):
        if obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    triangles = sum(len(poly.vertices) - 2 for poly in mesh.data.polygons)
    print(f"GOAL53_TEVY_STATIC_TRAIN_LOD lod={lod} triangles={triangles} materials={[m.name for m in mesh.data.materials]}")

bpy.ops.object.select_all(action="DESELECT")
group.select_set(True)
for mesh in levels:
    mesh.select_set(True)
bpy.context.view_layer.objects.active = group
bpy.ops.export_scene.fbx(
    filepath=str(OUTPUT),
    use_selection=True,
    object_types={"MESH", "EMPTY"},
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z",
    axis_up="Y",
    mesh_smooth_type="FACE",
    use_tspace=True,
    add_leaf_bones=False,
    path_mode="COPY",
    embed_textures=False,
)
print(f"GOAL53_TEVY_STATIC_TRAIN_EXPORT path={OUTPUT} bytes={OUTPUT.stat().st_size} lods={len(levels)}")
