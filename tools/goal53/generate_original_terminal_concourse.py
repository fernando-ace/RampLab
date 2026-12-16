"""Generate a project-owned terminal frontage and three static-mesh LODs.

Coordinates are metres. +Y faces the apron; the 210 x 46 m foundation fits
inside the synthetic terminal support pad. This is visual dressing only.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-terminal-concourse"
NAME = "SM_RampLabTerminalConcourse"
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, rgb, metallic, roughness):
    mat = bpy.data.materials.new("Concourse | " + name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat

materials = [
    material("limestone rainscreen", (.49, .46, .39), .08, .67),
    material("charcoal aluminium", (.075, .10, .11), .70, .30),
    material("standing seam zinc", (.47, .51, .50), .65, .38),
    material("blue curtain glass", (.035, .105, .13), .54, .19),
    material("sunlit curtain glass", (.075, .16, .18), .48, .23),
    material("stone plinth", (.18, .21, .20), .08, .81),
    material("service door", (.24, .28, .27), .42, .43),
    material("safety amber", (.78, .39, .055), .14, .43),
    material("roof plant dark", (.12, .15, .16), .53, .43),
]
vertices, faces, slots = [], [], []

def face(indices, slot):
    faces.append(tuple(indices))
    slots.append(slot)

def box(x, y, z, sx, sy, sz, slot):
    n = len(vertices)
    vertices.extend((x + dx * sx / 2, y + dy * sy / 2, z + dz * sz / 2)
                    for dx, dy, dz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                      (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)))
    for indices in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        face((n + i for i in indices), slot)

def roof(x0, x1, profile, slot=2, thickness=.26):
    """Closed roof extruded across X; profile is ordered (Y, Z)."""
    n, count = len(vertices), len(profile)
    for dz in (0, -thickness):
        for x in (x0, x1):
            vertices.extend((x, y, z + dz) for y, z in profile)
    for i in range(count - 1):
        face((n+i, n+count+i, n+count+i+1, n+i+1), slot)
        face((n+2*count+i+1, n+3*count+i+1, n+3*count+i, n+2*count+i), slot)
        face((n+i+1, n+2*count+i+1, n+2*count+i, n+i), slot)
        face((n+count+i, n+3*count+i, n+3*count+i+1, n+count+i+1), slot)
    for i in (0, count-1):
        face((n+i, n+2*count+i, n+3*count+i, n+count+i), slot)

def facade(x0, x1, front, top, bays):
    width = (x1 - x0) / bays
    for i in range(bays):
        x = x0 + (i + .5) * width
        # Separate panels and metal mullions give glazing a credible scale.
        box(x, front + .10, (top + 1.1)/2, width-.19, .18, top-1.1,
            4 if i % 7 in (1, 2) else 3)
    for i in range(bays + 1):
        box(x0 + i*width, front + .23, (top + 1.0)/2, .15, .27, top-.9, 1)
    for z in (1.05, 4.2, 7.4, top):
        if z <= top:
            box((x0+x1)/2, front+.24, z, x1-x0+.2, .28, .16, 1)

def wing(x0, x1, front, rear, height, bays):
    center, width = (x0+x1)/2, x1-x0
    box(center, (front+rear)/2, .30, width+.7, front-rear+.7, .6, 5)
    box(center, (front+rear)/2, height/2+.3, width, front-rear, height-.6, 0)
    facade(x0+3, x1-3, front, height-.4, bays)
    profile = ((rear-1.2, height+.10), ((rear+front)/2, height+1.05), (front+1.2, height+.10))
    roof(x0-1, x1+1, profile)
    for i in range(int(width / 1.25)):
        x = x0 + i*1.25
        roof(x, x+.055, tuple((y, z+.055) for y,z in profile), 2, .055)
    # Rear service elevation: clerestory, sectional doors and loading hoods.
    box(center, rear-.10, height-1.4, width-5, .18, 1.0, 4)
    for i in range(1, 5):
        x = x0 + width*i/5
        box(x, rear-.13, 2.55, 4.8, .22, 4.5, 6)
        for z in (1.0, 1.7, 2.4, 3.1, 3.8, 4.5):
            box(x, rear-.27, z, 4.5, .09, .065, 1)
        box(x, rear-1.1, 5.05, 5.8, 2.4, .20, 2)
        for side in (-1, 1):
            box(x+side*2.65, rear-.6, .68, .22, .22, 1.36, 7)
    for i in range(3):
        x = x0 + width*(i+1)/4
        box(x, (front+rear)/2, height+1.6, 4.2, 3.3, 1.5, 8)
        for rib in range(5):
            box(x-1.6+rib*.8, (front+rear)/2+1.68, height+1.6, .12, .12, 1.1, 2)

# A central atrium with two unequal-height wings gives the skyline a readable
# silhouette while keeping the facade and loading doors at human scale.
box(0, 0, .24, 210, 46, .48, 5)
wing(-103, -32, 11, -18, 8.5, 22)
wing(32, 103, 13, -19, 10.0, 22)
box(0, -1, 6.8, 64, 36, 13.2, 0)
facade(-31, 31, 17, 12.9, 22)
box(0, -19.12, 10.7, 59, .22, 2.8, 4)
for x in range(-30, 31, 3):
    box(x, -19.25, 10.7, .14, .24, 3.0, 1)
profile = ((-21, 13.5), (-13, 15.3), (-4, 16.5), (5, 16.2), (13, 14.9), (19, 13.4))
roof(-33.2, 33.2, profile)
for i in range(54):
    x = -32.8 + i*1.23
    roof(x, x+.06, tuple((y, z+.065) for y,z in profile), 2, .065)
# Entrance canopy, support columns, doors and protected bollards.
box(0, 19.4, 6.0, 29, 5.2, .36, 1)
box(0, 19.4, 6.23, 29.4, 5.4, .18, 2)
for x in (-12, 12):
    box(x, 21.2, 3.0, .30, .30, 6.0, 1)
for x in (-4.5, -1.5, 1.5, 4.5):
    box(x, 17.35, 2.2, 2.8, .22, 3.7, 4)
    box(x-1.42, 17.50, 2.2, .10, .17, 3.8, 1)
for x in (-10, -7, 7, 10):
    box(x, 20.5, .68, .23, .23, 1.36, 7)
for x in (-24, -13, 13, 24):
    box(x, -6, 16.8, 4.8, 3.2, .8, 8)

mesh = bpy.data.meshes.new(NAME + "_Geometry")
mesh.from_pydata(vertices, [], faces)
mesh.update()
for mat in materials:
    mesh.materials.append(mat)
for polygon, slot in zip(mesh.polygons, slots):
    polygon.material_index = slot
obj = bpy.data.objects.new("LOD0_" + NAME, mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bevel = obj.modifiers.new("Architectural edge highlights", "BEVEL")
bevel.width, bevel.segments = .025, 1
bevel.limit_method = "ANGLE"
bpy.ops.object.modifier_apply(modifier=bevel.name)

lods = [obj]
counts = [{"lod": 0, "polygons": len(obj.data.polygons)}]
for index, ratio in ((1, .55), (2, .25)):
    lod = obj.copy()
    lod.data = obj.data.copy()
    lod.name = f"LOD{index}_{NAME}"
    bpy.context.collection.objects.link(lod)
    bpy.ops.object.select_all(action="DESELECT")
    lod.select_set(True)
    bpy.context.view_layer.objects.active = lod
    mod = lod.modifiers.new("Distance reduction", "DECIMATE")
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)
    lods.append(lod)
    counts.append({"lod": index, "polygons": len(lod.data.polygons)})

bpy.ops.object.select_all(action="DESELECT")
for lod in lods:
    lod.select_set(True)
bpy.context.view_layer.objects.active = obj
source = OUT / (NAME + ".fbx")
bpy.ops.export_scene.fbx(filepath=str(source), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z",
    axis_up="Y", mesh_smooth_type="FACE", add_leaf_bones=False,
    path_mode="AUTO", embed_textures=False, use_metadata=False)
manifest = {
    "asset": NAME, "generator": "tools/goal53/generate_original_terminal_concourse.py",
    "license": "Original project-owned geometry and materials; no third-party inputs.",
    "dimensions_m": [210, 46, 17.3], "units": "metres; +Y faces apron",
    "blender_version": bpy.app.version_string, "lods": counts,
    "source": str(source.relative_to(ROOT)).replace("\\", "/"),
    "sha256": hashlib.sha256(source.read_bytes()).hexdigest().upper(),
}
(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_TERMINAL_CONCOURSE_EXPORTED", json.dumps(manifest))
