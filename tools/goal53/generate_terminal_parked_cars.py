"""Generate original static parking-lot cars and aligned FBX LODs with Blender."""

from __future__ import annotations

from pathlib import Path
import hashlib
import json
import math

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/airport-dressing/parked-cars"
LOD_DIR = OUT / "lods"
OUT.mkdir(parents=True, exist_ok=True)
LOD_DIR.mkdir(parents=True, exist_ok=True)

VARIANTS = {
    "Silver": ("#78838A", "01"),
    "Blue": ("#183B50", "02"),
    "Burgundy": ("#672E30", "03"),
    "Graphite": ("#292F32", "04"),
}


def rgb(hex_color: str):
    values = [int(hex_color[index:index + 2], 16) / 255.0 for index in (1, 3, 5)]
    return tuple(((value + 0.055) / 1.055) ** 2.4 if value > 0.04045 else value / 12.92
                 for value in values)


def material(name: str, color, metallic=0.0, roughness=0.5, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in shader.inputs:
        shader.inputs["Coat Weight"].default_value = coat
        shader.inputs["Coat Roughness"].default_value = 0.24
    return mat


def finish(obj, name, mat=None, bevel=0.0):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Formed automotive edge radius", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        normals = obj.modifiers.new("Automotive weighted normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=normals.name)
    return obj


def box(name, location, dims, mat, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, min(bevel, min(dims) * 0.22) if bevel else 0.0)


def beam(name, start, end, width, mat):
    direction = Vector(end) - Vector(start)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(Vector(start) + Vector(end)) * 0.5)
    obj = bpy.context.object
    obj.dimensions = (direction.length, width, width)
    obj.rotation_euler[1] = math.atan2(-direction.z, direction.x)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, width * 0.18)


def face(name, points, mat):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def cylinder(name, location, radius, depth, mat, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                        location=location, rotation=(math.pi / 2, 0, 0))
    obj = bpy.context.object
    return finish(obj, name, mat, min(radius * 0.08, depth * 0.18))


def torus(name, location, major, minor, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                    major_segments=32, minor_segments=10,
                                    location=location, rotation=(math.pi / 2, 0, 0))
    obj = bpy.context.object
    return finish(obj, name, mat)


