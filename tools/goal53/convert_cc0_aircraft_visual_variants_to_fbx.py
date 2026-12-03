"""Prepare documented CC0 aircraft variants as Unreal static meshes with LODs."""

from __future__ import annotations

from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "tools/goal53/assets/cc0-aircraft-visual-variants"
DESTINATION_DIR = ROOT / "Intermediate/goal53-static-fbx"
DESTINATION_DIR.mkdir(parents=True, exist_ok=True)

ASSETS = (
    {
        "source": "twin-turboprop-commuter.glb",
        "name": "SM_CC0TwinTurbopropCommuter",
        "meshes": 27,
        "materials": 11,
        "ratios": (0.35, 0.12),
    },
    {
        "source": "regional-jet-airliner.glb",
        "name": "SM_CC0RegionalJetAirliner",
        "meshes": 30,
        "materials": 10,
        "ratios": (0.35, 0.12),
    },
    {
        "source": "midsize-business-jet.glb",
        "name": "SM_CC0MidsizeBusinessJet",
        "meshes": 31,
        "materials": 11,
        "ratios": (0.35, 0.12),
    },
)


def triangles(obj: bpy.types.Object) -> int:
    return sum(len(poly.vertices) - 2 for poly in obj.data.polygons)


for asset in ASSETS:
    source = SOURCE_DIR / asset["source"]
    if not source.is_file():
        raise FileNotFoundError(source)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(meshes) != asset["meshes"]:
        raise RuntimeError(f"{asset['source']}: expected {asset['meshes']} meshes, got {len(meshes)}")

    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    aircraft = bpy.context.view_layer.objects.active
    aircraft.name = asset["name"]
    aircraft.data.name = asset["name"] + "_Geometry"
    if len(aircraft.data.materials) != asset["materials"]:
        raise RuntimeError(
            f"{asset['source']}: expected {asset['materials']} material slots, "
            f"got {len(aircraft.data.materials)}"
        )

    lod_objects = [aircraft]
    lod_stats = [{"lod": 0, "triangles": triangles(aircraft)}]
    for lod_index, ratio in enumerate(asset["ratios"], start=1):
        lod = aircraft.copy()
        lod.data = aircraft.data.copy()
        lod.name = f"LOD{lod_index}_{asset['name']}"
        aircraft.users_collection[0].objects.link(lod)
        bpy.context.view_layer.objects.active = lod
        bpy.ops.object.select_all(action="DESELECT")
        lod.select_set(True)
        modifier = lod.modifiers.new(f"LOD{lod_index} quadric reduction", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        lod_objects.append(lod)
        lod_stats.append({
            "lod": lod_index,
            "target_triangle_ratio": ratio,
            "triangles": triangles(lod),
        })

    destination = DESTINATION_DIR / (asset["name"].removeprefix("SM_CC0") + ".fbx")
    bpy.ops.object.select_all(action="DESELECT")
    for lod in lod_objects:
        lod.select_set(True)
    bpy.context.view_layer.objects.active = aircraft
    bpy.ops.export_scene.fbx(
        filepath=str(destination),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        path_mode="AUTO",
        embed_textures=False,
    )
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f"FBX export failed: {destination}")
    bpy.context.view_layer.update()
    print(
        "GOAL53_CC0_AIRCRAFT_VARIANT_EXPORTED "
        f"asset={asset['name']} source={source.name} bytes={destination.stat().st_size} "
        f"source_meshes={len(meshes)} materials={len(aircraft.data.materials)} "
        f"lods={lod_stats} dimensions_blender_m={tuple(round(v, 3) for v in aircraft.dimensions)}"
    )
