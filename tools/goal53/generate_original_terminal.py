"""Generate an original RampLab FBO terminal and three FBX mesh LODs.

Dimensions are metres; +X follows the terminal facade, +Y faces the apron,
and +Z is up. The model is wholly project-authored.
"""

from pathlib import Path
import hashlib
import json
import math
import os

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-structures"
LOD_DIR = OUT / "lods"
OUT.mkdir(parents=True, exist_ok=True)
LOD_DIR.mkdir(parents=True, exist_ok=True)
NAME = "SM_RampLabFboTerminal"
SOURCE = OUT / f"{NAME}.fbx"
LOD_SOURCE = LOD_DIR / f"{NAME}.fbx"


def mat(name, color, metallic=0.0, roughness=0.5):
    value = bpy.data.materials.new(name)
    value.diffuse_color = (*color, 1.0)
    value.use_nodes = True
    shader = value.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return value


M = {
    "wall": mat("FBO | warm mineral composite cladding", (0.55, 0.52, 0.45), 0.12, 0.48),
    "metal": mat("FBO | graphite anodized aluminium", (0.12, 0.16, 0.17), 0.72, 0.31),
    "roof": mat("FBO | light grey standing-seam roof", (0.62, 0.66, 0.64), 0.67, 0.32),
    "glass": mat("FBO | blue-grey insulated curtain wall", (0.045, 0.16, 0.19), 0.52, 0.18),
    "glass_light": mat("FBO | reflective upper clerestory", (0.14, 0.28, 0.29), 0.44, 0.22),
    "stone": mat("FBO | honed dark stone base", (0.19, 0.23, 0.23), 0.05, 0.78),
    "wood": mat("FBO | cedar sunshade slats", (0.36, 0.19, 0.085), 0.03, 0.59),
    "sign": mat("FBO | deep green sign enamel", (0.035, 0.09, 0.08), 0.30, 0.34),
    "letter": mat("FBO | ivory sign lettering", (0.89, 0.84, 0.68), 0.12, 0.36),
    "concrete": mat("FBO | reinforced foundation", (0.29, 0.31, 0.30), 0.02, 0.82),
    "safety": mat("FBO | amber safety marker", (0.92, 0.46, 0.045), 0.13, 0.36),
    "solar_cell": mat("FBO | blue-black photovoltaic glass", (0.026, 0.071, 0.105), 0.54, 0.19),
    "solar_frame": mat("FBO | photovoltaic aluminium framing", (0.37, 0.42, 0.43), 0.74, 0.28),
    "solar_grid": mat("FBO | photovoltaic cell separators", (0.10, 0.17, 0.20), 0.58, 0.24),
}