def build_variant(name: str, paint_hex: str):
    start_objects = set(bpy.data.objects)
    paint = material("Vehicle enamel " + name, rgb(paint_hex), 0.42, 0.29, 0.36)
    glass = material("Automotive solar glass", (0.035, 0.085, 0.11), 0.32, 0.17, 0.18)
    rubber = material("Tire rubber", (0.018, 0.021, 0.022), 0.0, 0.83)
    trim = material("Graphite exterior trim", (0.048, 0.058, 0.061), 0.18, 0.44)
    alloy = material("Machined alloy", (0.38, 0.41, 0.41), 0.78, 0.27)
    led = material("Clear headlamp lens", (0.72, 0.81, 0.83), 0.18, 0.17)
    tail = material("Red rear lamp lens", (0.48, 0.035, 0.025), 0.12, 0.2)
    plate = material("Unmarked registration plate", (0.72, 0.72, 0.67), 0.0, 0.48)

    # Four-door compact saloon proportions share the existing 4.3 x 1.78 m lot envelope.
    box("Unified lower bodyside", (0.0, 0.0, 0.70), (4.22, 1.79, 0.56), paint, 0.16)
    box("Pressed front hood", (1.40, 0.0, 0.96), (1.42, 1.68, 0.31), paint, 0.13)
    box("Rear deck and boot", (-1.55, 0.0, 0.94), (1.16, 1.69, 0.30), paint, 0.12)
    box("Front and rear bumper fascia", (2.095, 0.0, 0.54), (0.16, 1.72, 0.19), trim, 0.055)
    box("Rear impact bumper", (-2.095, 0.0, 0.55), (0.16, 1.70, 0.19), trim, 0.055)
    box("Glazed roof shell", (-0.12, 0.0, 1.56), (1.42, 1.46, 0.13), paint, 0.10)
    box("Front header and rear header", (-0.12, 0.0, 1.49), (1.54, 1.49, 0.10), paint, 0.06)

    # Sloped windscreens, rear glass and four framed side-window lights.
    face("Panoramic front windscreen", [
        (0.73, -0.68, 1.08), (0.73, 0.68, 1.08),
        (0.46, 0.64, 1.49), (0.46, -0.64, 1.49)], glass)
    face("Heated rear windscreen", [
        (-1.10, -0.63, 1.08), (-1.10, 0.63, 1.08),
        (-0.70, 0.64, 1.49), (-0.70, -0.64, 1.49)], glass)
    for side in (-1, 1):
        y = side * 0.735
        front_window = [(0.39, y, 1.12), (-0.20, y, 1.12), (-0.20, y, 1.47), (0.30, y, 1.47)]
        rear_window = [(-0.28, y, 1.12), (-0.96, y, 1.12), (-0.58, y, 1.47), (-0.28, y, 1.47)]
        if side < 0:
            front_window.reverse()
            rear_window.reverse()
        face("Front door laminated glass", front_window, glass)
        face("Rear door laminated glass", rear_window, glass)
        # Pillars, belt trim, mirror housings and door hardware.
        for x0, x1, z0, z1 in ((0.73, 0.43, 1.08, 1.51),
                               (-0.19, -0.19, 1.08, 1.52),
                               (-1.10, -0.68, 1.08, 1.51)):
            beam("Formed window pillar", (x0, y, z0), (x1, y, z1), 0.055, paint)
        beam("Upper door window frame", (0.40, y, 1.50), (-0.97, y, 1.50), 0.045, paint)
        beam("Window belt moulding", (0.55, y * 1.015, 1.10), (-1.02, y * 1.015, 1.10), 0.028, trim)
        box("Side mirror pedestal", (0.67, side * 0.90, 1.27), (0.20, 0.20, 0.10), trim, 0.035)
        box("Aerodynamic mirror shell", (0.72, side * 0.97, 1.31), (0.24, 0.12, 0.16), paint, 0.05)
        box("Mirror reflective insert", (0.73, side * 1.032, 1.31), (0.14, 0.012, 0.09), glass, 0.012)
        for x in (0.10, -0.76):
            box("Flush door pull", (x, side * 0.907, 0.93), (0.19, 0.025, 0.042), trim, 0.015)
        beam("Front door shut line", (-0.22, side * 0.903, 0.48), (-0.22, side * 0.903, 1.02), 0.012, trim)
        beam("Rear door shut line", (-1.04, side * 0.903, 0.48), (-1.04, side * 0.903, 1.02), 0.012, trim)
        beam("Rock panel bright trim", (0.48, side * 0.905, 0.49), (-1.66, side * 0.905, 0.49), 0.025, alloy)

    # Four complete road wheels: sculpted sidewalls, alloy faces, lug centers and hubs.
    for x in (-1.31, 1.30):
        for side in (-1, 1):
            y = side * 0.78
            torus("Radial tire sidewall", (x, y, 0.39), 0.268, 0.071, rubber)
            cylinder("Ventilated alloy wheel", (x, y + side * 0.035, 0.39), 0.205, 0.075, alloy)
            cylinder("Dark brake rotor", (x, y + side * 0.079, 0.39), 0.145, 0.018, trim)
            cylinder("Wheel hub cap", (x, y + side * 0.095, 0.39), 0.062, 0.025, alloy, 24)
            for lug in range(5):
                angle = math.tau * lug / 5
                cylinder("Wheel lug", (x + math.sin(angle) * 0.115,
                         y + side * 0.103, 0.39 + math.cos(angle) * 0.115),
                         0.016, 0.016, trim, 12)
            # Rubber tread shoulders and formed fender lip.
            for index in range(24):
                angle = math.tau * index / 24
                cylinder("Tire tread block", (x + math.sin(angle) * 0.333,
                         y, 0.39 + math.cos(angle) * 0.333), 0.025, 0.105,
                         rubber, 8)

    # Broad LED headlamps, grille and air openings; distinct tail lamps and plates.
    for side in (-1, 1):
        y = side * 0.56
        box("LED headlight bezel", (2.06, y, 0.99), (0.10, 0.41, 0.20), trim, 0.045)
        box("Clear LED headlamp optic", (2.115, y, 0.99), (0.035, 0.33, 0.135), led, 0.04)
        box("Rear lamp dark surround", (-2.06, y, 0.88), (0.09, 0.30, 0.25), trim, 0.045)
        box("Rear combination lamp", (-2.11, y, 0.88), (0.035, 0.22, 0.17), tail, 0.035)
    box("Front grille recess", (2.11, 0.0, 0.76), (0.045, 0.64, 0.22), trim, 0.045)
    for index in range(6):
        box("Grille horizontal vane", (2.14, -0.26 + index * 0.104, 0.76),
            (0.035, 0.085, 0.018), alloy, 0.008)
    box("Front registration plate", (2.16, 0.0, 0.54), (0.022, 0.31, 0.095), plate, 0.01)
    box("Rear registration plate", (-2.16, 0.0, 0.55), (0.022, 0.31, 0.095), plate, 0.01)
    for x in (-1.75, 1.75):
        box("Lift point and sill detail", (x, 0.0, 0.43), (0.20, 0.72, 0.10), trim, 0.035)

    made = [obj for obj in bpy.data.objects if obj not in start_objects]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in made:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = "SM_RampLabParkedCar" + name
    root.data.name = root.name + "_Geometry"
    # Recalculate the joined geometry's smooth shading where appropriate.
    for polygon in root.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 16
    return root


