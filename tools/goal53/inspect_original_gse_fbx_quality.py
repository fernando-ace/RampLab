"""Report geometric and UV degeneracies in a generated original-GSE FBX."""

from pathlib import Path
import json
import sys

import bpy


def source_path() -> Path:
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(arguments) != 1:
        raise SystemExit("usage: blender --background --python inspect_original_gse_fbx_quality.py -- <mesh.fbx>")
    return Path(arguments[0]).resolve()


def inspect(path: Path) -> dict[str, object]:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    result: dict[str, object] = {"file": str(path), "mesh_objects": len(objects), "meshes": []}
    details = []
    for obj in objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        uv_layer = mesh.uv_layers.active
        zero_area_faces = sum(poly.area <= 1e-12 for poly in mesh.polygons)
        zero_area_triangles = 0
        zero_uv_triangles = 0
        if uv_layer:
            for triangle in mesh.loop_triangles:
                coords = [uv_layer.data[index].uv for index in triangle.loops]
                uv_area = abs((coords[1].x-coords[0].x)*(coords[2].y-coords[0].y)
                              - (coords[1].y-coords[0].y)*(coords[2].x-coords[0].x)) * 0.5
                if uv_area <= 1e-14:
                    zero_uv_triangles += 1
                points = [mesh.vertices[index].co for index in triangle.vertices]
                if (points[1]-points[0]).cross(points[2]-points[0]).length <= 1e-12:
                    zero_area_triangles += 1
            try:
                mesh.calc_tangents(uvmap=uv_layer.name)
                tangent_samples = [
                    {"loop": loop.index, "vertex": loop.vertex_index,
                     "position": list(mesh.vertices[loop.vertex_index].co),
                     "normal_length": loop.normal.length,
                     "uv": list(uv_layer.data[loop.index].uv),
                     "tangent_length": loop.tangent.length}
                    for loop in mesh.loops if loop.tangent.length <= 1e-8]
                zero_tangent_loops = len(tangent_samples)
            except RuntimeError as error:
                zero_tangent_loops = None
                tangent_samples = []
                tangent_error = str(error)
            else:
                tangent_error = None
        else:
            zero_uv_triangles = None
            zero_tangent_loops = None
            tangent_error = "missing UV layer"
            for triangle in mesh.loop_triangles:
                points = [mesh.vertices[index].co for index in triangle.vertices]
                if (points[1]-points[0]).cross(points[2]-points[0]).length <= 1e-12:
                    zero_area_triangles += 1
        details.append({
            "object": obj.name,
            "vertices": len(mesh.vertices),
            "polygons": len(mesh.polygons),
            "non_tri_quad_polygons": sum(len(poly.vertices) > 4 for poly in mesh.polygons),
            "triangles": len(mesh.loop_triangles),
            "material_slots": len(mesh.materials),
            "active_uv": uv_layer.name if uv_layer else None,
            "zero_area_faces": zero_area_faces,
            "zero_area_triangles": zero_area_triangles,
            "zero_uv_triangles": zero_uv_triangles,
            "zero_tangent_loops": zero_tangent_loops,
            "degenerate_tangent_samples": tangent_samples if uv_layer else [],
            "tangent_error": tangent_error,
        })
    result["meshes"] = details
    return result


print("GOAL53_ORIGINAL_GSE_FBX_QUALITY", json.dumps(inspect(source_path()), indent=2))
