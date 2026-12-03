"""Generate an original, detailed static airport hangar for the Demo Airport.

All dimensions are metres; +X is the long axis, +Y faces the apron, and +Z is up.
The model is project-authored and uses no copied meshes, logos, or textures.
Run with Blender 5.2 background mode.
"""

from pathlib import Path
import hashlib
import json
import math

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-structures"
OUT.mkdir(parents=True, exist_ok=True)
DEST = OUT / "SM_RampLabMaintenanceHangar.fbx"


def material(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1.0)
    node.inputs["Metallic"].default_value = metallic
    node.inputs["Roughness"].default_value = roughness
    return mat


M = {
    "wall": material("Hangar | cool grey standing seam", (0.38, 0.43, 0.44), 0.58, 0.39),
    "roof": material("Hangar | zinc roof panels", (0.52, 0.57, 0.57), 0.72, 0.31),
    "dark": material("Hangar | graphite structural steel", (0.075, 0.095, 0.098), 0.68, 0.35),
    "trim": material("Hangar | anodized aluminium trim", (0.69, 0.72, 0.70), 0.78, 0.27),
    "door": material("Hangar | insulated sliding door panels", (0.29, 0.35, 0.36), 0.38, 0.42),
    "glass": material("Hangar | blue grey low-e glazing", (0.055, 0.18, 0.205), 0.42, 0.2),
    "sign": material("Hangar | sign panel", (0.045, 0.075, 0.082), 0.31, 0.37),
    "letter": material("Hangar | sign lettering", (0.88, 0.77, 0.49), 0.18, 0.34),
    "safety": material("Hangar | safety yellow", (0.9, 0.48, 0.035), 0.2, 0.36),
    "concrete": material("Hangar | foundation concrete", (0.25, 0.27, 0.27), 0.05, 0.77),
}


