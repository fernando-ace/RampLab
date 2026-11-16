"""Flatten the licensed CC0 regional turboprop GLB for Unreal static-mesh import."""

from pathlib import Path
import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/3dassets-aircraft-fleet-and-airfield-review/regional-turboprop-airliner.glb"
DESTINATION = ROOT / "Intermediate/goal53-static-fbx/regional-turboprop-airliner.fbx"
DESTINATION.parent.mkdir(parents=True, exist_ok=True)

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if len(meshes) != 32:
    raise RuntimeError(f"Expected the documented 32 source meshes, found {len(meshes)}")

bpy.ops.object.select_all(action="DESELECT")
for obj in meshes:
    obj.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
aircraft = bpy.context.view_layer.objects.active
aircraft.name = "SM_CC0RegionalTurbopropAirliner"

lod_objects = [aircraft]
lod_stats = [{"lod": 0, "triangles": sum(len(poly.vertices) - 2 for poly in aircraft.data.polygons)}]
for lod_index, ratio in ((1, 0.35), (2, 0.12)):
    lod = aircraft.copy()
    lod.data = aircraft.data.copy()
    lod.name = f"LOD{lod_index}_SM_CC0RegionalTurbopropAirliner"
    aircraft.users_collection[0].objects.link(lod)
    bpy.context.view_layer.objects.active = lod
    lod.select_set(True)
    modifier = lod.modifiers.new(f"LOD{lod_index} quadric reduction", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    lod_objects.append(lod)
    lod_stats.append({
        "lod": lod_index,
        "target_triangle_ratio": ratio,
        "triangles": sum(len(poly.vertices) - 2 for poly in lod.data.polygons),
    })
    bpy.ops.object.select_all(action="DESELECT")

bpy.ops.object.select_all(action="DESELECT")
for lod in lod_objects:
    lod.select_set(True)
bpy.context.view_layer.objects.active = aircraft
bpy.ops.export_scene.fbx(
    filepath=str(DESTINATION), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
    use_tspace=True, add_leaf_bones=False, path_mode="AUTO", embed_textures=False,
)
if not DESTINATION.is_file() or DESTINATION.stat().st_size == 0:
    raise RuntimeError("Regional turboprop FBX export failed")

bpy.context.view_layer.update()
corners = [aircraft.matrix_world @ Vector(corner) for corner in aircraft.bound_box]
dimensions = [
    max(point[i] for point in corners) - min(point[i] for point in corners)
    for i in range(3)
]
print(
    "GOAL53_CC0_REGIONAL_TURBOPROP_FBX_EXPORTED "
    f"path={DESTINATION} bytes={DESTINATION.stat().st_size} "
    f"source_meshes={len(meshes)} lods={lod_stats} "
    f"materials={len(aircraft.data.materials)} dimensions_blender_m={dimensions}"
)
