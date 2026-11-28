"""Export the publisher's three GLB levels as native Unreal FBX LOD groups."""

import json
import math
import re
import struct
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[4]
ASSET_DIR = ROOT / "tools/goal53/assets/tevy-baggage-tractor"
OUT = ROOT / "Intermediate/goal53-static-fbx"
OUT.mkdir(parents=True, exist_ok=True)
SOURCES = [
    ASSET_DIR / "Intermediate" / "baggage-tractor-train-textured-blender.glb",
    ASSET_DIR / "Intermediate" / "baggage-tractor-train-lod1-textured-blender.glb",
    ASSET_DIR / "Intermediate" / "baggage-tractor-train-lod2-textured-blender.glb",
]
TRACTOR_PARTS = {"body", "fittings"}


def read_glb_triangle_count(path: Path) -> int:
    data = path.read_bytes()
    json_length, _ = struct.unpack_from("<II", data, 12)
    doc = json.loads(data[20:20 + json_length].decode("utf-8").rstrip(" \t\r\n\0"))
    total = 0
    for mesh in doc.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            accessor = doc["accessors"][primitive["indices"]]
            total += accessor["count"] // 3
    return total


def join_part(name: str, source_objects: list, pivot: Vector):
    bpy.ops.object.select_all(action="DESELECT")
    rotate_to_forward_x = Matrix.Rotation(math.radians(90), 4, "Z")
    move_to_pivot = Matrix.Translation(-pivot)
    pieces = []
    for source in source_objects:
        mesh = source.data.copy()
        mesh.transform(rotate_to_forward_x @ move_to_pivot @ source.matrix_world)
        mesh.update()
        obj = bpy.data.objects.new(name + "_piece", mesh)
        bpy.context.collection.objects.link(obj)
        obj.select_set(True)
        pieces.append(obj)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = name
    root.data.name = name + "_Geometry"
    for polygon in root.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    return root


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def export_lod_group(asset_name: str, output: Path):
    clear_scene()
    group = bpy.data.objects.new(asset_name, None)
    group.empty_display_type = "PLAIN_AXES"
    group["fbx_type"] = "LodGroup"
    bpy.context.collection.objects.link(group)
    levels = []
    for lod, source_path in enumerate(SOURCES):
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        bpy.ops.import_scene.gltf(filepath=str(source_path))
        objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        by_name = {obj.name: obj for obj in objects}
        if asset_name == "TevyBaggageTractor":
            names = TRACTOR_PARTS
            pivot = Vector((0, 0, 0))
        else:
            index = int(asset_name[-1])
            pivot_obj = bpy.data.objects.get(f"cart_{index}")
            if pivot_obj is None:
                raise RuntimeError(f"LOD{lod} is missing cart_{index} pivot")
            prefix = f"cart_{index}_"
            names = {
                obj.name for obj in objects
                if obj.name.startswith(prefix)
                and "wheel_" not in obj.name
                and (obj.name.endswith("_mesh") or obj.name.endswith("_fittings"))
            }
            names.add(f"drawbar_{index}_mesh")
            pivot = pivot_obj.matrix_world.translation.copy()
        missing = names - by_name.keys()
        if missing:
            raise RuntimeError(f"LOD{lod} {asset_name} missing parts: {sorted(missing)}")
        mesh = join_part(f"{asset_name}_LOD{lod}", [by_name[n] for n in sorted(names)], pivot)
        # Keep one material slot identity across all imported LODs. Blender
        # suffixes repeated source material datablocks as `.001`, while the
        # body material also carries a source LOD suffix. Unreal would treat
        # each as a new slot unless these names are normalized here.
        material_remap = {}
        for slot_index, material in enumerate(list(mesh.data.materials)):
            if material is None:
                continue
            canonical = re.sub(r"\.\d+$", "", material.name)
            canonical = re.sub(r"^baggage-tractor_body\d+$", "body", canonical)
            shared = bpy.data.materials.get(canonical)
            if shared is None:
                material.name = canonical
                shared = material
            mesh.data.materials[slot_index] = shared
            material_remap[material.name] = canonical
        mesh.parent = group
        mesh.matrix_parent_inverse = Matrix.Identity(4)
        mesh.location = (0, 0, 0)
        mesh.rotation_euler = (0, 0, 0)
        mesh.scale = (1, 1, 1)
        levels.append(mesh)
        keep = {group, mesh}
        for obj in list(bpy.context.scene.objects):
            if obj not in keep and obj not in levels:
                bpy.data.objects.remove(obj, do_unlink=True)
        print("GOAL53_TEVY_LOD_LEVEL", json.dumps({
            "asset": asset_name,
            "lod": lod,
            "source_triangles": read_glb_triangle_count(source_path),
            "part_triangles": sum(len(poly.vertices) - 2 for poly in mesh.data.polygons),
            "materials": [m.name for m in mesh.data.materials],
            "material_remap": material_remap,
        }))

    bpy.ops.object.select_all(action="DESELECT")
    group.select_set(True)
    for mesh in levels:
        mesh.select_set(True)
    bpy.context.view_layer.objects.active = group
    bpy.ops.export_scene.fbx(
        filepath=str(output),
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
    print("GOAL53_TEVY_LOD_GROUP", json.dumps({
        "asset": asset_name,
        "path": str(output),
        "lod_count": len(levels),
        "bytes": output.stat().st_size,
    }))


for name in (
    "TevyBaggageTractor",
    "TevyBaggageCart1",
    "TevyBaggageCart2",
    "TevyBaggageCart3",
):
    export_lod_group(name, OUT / f"{name}.fbx")


def export_wheel_lod_group(asset_name: str, source_names: list[str], output: Path):
    """Export a wheel mesh around its source-authored axle pivot for visual roll."""
    clear_scene()
    group = bpy.data.objects.new(asset_name, None)
    group.empty_display_type = "PLAIN_AXES"
    group["fbx_type"] = "LodGroup"
    bpy.context.collection.objects.link(group)
    levels = []
    for lod, source_path in enumerate(SOURCES):
        bpy.ops.import_scene.gltf(filepath=str(source_path))
        by_name = {obj.name: obj for obj in bpy.context.scene.objects if obj.type == "MESH"}
        source = by_name.get(source_names[lod])
        if source is None or source.parent is None:
            raise RuntimeError(f"LOD{lod} is missing wheel mesh/pivot {source_names[lod]}")
        wheel = join_part(f"{asset_name}_LOD{lod}", [source], source.parent.matrix_world.translation.copy())
        material_remap = {}
        for slot_index, material in enumerate(list(wheel.data.materials)):
            if material is None:
                continue
            canonical = re.sub(r"\.\d+$", "", material.name)
            shared = bpy.data.materials.get(canonical)
            if shared is None:
                material.name = canonical
                shared = material
            wheel.data.materials[slot_index] = shared
            material_remap[material.name] = canonical
        wheel.parent = group
        wheel.matrix_parent_inverse = Matrix.Identity(4)
        wheel.location = (0, 0, 0)
        wheel.rotation_euler = (0, 0, 0)
        wheel.scale = (1, 1, 1)
        levels.append(wheel)
        keep = {group, wheel}
        for obj in list(bpy.context.scene.objects):
            if obj not in keep and obj not in levels:
                bpy.data.objects.remove(obj, do_unlink=True)
        print("GOAL53_TEVY_WHEEL_LOD", json.dumps({
            "asset": asset_name,
            "lod": lod,
            "part_triangles": sum(len(poly.vertices) - 2 for poly in wheel.data.polygons),
            "materials": [m.name for m in wheel.data.materials],
            "material_remap": material_remap,
        }))
    bpy.ops.object.select_all(action="DESELECT")
    group.select_set(True)
    for wheel in levels:
        wheel.select_set(True)
    bpy.context.view_layer.objects.active = group
    bpy.ops.export_scene.fbx(
        filepath=str(output), use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z",
        axis_up="Y", mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, path_mode="COPY", embed_textures=False)
    print("GOAL53_TEVY_WHEEL_GROUP", json.dumps({
        "asset": asset_name, "path": str(output), "lod_count": len(levels), "bytes": output.stat().st_size}))


for asset_name, source_names in (
    ("TevyTractorWheelLeft", ["wheel_FL_mesh"] * 3),
    ("TevyTractorWheelRight", ["wheel_FR_mesh"] * 3),
    ("TevyCartWheelLeft", [f"cart_1_wheel_FL_mesh"] * 3),
    ("TevyCartWheelRight", [f"cart_1_wheel_FR_mesh"] * 3),
):
    export_wheel_lod_group(asset_name, source_names, OUT / f"{asset_name}.fbx")
