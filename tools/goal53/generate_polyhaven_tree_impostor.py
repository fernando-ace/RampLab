"""Render and export a CC0 multi-view tree impostor with an aerial canopy card."""
from __future__ import annotations

import hashlib
import json
import math
import os
from array import array
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
ASSET = ROOT / "tools/goal53/assets/polyhaven-tree-small-02"
SOURCE = ASSET / "tree_small_02_2k.gltf"
ALPHA = ASSET / "textures/tree_small_02_leaves_alpha_2k.png"
ATLAS = ASSET / "T_PolyHavenTreeSmall02_Impostor.png"
FBX = ASSET / "SM_PolyHavenTreeSmall02Impostor.fbx"
MANIFEST = ASSET / "impostor-provenance.json"
SIZE = 512
CAMERA_ORTHO = 5.3
TREE_CENTER_Z = 2.28
TREE_WIDTH_M = 5.3
TREE_HEIGHT_M = 5.3
TREE_MATERIAL = "PolyHaven_TreeSmall02_Impostor"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    if not SOURCE.is_file() or not ALPHA.is_file():
        raise FileNotFoundError("Download the Poly Haven glTF and leaf-alpha texture before generation")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    source_tree = next(obj for obj in bpy.context.scene.objects
                       if obj.type == "MESH" and "tree_small_02_LOD0" in obj.name)

    alpha_image = bpy.data.images.load(str(ALPHA), check_existing=True)
    for material in source_tree.data.materials:
        if material and "leaves" in material.name.lower():
            material.use_nodes = True
            nodes = material.node_tree.nodes
            principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
            alpha = nodes.new("ShaderNodeTexImage")
            alpha.image = alpha_image
            material.node_tree.links.new(alpha.outputs["Color"], principled.inputs["Alpha"])
            material.surface_render_method = "DITHERED"

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = SIZE
    scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_depth = "8"
    scene.camera = None
    scene.world.color = (0.16, 0.17, 0.16)
    center = Vector((0.0, 0.0, TREE_CENTER_Z))
    camera_data = bpy.data.cameras.new("TreeImpostorCamera")
    camera = bpy.data.objects.new("TreeImpostorCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = CAMERA_ORTHO
    scene.camera = camera

    def area(name: str, loc: tuple[float, float, float], energy: float,
             size: float, color: tuple[float, float, float]) -> None:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        data.color = color
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = loc
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()

    area("TreeImpostor_Key", (-4.0, -6.0, 8.0), 2100.0, 6.0, (1.0, 0.95, 0.86))
    area("TreeImpostor_Fill", (5.0, -3.0, 4.5), 900.0, 5.0, (0.82, 0.9, 1.0))
    area("TreeImpostor_Rim", (0.0, 5.0, 7.0), 1500.0, 5.0, (0.9, 1.0, 0.82))

    if os.environ.get("RAMPLAB_GOAL53_REUSE_TREE_ATLAS") != "1":
        tile_paths = []
        for view in range(9):
            if view == 8:
                # The fixed airport Overview looks down steeply. A top-facing
                # foliage card preserves the canopy silhouette from aerial views.
                camera.location = (0.0, 0.0, 12.0)
                camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
                tile = ASSET / f".tree_small_02_view_{view}.png"
                if not tile.is_file():
                    scene.render.filepath = str(tile)
                    bpy.ops.render.render(write_still=True)
                tile_paths.append(tile)
                continue
            angle = math.tau * view / 8.0
            camera.location = (math.cos(angle) * 12.0, math.sin(angle) * 12.0, TREE_CENTER_Z)
            camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
            tile = ASSET / f".tree_small_02_view_{view}.png"
            if not tile.is_file():
                scene.render.filepath = str(tile)
                bpy.ops.render.render(write_still=True)
            tile_paths.append(tile)

        atlas_image = bpy.data.images.new("PolyHavenTreeSmall02ImpostorAtlas",
                                          width=SIZE * 9, height=SIZE, alpha=True)
        pixels = array("f", [0.0]) * (SIZE * 9 * SIZE * 4)
        for view, tile_path in enumerate(tile_paths):
            tile_image = bpy.data.images.load(str(tile_path), check_existing=False)
            tile_pixels = array("f", tile_image.pixels[:])
            for row in range(SIZE):
                src = row * SIZE * 4
                dst = (row * SIZE * 9 + view * SIZE) * 4
                pixels[dst:dst + SIZE * 4] = tile_pixels[src:src + SIZE * 4]
            bpy.data.images.remove(tile_image)
        atlas_image.pixels[:] = pixels
        atlas_image.filepath_raw = str(ATLAS)
        atlas_image.file_format = "PNG"
        atlas_image.save()
        for tile in tile_paths:
            tile.unlink()
    elif not ATLAS.is_file():
        raise FileNotFoundError("Atlas reuse requested but generated tree atlas is missing")

    # Two crossed vertical planes with separately rendered back faces provide
    # four cardinal silhouettes while halving masked pixel overdraw.
    vertices = []
    faces = []
    face_uvs = []
    for plane in range(2):
        angle = math.pi * plane / 2.0
        normal = Vector((math.cos(angle), math.sin(angle), 0.0))
        right = Vector((-math.sin(angle), math.cos(angle), 0.0))
        for direction, view in ((1.0, plane * 2), (-1.0, plane * 2 + 4)):
            r = right * direction
            base = len(vertices)
            for point in (-r * (TREE_WIDTH_M / 2.0), r * (TREE_WIDTH_M / 2.0)):
                vertices.append((point.x, point.y, 0.0))
            for point in (r * (TREE_WIDTH_M / 2.0), -r * (TREE_WIDTH_M / 2.0)):
                vertices.append((point.x, point.y, TREE_HEIGHT_M))
            # The pair of triangles faces the requested direction and uses its
            # matching atlas view; duplicate back faces receive the opposite view.
            faces.extend(((base, base + 1, base + 2), (base, base + 2, base + 3)))
            u0, u1 = view / 9.0, (view + 1) / 9.0
            face_uvs.extend((((u0, 0.0), (u1, 0.0), (u1, 1.0)),
                             ((u0, 0.0), (u1, 1.0), (u0, 1.0))))
    # A shallow top-facing canopy card supplies the missing silhouette from
    # elevated airport cameras; it is edge-on from the apron and ground views.
    canopy_z = TREE_HEIGHT_M - 0.18
    canopy_width = TREE_WIDTH_M * 0.86
    base = len(vertices)
    vertices.extend(((-canopy_width / 2.0, -canopy_width / 2.0, canopy_z),
                     ( canopy_width / 2.0, -canopy_width / 2.0, canopy_z),
                     ( canopy_width / 2.0,  canopy_width / 2.0, canopy_z),
                     (-canopy_width / 2.0,  canopy_width / 2.0, canopy_z)))
    faces.extend(((base, base + 1, base + 2), (base, base + 2, base + 3)))
    u0, u1 = 8.0 / 9.0, 1.0
    face_uvs.extend((((u0, 0.0), (u1, 0.0), (u1, 1.0)),
                     ((u0, 0.0), (u1, 1.0), (u0, 1.0))))
    mesh = bpy.data.meshes.new("PolyHavenTreeSmall02ImpostorMesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="AtlasUV")
    for polygon, uv_coords in zip(mesh.polygons, face_uvs):
        for loop_index, coordinate in zip(polygon.loop_indices, uv_coords):
            uv.data[loop_index].uv = coordinate
    material = bpy.data.materials.new(TREE_MATERIAL)
    material.use_nodes = True
    material.node_tree.nodes.clear()
    output = material.node_tree.nodes.new("ShaderNodeOutputMaterial")
    principled = material.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    principled.inputs["Roughness"].default_value = 0.88
    principled.inputs["Alpha"].default_value = 1.0
    material.node_tree.links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    tree = bpy.data.objects.new("SM_PolyHavenTreeSmall02Impostor", mesh)
    scene.collection.objects.link(tree)
    tree.data.materials.append(material)
    bpy.ops.object.select_all(action="DESELECT")
    tree.select_set(True)
    bpy.context.view_layer.objects.active = tree
    result = bpy.ops.export_scene.fbx(filepath=str(FBX), use_selection=True,
        object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-X", axis_up="Z", path_mode="AUTO",
        add_leaf_bones=False, bake_anim=False)
    if "FINISHED" not in result:
        raise RuntimeError(f"FBX export failed: {result}")
    manifest = {
        "asset": "Tree Small 02",
        "publisher": "Poly Haven",
        "author": "Rico Cilliers",
        "source_page": "https://polyhaven.com/a/tree_small_02",
        "license": "CC0 1.0 Universal",
        "license_url": "https://polyhaven.com/license",
        "acquisition": "Public Poly Haven API/CDN; no account, terms acceptance, or spend.",
        "source_gltf_sha256": sha(SOURCE),
        "leaf_alpha_sha256": sha(ALPHA),
        "generator": "tools/goal53/generate_polyhaven_tree_impostor.py",
        "blender_version": bpy.app.version_string,
        "approach": "Eight Blender-rendered cardinal views and one top-down canopy view of the CC0 model are composited into one RGBA atlas. Four cardinal views map to two crossed static planes; the aerial view maps to one horizontal crown card for steep camera angles.",
        "atlas": str(ATLAS.relative_to(ROOT)).replace("\\", "/"),
        "atlas_sha256": sha(ATLAS),
        "mesh": str(FBX.relative_to(ROOT)).replace("\\", "/"),
        "mesh_sha256": sha(FBX),
        "mesh_bytes": FBX.stat().st_size,
        "geometry": {"vertical_impostor_planes": 4, "horizontal_canopy_planes": 1, "triangles": len(faces), "dimensions_m": [TREE_WIDTH_M, TREE_WIDTH_M, TREE_HEIGHT_M]},
        "suggested_instance_scale": 2.0,
        "rights": "Source model and textures are CC0. The rendered atlas and low-cost crossed-plane mesh are modifications of that CC0 source.",
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("GOAL53_POLYHAVEN_TREE_IMPOSTOR", json.dumps(manifest))


if __name__ == "__main__":
    main()
