"""Convert the permissive CC0 aircraft GLB to one Unreal static-mesh FBX."""

from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/3dassets-narrow-body-twinjet-airliner.glb"
DESTINATION = ROOT / "tools/goal53/assets/3dassets-narrow-body-twinjet-airliner-static.fbx"

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if not meshes:
    raise RuntimeError("Source aircraft contains no mesh objects")

bpy.ops.object.select_all(action="DESELECT")
for obj in meshes:
    obj.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
aircraft = bpy.context.view_layer.objects.active
aircraft.name = "SM_CC0NarrowBodyAirliner"

for obj in bpy.context.scene.objects:
    obj.select_set(obj is aircraft)

bpy.ops.export_scene.fbx(
    filepath=str(DESTINATION),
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

if not DESTINATION.is_file() or DESTINATION.stat().st_size == 0:
    raise RuntimeError("FBX export did not produce a nonempty file")

bpy.context.view_layer.update()
bounds = [aircraft.matrix_world @ Vector(corner) for corner in aircraft.bound_box]
dimensions = [
    max(point[i] for point in bounds) - min(point[i] for point in bounds)
    for i in range(3)
]
print(
    "GOAL53_AIRCRAFT_FBX_EXPORTED "
    f"path={DESTINATION} bytes={DESTINATION.stat().st_size} "
    f"mesh_objects=1 materials={len(aircraft.data.materials)} dimensions={dimensions}"
)
