"""Generate an original shallow-gable maintenance hangar and static FBX LODs.
Run with Blender in background mode. Coordinates are in metres.
"""
import bpy
import hashlib
import json
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-mro"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, metallic, roughness):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    return m

wall = material("MRO galvanized cladding", (.29,.36,.38), .55,.46)
roof = material("MRO zinc roof", (.39,.46,.48), .65,.38)
steel = material("MRO graphite steel", (.055,.085,.095), .62,.39)
door = material("MRO sliding doors", (.19,.26,.28), .42,.49)
glass = material("MRO blue grey glazing", (.035,.13,.17), .48,.23)
trim = material("MRO aluminium", (.52,.57,.56), .72,.30)
safety = material("MRO safety ochre", (.82,.46,.045), .25,.42)
concrete = material("MRO foundation", (.23,.25,.25), .05,.82)
parts = []

def box(name, pos, size, mat, bevel=0, rotation=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler.y = rotation
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Edge radius", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
        mod = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=mod.name)
    parts.append(obj)
    return obj

box("Concrete plinth", (0,0,.18), (74,46,.36), concrete,.10)
# 68 m wide, 38 m deep. The front is +Y.
box("Rear cladding", (0,-18.8,7.2), (68,.45,14), wall,.04)
for x in (-33.8,33.8):
    box("Side cladding", (x,0,7.2), (.45,38,14), wall,.04)
    for i in range(31):
        box("Side standing seam", (x + math.copysign(.25,x),-18+i*1.2,7.2),
            (.08,.09,13.5), trim)
# A shallow 9 degree roof, supported by continuous eaves.
pitch = math.atan2(5.3,34.0)
length = math.hypot(34,5.3)
for side in (-1,1):
    box("Roof slope", (side*17,0,16.6), (length+1,40,.38), roof,.07, side*pitch)
    for i in range(33):
        y = -19.5+i*1.22
        box("Roof standing seam", (side*17,y,16.86), (length+.7,.07,.10), trim,0,side*pitch)
    box("Eave gutter", (side*34.3,0,13.95), (.35,40,.34), steel,.04)
    for y in (-17,17):
        box("Downpipe", (side*34.45,y,7), (.19,.19,13.8), steel,.03)
# Close both gable ends below the roof ridge.
for y in (-18.8, 18.8):
    mesh = bpy.data.meshes.new("Gable cladding")
    vertices = [(-34,y,13.8),(34,y,13.8),(0,y,19.25)]
    mesh.from_pydata(vertices, [], [(0,1,2) if y < 0 else (2,1,0)])
    mesh.update()
    obj = bpy.data.objects.new("Gable cladding", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(wall)
    parts.append(obj)
# Front sliding doors and weather seals.
box("Door lintel", (0,19.05,12.7), (68,.75,2.7), steel,.06)
for side in (-1,1):
    box("Door jamb", (side*32.8,19.2,6.3), (1.4,1,12.5), wall,.06)
for i in range(8):
    x = -28.8 + (i+.5)*7.2
    box("Sliding door leaf", (x,19.18,6.1), (7.12,.34,12), door,.04)
    for z in (1.1,2.6,4.1,5.6,7.1,9.8):
        box("Door horizontal stiffener", (x,19.39,z), (6.98,.11,.065), trim)
    box("Door vision glazing", (x,19.42,8.65), (5.9,.10,1.25), glass,.04)
    for dx in (-1.95,0,1.95):
        box("Glazing mullion", (x+dx,19.50,8.65), (.07,.10,1.3), steel)
for x in (-32.5,32.5):
    box("Bollard", (x,20.2,1.0), (.28,.28,1.9), safety,.05)
# Attached low office wing on the side, with a glazed entrance.
box("Office foundation", (-39,5,.18), (13,25,.36), concrete,.06)
box("Office volume", (-39,5,3.1), (12,24,5.8), wall,.08)
box("Office roof", (-39,5,6.15), (13,25,.42), roof,.05)
box("Office glazing", (-39,17.08,3.3), (10.5,.15,3.7), glass,.04)
for x in range(7):
    box("Office mullion", (-44.1+x*1.7,17.2,3.3), (.10,.16,3.8), trim)
box("Office canopy", (-39,18.0,5.25), (12,2.5,.23), steel,.04)
for x in (-44,-34):
    box("Canopy post", (x,18.8,2.6), (.16,.16,5.1), trim)
for y in (-10,0,10):
    box("Rooftop plant curb", (-13,y,17.4), (3.0,3.6,.32), steel,.04)
    box("Rooftop plant", (-13,y,18.0), (2.7,3.3,1.0), wall,.07)

bpy.ops.object.select_all(action="DESELECT")
for obj in parts: obj.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
base = bpy.context.object
# Put the origin at the ground centre before exporting.
bpy.context.scene.cursor.location = (0,0,0)
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
base.name = "LOD0_SM_RampLabMROHangar"
lods = [base]
counts = [{"lod":0,"polygons":len(base.data.polygons)}]
for n, ratio in ((1,.55),(2,.25)):
    obj = base.copy()
    obj.data = base.data.copy()
    base.users_collection[0].objects.link(obj)
    obj.name = f"LOD{n}_SM_RampLabMROHangar"
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new("Distance reduction", "DECIMATE")
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)
    counts.append({"lod":n,"polygons":len(obj.data.polygons)})
    lods.append(obj)
    bpy.ops.object.select_all(action="DESELECT")
for obj in lods: obj.select_set(True)
bpy.context.view_layer.objects.active = base
target = OUT / "SM_RampLabMROHangar.fbx"
bpy.ops.export_scene.fbx(filepath=str(target), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, embed_textures=False)
manifest = {"asset":target.name,"generator":"tools/goal53/generate_original_mro.py",
    "sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"lods":counts,
    "license":"Original RampLab project-authored geometry and materials. No third-party assets.",
    "units":"metres, +Y front, ground origin","blender":bpy.app.version_string}
(OUT/"provenance.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print("GOAL53_MRO_EXPORTED",json.dumps(manifest))
