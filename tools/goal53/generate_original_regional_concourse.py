"""Generate a compact, original regional airport concourse with three LODs."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-regional-concourse"
NAME = "SM_RampLabRegionalConcourse"
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, rgb, metallic, roughness):
    mat = bpy.data.materials.new("Regional concourse | " + name)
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


# Compact regional concourse. The roof rises above the central lounge and
# descends toward the service wing, with a continuous folded metal edge.
def roof_height(x):
    t = (x + 40.0) / 80.0
    return 8.3 + 4.0 * math.sin(math.pi * t) ** 2 + 0.8 * math.sin(math.tau * t)

box(0, 0, .18, 80.8, 33, .36, 5)
box(0, 0, 3.95, 79.6, 29.8, 7.5, 0)
# Curtain wall facing the apron, with individual glazed lights and frames.
for i in range(32):
    x = -40 + (i + .5) * 2.5
    h = roof_height(x) - .55
    box(x, 15.08, (h + .75)/2, 2.30, .20, h-.75, 4 if i % 9 in (2, 3) else 3)
    box(x-1.25, 15.25, (h+.55)/2, .15, .32, h-.55, 1)
    for z in (3.5, 6.6):
        box(x, 15.25, z, 2.5, .30, .13, 1)
    if h > 9:
        box(x, 15.25, 8.9, 2.5, .30, .13, 1)
# Side elevations use deep rainscreen joints and high clerestories.
for side in (-1, 1):
    for i in range(12):
        y = -14 + (i + .5) * 28/12
        box(side*39.9, y, 4.2, .22, 28/12-.08, 7.5, 0)
        box(side*40.03, y, 6.6, .12, 28/12-.20, 1.1, 4)
    box(side*40.1, 0, .7, .28, 30.8, .42, 5)
# Back-of-house elevation, loading doors, hood flashings and bollards.
for x in range(-32, 33, 8):
    box(x, -15.03, 2.35, 4.5, .23, 3.8, 6)
    for z in (1.0, 1.6, 2.2, 2.8, 3.4, 4.0):
        box(x, -15.18, z, 4.25, .08, .06, 1)
    box(x, -15.85, 4.5, 5.3, 2.0, .18, 2)
    for dx in (-2.65, 2.65):
        box(x+dx, -15.8, .72, .20, .20, 1.44, 7)
# Roof segments carry a continuous shallow transverse pitch.
for i in range(40):
    x0, x1 = -40.8 + i*81.6/40, -40.8 + (i+1)*81.6/40
    h0, h1 = roof_height(max(-40, x0)), roof_height(min(40, x1))
    n = len(vertices)
    vertices.extend([(x0,-16.4,h0-.55),(x1,-16.4,h1-.55),
                     (x1,16.4,h1),(x0,16.4,h0),
                     (x0,-16.4,h0-.83),(x1,-16.4,h1-.83),
                     (x1,16.4,h1-.28),(x0,16.4,h0-.28)])
    for f in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)):
        face((n+j for j in f), 2)
    box((x0+x1)/2, 16.35, (h0+h1)/2-.13, x1-x0+.04, .23, .34, 1)
    # Fine standing seams stop short of the fascia.
    box((x0+x1)/2, 0, (h0+h1)/2-.22, .05, 31.8, .09, 2)
# Recessed entry doors and a supported, glazed entrance canopy.
box(0, 15.55, 2.25, 8.1, .26, 3.8, 1)
for x in (-3, -1, 1, 3):
    box(x, 15.73, 2.2, 1.82, .16, 3.6, 4)
    box(x+.76, 15.85, 1.85, .07, .12, .70, 2)
box(0, 17.0, 4.65, 19, 4.1, .25, 1)
box(0, 17.0, 4.84, 19.2, 4.2, .12, 2)
for x in (-8, 8):
    box(x, 18.4, 2.30, .24, .24, 4.6, 1)
for x in (-6, 6):
    box(x, 18.0, .65, .22, .22, 1.30, 7)
# Roof plant is set back from the facade.
for x in (-29, -20, 20, 29):
    box(x, -5, roof_height(x)+.12, 4.0, 3.0, .95, 8)
    for j in range(6):
        box(x-1.6+j*.64, -3.47, roof_height(x)+.12, .12, .12, .74, 2)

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
    "asset": NAME, "generator": "tools/goal53/generate_original_regional_concourse.py",
    "license": "Original project-owned geometry and materials; no third-party inputs.",
    "dimensions_m": [80.8, 38.5, 13.1], "units": "metres; +Y faces apron",
    "blender_version": bpy.app.version_string, "lods": counts,
    "source": str(source.relative_to(ROOT)).replace("\\", "/"),
    "sha256": hashlib.sha256(source.read_bytes()).hexdigest().upper(),
}
(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_REGIONAL_CONCOURSE_EXPORTED", json.dumps(manifest))
