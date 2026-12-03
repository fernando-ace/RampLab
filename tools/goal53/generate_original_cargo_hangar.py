"""Generate an original, detailed synthetic-airport cargo and maintenance hall.

Blender 5.2.3 background script. Geometry is project-authored and unbranded;
dimensions are metres, with the public apron/loading facade facing local +Y.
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
OUT = ROOT / "tools/goal53/assets/original-structures/cargo-hangar"
OUT.mkdir(parents=True, exist_ok=True)
FBX = OUT / "SM_RampLabCargoHangar.fbx"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)


def material(name: str, color: tuple[float, float, float], metallic: float, roughness: float):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


M = {
    "cladding": material("Cargo Hall | blue-grey standing seam", (.31, .38, .39), .53, .46),
    "panel": material("Cargo Hall | zinc-grey insulated panels", (.53, .56, .54), .52, .42),
    "roof": material("Cargo Hall | weathered zinc roof", (.40, .45, .45), .68, .42),
    "dark": material("Cargo Hall | graphite structure", (.075, .09, .095), .68, .39),
    "alloy": material("Cargo Hall | anodized aluminium", (.68, .70, .68), .78, .28),
    "concrete": material("Cargo Hall | cast concrete", (.34, .35, .33), .04, .84),
    "glass": material("Cargo Hall | low-e clerestory glass", (.06, .15, .17), .18, .19),
    "door": material("Cargo Hall | insulated roller door", (.20, .25, .26), .33, .52),
    "seal": material("Cargo Hall | dock shelter rubber", (.065, .075, .07), .01, .84),
    "amber": material("Cargo Hall | safety amber", (.88, .38, .025), .03, .40),
    "white": material("Cargo Hall | reflective white marking", (.80, .80, .72), .08, .42),
    "light": material("Cargo Hall | LED diffuser", (.88, .77, .57), .0, .24),
}
created = []


def finish(obj, mat, bevel=0.0, smooth=False):
    obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Small formed-edge radii", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for face in obj.data.polygons:
        face.use_smooth = smooth
    created.append(obj)
    return obj


def box(name, center, size, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, min(bevel, min(size) * .22))


def beam(name, start, end, radius, mat, vertices=12):
    a, b = Vector(start), Vector(end)
    delta = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
        depth=delta.length, location=(a + b) * .5)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return finish(obj, mat, min(radius * .2, .012), True)


def cylinder(name, center, radius, depth, mat, axis="Z", verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    obj = bpy.context.object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler[0] = math.pi / 2
    return finish(obj, mat, min(.018, radius * .15), True)


# Primary industrial hall: 72 m wide, 43 m deep, 15.8 m to the ridge.
W, D = 72.0, 43.0
box("Continuous sealed concrete plinth", (0, 0, .42), (W + 1.6, D + 1.6, .84), M["concrete"], .10)
box("Insulated cargo-hall wall envelope", (0, 0, 7.25), (W, D, 13.7), M["cladding"], .06)
box("Apron-side loading elevation", (0, D / 2 + .05, 7.2), (W - 1.0, .24, 13.5), M["panel"], .035)

# Six recessed, full-height cargo openings with dock seals and ribbed shutters.
bay_centers = [-29.2, -17.5, -5.8, 5.8, 17.5, 29.2]
for index, x in enumerate(bay_centers, 1):
    box(f"Loading bay {index} reveal", (x, D / 2 + .19, 5.35), (8.5, .16, 7.8), M["dark"], .06)
    box(f"Loading bay {index} insulated shutter", (x, D / 2 + .31, 5.25), (7.35, .11, 6.95), M["door"], .045)
    # Closely spaced pressed ribs and edge guides communicate a working roller door.
    for rib in range(12):
        z = 2.0 + rib * .575
        box(f"Loading bay {index} shutter rib {rib:02d}", (x, D / 2 + .385, z),
            (7.1, .045, .055), M["alloy"], .012)
    for side in (-1, 1):
        box(f"Loading bay {index} rubber dock shelter", (x + side * 4.3, D / 2 + .43, 5.45),
            (.34, .42, 7.45), M["seal"], .11)
        box(f"Loading bay {index} amber safety marker", (x + side * 4.56, D / 2 + .16, 1.72),
            (.12, .08, 1.05), M["amber"], .025)
    box(f"Loading bay {index} canopy", (x, D / 2 + 1.05, 9.5), (9.6, 2.1, .22), M["dark"], .045)
    for px in (-3.7, 3.7):
        beam(f"Loading bay {index} canopy bracket", (x + px, D / 2 + .28, 8.25),
             (x + px, D / 2 + 1.55, 9.35), .055, M["alloy"])
    box(f"Loading bay {index} LED task light", (x, D / 2 + 1.18, 9.35), (2.0, .20, .07), M["light"], .025)

# Staff and service entrances, equipment ventilation and a modest office band.
for x in (-33.0, 33.0):
    box("Personnel entrance recess", (x, D / 2 + .19, 2.55), (2.2, .12, 4.0), M["dark"], .04)
    box("Insulated personnel door", (x, D / 2 + .29, 2.5), (1.55, .09, 3.25), M["cladding"], .035)
    for z in (1.35, 2.1, 2.85, 3.6):
        box("Door pressed horizontal seam", (x, D / 2 + .35, z), (1.45, .04, .035), M["alloy"], .008)
    box("Entrance weather canopy", (x, D / 2 + .85, 4.55), (3.1, 1.15, .16), M["roof"], .04)

for index, x in enumerate((-25, -15, -5, 5, 15, 25)):
    box(f"High level louvre surround {index}", (x, -D / 2 - .18, 10.7), (5.1, .16, 1.65), M["dark"], .035)
    for louvre in range(7):
        box(f"High level louvre blade {index}-{louvre}", (x, -D / 2 - .28, 10.12 + louvre * .19),
            (4.55, .08, .055), M["alloy"], .015)

# A shallow pitched industrial roof, expressed with structural trusses, purlins,
# folded standing seams, skylight strips, gutters and downpipes.
for x in [i * 6.0 for i in range(-6, 7)]:
    beam("Roof portal-rafter left", (x, -D / 2, 14.0), (x, 0, 15.9), .105, M["dark"])
    beam("Roof portal-rafter right", (x, 0, 15.9), (x, D / 2, 14.0), .105, M["dark"])
for z in (13.1, 13.55, 14.0):
    beam("Longitudinal wall girt", (-W / 2, 0, z), (W / 2, 0, z), .055, M["alloy"])
    beam("Apron facade canopy rail", (-W / 2, D / 2 + .34, z), (W / 2, D / 2 + .34, z), .045, M["alloy"])
for side in (-1, 1):
    y0, y1 = (0, -D / 2) if side < 0 else (0, D / 2)
    for seam in range(17):
        x = -W / 2 + seam * W / 16
        beam("Roof standing seam", (x, y0, 15.96), (x, y1, 14.05), .022, M["alloy"], 8)
for x in (-19, 0, 19):
    box("Continuous translucent rooflight", (x, 0, 15.78), (2.4, 33.0, .12), M["glass"], .035)
    for y in (-16.8, 16.8):
        beam("Rooflight upstand", (x - 1.35, y, 15.65), (x + 1.35, y, 15.65), .045, M["alloy"])
for side in (-1, 1):
    y = side * (D / 2 + .78)
    beam("Continuous aluminium gutter", (-W / 2 - .35, y, 13.96), (W / 2 + .35, y, 13.96), .065, M["alloy"])
    for x in (-34, -17, 0, 17, 34):
        beam("Rainwater downpipe", (x, y, 13.85), (x, y, .9), .055, M["alloy"])

# Visible but restrained roof plant, service walkway and guardrails.
for index, x in enumerate((-25, -9, 9, 25)):
    box(f"Rooftop packaged ventilation unit {index}", (x, -10, 14.35), (5.4, 3.4, .72), M["panel"], .09)
    for vent in (-1, 1):
        box("Rooftop condenser grille", (x + vent * 1.6, -11.75, 14.35), (1.9, .07, .38), M["dark"], .035)
    box("Rooftop service curb", (x, -10, 13.98), (5.65, 3.65, .14), M["dark"], .04)

# The clerestory band gives the office end a distinct terminal-adjacent silhouette.
box("South clerestory spandrel", (0, -D / 2 - .12, 11.65), (W - 2, .18, 2.0), M["glass"], .035)
for mullion in range(21):
    x = -34.0 + mullion * 3.4
    beam("South clerestory mullion", (x, -D / 2 - .24, 10.65), (x, -D / 2 - .24, 12.62), .042, M["alloy"])

# Nameplate and light band are generic, unbranded airport/cargo hall signage.
box("Generic cargo operations fascia", (0, D / 2 + .22, 12.25), (21.0, .22, 1.25), M["dark"], .07)
box("Generic illuminated fascia", (0, D / 2 + .37, 11.49), (12.0, .05, .085), M["light"], .025)
for x in (-W / 2 + .55, W / 2 - .55):
    box("Facade corner downlight housing", (x, D / 2 + .2, 12.55), (.35, .24, .42), M["alloy"], .045)

# Assemble a single static mesh so the authored slot layout and imported LODs
# stay compact and reproducible; no skeletal hierarchy or hidden moving parts.
bpy.ops.object.select_all(action="DESELECT")
for obj in created:
    obj.select_set(True)
bpy.context.view_layer.objects.active = created[0]
bpy.ops.object.join()
root = bpy.context.object
root.name = "SM_RampLabCargoHangar"
root.data.name = "SM_RampLabCargoHangar_Geometry"
root.data.validate(clean_customdata=True)
bm = bmesh.new()
bm.from_mesh(root.data)
ngons = [face for face in bm.faces if len(face.verts) > 4]
if ngons:
    bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(root.data)
bm.free()
root.data.update()
bpy.context.view_layer.objects.active = root
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=.018)
bpy.ops.object.mode_set(mode="OBJECT")
for polygon in root.data.polygons:
    polygon.use_smooth = len(polygon.vertices) <= 4
bpy.ops.export_scene.fbx(filepath=str(FBX), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, path_mode="AUTO", embed_textures=False)

manifest = {
    "asset": "SM_RampLabCargoHangar",
    "generator": "tools/goal53/generate_original_cargo_hangar.py",
    "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "blender_version": bpy.app.version_string,
    "source": str(FBX.relative_to(ROOT)).replace("\\", "/"),
    "source_sha256": hashlib.sha256(FBX.read_bytes()).hexdigest(),
    "dimensions_m": [round(v, 4) for v in root.dimensions],
    "polygon_count": len(root.data.polygons),
    "material_slots": [m.name for m in root.data.materials],
    "configuration": "72 x 43 m synthetic airport cargo and maintenance hall with six detailed dock bays, industrial rooflights, HVAC, ribbed cladding, drainage and service entrances",
    "license": "Original RampLab project-owned geometry and material definitions; no third-party meshes, textures, branding, or copied trade dress",
    "reference_use": "General airport cargo-facility engineering and visual study only; all dimensions and geometry independently authored",
    "zero_spend": True,
    "runtime_use": "Static, non-colliding scenery in synthetic Demo Airport only; not a simulator entity or KAUO geometry",
}
(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_ORIGINAL_CARGO_HANGAR", json.dumps(manifest))