def finish(obj, name, material=None, radius=0.0):
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if radius and obj.type == "MESH":
        bevel = obj.modifiers.new("Small architectural edge bevel", "BEVEL")
        bevel.width = radius
        bevel.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=bevel.name)
        normal = obj.modifiers.new("Weighted facade normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=normal.name)
    return obj


def box(name, location, dims, material, radius=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material, min(radius, min(dims) * 0.15) if radius else 0.0)


def cylinder(name, location, radius, depth, material, vertices=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    return finish(bpy.context.object, name, material)


def add_text(name, body, location, size, material):
    data = bpy.data.curves.new(name, "FONT")
    data.body = body
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.size = size
    data.extrude = 0.018
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    # Blender text faces local +Z. The apron facade faces +Y, so rotate
    # the lettering toward +Y (the previous sign read backwards from apron).
    obj.rotation_euler[0] = -math.pi * 0.5
    data.materials.append(material)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    # Blender's converted font faces away from the apron in the exported
    # axis convention. Mirror the glyph geometry once so both preview and
    # Unreal's one-sided material show normally readable copy.
    obj.scale.x = -1.0
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def add_standing_seam_roof():
    """Add one efficient raised-profile mesh across the FBO's roof membrane."""
    vertices, faces = [], []
    roof_z = 8.74
    y0, y1 = -12.9, 12.9
    cross_section = ((-.055, 0.0), (-.033, .024), (-.020, .052),
                     (.020, .052), (.033, .024), (.055, 0.0))
    seam_centres = [(-40.0 + index * .62) for index in range(130)]
    for centre in seam_centres:
        offset = len(vertices)
        for y in (y0, y1):
            vertices.extend((centre + x, y, roof_z + z) for x, z in cross_section)
        for section in range(len(cross_section) - 1):
            faces.append((offset + section, offset + section + 1,
                          offset + len(cross_section) + section + 1,
                          offset + len(cross_section) + section))
        faces.extend(((offset, offset + len(cross_section),
                       offset + len(cross_section) + 1, offset + 1),
                      (offset + len(cross_section) - 1, offset + 2 * len(cross_section) - 1,
                       offset + 2 * len(cross_section) - 2, offset + len(cross_section) - 2)))
    mesh = bpy.data.meshes.new("FBO_StandingSeamRoof_IntegratedMesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(clean_customdata=True)
    mesh.update()
    obj = bpy.data.objects.new("Raised folded standing-seam roof ribs", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(M["roof"])
    return obj


def add_solar_roof_arrays(add):
    """Add two restrained, serviceable PV fields on the landside roof plane."""
    modules_x, modules_y = 6, 4
    module_w, module_d = 1.48, .93
    pitch_x, pitch_y = 1.58, 1.05
    roof_z = 8.792
    for array_index, centre_x in enumerate((-20.5, 15.5), start=1):
        centre_y = 7.0
        x0 = centre_x - (modules_x - 1) * pitch_x * .5
        y0 = centre_y - (modules_y - 1) * pitch_y * .5
        array_width = (modules_x - 1) * pitch_x + module_w
        array_depth = (modules_y - 1) * pitch_y + module_d
        # Low-profile aluminium rails and short feet keep the photovoltaic field
        # grounded on the metal roof without a visually heavy support structure.
        for side in (-1, 1):
            add(box(f"PV array {array_index} transverse support rail",
                (centre_x, centre_y + side * array_depth * .31, roof_z + .075),
                (array_width + .24, .075, .11), M["solar_frame"], .018))
        for row in range(modules_y):
            for column in range(modules_x):
                x = x0 + column * pitch_x
                y = y0 + row * pitch_y
                z = roof_z + .19
                # Dark glass laminates have thin silver perimeter rails; faint
                # crossbars break the large surfaces at real module scale.
                add(box(f"PV array {array_index} module glass",
                    (x, y, z), (module_w, module_d, .035), M["solar_cell"], .018))
                for side in (-1, 1):
                    add(box(f"PV array {array_index} module side frame",
                        (x + side * (module_w - .05) * .5, y, z + .022),
                        (.045, module_d, .026), M["solar_frame"], .008))
                    add(box(f"PV array {array_index} module end frame",
                        (x, y + side * (module_d - .05) * .5, z + .022),
                        (module_w, .045, .026), M["solar_frame"], .008))
                for divider in (-1, 1):
                    add(box(f"PV array {array_index} cell separator",
                        (x + divider * module_w / 6, y, z + .021),
                        (.012, module_d - .09, .009), M["solar_grid"], .003))
                add(box(f"PV array {array_index} cell crossbar",
                    (x, y, z + .021), (module_w - .09, .012, .009), M["solar_grid"], .003))


def build_terminal():
    made = []
    add = lambda obj: made.append(obj) or obj
    length, depth, wall_h = 82.0, 25.0, 8.2
    apron_y = depth * 0.5

    add(box("Raised continuous foundation and lobby plinth", (0, 0, 0.35),
            (length + 0.8, depth + 0.8, 0.7), M["concrete"], 0.12))
    add(box("Honed stone base course", (0, 0, 1.15), (length, depth, 1.0), M["stone"], 0.09))
    add(box("Upper mineral-clad terminal volume", (0, 0, 5.25),
            (length, depth, wall_h - 2.0), M["wall"], 0.08))
    add(box("Deep roof overhang", (0, 0, wall_h), (length + 2.0, depth + 2.0, 0.42), M["metal"], 0.11))
    add(box("Roof membrane and parapet cap", (0, 0, wall_h + 0.36),
            (length + 1.0, depth + 1.0, 0.36), M["roof"], 0.08))
    add(add_standing_seam_roof())
    add_solar_roof_arrays(add)

    # The apron facade is a full-height lobby curtain wall set between broad
    # mineral-clad end piers, with separate glass bays and three transoms.
    glass_x0, glass_x1 = -30.0, 30.0
    add(box("Apron-facing curtain-wall glazing", ((glass_x0 + glass_x1) * 0.5,
            apron_y + 0.12, 4.65), (glass_x1 - glass_x0, 0.18, 6.7), M["glass"], 0.025))
    for index in range(25):
        x = glass_x0 + index * (glass_x1 - glass_x0) / 24
        add(box("Curtain-wall vertical mullion", (x, apron_y + 0.26, 4.65),
                (0.13, 0.20, 6.8), M["metal"], 0.025))
    for z in (1.45, 2.15, 5.05, 7.7):
        add(box("Curtain-wall transom rail", (0, apron_y + 0.27, z),
                (60.2, 0.20, 0.14), M["metal"], 0.025))

    # Recessed lobby entry and a deep supported canopy with cedar sunshades.
    add(box("Recessed double entrance doors", (-5.0, apron_y + 0.28, 2.55),
            (5.6, 0.28, 3.8), M["glass_light"], 0.04))
    for x in (-8.0, -5.0, -2.0):
        add(box("Entrance door stile", (x, apron_y + 0.47, 2.55),
                (0.12, 0.16, 3.85), M["metal"], 0.025))
    canopy_y = apron_y + 3.0
    add(box("Floating timber-and-metal arrival canopy", (-5.0, canopy_y, 7.25),
            (26.0, 5.5, 0.48), M["metal"], 0.12))
    for i in range(38):
        x = -18.0 + i * 0.70
        add(box("Cedar canopy sunshade blade", (x, apron_y + 1.4, 7.57),
                (0.11, 2.55, 0.16), M["wood"], 0.025))
    for x in (-15.5, 5.5):
        add(box("Canopy structural post", (x, canopy_y + 1.5, 3.8),
                (0.28, 0.28, 7.1), M["metal"], 0.05))

    # A projecting two-storey FBO lobby lounge creates a clear entry silhouette.
    wing_x, wing_y = -31.0, 14.0
    add(box("Lounge wing projecting volume", (wing_x, wing_y, 7.4),
            (19.0, 9.0, 5.2), M["wall"], 0.11))
    add(box("Lounge wing panoramic glazing", (wing_x, wing_y + 4.55, 7.4),
            (16.5, 0.18, 4.1), M["glass_light"], 0.025))
    for x in (wing_x - 8.0, wing_x - 4.0, wing_x, wing_x + 4.0, wing_x + 8.0):
        add(box("Lounge wing vertical window frame", (x, wing_y + 4.72, 7.4),
                (0.13, 0.22, 4.2), M["metal"], 0.02))
    add(box("Lounge wing roof terrace parapet", (wing_x, wing_y, 10.3),
            (20.0, 10.0, 0.36), M["roof"], 0.06))

    # Service wing: a high equipment door and horizontal ventilation louvers.
    for x in (34.0, 37.0):
        add(box("Service loading door jamb", (x, apron_y + 0.22, 3.2),
                (0.40, 0.44, 6.0), M["metal"], 0.04))
    add(box("Service loading door", (35.5, apron_y + 0.25, 3.0),
            (2.7, 0.20, 5.3), M["stone"], 0.04))
    for z in (1.2, 1.65, 2.1, 2.55, 3.0, 3.45, 3.9, 4.35, 4.8):
        add(box("Service door horizontal rib", (35.5, apron_y + 0.38, z),
                (2.45, 0.08, 0.055), M["roof"], 0.012))
    for i in range(12):
        x = 16.0 + i * 1.3
        add(box("High-level facade ventilation louver", (x, apron_y + 0.18, 7.6),
                (0.92, 0.18, 0.16), M["metal"], 0.025))

    # The landside/service elevation is visible from the fixed Cinematic view.
    # Give it the same architectural care as the apron front: a continuous
    # clerestory ribbon, articulated loading bays, weather canopies, and light.
    rear_y = -depth * 0.5
    add(box("Landside clerestory glazing", (0.0, rear_y - 0.12, 6.45),
            (62.0, 0.18, 1.35), M["glass_light"], 0.025))
    for index in range(22):
        x = -30.0 + index * (60.0 / 21.0)
        add(box("Landside clerestory mullion", (x, rear_y - 0.26, 6.45),
                (0.10, 0.16, 1.42), M["metal"], 0.018))
    for z in (5.72, 7.16):
        add(box("Landside clerestory transom", (0.0, rear_y - 0.26, z),
                (62.2, 0.16, 0.10), M["metal"], 0.018))

    for door_index, x in enumerate((-27.0, -14.0, 12.0, 27.0)):
        # Distinct framed sectional doors read as genuine service openings at
        # ground level without adding operational access or collision logic.
        add(box(f"Landside service door {door_index + 1} leaf", (x, rear_y - 0.20, 3.10),
                (6.4, 0.18, 4.35), M["stone"], 0.035))
        for side in (-1.0, 1.0):
            add(box(f"Landside service door {door_index + 1} jamb", (x + side * 3.35, rear_y - 0.34, 3.12),
                    (0.24, 0.22, 4.72), M["metal"], 0.025))
        add(box(f"Landside service door {door_index + 1} head", (x, rear_y - 0.34, 5.50),
                (6.94, 0.22, 0.24), M["metal"], 0.025))
        for rib in range(8):
            z = 1.18 + rib * 0.52
            add(box(f"Landside sectional door {door_index + 1} rib {rib + 1}",
                    (x, rear_y - 0.33, z), (6.15, 0.08, 0.055), M["roof"], 0.012))
        canopy_y = rear_y - 2.35
        add(box(f"Landside dock canopy {door_index + 1}", (x, canopy_y, 5.76),
                (8.8, 4.15, 0.22), M["metal"], 0.06))
        for side in (-1.0, 1.0):
            add(box(f"Landside canopy post {door_index + 1} {int(side)}",
                    (x + side * 3.8, canopy_y - 1.45, 2.92),
                    (0.16, 0.16, 5.7), M["metal"], 0.025))
        add(box(f"Landside dock light {door_index + 1}", (x, rear_y - 0.48, 5.84),
                (0.46, 0.12, 0.12), M["safety"], 0.035))

    for index in range(16):
        x = -36.0 + index * 4.8
        add(box("Landside rainscreen reveal", (x, rear_y - 0.075, 4.95),
                (0.055, 0.08, 1.45), M["stone"], 0.008))

    # Repeated but restrained facade joints, roof drainage, and rooftop plant.
    for i in range(21):
        x = -40.0 + i * 4.0
        add(box("Upper cladding expansion joint", (x, apron_y + 0.075, 5.3),
                (0.045, 0.09, 3.8), M["stone"], 0.01))
    for x in (-39.0, -20.0, 20.0, 39.0):
        add(box("Facade rainwater downpipe", (x, apron_y + 0.42, 4.5),
                (0.12, 0.15, 7.3), M["metal"], 0.025))
    for x in (-29.0, -16.0, 18.0, 30.0):
        add(box("Roof HVAC acoustic enclosure", (x, -4.0, 9.45),
                (5.4, 4.2, 1.45), M["metal"], 0.10))
        for side in (-1, 1):
            add(box("Rooftop plant intake grille", (x, -4.0 + side * 2.13, 9.46),
                    (4.6, 0.10, 1.0), M["roof"], 0.025))

    # Entry sign is original project copy, not a third-party mark.
    add(box("FBO signboard", (-5.0, apron_y + 0.34, 9.45),
            (18.0, 0.34, 2.1), M["sign"], 0.11))
    add(add_text("RAMP LAB FLIGHT CENTER facade lettering", "RAMP LAB  |  FLIGHT CENTER",
                 (-5.0, apron_y + 0.57, 9.45), 0.94, M["letter"]))

    # Apron-side wheel guards, bollards, and low landscape planters are static.
    for x in (-17.0, -13.0, 3.0, 7.0):
        cylinder("Entry safety bollard", (x, apron_y + 0.9, 0.68), 0.13, 1.36, M["safety"], 16)
    for x in (-39.0, 39.0):
        add(box("Facade end planter", (x, apron_y + 1.0, 0.48),
                (3.0, 1.0, 0.9), M["stone"], 0.16))

    return made


def merge(objects):
    # World-meter UVs keep architectural materials at a predictable physical
    # tile size after the pieces are joined into one static mesh. The facade
    # uses the 1.8 m Poly Haven concrete tile; other slots are left untouched.
    for obj in objects:
        if obj.type != "MESH" or not any(
            material is not None and material.name == M["wall"].name
            for material in obj.data.materials
        ):
            continue
        mesh = obj.data
        uv_layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
        for polygon in mesh.polygons:
            normal = polygon.normal
            axis = max(range(3), key=lambda candidate: abs(normal[candidate]))
            uv_axes = [candidate for candidate in range(3) if candidate != axis]
            for loop_index in polygon.loop_indices:
                vertex = mesh.vertices[mesh.loops[loop_index].vertex_index]
                uv_layer.data[loop_index].uv = (
                    vertex.co[uv_axes[0]] / 1.8,
                    vertex.co[uv_axes[1]] / 1.8,
                )
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = NAME
    root.data.name = NAME + "_Geometry"
    for polygon in root.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    return root


def export_mesh(path, objects):
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, path_mode="AUTO",
        use_metadata=False,
        embed_textures=False)


def make_lods(base):
    base.name = f"LOD0_{NAME}"
    lods = [base]
    counts = [{"lod": 0, "polygons": len(base.data.polygons), "vertices": len(base.data.vertices)}]
    for index, ratio in ((1, 0.55), (2, 0.25)):
        lod = base.copy()
        lod.data = base.data.copy()
        lod.name = f"LOD{index}_{NAME}"
        base.users_collection[0].objects.link(lod)
        bpy.context.view_layer.objects.active = lod
        lod.select_set(True)
        modifier = lod.modifiers.new(f"LOD{index} quadric reduction", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        counts.append({"lod": index, "target_triangle_ratio": ratio,
                       "polygons": len(lod.data.polygons), "vertices": len(lod.data.vertices)})
        lods.append(lod)
        bpy.ops.object.select_all(action="DESELECT")
    for lod in lods:
        lod.select_set(True)
    bpy.context.view_layer.objects.active = base
    export_mesh(LOD_SOURCE, lods)
    return counts


def render_preview(objects):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / "original-terminal-preview.png")
    scene.world.color = (0.34, 0.36, 0.38)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.34, 0.36, 0.38, 1.0)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.65
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    bpy.ops.object.camera_add(location=(105.0, 135.0, 68.0))
    camera = bpy.context.object
    camera.data.lens = 55
    camera.rotation_euler = (Vector((0, 2.0, 5.0)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for location, power, size in (((25, 70, 85), 32000, 50), ((-70, -35, 60), 22000, 40), ((15, -80, 45), 16000, 30)):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy, light.data.shape, light.data.size = power, "DISK", size
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
objects = build_terminal()
base = merge(objects)
export_mesh(SOURCE, [base])
lod_counts = make_lods(base)
if os.environ.get("RAMPLAB_SKIP_ORIGINAL_TERMINAL_PREVIEW") != "1":
    render_preview(objects)
manifest = {
    "asset": NAME,
    "generator": "tools/goal53/generate_original_terminal.py",
    "file": SOURCE.name,
    "bytes": SOURCE.stat().st_size,
    "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "blender_version": bpy.app.version_string,
    "license": "Original RampLab project-authored geometry and materials. No third-party mesh, texture, logo, or copied drawing.",
    "units": "metres; +X terminal frontage, +Y apron-facing facade, +Z up",
    "dimensions": "82 m facade length x 35.93 m overall depth including lounge and canopies x 10.5 m height",
    "references": "Original FBO design informed by publicly available airport terminal planning and manufacturer facade photographs; no reference image is redistributed.",
    "cladding_uv": "World-meter UVs at 1 UV unit per 1.8 m Poly Haven tile on warm mineral composite cladding. Other material slots retain their original UVs.",
    "lod_pipeline": {
        "engine_import": "FBX Static Mesh import with Import Mesh LODs enabled",
        "file": str(LOD_SOURCE.relative_to(ROOT)),
        "bytes": LOD_SOURCE.stat().st_size,
        "sha256": hashlib.sha256(LOD_SOURCE.read_bytes()).hexdigest(),
        "lods": lod_counts,
    },
    "preview": "original-terminal-preview.png",
}
(OUT / "terminal-provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_TERMINAL_EXPORTED", json.dumps(manifest))