def export_lods(name: str):
    base = bpy.context.object
    base.name = "LOD0_" + base.name
    lods = [base]
    for level, ratio in ((1, 0.42), (2, 0.16)):
        lod = base.copy()
        lod.data = base.data.copy()
        lod.name = f"LOD{level}_SM_RampLabParkedCar{name}"
        base.users_collection[0].objects.link(lod)
        bpy.context.view_layer.objects.active = lod
        lod.select_set(True)
        modifier = lod.modifiers.new("Automotive silhouette LOD", "DECIMATE")
        modifier.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        lods.append(lod)
        bpy.ops.object.select_all(action="DESELECT")
    for obj in lods:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = base
    target = LOD_DIR / (base.name.removeprefix("LOD0_") + ".fbx")
    bpy.ops.export_scene.fbx(filepath=str(target), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, path_mode="AUTO",
        embed_textures=False)
    return {"lod_file": str(target.relative_to(ROOT)), "bytes": target.stat().st_size,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "polygons": [len(obj.data.polygons) for obj in lods],
            "dimensions_m": [round(value, 4) for value in base.dimensions]}


manifest = {"generator": "tools/goal53/generate_terminal_parked_cars.py",
            "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "blender_version": bpy.app.version_string,
            "license": "Original project-authored geometry and physically based materials; no third-party meshes, textures, brands, or trade dress.",
            "use": "Static, non-colliding visitor parking scenery derived from the synthetic terminal support-area footprint; not simulator entities.",
            "units": "metres; +X is vehicle front, +Z is up", "assets": []}
for name, (paint_hex, fleet_number) in VARIANTS.items():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    obj = build_variant(name, paint_hex)
    destination = OUT / (obj.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=str(destination), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, path_mode="AUTO",
        embed_textures=False)
    source_hash = hashlib.sha256(destination.read_bytes()).hexdigest()
    lod_info = export_lods(name)
    manifest["assets"].append({"name": obj.name, "source_file": str(destination.relative_to(ROOT)),
        "bytes": destination.stat().st_size, "sha256": source_hash, "paint_srgb": paint_hex,
        "fleet_marking": "none", **lod_info})
    # LOD export selected the copies too; clear them before the next variant.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_PARKED_CARS_EXPORTED", json.dumps(manifest))
