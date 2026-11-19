"""Generate an original solar-roof GSE service canopy for the synthetic Demo Airport.

All dimensions are metres. The 46 m long by 18 m deep shelter is open on both
long sides, uses no copied meshes or branding, and is static scenery only.
Run with Blender 5.2.3 in background mode.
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
LOD = OUT / "lods"
OUT.mkdir(parents=True, exist_ok=True)
LOD.mkdir(parents=True, exist_ok=True)
NAME = "SM_RampLabGseDepotCanopy"
DEST = OUT / f"{NAME}.fbx"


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
    "steel": material("Depot canopy | graphite structural steel", (0.09, 0.12, 0.13), 0.72, 0.34),
    "galvanized": material("Depot canopy | galvanized standing-seam roof", (0.48, 0.53, 0.54), 0.63, 0.38),
    "trim": material("Depot canopy | anodized aluminium trim", (0.67, 0.70, 0.68), 0.78, 0.28),
    "screen": material("Depot canopy | perforated wind screen", (0.30, 0.35, 0.36), 0.48, 0.56),
    "solar": material("Depot canopy | anti-glare photovoltaic glass", (0.035, 0.095, 0.15), 0.58, 0.24),
    "yellow": material("Depot canopy | safety yellow guards", (0.93, 0.47, 0.035), 0.22, 0.36),
    "concrete": material("Depot canopy | cast concrete plinth", (0.31, 0.33, 0.32), 0.05, 0.79),
    "glass": material("Depot canopy | linear LED diffuser", (0.88, 0.91, 0.84), 0.08, 0.22),
    "sign": material("Depot canopy | charcoal sign enamel", (0.035, 0.055, 0.06), 0.25, 0.4),
    "letter": material("Depot canopy | warm ivory lettering", (0.88, 0.80, 0.62), 0.16, 0.39),
}
_lamp = M["glass"].node_tree.nodes.get("Principled BSDF")
_lamp.inputs["Emission Color"].default_value = (0.58, 0.70, 0.76, 1.0)
_lamp.inputs["Emission Strength"].default_value = 0.65


def finish(obj, name: str, mat, bevel: float = 0.0):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel and obj.type == "MESH":
        modifier = obj.modifiers.new("Manufactured edge radius", "BEVEL")
        modifier.width = min(bevel, min(obj.dimensions) * 0.20)
        modifier.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        normal = obj.modifiers.new("Weighted panel normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=normal.name)
    return obj


def box(name, loc, dims, mat, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, bevel)


def beam(name, start, end, width: float, mat, vertices: int = 10):
    a, b = Vector(start), Vector(end)
    delta = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=width * 0.5,
                                        depth=delta.length, location=(a + b) * 0.5)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return finish(obj, name, mat)


def roof_slope_mesh():
    """Two standing-seam roof planes with shallow gable pitch and broad eaves."""
    half_length = 23.0
    half_depth = 9.55
    eave_z, ridge_z = 6.8, 8.25
    verts = [(-half_length, -half_depth, eave_z),
             (half_length, -half_depth, eave_z),
             (half_length, 0.0, ridge_z),
             (-half_length, 0.0, ridge_z),
             (-half_length, 0.0, ridge_z),
             (half_length, 0.0, ridge_z),
             (half_length, half_depth, eave_z),
             (-half_length, half_depth, eave_z)]
    mesh = bpy.data.meshes.new("GSEDepotCanopy_GabledRoof")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3), (4, 5, 6, 7)])
    mesh.materials.append(M["galvanized"])
    mesh.materials.append(M["solar"])
    mesh.update()
    obj = bpy.data.objects.new("Gabled standing seam roof", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def add_text(name: str, body: str, loc, size: float, mat):
    curve = bpy.data.curves.new(name, type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.006
    curve.bevel_depth = 0.002
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler[0] = math.pi * 0.5  # front lettering faces toward -Y
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    return finish(obj, name, mat)


made = []
add = lambda obj: made.append(obj) or obj

# Low cast plinths, portal frames, bracing and safety-protected column feet.
for side in (-1.0, 1.0):
    y = side * 7.65
    add(box("Continuous column base curb", (0.0, y, 0.12), (45.2, 0.50, 0.24), M["concrete"], 0.04))
    for index in range(7):
        x = -21.5 + index * (43.0 / 6.0)
        add(box("Portal column shoe", (x, y, 0.24), (0.62, 0.62, 0.24), M["trim"], 0.04))
        add(box("Portal H-section column", (x, y, 3.48), (0.34, 0.38, 6.48), M["steel"], 0.035))
        add(box("Column web stiffener", (x, y - side * 0.215, 5.65), (0.62, 0.09, 0.48), M["trim"], 0.02))
        add(box("Safety bollard", (x, y - side * 0.58, 0.62), (0.17, 0.17, 1.10), M["yellow"], 0.045))
    add(box("Eave box girder", (0.0, y, 6.55), (46.0, 0.44, 0.48), M["steel"], 0.04))

for index in range(7):
    x = -21.5 + index * (43.0 / 6.0)
    # Shallow gable truss with paired rafters and a tension tie.
    add(beam("Portal roof rafter", (x, -7.65, 6.68), (x, 0.0, 8.15), 0.24, M["steel"]))
    add(beam("Portal roof rafter", (x, 0.0, 8.15), (x, 7.65, 6.68), 0.24, M["steel"]))
    add(beam("Portal tension tie", (x, -7.50, 6.40), (x, 7.50, 6.40), 0.16, M["steel"]))
    add(beam("Gable king post", (x, 0.0, 6.45), (x, 0.0, 8.0), 0.12, M["trim"]))

# Lengthwise purlins and standing seams follow each roof plane.
for seam in range(13):
    y = -9.30 + seam * 1.55
    z = 6.80 + 1.45 * (1.0 - abs(y) / 9.55)
    add(box("Roof Z purlin", (0.0, y, z - 0.11), (45.2, 0.12, 0.18), M["steel"], 0.018))
    add(box("Raised standing seam", (0.0, y, z + 0.008), (45.4, 0.035, 0.045), M["trim"], 0.008))

add(roof_slope_mesh())
for side in (-1.0, 1.0):
    y = side * 9.52
    add(box("Eaves gutter", (0.0, y, 6.73), (46.8, 0.28, 0.24), M["trim"], 0.04))
    add(box("Gutter drip edge", (0.0, y + side * 0.15, 6.58), (46.8, 0.035, 0.09), M["steel"], 0.01))
    for x in (-21.8, 21.8):
        add(box("Downpipe", (x, y + side * 0.04, 3.3), (0.12, 0.12, 6.1), M["trim"], 0.018))
        add(box("Downpipe shoe", (x, y + side * 0.04, 0.18), (0.16, 0.16, 0.32), M["steel"], 0.02))

# Dark anti-glare photovoltaic fields run in portrait rows on both slopes.
for side in (-1.0, 1.0):
    slope = 1.0 if side < 0 else -1.0
    for row in range(4):
        y = side * (1.15 + row * 1.48)
        z = 8.25 - abs(y) * (1.45 / 9.55) + 0.12
        for column in range(12):
            x = -20.7 + column * 3.75
            panel = box("Anti-glare photovoltaic module", (x, y, z), (3.35, 1.27, 0.075), M["solar"], 0.025)
            panel.rotation_euler[0] = math.atan2(slope * 1.45, 9.55)
            # Fine perimeter rails are metallic and shared along each module edge.
            for dx in (-1.70, 1.70):
                beam("Solar panel longitudinal frame", (x + dx, y - 0.70, z + 0.055),
                     (x + dx, y + 0.70, z + 0.055), 0.035, M["trim"])

# Open sides preserve vehicle sightlines. A partial rear perforated wind baffle
# is raised above bumper height so it reads as a working shelter, not a blank wall.
add(box("Rear perforated wind screen", (0.0, 8.62, 2.30), (37.0, 0.12, 4.30), M["screen"], 0.025))
for x in range(-18, 19, 3):
    add(box("Wind-screen seam", (float(x), 8.51, 2.32), (0.055, 0.08, 4.10), M["trim"], 0.008))
for x in (-18.5, 18.5):
    add(box("Rear baffle return", (x, 7.7, 2.15), (0.16, 1.90, 3.90), M["screen"], 0.02))

# Recessed LED battens, emergency luminaires and bay-number boards under roof.
for x in (-17.5, -10.5, -3.5, 3.5, 10.5, 17.5):
    for y in (-4.8, 4.8):
        add(box("Linear LED housing", (x, y, 6.18), (4.8, 0.20, 0.12), M["steel"], 0.025))
        add(box("Linear LED diffuser", (x, y, 6.105), (4.3, 0.12, 0.025), M["glass"], 0.01))
    add(box("Emergency luminaire", (x, 0.0, 6.20), (0.55, 0.28, 0.15), M["yellow"], 0.025))

for bay, x in enumerate((-17.0, -10.0, -3.0, 4.0, 11.0, 18.0), start=1):
    add(box("Bay identification backing", (x, -8.03, 5.88), (1.15, 0.16, 0.82), M["sign"], 0.04))
    add_text("Numbered equipment bay sign", f"{bay:02d}", (x - 0.30, -8.13, 5.68), 0.56, M["letter"])

add(box("Operations sign backing", (-0.5, -8.00, 6.35), (10.8, 0.24, 1.12), M["sign"], 0.06))
add_text("Unbranded ramp operations signage", "RAMP OPERATIONS", (-5.15, -8.16, 6.10), 0.60, M["letter"])

# Ribbed threshold curb, safety edge marking and wheel-stop bays remain visual
# dressing only; no collision or simulator access rule is added.
add(box("Shelter threshold curb", (0.0, -8.55, 0.10), (45.0, 0.28, 0.20), M["concrete"], 0.035))
for index in range(12):
    x = -22.0 + index * 4.0
    add(box("Yellow column-foot edge marking", (x, -8.72, 0.025), (1.4, 0.065, 0.035), M["yellow"], 0.008))

# Join all authored parts and export one reproducible static mesh with stable
# material slots, coherent UVs, and the project-wide +X forward axis.
bpy.ops.object.select_all(action="DESELECT")
for obj in made:
    obj.select_set(True)
bpy.context.view_layer.objects.active = made[0]
bpy.ops.object.join()
root = bpy.context.object
root.name = NAME
root.data.name = NAME + "_Geometry"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=0.012)
bpy.ops.object.mode_set(mode="OBJECT")
for polygon in root.data.polygons:
    polygon.use_smooth = len(polygon.vertices) <= 4
bpy.ops.export_scene.fbx(filepath=str(DEST), use_selection=True,
    object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=True,
    add_leaf_bones=False, path_mode="AUTO", embed_textures=False)

sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest().upper()
manifest = {
    "asset": NAME,
    "generator": "tools/goal53/generate_gse_depot_canopy.py",
    "generator_sha256": sha(Path(__file__)),
    "blender_version": bpy.app.version_string,
    "source_file": DEST.name,
    "source_bytes": DEST.stat().st_size,
    "source_sha256": sha(DEST),
    "dimensions_m": {"length": 46.8, "depth": 19.1, "height": 8.37},
    "license": "Original RampLab project-owned geometry and material definitions; no third-party meshes, textures, logos, or copied trade dress.",
    "scene_role": "Static, non-colliding synthetic GSE depot shelter; no simulator participant or operational decision.",
    "features": ["open-sided seven-bay steel portal frame", "standing-seam pitched roof", "anti-glare photovoltaic panels", "rear perforated wind baffle", "rain gutters and downpipes", "linear LED battens", "numbered bay signage", "generic ramp operations sign", "safety bollards and curb"],
}
(OUT / f"{NAME}.provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_GSE_DEPOT_CANOPY_EXPORTED", json.dumps(manifest))
