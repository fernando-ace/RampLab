"""Extract Tevy's hierarchy into Unreal static-mesh FBX parts.

Input must be produced by prepare_uncompressed_glb_for_blender.py.  The source
GLB remains intact; the vehicle and each of its three trailers are exported as
separate static meshes with world transforms baked relative to each named node
pivot.  Source UVs, material slots, and PBR images are retained.
"""

import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "tools/goal53/assets/tevy-baggage-tractor/Intermediate/baggage-tractor-train-textured-blender.glb"
OUT = ROOT / "Intermediate/goal53-static-fbx"
OUT.mkdir(parents=True, exist_ok=True)
TEXTURE_OUT = ROOT / "tools/goal53/assets/tevy-baggage-tractor/textures"
TEXTURE_OUT.mkdir(parents=True, exist_ok=True)


def join_part(asset_name: str, source_objects: list, pivot: Vector):
    bpy.ops.object.select_all(action="DESELECT")
    rotate_to_forward_x = Matrix.Rotation(math.radians(90), 4, "Z")
    move_to_pivot = Matrix.Translation(-pivot)
    pieces = []
    for source in source_objects:
        mesh = source.data.copy()
        mesh.transform(rotate_to_forward_x @ move_to_pivot @ source.matrix_world)
        mesh.update()
        obj = bpy.data.objects.new(asset_name + "_piece", mesh)
        bpy.context.collection.objects.link(obj)
        obj.select_set(True)
        pieces.append(obj)

    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = asset_name
    root.data.name = asset_name + "_Geometry"
    for polygon in root.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    return root


def export_group(root, filepath: Path):
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        path_mode="COPY",
        embed_textures=True,
    )
    print("GOAL53_TEVY_FBX", json.dumps({
        "asset": root.name,
        "path": str(filepath),
        "bounds_m": [round(float(v), 4) for v in root.dimensions],
        "triangles": sum(len(poly.vertices) - 2 for poly in root.data.polygons),
        "materials": [material.name for material in root.data.materials],
        "bytes": filepath.stat().st_size,
    }))
    # Blender's glTF importer decodes the KTX2 sources, then the FBX exporter
    # writes PNG image data without an extension into the sibling .fbm folder.
    # Copy those exact payloads with explicit extensions for Unreal's texture
    # importer; no image is re-encoded by this step.
    if filepath.stem == "TevyBaggageTractor":
        embedded = filepath.with_suffix(".fbm")
        for name in ("body_color", "nrm0", "rough0", "tyre_color"):
            source = embedded / name
            if not source.is_file():
                source = (ROOT / "tools/goal53/assets/tevy-baggage-tractor/Intermediate/textures"
                          / f"{name}_unpacked_rgb_ETC1_RGB_0_0_0000.png")
            if not source.is_file():
                raise RuntimeError(f"FBX export omitted decoded PBR texture: {source}")
            destination = TEXTURE_OUT / f"{name}.png"
            destination.write_bytes(source.read_bytes())
            print("GOAL53_TEVY_TEXTURE", json.dumps({
                "path": str(destination), "bytes": destination.stat().st_size
            }))
    bpy.data.objects.remove(root, do_unlink=True)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
by_name = {obj.name: obj for obj in objects}

tractor_names = {"body", "fittings", "wheel_FL_mesh", "wheel_FR_mesh", "wheel_RL_mesh", "wheel_RR_mesh"}
missing = tractor_names - by_name.keys()
if missing:
    raise RuntimeError(f"Missing named source tractor parts: {sorted(missing)}")
root = join_part("SM_TevyBaggageTractor", [by_name[n] for n in sorted(tractor_names)], Vector((0, 0, 0)))
export_group(root, OUT / "TevyBaggageTractor.fbx")

for index in range(1, 4):
    empty_name = f"cart_{index}"
    pivot_object = bpy.data.objects.get(empty_name)
    if pivot_object is None:
        raise RuntimeError(f"Missing named source trailer pivot: {empty_name}")
    prefix = f"cart_{index}_"
    names = {
        obj.name for obj in objects
        if obj.name.startswith(prefix)
        and (obj.name.endswith("_mesh") or obj.name.endswith("_fittings"))
    }
    names.add(f"drawbar_{index}_mesh")
    expected = {f"cart_{index}_mesh", f"cart_{index}_fittings", f"drawbar_{index}_mesh"}
    expected.update({
        f"cart_{index}_wheel_{corner}_mesh"
        for corner in ("FL", "FR", "RL", "RR")
    })
    missing = expected - names
    if missing:
        raise RuntimeError(f"Missing source trailer parts for {index}: {sorted(missing)}")
    root = join_part(
        f"SM_TevyBaggageCart{index}",
        [by_name[n] for n in sorted(names)],
        pivot_object.matrix_world.translation,
    )
    export_group(root, OUT / f"TevyBaggageCart{index}.fbx")
