"""Generate a project-owned, real-scale synthetic airport control tower.

Run with Blender 5.2 in background mode. The exported FBX is a static mesh;
its geometry and PBR materials are original and carry no third-party content.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-structures"
OUT.mkdir(parents=True, exist_ok=True)
FBX = OUT / "SM_RampLabControlTower.fbx"
PROVENANCE = OUT / "control-tower-provenance.json"


def make_material(name: str, color: tuple[float, float, float], metallic: float, roughness: float):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if name == "Tower | mineral concrete":
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 7.0
        noise.inputs["Detail"].default_value = 2.5
        noise.inputs["Roughness"].default_value = 0.72
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.025
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


M = {
    "concrete": make_material("Tower | mineral concrete", (0.57, 0.59, 0.57), 0.03, 0.84),
    "concrete_light": make_material("Tower | precast edge", (0.70, 0.71, 0.67), 0.06, 0.60),
    "metal": make_material("Tower | coated structural steel", (0.11, 0.15, 0.16), 0.68, 0.34),
    "roof": make_material("Tower | weathered roof membrane", (0.18, 0.21, 0.21), 0.12, 0.74),
    "glass": make_material("Tower | blue-gray laminated glazing", (0.055, 0.19, 0.23), 0.36, 0.20),
    "interior": make_material("Tower | shaded interior", (0.025, 0.038, 0.04), 0.05, 0.82),
    "white": make_material("Tower | aviation white marking", (0.82, 0.84, 0.80), 0.18, 0.38),
    "amber": make_material("Tower | obstruction beacon", (1.0, 0.22, 0.025), 0.10, 0.22),
}


def finish(obj, name, material, bevel=0.0):
    obj.name = name
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Manufactured edge radius", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def box(name, loc, dims, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material, min(bevel, min(dims) * 0.22) if bevel else 0.0)


def beam(name, a, b, width, depth, material, bevel=0.025):
    start, end = Vector(a), Vector(b)
    delta = end - start
    obj = box(name, (start + end) * 0.5, (width, depth, delta.length), material, bevel)
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def cylinder(name, loc, radius, depth, material, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    return finish(bpy.context.object, name, material, min(0.035, radius * 0.12))


def mesh_object(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth = len(poly.vertices) <= 4
    return obj


def tapered_shaft():
    z0, z1 = 0.55, 20.5
    bottom = [(-3.25, -3.25), (3.25, -3.25), (3.25, 3.25), (-3.25, 3.25)]
    top = [(-2.48, -2.48), (2.48, -2.48), (2.48, 2.48), (-2.48, 2.48)]
    verts = [(x, y, z) for ring, z in ((bottom, z0), (top, z1)) for x, y in ring]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7)]
    faces.extend((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4))
    return mesh_object("Tapered reinforced tower shaft", verts, faces, M["concrete"])


def cab_ring():
    # Eight chamfered corners create a broad glazed operator cab without a boxy outline.
    plan = [(-3.2, -2.15), (-2.45, -2.95), (2.45, -2.95), (3.2, -2.15),
            (3.2, 2.15), (2.45, 2.95), (-2.45, 2.95), (-3.2, 2.15)]
    z0, z1 = 20.65, 24.35
    faces = []
    verts = [(x, y, z) for z in (z0, z1) for x, y in plan]
    for i in range(8):
        j = (i + 1) % 8
        faces.append((i, j, j + 8, i + 8))
    mesh_object("Eight-sided insulated control cab glazing", verts, faces, M["glass"])
    for i, (x, y) in enumerate(plan):
        cylinder(f"Cab corner mullion {i+1}", (x, y, (z0 + z1) * .5), .075, z1 - z0,
                 M["metal"], 12)
    # Heavy intermediate vertical mullions divide the panoramic windows into realistic bays.
    for y in (-2.96, 2.96):
        for x in (-1.68, 0.0, 1.68):
            box("Front and rear window mullion", (x, y, 22.5), (.075, .11, 3.55), M["metal"], .025)
    for x in (-3.21, 3.21):
        for y in (-1.15, 0.0, 1.15):
            box("Side window mullion", (x, y, 22.5), (.11, .075, 3.55), M["metal"], .025)
    for z, thickness in ((20.72, .16), (24.28, .18)):
        # Four facade rails sit just outside the glazing to form crisp horizontal seals.
        box("Cab facade rail front", (0, -2.99, z), (6.5, .13, thickness), M["metal"], .035)
        box("Cab facade rail rear", (0, 2.99, z), (6.5, .13, thickness), M["metal"], .035)
        box("Cab facade rail left", (-3.24, 0, z), (.13, 4.4, thickness), M["metal"], .035)
        box("Cab facade rail right", (3.24, 0, z), (.13, 4.4, thickness), M["metal"], .035)


def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    box("Raised concrete foundation plinth", (0, 0, .28), (8.5, 8.5, .56), M["concrete_light"], .12)
    box("Weather joint course", (0, 0, .64), (6.8, 6.8, .12), M["metal"], .035)
    tapered_shaft()
    # Horizontal formwork joints and corner reveals scale the 20 m shaft.
    for z in (2.3, 5.9, 9.5, 13.1, 16.7, 20.35):
        half = 3.2 - (z - .55) * .0386
        for side in (-1, 1):
            box("Shaft horizontal reveal", (0, side * half, z), (half * 2, .035, .025), M["concrete_light"], .008)
            box("Shaft horizontal reveal", (side * half, 0, z), (.035, half * 2, .025), M["concrete_light"], .008)
    # Ground entrance and a recessed glazed service door.
    box("Tower entry recess", (0, -3.27, 1.85), (1.75, .08, 2.7), M["metal"], .04)
    box("Recessed tower service door", (0, -3.33, 1.82), (1.28, .055, 2.34), M["roof"], .035)
    box("Door vision panel", (0, -3.365, 2.15), (.39, .018, .82), M["glass"], .02)
    cylinder("Door handle", (.48, -3.38, 1.55), .035, .14, M["white"], 12)
    for x in (-1.55, 1.55):
        box("Vertical concrete reveal", (x, -3.28, 10.5), (.055, .06, 18.8), M["concrete_light"], .012)
    # Cab, cantilevered observation balcony and perimeter safety rails.
    box("Operator cab floor slab", (0, 0, 20.55), (7.2, 6.6, .42), M["concrete_light"], .09)
    cab_ring()
    box("Cab roof fascia", (0, 0, 24.48), (8.0, 7.2, .34), M["metal"], .08)
    box("Cab roof membrane", (0, 0, 24.72), (7.8, 7.0, .18), M["roof"], .06)
    box("Overhanging observation balcony", (0, 0, 20.35), (9.0, 8.2, .28), M["concrete_light"], .06)
    # Guardrails have toe boards, stanchions, and two continuous rails on each side.
    for axis in ("x", "y"):
        for side in (-1, 1):
            for step in range(9):
                t = -3.55 + step * .8875
                loc = (t, side * 3.95, 21.15) if axis == "x" else (side * 4.35, t, 21.15)
                box("Balcony guardrail stanchion", loc, (.055, .055, 1.45), M["metal"], .018)
            if axis == "x":
                for z in (20.55, 21.15, 21.83):
                    beam("Balcony horizontal rail", (-4, side*3.95, z), (4, side*3.95, z), .055, .055, M["metal"], .012)
                box("Balcony toe board", (0, side*3.95, 20.49), (8.0, .08, .18), M["concrete_light"], .02)
            else:
                for z in (20.55, 21.15, 21.83):
                    beam("Balcony horizontal rail", (side*4.35, -3.55, z), (side*4.35, 3.55, z), .055, .055, M["metal"], .012)
                box("Balcony toe board", (side*4.35, 0, 20.49), (.08, 7.1, .18), M["concrete_light"], .02)
    # Roof plant, radar dome, lightning mast, paired obstruction beacons and aerials.
    box("Roof HVAC curb", (1.9, 1.65, 24.98), (1.8, 1.2, .36), M["metal"], .08)
    for x in (1.35, 1.75, 2.15, 2.55):
        box("Roof HVAC louver", (x, 1.02, 25.0), (.09, .035, .21), M["white"], .015)
    cylinder("Radar pedestal", (-1.7, 1.55, 25.05), .30, .45, M["metal"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0,
                                         location=(-1.7, 1.55, 25.68))
    dome = bpy.context.object
    dome.scale = (1.05, 1.05, .78)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish(dome, "Weatherproof radar radome", M["white"])
    cylinder("Lightning mast foot", (.65, -1.7, 25.12), .11, .42, M["metal"])
    cylinder("Lightning mast", (.65, -1.7, 26.05), .035, 1.55, M["metal"], 12)
    for x, y in ((-3.45, -3.0), (3.45, 3.0)):
        cylinder("Aircraft obstruction beacon housing", (x, y, 24.98), .19, .30, M["amber"])
        box("Beacon mounting plate", (x, y, 24.82), (.52, .52, .10), M["metal"], .025)
    for x, y, height in ((-2.8, 1.9, 1.3), (2.95, -1.85, 1.8), (2.75, 1.85, 1.1)):
        cylinder("Radio aerial base", (x, y, 24.97), .12, .20, M["metal"], 16)
        cylinder("Radio aerial whip", (x, y, 25.0 + height*.5), .018, height, M["white"], 10)
    # An exterior fixed ladder and intermediate rest cages on the rear face.
    for x in (-1.6, 1.6):
        beam("Fixed ladder stringer", (x, 3.30, .9), (x, 3.30, 19.8), .055, .055, M["metal"], .015)
    for z in [1.4 + i * .34 for i in range(54)]:
        beam("Ladder rung", (-1.6, 3.28, z), (1.6, 3.28, z), .035, .04, M["metal"], .008)
    for z in (6.8, 13.4):
        for x in (-1.78, 1.78):
            beam("Ladder safety cage hoop", (x, 3.25, z-.65), (x, 3.25, z+.65), .035, .035, M["white"], .009)
        beam("Ladder safety cage arch", (-1.78, 3.25, z+.65), (1.78, 3.25, z+.65), .035, .035, M["white"], .009)
    # Join to a single static-mesh FBX while retaining distinct material slots.
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    root = meshes[0]
    bpy.context.view_layer.objects.active = root
    bpy.ops.object.join()
    root.name = "SM_RampLabControlTower"
    root.data.name = "SM_RampLabControlTower_Geometry"
    bpy.context.view_layer.objects.active = root
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=.015)
    bpy.ops.object.mode_set(mode="OBJECT")
    for poly in root.data.polygons:
        poly.use_smooth = len(poly.vertices) <= 4
    bpy.ops.export_scene.fbx(filepath=str(FBX), use_selection=True, object_types={"MESH"},
        axis_forward="-Y", axis_up="Z", apply_scale_options="FBX_SCALE_ALL",
        apply_unit_scale=True, use_mesh_modifiers=True, mesh_smooth_type="FACE",
        add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=False)
    digest = hashlib.sha256(FBX.read_bytes()).hexdigest().upper()
    manifest = {
        "name": "RampLab Synthetic Airport Control Tower",
        "generator": "tools/goal53/generate_original_control_tower.py",
        "license": "Original project-authored geometry and materials; no third-party assets or marks",
        "units": "metres in Blender; centimetres in FBX export",
        "nominal_dimensions_m": [9.0, 8.2, 26.8],
        "mesh_objects_joined": len(meshes),
        "triangle_count": sum(len(poly.vertices)-2 for poly in root.data.polygons),
        "material_slots": [mat.name for mat in root.data.materials],
        "fbx": FBX.relative_to(ROOT).as_posix(),
        "fbx_sha256": digest,
    }
    PROVENANCE.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    build()
