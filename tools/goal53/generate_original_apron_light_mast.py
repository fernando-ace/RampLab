"""Generate a detailed, project-owned airport apron floodlight mast.

All dimensions are in metres. The FBX is a static decorative prop; it contains
no third-party geometry, textures, marks, or branding.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-structures"
OUT.mkdir(parents=True, exist_ok=True)
FBX = OUT / "SM_RampLabApronLightMast.fbx"
PROVENANCE = OUT / "apron-light-mast-provenance.json"


def mat(name: str, color: tuple[float, float, float], metallic: float, roughness: float,
        emission: float = 0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if emission:
        shader.inputs["Emission Color"].default_value = (*color, 1.0)
        shader.inputs["Emission Strength"].default_value = emission
    return material


M = {
    "galvanized": mat("Mast | hot-dip galvanized steel", (0.46, 0.49, 0.47), 0.78, 0.37),
    "hardware": mat("Mast | stainless fasteners", (0.68, 0.69, 0.66), 0.86, 0.26),
    "dark": mat("Mast | service coating", (0.075, 0.095, 0.095), 0.48, 0.43),
    "cabinet": mat("Mast | electrical cabinet enamel", (0.31, 0.35, 0.33), 0.31, 0.46),
    "amber": mat("Mast | aviation service marking", (0.91, 0.53, 0.12), 0.19, 0.4),
    "lens": mat("Luminaire | frosted LED optic", (0.92, 0.84, 0.66), 0.06, 0.23, 0.18),
}


def finish(obj, material, bevel=0.0):
    obj.data.materials.append(material)
    if bevel:
        modifier = obj.modifiers.new("Manufactured edge radius", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        obj.modifiers.new("Weighted mechanical normals", "WEIGHTED_NORMAL")
    return obj


def box(name, location, dimensions, material, bevel=0.0, rotation=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    if rotation is not None:
        obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, material, min(bevel, min(dimensions) * 0.22) if bevel else 0.0)


def cylinder(name, location, radius, depth, material, vertices=16, radius_top=None):
    if radius_top is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius_top,
                                        depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    return finish(obj, material, min(0.025, depth * 0.06))


def beam(name, start, end, width, material, vertices=10):
    a, b = Vector(start), Vector(end)
    delta = b - a
    midpoint = (a + b) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=width * 0.5,
                                        depth=delta.length, location=midpoint)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return finish(obj, material, min(width * 0.12, 0.012))


def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    # A real-scale tapered, multi-sided steel shaft with a bolted base plate.
    cylinder("Base plate | 16 anchor points", (0, 0, 0.14), 0.54, 0.24, M["dark"], 16)
    cylinder("Anchor cover", (0, 0, 0.28), 0.39, 0.10, M["hardware"], 16)
    cylinder("Tapered octagonal mast", (0, 0, 10.52), 0.255, 20.4,
             M["galvanized"], 12, radius_top=0.115)
    for z in (0.48, 0.72, 20.62):
        cylinder("Shaft flange", (0, 0, z), 0.30 if z < 1 else 0.17, 0.08,
                 M["hardware"], 12)
    for index in range(12):
        angle = index * math.tau / 12
        x, y = math.cos(angle) * 0.45, math.sin(angle) * 0.45
        cylinder("Foundation anchor nut", (x, y, 0.30), 0.043, 0.08, M["hardware"], 8)
        cylinder("Foundation washer", (x, y, 0.25), 0.067, 0.025, M["dark"], 12)

    # Service cabinet, conduit, inspection plates, and warning bands at human scale.
    box("Weatherproof electrical cabinet", (0.72, 0.0, 1.28), (0.66, 0.40, 1.15),
        M["cabinet"], 0.065)
    box("Cabinet door seam", (0.72, -0.204, 1.31), (0.51, 0.018, 0.84), M["dark"], 0.01)
    for z in (0.96, 1.66):
        cylinder("Cabinet quarter-turn latch", (0.94, -0.223, z), 0.026, 0.026,
                 M["hardware"], 8)
    beam("Flexible conduit", (0.43, -0.12, 0.55), (0.43, -0.12, 2.2), 0.07, M["dark"])
    box("Base aviation-yellow band lower", (0, 0, 1.02), (0.57, 0.57, 0.16), M["amber"], 0.02)
    box("Base aviation-yellow band upper", (0, 0, 2.02), (0.51, 0.51, 0.14), M["amber"], 0.02)

    # Fixed vertical ladder and safety cage terminate at the top-service platform.
    for x in (-0.18, 0.18):
        beam("Ladder stringer", (x, -0.255, 0.8), (x, -0.255, 19.7), 0.055, M["hardware"])
    for z in [1.0 + i * 0.36 for i in range(52)]:
        beam("Ladder rung", (-0.18, -0.29, z), (0.18, -0.29, z), 0.038, M["hardware"], 8)
    for z in (4.0, 5.4, 6.8, 8.2, 9.6, 11.0, 12.4, 13.8, 15.2, 16.6, 18.0):
        for x in (-0.55, 0.55):
            beam("Ladder cage hoop return", (x * 0.6, -0.12, z - 0.72),
                 (x, -0.40, z), 0.035, M["galvanized"], 8)
            beam("Ladder cage hoop return", (x, -0.40, z),
                 (x * 0.6, -0.12, z + 0.72), 0.035, M["galvanized"], 8)
        beam("Ladder cage hoop crossbar", (-0.55, -0.40, z), (0.55, -0.40, z),
             0.035, M["galvanized"], 8)

    # Triangulated crown with a grated maintenance deck and tubular guardrail.
    deck_z = 20.55
    cylinder("Crown collar", (0, 0, 20.20), 0.23, 0.55, M["hardware"], 12)
    cylinder("Maintenance platform deck", (0, 0, deck_z), 1.34, 0.16, M["dark"], 32)
    cylinder("Deck outer lip", (0, 0, deck_z + 0.085), 1.38, 0.055, M["hardware"], 32)
    for i in range(12):
        angle = math.tau * i / 12
        x, y = math.cos(angle) * 1.45, math.sin(angle) * 1.45
        beam("Guardrail stanchion", (x, y, deck_z + 0.1), (x, y, deck_z + 1.0),
             0.045, M["hardware"], 8)
    for rail_z in (deck_z + 0.43, deck_z + 0.98):
        for i in range(24):
            a, b = math.tau * i / 24, math.tau * (i + 1) / 24
            beam("Circular guardrail", (1.45 * math.cos(a), 1.45 * math.sin(a), rail_z),
                 (1.45 * math.cos(b), 1.45 * math.sin(b), rail_z), 0.04, M["hardware"], 8)
    for index in range(3):
        angle = math.tau * index / 3
        beam("Crown support brace", (0.12 * math.cos(angle), 0.12 * math.sin(angle), 19.8),
             (1.08 * math.cos(angle), 1.08 * math.sin(angle), deck_z), 0.085, M["galvanized"])

    # Four independently readable LED floodlight housings, mounted in a shallow outward rake.
    for index in range(4):
        angle = math.tau * index / 4 + math.pi / 4
        radial = Vector((math.cos(angle), math.sin(angle), 0))
        tangent = Vector((-radial.y, radial.x, 0))
        mount = radial * 0.75
        beam("Luminaire radial bracket", (0, 0, deck_z + 0.8),
             (mount.x, mount.y, deck_z + 2.35), 0.09, M["hardware"])
        center = radial * 1.45 + Vector((0, 0, deck_z + 2.26))
        box("LED luminaire die-cast housing", center,
            (1.22, 0.72, 0.56), M["dark"], 0.085,
            rotation=(math.radians(-18), math.radians(8), angle))
        # A lightly recessed, warm optical face on the apron-facing underside.
        face = center + Vector((0, 0.0, -0.293))
        box("LED optical panel", face, (0.91, 0.47, 0.025), M["lens"], 0.018,
            rotation=(math.radians(-18), math.radians(8), angle))
        box("Luminaire rear heat-sink panel", center + radial * -0.36,
            (0.46, 0.045, 0.34), M["galvanized"], 0.018,
            rotation=(math.radians(-18), math.radians(8), angle))
        for bolt in (-0.44, 0.44):
            cylinder("Luminaire service fastener", (center.x + tangent.x * bolt,
                center.y + tangent.y * bolt, center.z + 0.20), 0.024, 0.035,
                M["hardware"], 8)

    # Join mesh objects only after authored parts are complete; retain PBR material slots.
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    root = meshes[0]
    bpy.context.view_layer.objects.active = root
    bpy.ops.object.join()
    root.name = "SM_RampLabApronLightMast"
    root.data.name = "SM_RampLabApronLightMast_Geometry"
    bpy.context.view_layer.objects.active = root
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.012)
    bpy.ops.object.mode_set(mode="OBJECT")
    for polygon in root.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    bpy.ops.export_scene.fbx(filepath=str(FBX), use_selection=True, object_types={"MESH"},
        axis_forward="-Y", axis_up="Z", apply_scale_options="FBX_SCALE_ALL",
        apply_unit_scale=True, use_mesh_modifiers=True, mesh_smooth_type="FACE",
        add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=False)
    digest = hashlib.sha256(FBX.read_bytes()).hexdigest().upper()
    manifest = {
        "name": "RampLab Synthetic Airport Apron Floodlight Mast",
        "generator": "tools/goal53/generate_original_apron_light_mast.py",
        "license": "Original project-authored geometry and materials; no third-party assets or marks",
        "units": "metres in Blender; centimetres in FBX export",
        "nominal_dimensions_m": [3.43, 3.43, 23.21],
        "mesh_objects_joined": len(meshes),
        "triangle_count": sum(len(poly.vertices) - 2 for poly in root.data.polygons),
        "material_slots": [material.name for material in root.data.materials],
        "fbx": FBX.relative_to(ROOT).as_posix(),
        "fbx_sha256": digest,
    }
    PROVENANCE.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    build()
