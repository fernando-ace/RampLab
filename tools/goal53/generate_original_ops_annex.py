"""Generate the original RampLab airside operations and workshop annex.

Dimensions are metres. The long axis is X, the apron/service-bay facade faces
+Y, and +Z is up. All geometry and material definitions are project-authored.
Run with Blender 5.2 in background mode.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-structures/ops-annex"
OUT.mkdir(parents=True, exist_ok=True)
FBX = OUT / "SM_RampLabAirsideOpsAnnex.fbx"


def make_material(name: str, color: tuple[float, float, float], metallic: float, roughness: float):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in shader.inputs:
        shader.inputs["Coat Weight"].default_value = 0.24 if metallic < 0.5 else 0.08
        shader.inputs["Coat Roughness"].default_value = 0.31
    return material


MAT = {
    "cladding": make_material("Ops Annex | blue-grey insulated standing seam", (0.38, 0.43, 0.44), 0.48, 0.44),
    "cladding_light": make_material("Ops Annex | zinc-grey secondary panels", (0.58, 0.61, 0.60), 0.62, 0.38),
    "roof": make_material("Ops Annex | pre-weathered zinc roof", (0.50, 0.54, 0.54), 0.72, 0.37),
    "frame": make_material("Ops Annex | structural graphite steel", (0.09, 0.105, 0.11), 0.72, 0.38),
    "trim": make_material("Ops Annex | anodized aluminium trim", (0.69, 0.72, 0.70), 0.78, 0.27),
    "door": make_material("Ops Annex | insulated sectional service doors", (0.27, 0.32, 0.33), 0.42, 0.45),
    "glass": make_material("Ops Annex | neutral low-e glazing", (0.075, 0.17, 0.19), 0.16, 0.18),
    "glass_interior": make_material("Ops Annex | muted interior shadow", (0.075, 0.095, 0.096), 0.08, 0.76),
    "safety": make_material("Ops Annex | safety amber equipment paint", (0.91, 0.47, 0.035), 0.26, 0.39),
    "concrete": make_material("Ops Annex | sealed cast concrete plinth", (0.38, 0.39, 0.37), 0.05, 0.78),
    "light": make_material("Ops Annex | exterior LED diffuser", (0.91, 0.82, 0.62), 0.05, 0.22),
}

OBJECTS: list[bpy.types.Object] = []


def finish(obj, name: str, material, bevel: float = 0.0):
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if bevel and obj.type == "MESH":
        mod = obj.modifiers.new("Formed edge radius", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        for face in obj.data.polygons:
            face.use_smooth = len(face.vertices) <= 4
        normals = obj.modifiers.new("Weighted hard-surface normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=normals.name)
    OBJECTS.append(obj)
    return obj


def box(name, loc, dims, material, bevel=0.035):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material, min(bevel, min(dims) * 0.18) if bevel else 0.0)


def beam(name, start, end, radius, material, vertices=12):
    a, b = Vector(start), Vector(end)
    delta = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                         depth=delta.length, location=(a + b) * 0.5)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return finish(obj, name, material)


def roof_panel(name, x0, x1, y0, y1, z0, z1, material):
    vertices = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], [(0, 1, 2, 3)])
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    OBJECTS.append(obj)
    return obj


def gable_wall(name, x, half_depth, eave_z, ridge_z, thickness, material):
    """Close a workshop end with a real triangular insulated wall panel."""
    half = thickness * 0.5
    vertices = [
        (x - half, -half_depth, eave_z), (x - half, 0.0, ridge_z), (x - half, half_depth, eave_z),
        (x + half, -half_depth, eave_z), (x + half, 0.0, ridge_z), (x + half, half_depth, eave_z),
    ]
    faces = [
        (0, 1, 2), (3, 5, 4),
        (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0),
    ]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    OBJECTS.append(obj)
    return obj


def glazing_panel(name, x0, x1, z0, z1, y, material):
    box(name + " shadow cavity", ((x0 + x1) / 2, y, (z0 + z1) / 2),
        (x1 - x0, 0.075, z1 - z0), MAT["frame"], 0.012)
    box(name + " low-e pane", ((x0 + x1) / 2, y + 0.043, (z0 + z1) / 2),
        (x1 - x0 - 0.10, 0.018, z1 - z0 - 0.10), material, 0.008)


def create_building():
    # Workshop volume: 48 x 34 m; 12 m eaves and a 5 m pitched roof rise.
    # The frontage is laid out on a 10 m service-bay module.
    box("Workshop reinforced foundation", (-3.0, 0.0, 0.32), (49.0, 35.0, 0.64), MAT["concrete"], 0.12)
    box("Workshop west insulated wall", (-27.0, -0.1, 6.25), (0.42, 34.6, 11.5), MAT["cladding"], 0.06)
    box("Workshop rear insulated wall", (-3.0, -17.0, 6.25), (48.4, 0.42, 11.5), MAT["cladding"], 0.06)
    box("Workshop east fire wall", (21.0, -0.1, 6.25), (0.42, 34.6, 11.5), MAT["cladding_light"], 0.06)

    # Apron-facing bay piers and insulated sectional doors.
    facade_y = 17.0
    for index, center_x in enumerate((-22.0, -12.0, -2.0, 8.0, 18.0), start=1):
        box(f"Bay {index} structural portal", (center_x, facade_y, 6.25),
            (0.46, 0.62, 11.5), MAT["frame"], 0.05)
        if index <= 4:
            # 7.2 m door opening with clear upper vision lites.
            door_center = center_x + 5.0
            box(f"Bay {index} insulated sectional door", (door_center, facade_y + 0.03, 4.55),
                (8.65, 0.28, 8.1), MAT["door"], 0.07)
            for rib in range(1, 15):
                z = 0.72 + rib * 0.48
                box(f"Bay {index} sectional door rib {rib:02d}", (door_center, facade_y + 0.19, z),
                    (8.48, 0.045, 0.035), MAT["trim"], 0.009)
            for pane in range(5):
                x = door_center - 3.15 + pane * 1.575
                box(f"Bay {index} upper vision lite {pane + 1}", (x, facade_y + 0.205, 8.34),
                    (1.36, 0.027, 0.66), MAT["glass"], 0.022)
            for side in (-1, 1):
                box(f"Bay {index} safety jamb {side}", (door_center + side * 4.52, facade_y + 0.2, 4.5),
                    (0.13, 0.11, 8.8), MAT["safety"], 0.025)
                box(f"Bay {index} amber dock bumper {side}", (door_center + side * 4.86, facade_y + 0.58, 0.74),
                    (0.36, 0.42, 0.72), MAT["safety"], 0.08)
            # Safety stop and a restrained bay number, embossed as geometry.
            box(f"Bay {index} number plaque", (door_center, facade_y + 0.22, 9.35),
                (1.22, 0.10, 0.52), MAT["frame"], 0.055)
            bpy.ops.object.text_add(location=(door_center, facade_y + 0.285, 9.21),
                                    rotation=(math.pi / 2, 0, math.pi))
            txt = bpy.context.object
            txt.name = f"Bay {index} number"
            txt.data.body = f"0{index}"
            txt.data.align_x = "CENTER"
            txt.data.align_y = "CENTER"
            txt.data.size = 0.33
            txt.data.extrude = 0.003
            txt.data.materials.append(MAT["trim"])
            bpy.ops.object.convert(target="MESH")
            OBJECTS.append(bpy.context.object)
        else:
            # A walk-in personnel door between the final service bays.
            box("Workshop personnel door", (center_x - 4.65, facade_y + 0.07, 2.2),
                (1.65, 0.20, 3.6), MAT["door"], 0.05)
            box("Workshop personnel door vision pane", (center_x - 4.65, facade_y + 0.20, 2.8),
                (0.73, 0.04, 1.15), MAT["glass"], 0.025)
            beam("Workshop door pull", (center_x - 4.1, facade_y + 0.24, 1.8),
                 (center_x - 4.1, facade_y + 0.24, 2.25), 0.025, MAT["trim"])

    # Perimeter cladding rails and standing-seam ribs break up large flat panels.
    for z in (1.25, 11.55):
        box(f"Apron facade continuous steel channel {z}", (-3.0, facade_y + 0.14, z),
            (48.4, 0.20, 0.26), MAT["trim"], 0.035)
    for x in range(-25, 21, 2):
        if any(abs(x - (cx + 5.0)) < 4.7 for cx in (-22.0, -12.0, -2.0, 8.0)):
            continue
        box(f"Apron facade seam {x}", (x, facade_y + 0.225, 10.0), (0.035, 0.025, 2.85), MAT["cladding_light"], 0.009)
    for x in range(-25, 21, 2):
        box(f"Rear facade standing seam {x}", (x, -17.24, 6.2), (0.032, 0.027, 10.5), MAT["cladding_light"], 0.008)
    for y in range(-15, 16, 2):
        box(f"West wall standing seam {y}", (-27.24, y, 6.2), (0.027, 0.032, 10.5), MAT["cladding_light"], 0.008)

    # Long low-pitch standing-seam roof with mechanically distinct ridge/cap.
    eave_z, ridge_z, half_depth = 12.1, 16.5, 17.3
    roof_panel("Workshop north roof skin", -27.5, 21.5, -half_depth, 0.0, eave_z, ridge_z, MAT["roof"])
    roof_panel("Workshop south roof skin", -27.5, 21.5, 0.0, half_depth, ridge_z, eave_z, MAT["roof"])
    gable_wall("Workshop west triangular insulated gable", -27.0, half_depth, eave_z, ridge_z, 0.42, MAT["cladding"])
    gable_wall("Workshop east triangular insulated gable", 21.0, half_depth, eave_z, ridge_z, 0.42, MAT["cladding_light"])
    for x in range(-27, 22):
        beam(f"Roof standing seam north {x}", (x, -17.45, 12.02),
             (x, 0.0, 16.53), 0.023, MAT["trim"], 8)
        beam(f"Roof standing seam south {x}", (x, 0.0, 16.53),
             (x, 17.45, 12.02), 0.023, MAT["trim"], 8)
    box("Ridge cap", (-3.0, 0.0, ridge_z + 0.11), (49.4, 0.82, 0.22), MAT["trim"], 0.09)
    for x in (-19.0, -4.0, 11.0):
        box(f"Ridge smoke ventilator base {x}", (x, 0.0, 16.75), (4.6, 3.0, 0.42), MAT["frame"], 0.11)
        box(f"Ridge smoke ventilator louver {x}", (x, 0.0, 17.38), (4.1, 2.75, 0.78), MAT["cladding_light"], 0.16)
        for vent in range(7):
            box(f"Ridge ventilator slot {x} {vent}", (x - 1.5 + vent * 0.5, -1.39, 17.39),
                (0.08, 0.035, 0.45), MAT["frame"], 0.018)

    # An attached two-storey glazed operations office, visibly distinct from the workshop.
    office_x, office_y = 35.0, -1.0
    box("Office plinth", (office_x, office_y, 0.3), (23.4, 26.2, 0.6), MAT["concrete"], 0.11)
    box("Office east core", (46.0, office_y, 5.7), (0.45, 25.8, 10.4), MAT["cladding"], 0.05)
    box("Office rear core", (office_x, -13.85, 5.7), (22.7, 0.42, 10.4), MAT["cladding_light"], 0.05)
    box("Office apron-side core", (office_x, 11.85, 5.7), (22.7, 0.38, 10.4), MAT["frame"], 0.04)
    box("Office north end core", (24.0, office_y, 5.7), (0.42, 25.2, 10.4), MAT["cladding_light"], 0.05)
    for floor in range(2):
        z0 = 1.35 + floor * 4.6
        z1 = z0 + 3.4
        glazing_panel(f"Office curtain wall floor {floor + 1}", 25.0, 44.7, z0, z1, 12.11, MAT["glass"])
        for x in range(26, 45, 3):
            beam(f"Office curtain wall mullion {floor} {x}", (x, 12.23, z0 + 0.05),
                 (x, 12.23, z1 - 0.05), 0.045, MAT["trim"], 8)
        beam(f"Office curtain wall transom {floor}", (25.0, 12.23, z0 + 1.7),
             (44.7, 12.23, z0 + 1.7), 0.034, MAT["trim"], 8)
    box("Office projecting sunshade", (35.0, 12.62, 9.85), (22.6, 1.05, 0.34), MAT["trim"], 0.09)
    for x in (26.2, 43.8):
        beam(f"Office sunshade hanger {x}", (x, 12.25, 8.75), (x, 12.95, 9.78), 0.035, MAT["frame"])
    # Flat office roof parapet, roof hatch, and commercial HVAC equipment.
    box("Office roof slab", (35.0, -1.0, 11.15), (23.8, 26.5, 0.56), MAT["roof"], 0.08)
    for x in (23.3, 46.7):
        box(f"Office roof parapet end {x}", (x, -1.0, 11.75), (0.22, 26.5, 0.72), MAT["cladding_light"], 0.04)
    for y in (-14.1, 12.1):
        box(f"Office roof parapet side {y}", (35.0, y, 11.75), (23.8, 0.22, 0.72), MAT["cladding_light"], 0.04)
    for x, y in ((29.0, -7.5), (37.0, -7.5), (29.0, 1.5), (37.0, 1.5)):
        box(f"Office rooftop HVAC curb {x} {y}", (x, y, 11.6), (3.1, 2.5, 0.38), MAT["frame"], 0.07)
        box(f"Office rooftop HVAC cabinet {x} {y}", (x, y, 12.28), (2.65, 2.08, 1.05), MAT["cladding_light"], 0.11)
        for side in (-1, 1):
            for slot in range(5):
                box(f"HVAC grille {x} {y} {side} {slot}",
                    (x - 0.85 + slot * 0.42, y + side * 1.05, 12.28),
                    (0.19, 0.045, 0.56), MAT["frame"], 0.025)

    # Office entry vestibule, canopy, pier lights, and a modest fictional sign.
    box("Office entry vestibule", (35.0, 13.15, 2.0), (5.4, 2.15, 4.0), MAT["frame"], 0.08)
    box("Office entry glass", (35.0, 14.25, 2.0), (4.85, 0.055, 3.34), MAT["glass"], 0.025)
    for x in (33.8, 35.0, 36.2):
        beam(f"Entry curtain wall mullion {x}", (x, 14.30, 0.5), (x, 14.30, 3.52), 0.035, MAT["trim"], 8)
    box("Office entry canopy", (35.0, 14.4, 4.27), (7.0, 2.2, 0.28), MAT["trim"], 0.09)
    for x in (32.2, 37.8):
        beam(f"Entry canopy tie {x}", (x, 13.45, 4.0), (x, 14.6, 4.2), 0.04, MAT["frame"])
    box("Office sign backer", (35.0, 12.20, 8.9), (12.5, 0.28, 1.15), MAT["frame"], 0.07)
    bpy.ops.object.text_add(location=(35.0, 12.36, 8.9), rotation=(math.pi / 2, 0, math.pi))
    sign = bpy.context.object
    sign.name = "RampLab airside operations lettering"
    sign.data.body = "RAMP OPERATIONS"
    sign.data.align_x = "CENTER"
    sign.data.align_y = "CENTER"
    sign.data.size = 0.57
    sign.data.extrude = 0.006
    sign.data.materials.append(MAT["trim"])
    bpy.ops.object.convert(target="MESH")
    OBJECTS.append(bpy.context.object)

    # Manufactured details: downpipes, amber door beacons, wall packs, and bollards.
    for x in (-26.3, 20.0):
        for y in (-15.8, 15.8):
            beam(f"Rain downpipe {x} {y}", (x, y, 0.55), (x, y, 11.7), 0.065, MAT["trim"], 12)
            box(f"Downpipe shoe {x} {y}", (x, y, 0.82), (0.28, 0.22, 0.46), MAT["frame"], 0.04)
    for bay, x in enumerate((-17.0, -7.0, 3.0, 13.0), start=1):
        box(f"Bay {bay} exterior wall luminaire", (x, 17.52, 10.65), (0.95, 0.20, 0.34), MAT["frame"], 0.08)
        box(f"Bay {bay} LED lens", (x, 17.64, 10.63), (0.72, 0.055, 0.13), MAT["light"], 0.045)
        box(f"Bay {bay} amber warning beacon", (x + 4.15, 17.58, 10.55), (0.24, 0.18, 0.34), MAT["safety"], 0.055)
    for x in (31.3, 38.7):
        box(f"Vestibule wall luminaire {x}", (x, 12.45, 5.3), (0.48, 0.15, 0.28), MAT["light"], 0.06)
    for bay, x in enumerate((-22.0, -12.0, -2.0, 8.0), start=1):
        for side in (-1, 1):
            beam(f"Bay {bay} door guide rail {side}", (x + 0.7, 17.18, 0.9),
                 (x + 0.7, 17.18, 8.45), 0.038, MAT["trim"], 8)

    # Four equipment curbs on the north roof with access rails.
    for x in (-21.0, -8.0, 5.0, 17.0):
        box(f"Workshop rooftop plant curb {x}", (x, -10.0, 12.6), (4.8, 3.7, 0.54), MAT["frame"], 0.08)
        box(f"Workshop rooftop plant cabinet {x}", (x, -10.0, 13.55), (4.0, 3.0, 1.6), MAT["cladding_light"], 0.13)
        for slot in range(7):
            box(f"Workshop rooftop louver {x} {slot}", (x - 1.25 + slot * 0.42, -11.55, 13.55),
                (0.18, 0.06, 0.95), MAT["frame"], 0.026)

    return OBJECTS


def export_asset(objects):
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [obj for obj in objects if obj.type == "MESH"]
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = "SM_RampLabAirsideOpsAnnex"
    root.data.name = root.name + "_Geometry"
    bm = bmesh.new()
    bm.from_mesh(root.data)
    faces = [face for face in bm.faces if len(face.verts) > 4]
    if faces:
        bmesh.ops.triangulate(bm, faces=faces, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.to_mesh(root.data)
    bm.free()
    root.data.update()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.012)
    bpy.ops.object.mode_set(mode="OBJECT")
    for face in root.data.polygons:
        face.use_smooth = len(face.vertices) <= 4
    bpy.ops.export_scene.fbx(filepath=str(FBX), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, path_mode="AUTO", embed_textures=False)
    return root


def create_preview():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / "ops-annex-preview.png")
    scene.world.color = (0.14, 0.16, 0.17)
    bpy.ops.object.camera_add(location=(100, 120, 82))
    camera = bpy.context.object
    camera.data.lens = 55
    camera.rotation_euler = (Vector((7, 0, 7)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for location, power, size in (((-20, 35, 75), 18000, 45), ((55, -40, 55), 12000, 38), ((-45, -25, 40), 6500, 32)):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy, light.data.shape, light.data.size = power, "DISK", size
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
root = export_asset(create_building())
create_preview()
manifest = {
    "asset": root.name,
    "generator": "tools/goal53/generate_original_ops_annex.py",
    "source_file": FBX.name,
    "source_bytes": FBX.stat().st_size,
    "source_sha256": hashlib.sha256(FBX.read_bytes()).hexdigest(),
    "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "blender_version": bpy.app.version_string,
    "units": "metres; +X long axis, +Y apron/service facade, +Z up",
    "license": "Original RampLab project-authored geometry and material definitions; no third-party geometry, textures, logos, or copied drawings.",
    "references": [
        {"source": "https://www.tld-group.com/products/baggage-tractors/jet-16/", "use": "Industrial airport-vehicle/service-bay context; no branding, image, or geometry copied."},
        {"source": "https://www.mulag.de/en/ground-support-equipment/products/towing-tractors/comet-4d/", "use": "Published airport workshop/product support context; no branding, image, or geometry copied."}
    ],
    "dimensions_m": [round(root.dimensions.x, 3), round(root.dimensions.y, 3), round(root.dimensions.z, 3)],
    "mesh_vertices": len(root.data.vertices),
    "mesh_polygons": len(root.data.polygons),
    "material_slots": [slot.name for slot in root.data.materials],
    "preview": "ops-annex-preview.png",
}
(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_OPS_ANNEX_EXPORTED", json.dumps(manifest))
