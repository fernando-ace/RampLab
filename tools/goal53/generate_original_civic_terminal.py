"""Generate the original synthetic Demo Airport terminal as an FBX with LODs.

Run with Blender in background mode. The +Y elevation faces the apron before
the viewer rotates the building. All geometry and materials are project-owned.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-civic-terminal"
OUT.mkdir(parents=True, exist_ok=True)
NAME = "SM_RampLabCivicTerminal"
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, metal, rough):
    mat = bpy.data.materials.new("Civic terminal | " + name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    return mat

materials = [
    material("warm precast", (.40, .37, .31), .04, .72),
    material("anodized frame", (.12, .16, .18), .72, .32),
    material("standing seam zinc", (.40, .46, .48), .66, .39),
    material("deep blue curtain glass", (.028, .090, .115), .58, .18),
    material("sky tinted glass", (.070, .145, .165), .48, .24),
    material("dark stone plinth", (.13, .16, .16), .07, .83),
    material("service doors", (.20, .25, .25), .44, .42),
    material("safety amber", (.80, .40, .045), .14, .44),
    material("plant enclosure", (.09, .12, .13), .52, .46),
]
vertices, faces, slots = [], [], []

def face(indices, slot):
    faces.append(tuple(indices))
    slots.append(slot)

def box(x, y, z, sx, sy, sz, slot):
    start = len(vertices)
    vertices.extend((x + a*sx/2, y + b*sy/2, z + c*sz/2)
                    for a,b,c in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                  (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)))
    for indices in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        face((start+i for i in indices), slot)

def beam(a, b, radius, slot, sides=12):
    start = len(vertices)
    a, b = Vector(a), Vector(b)
    rotation = (b-a).to_track_quat("Z", "Y")
    for center in (a, b):
        for i in range(sides):
            angle = math.tau*i/sides
            vertices.append(tuple(center + rotation @ Vector(
                (radius*math.cos(angle), radius*math.sin(angle), 0))))
    face((start+i for i in reversed(range(sides))), slot)
    face((start+sides+i for i in range(sides)), slot)
    for i in range(sides):
        j = (i+1) % sides
        face((start+i, start+j, start+sides+j, start+sides+i), slot)

def roof_z(x, y):
    # A continuous asymmetric sweep rises over the central passenger hall.
    t = (x+42)/84
    u = (y+18)/36
    return 8.7 + 4.8*math.sin(math.pi*t)**2 + 1.8*math.sin(math.pi*u) + .7*u

def roof_panel(x0, x1, y0, y1, slot, thickness=.22):
    start = len(vertices)
    for dz in (0, -thickness):
        vertices.extend((x,y,roof_z(x,y)+dz) for x,y in
                        ((x0,y0),(x1,y0),(x1,y1),(x0,y1)))
    for indices in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):
        face((start+i for i in indices), slot)

# Plinth, two occupied levels and a recessed upper hall.
box(0, 0, .19, 82, 33, .38, 5)
box(0, 0, 3.95, 79.5, 29.4, 7.2, 0)
box(0, 0, 4.2, 80, 30.4, .32, 1)
box(0, 0, 7.55, 80, 30.4, .30, 1)
for i in range(32):
    x = -40 + (i+.5)*2.5
    top = roof_z(x, 15)-.52
    # Glazed panels alternate subtly, with real mullion and spandrel depth.
    for low, high in ((.65,3.8),(4.5,7.25),(7.85,top)):
        if high > low:
            box(x, 15.12, (low+high)/2, 2.31, .20, high-low, 4 if i%9 in (2,3) else 3)
    box(x-1.25, 15.3, (top+.5)/2, .15, .34, top-.5, 1)
    for z in (3.95, 7.55):
        box(x, 15.32, z, 2.5, .30, .22, 1)
    # Back elevation uses precast panels and a narrow clerestory.
    box(x, -15.03, 4.25, 2.42, .22, 7.6, 0)
    box(x, -15.18, 7.0, 2.20, .14, .90, 4)
for side in (-1, 1):
    for i in range(12):
        y = -14 + (i+.5)*28/12
        box(side*39.85, y, 4.05, .25, 28/12-.07, 7.4, 0)
        box(side*40.02, y, 6.8, .15, 28/12-.22, 1.05, 4)
    box(side*40.05, 0, .65, .30, 31.0, .40, 5)

# Swept metal roof, glazed skylight ribbon, raised seams and fascia.
for i in range(42):
    x0, x1 = -42+i*2, -40+i*2
    for y0, y1, slot in ((-18,-5,2),(-5,-2,4),(-2,18,2)):
        for j in range(4):
            a, b = y0+(y1-y0)*j/4, y0+(y1-y0)*(j+1)/4
            roof_panel(x0, x1, a, b, slot)
        roof_panel(x0, x0+.055, y0, y1, 1, .055)
    for y in (-18, 18):
        box((x0+x1)/2, y, roof_z((x0+x1)/2,y)-.25, 2.04, .28, .50, 1)

# Apron canopy on tapered steel columns and diagonal braces.
for i in range(12):
    x = -24 + (i+.5)*4
    box(x, 17.4, 4.55, 4.03, 4.7, .20, 2)
    box(x, 19.68, 4.48, 4.03, .22, .34, 1)
for x in (-22,-11,0,11,22):
    beam((x,19.1,.38),(x,19.1,4.45),.13,1)
    beam((x,19.1,3.25),(x+1.2,17.5,4.42),.075,1)
for x in (-4.5,-1.5,1.5,4.5):
    box(x, 15.43, 2.12, 2.75, .22, 3.5, 4)
    box(x+.96, 15.61, 1.85, .07, .10, .62, 2)
for x in (-32,-24,24,32):
    box(x, -15.26, 2.35, 4.5, .24, 3.8, 6)
    for z in (1.1,1.7,2.3,2.9,3.5,4.1):
        box(x, -15.41, z, 4.3, .09, .065, 1)
    box(x, -16.2, 4.5, 5.2, 2.2, .18, 2)
    for dx in (-2.5,2.5):
        beam((x+dx,-16,.38),(x+dx,-16,1.5),.11,7)

# Set-back screened mechanical equipment along the rear roof.
for x in (-32,-23,23,32):
    z = roof_z(x,-10)
    box(x,-10,z+.20,4.4,3.3,.40,1)
    box(x,-10,z+1.0,4.0,3.0,1.25,8)
    for j in range(6):
        box(x-1.6+j*.64,-8.47,z+1.0,.12,.14,1.0,2)

mesh = bpy.data.meshes.new(NAME + "_Geometry")
mesh.from_pydata(vertices, [], faces)
mesh.update()
for mat in materials:
    mesh.materials.append(mat)
for polygon, slot in zip(mesh.polygons, slots, strict=True):
    polygon.material_index = slot
obj = bpy.data.objects.new("LOD0_" + NAME, mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bevel = obj.modifiers.new("Edge highlights", "BEVEL")
bevel.width, bevel.segments = .025, 1
bevel.limit_method = "ANGLE"
bpy.ops.object.modifier_apply(modifier=bevel.name)
lods, counts = [obj], [{"lod":0, "polygons":len(obj.data.polygons)}]
for index, ratio in ((1,.55),(2,.25)):
    lod = obj.copy()
    lod.data = obj.data.copy()
    lod.name = f"LOD{index}_{NAME}"
    bpy.context.collection.objects.link(lod)
    bpy.ops.object.select_all(action="DESELECT")
    lod.select_set(True)
    bpy.context.view_layer.objects.active = lod
    modifier = lod.modifiers.new("Distance reduction", "DECIMATE")
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    lods.append(lod)
    counts.append({"lod":index, "polygons":len(lod.data.polygons)})
bpy.ops.object.select_all(action="DESELECT")
for lod in lods:
    lod.select_set(True)
bpy.context.view_layer.objects.active = obj
source = OUT / (NAME + ".fbx")
bpy.ops.export_scene.fbx(filepath=str(source), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z",
    axis_up="Y", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="AUTO",
    embed_textures=False, use_metadata=False)
manifest = {"asset": NAME, "generator": "tools/goal53/generate_original_civic_terminal.py",
    "license": "Original project-owned geometry and materials; no third-party inputs.",
    "units": "metres; +Y faces apron before viewer rotation", "blender_version": bpy.app.version_string,
    "lods": counts, "source": source.relative_to(ROOT).as_posix(),
    "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
(OUT/"provenance.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
print("GOAL53_CIVIC_TERMINAL_EXPORTED", json.dumps(manifest))
