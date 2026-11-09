"""Convert selected Polyfork Airport GLBs to ground-pivoted static FBX meshes."""

import bpy
import json
from pathlib import Path
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/polyfork-airport-ccby"
DESTINATION = ROOT / "Intermediate/goal53-static-fbx"
ASSETS = [
    ("control-tower-c95a65", "polyfork-control-tower-c95a65"),
    ("windsock-d5df79", "polyfork-windsock-d5df79"),
]
DESTINATION.mkdir(parents=True, exist_ok=True)

for source_name, output_name in ASSETS:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    source_path = SOURCE / f"{source_name}.glb"
    output_path = DESTINATION / f"{output_name}.fbx"
    bpy.ops.import_scene.gltf(filepath=str(source_path))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh imported from {source_path}")
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in meshes:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        mesh = bpy.context.view_layer.objects.active
    else:
        mesh = meshes[0]

    mesh.data.transform(mesh.matrix_world)
    mesh.location = (0.0, 0.0, 0.0)
    mesh.rotation_euler = (0.0, 0.0, 0.0)
    mesh.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    corners = [Vector(corner) for corner in mesh.bound_box]
    low = Vector(tuple(min(point[axis] for point in corners) for axis in range(3)))
    high = Vector(tuple(max(point[axis] for point in corners) for axis in range(3)))
    origin = Vector(((low.x + high.x) * 0.5, (low.y + high.y) * 0.5, low.z))
    mesh.data.transform(Matrix.Translation(-origin))
    mesh.name = f"SM_{output_name}"

    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.export_scene.fbx(
        filepath=str(output_path),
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
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"FBX export failed: {output_path}")
    print(json.dumps({
        "source": str(source_path),
        "fbx": str(output_path),
        "bytes": output_path.stat().st_size,
        "dimensions_m": [round(value, 4) for value in (high - low)],
        "triangles": sum(len(poly.vertices) - 2 for poly in mesh.data.polygons),
        "materials": len(mesh.data.materials),
    }))