def finish(obj, name, mat, bevel=0.0):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel and obj.type == "MESH":
        modifier = obj.modifiers.new("Small manufactured edge radius", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        normal = obj.modifiers.new("Weighted surface normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=normal.name)
    return obj


def box(name, location, dimensions, mat, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, min(bevel, min(dimensions) * 0.18) if bevel else 0.0)


def beam(name, start, end, radius, mat, vertices=10):
    start, end = Vector(start), Vector(end)
    delta = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=delta.length,
                                        location=(start + end) * 0.5)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return finish(obj, name, mat)


def curved_roof():
    """Create a segmented cylindrical barrel shell with fixed roof panels."""
    length, radius, eave, nx, na = 66.0, 23.0, 9.0, 36, 48
    vertices, faces, material_ids = [], [], []
    for ix in range(nx + 1):
        y = -length * 0.5 + length * ix / nx
        for ia in range(na + 1):
            angle = math.pi * ia / na
            x = radius * math.cos(angle)
            z = eave + radius * math.sin(angle)
            vertices.append((x, y, z))
    for ix in range(nx):
        for ia in range(na):
            a = ix * (na + 1) + ia
            b = (ix + 1) * (na + 1) + ia
            faces.append((a, b, b + 1, a + 1))
            center_angle = (ia + 0.5) * math.pi / na
            skylight = any(abs(center_angle - strip) < 0.055
                           for strip in (0.78, math.pi * 0.5, 2.36))
            material_ids.append(1 if skylight else 0)
    mesh = bpy.data.meshes.new("BarrelVaultRoofPanels")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(M["roof"])
    mesh.materials.append(M["glass"])
    mesh.update()
    obj = bpy.data.objects.new("Curved standing seam roof with daylight strips", mesh)
    bpy.context.collection.objects.link(obj)
    for poly, material_id in zip(mesh.polygons, material_ids):
        poly.material_index = material_id
    return obj


def curved_roof_ribs():
    """Build every arched portal rib as one efficient swept-tube mesh."""
    radius, eave = 23.0, 9.0
    segments, sides = 48, 8
    vertices, faces = [], []
    for y in range(-32, 33, 2):
        first = len(vertices)
        for segment in range(segments + 1):
            angle = math.pi * segment / segments
            center = Vector((radius * math.cos(angle), float(y),
                             eave + radius * math.sin(angle)))
            radial = Vector((math.cos(angle), 0.0, math.sin(angle)))
            across = Vector((0.0, 1.0, 0.0))
            for side in range(sides):
                phi = math.tau * side / sides
                vertices.append(tuple(center + 0.075 * (math.cos(phi) * across
                                                         + math.sin(phi) * radial)))
        for segment in range(segments):
            for side in range(sides):
                a = first + segment * sides + side
                b = first + segment * sides + (side + 1) % sides
                faces.append((a, b, b + sides, a + sides))
        faces.append(tuple(first + i for i in reversed(range(sides))))
        last = first + segments * sides
        faces.append(tuple(last + i for i in range(sides)))
    mesh = bpy.data.meshes.new("ContinuousArchedPortalRibs")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(M["dark"])
    mesh.update()
    obj = bpy.data.objects.new("Continuous swept portal frame ribs", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build_hangar():
    made = []
    add = lambda obj: made.append(obj) or obj
    length, radius, eave = 66.0, 23.0, 9.0
    # Foundation, apron-level sill and insulated end wall.
    add(box("Reinforced continuous foundation plinth", (0, 0, 0.30),
            (radius * 2 + 0.6, length + 0.8, 0.60), M["concrete"], 0.12))
    for side in (-1, 1):
        x = side * (radius - 0.3)
        add(box("Long insulated side wall", (x, 0, eave * 0.5),
                (0.55, length, eave), M["wall"], 0.06))
        # Vertical standing-seam ribs and structural stanchions give a real
        # industrial scale to both long facades.
        for i in range(53):
            y = -length * 0.5 + 0.5 + i * (length - 1.0) / 52
            add(box("Sidewall standing seam", (x + side * 0.31, y, eave * 0.5),
                    (0.075, 0.055, eave - 0.8), M["trim"], 0.012))
        for y in (-31.0, -23.0, -15.0, -7.0, 1.0, 9.0, 17.0, 25.0, 31.0):
            add(box("Portal frame column", (x + side * 0.43, y, eave * 0.5),
                    (0.42, 0.42, eave), M["dark"], 0.06))
        add(box("Continuous wall base flashing", (x + side * 0.40, 0, 0.70),
                (0.12, length - 1.0, 0.38), M["trim"], 0.025))

    # Arched roof and evenly spaced curved portal ribs.
    add(curved_roof())
    add(curved_roof_ribs())

    # Apron-facing arch end wall, built in cladding bays around the main doors.
    front_y = length * 0.5 - 0.15
    add(box("Front gable end wall", (0, front_y, eave * 0.5),
            (radius * 2, 0.50, eave), M["wall"], 0.025))
    door_width, door_height = 40.0, 17.5
    for panel in range(6):
        x = -door_width * 0.5 + door_width * (panel + 0.5) / 6
        add(box("Hangar sliding door leaf", (x, front_y + 0.31, door_height * 0.5),
                (door_width / 6 - 0.12, 0.22, door_height), M["door"], 0.06))
        for rib in range(1, 12):
            z = door_height * rib / 12
            add(box("Insulated door horizontal reveal", (x, front_y + 0.45, z),
                    (door_width / 6 - 0.22, 0.065, 0.045), M["trim"], 0.012))
    for x in (-door_width * 0.5 - 0.4, door_width * 0.5 + 0.4):
        add(box("Heavy sliding door jamb", (x, front_y + 0.24, door_height * 0.5),
                (0.80, 0.75, door_height + 0.45), M["dark"], 0.10))
        add(box("Safety bumper", (x, front_y + 0.70, 0.75), (0.75, 0.32, 1.5), M["safety"], 0.09))
    add(box("Door head beam", (0, front_y + 0.14, door_height + 0.48),
            (door_width + 2.2, 0.85, 0.95), M["dark"], 0.12))
    # Corrugated infill above the door follows the arch with tapered panels.
    for i in range(23):
        x = -22.0 + i * 2.0
        top = eave + math.sqrt(max(0.0, radius * radius - x * x))
        bottom = door_height if abs(x) < door_width * 0.5 else eave
        if top <= bottom:
            continue
        add(box("Arched end-wall infill bay", (x, front_y, (top + bottom) * 0.5),
                (1.88, 0.50, top - bottom), M["wall"], 0.035))
        add(box("Arched facade seam", (x - 0.94, front_y + 0.30, (top + bottom) * 0.5),
                (0.045, 0.055, top - bottom), M["trim"], 0.01))

    # The opposite gable is fully enclosed; no open end exposes the terrain
    # through the barrel vault in the Hangar and overview camera views.
    rear_y = -length * 0.5 + 0.15
    for i in range(23):
        x = -22.0 + i * 2.0
        top = eave + math.sqrt(max(0.0, radius * radius - x * x))
        add(box("Rear insulated gable panel", (x, rear_y, top * 0.5),
                (1.88, 0.50, top), M["wall"], 0.035))
        add(box("Rear gable vertical seam", (x - 0.94, rear_y - 0.30, top * 0.5),
                (0.045, 0.055, top - 0.25), M["trim"], 0.01))

    # Apron-facing office wing: glass lobby, metal spandrels, sunshade canopy.
    office_x, office_y, office_len, office_depth, office_h = 30.0, 22.5, 18.0, 13.0, 8.0
    add(box("FBO office insulated rear and end walls", (office_x, office_y, office_h * 0.5),
            (office_depth, office_len, office_h), M["wall"], 0.12))
    add(box("FBO apron-side curtain wall", (office_x, office_y + office_len * 0.5 + 0.08, 4.6),
            (office_depth - 1.0, 0.16, 5.8), M["glass"], 0.025))
    for i in range(9):
        x = office_x - (office_depth - 1.0) * 0.5 + i * (office_depth - 1.0) / 8
        add(box("FBO curtain-wall mullion", (x, office_y + office_len * 0.5 + 0.19, 4.6),
                (0.16, 0.20, 5.8), M["trim"], 0.035))
    for z in (2.0, 7.15):
        add(box("FBO curtain-wall transom", (office_x, office_y + office_len * 0.5 + 0.20, z),
                (office_depth - 0.9, 0.20, 0.14), M["trim"], 0.03))
    add(box("FBO entry canopy", (office_x, office_y + office_len * 0.5 + 1.7, 7.1),
            (office_depth + 2.4, 3.2, 0.38), M["dark"], 0.12))
    for x in (office_x - 5.5, office_x + 5.5):
        add(box("FBO canopy support", (x, office_y + office_len * 0.5 + 2.4, 3.6),
                (0.24, 0.24, 7.0), M["trim"], 0.06))
    for y in (office_y - 7.0, office_y + 1.0):
        add(box("FBO rooftop mechanical enclosure", (office_x, y, 8.7),
                (3.8, 4.0, 1.4), M["dark"], 0.12))

    # Continuous roof gutters, downpipes, emergency lights, and apron signage.
    for side in (-1, 1):
        x = side * (radius + 0.28)
        add(box("Eaves gutter", (x, 0, eave + 0.08), (0.34, length, 0.30), M["trim"], 0.08))
        for y in (-30.0, -15.0, 0.0, 15.0, 30.0):
            add(beam("Rainwater downpipe", (x, y, 0.7), (x, y, eave), 0.09, M["trim"]))
    office_front_y = office_y + office_len * 0.5 + 0.55
    add(box("FBO sign fascia", (office_x, office_front_y, 10.2), (11.0, 0.42, 2.1), M["sign"], 0.10))
    text = bpy.data.curves.new("Original non-branded FBO sign", "FONT")
    text.body = "RAMP LAB  |  AVIATION"
    text.align_x = "CENTER"
    text.align_y = "CENTER"
    text.size = 0.88
    text.extrude = 0.018
    sign = bpy.data.objects.new("RAMP LAB AVIATION facade letters", text)
    bpy.context.collection.objects.link(sign)
    sign.location = (office_x, office_front_y + 0.25, 10.2)
    sign.rotation_euler[0] = -math.pi * 0.5
    sign.data.materials.append(M["letter"])
    bpy.context.view_layer.objects.active = sign
    sign.select_set(True)
    bpy.ops.object.convert(target="MESH")
    made.append(bpy.context.object)

    return made


def export_mesh(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = "SM_RampLabMaintenanceHangar"
    root.data.name = root.name + "_Geometry"
    for polygon in root.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    bpy.ops.export_scene.fbx(filepath=str(DEST), use_selection=True,
        object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, path_mode="AUTO", embed_textures=False)


def preview(objects):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / "original-hangar-preview.png")
    scene.world.color = (0.12, 0.13, 0.14)
    bpy.ops.object.camera_add(location=(115.0, 145.0, 78.0))
    camera = bpy.context.object
    camera.data.lens = 52
    camera.rotation_euler = (Vector((0.0, 2.0, 12.0)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for location, power, size in (((30, 80, 100), 17000, 55), ((-65, -30, 70), 11000, 45), ((30, -80, 50), 8000, 35)):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy, light.data.shape, light.data.size = power, "DISK", size
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
model = build_hangar()
export_mesh(model)
preview(model)
manifest = {
    "asset": "SM_RampLabMaintenanceHangar",
    "generator": "tools/goal53/generate_original_hangar.py",
    "file": DEST.name,
    "bytes": DEST.stat().st_size,
    "sha256": hashlib.sha256(DEST.read_bytes()).hexdigest(),
    "blender_version": bpy.app.version_string,
    "license": "Original RampLab project-authored geometry and material definitions. No third-party mesh, texture, logo, or copied drawing.",
    "units": "metres; +X long axis, +Y apron-facing facade, +Z up",
    "design_reference": "Dimensions and components are an original composite informed by public ACRP terminal-planning literature and manufacturer hangar photographs; no reference image is redistributed.",
    "preview": "original-hangar-preview.png",
}
(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_HANGAR_EXPORTED", json.dumps(manifest))
