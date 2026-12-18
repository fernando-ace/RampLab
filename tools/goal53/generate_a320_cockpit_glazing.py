"""Project clean cockpit panels onto the attributed AMVLab A320 airframe.

Run Blender in background mode with --python-exit-code 1 -P this_file.
The generated header uses the same transform as the aircraft conversion.
The source mesh is unchanged and the output is presentation-only.
"""
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/amvlab-aircraft-models/A320_nologo.glb"
OUTPUT = ROOT / "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabA320Cockpit.h"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
planes = [o for o in bpy.context.scene.objects if o.type == "MESH" and "airplane" in o.name.lower()]
if len(planes) != 1:
    raise RuntimeError("Expected one A320 airframe")
plane = planes[0]

def bounds():
    points = [plane.matrix_world @ Vector(c) for c in plane.bound_box]
    return (Vector(tuple(min(p[i] for p in points) for i in range(3))),
            Vector(tuple(max(p[i] for p in points) for i in range(3))))

bpy.context.view_layer.update()
lo, hi = bounds()
center = (lo + hi) * 0.5
plane.matrix_world = (Matrix.Translation(center) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
                      @ Matrix.Translation(-center) @ plane.matrix_world)
bpy.context.view_layer.update()
lo, hi = bounds()
plane.matrix_world = Matrix.Translation(Vector((-(lo.x+hi.x)*0.5, -(lo.y+hi.y)*0.5,
                                                1.8-lo.z))) @ plane.matrix_world
bpy.context.view_layer.update()
mesh = plane.data
mesh.calc_loop_triangles()
uv = mesh.uv_layers.active.data
normal_matrix = plane.matrix_world.to_3x3().inverted().transposed()
triangles = []
for tri in mesh.loop_triangles:
    points = [plane.matrix_world @ mesh.vertices[i].co for i in tri.vertices]
    center = sum(points, Vector()) / 3
    if abs(center.y) < 12 or abs(center.x) > 3.5 or center.z < 2.8:
        continue
    coords = [Vector((uv[i].uv.x * 1024, (1-uv[i].uv.y) * 1024)) for i in tri.loops]
    a, b, c = coords
    den = (b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y)
    if abs(den) < 1e-8:
        continue
    normals = [(normal_matrix @ mesh.vertices[i].normal).normalized() for i in tri.vertices]
    triangles.append((coords, points, normals, den))

def cross(a, b):
    return a.x*b.y - a.y*b.x

def clip(subject, boundary):
    # Clip a convex polygon to a source UV triangle.
    if cross(boundary[1]-boundary[0], boundary[2]-boundary[0]) < 0:
        boundary = list(reversed(boundary))
    for i in range(3):
        a, b = boundary[i], boundary[(i+1) % 3]
        edge = b-a
        result = []
        if not subject:
            return []
        previous = subject[-1]
        dp = cross(edge, previous-a)
        for current in subject:
            dc = cross(edge, current-a)
            if (dc >= -1e-6) != (dp >= -1e-6):
                result.append(previous + (current-previous) * (dp/(dp-dc)))
            if dc >= -1e-6:
                result.append(current)
            previous, dp = current, dc
        subject = result
    return subject

def projected(pixel, triangle, offset):
    coords, points, normals, den = triangle
    a, b, c = coords
    w0 = ((b.y-c.y)*(pixel.x-c.x)+(c.x-b.x)*(pixel.y-c.y))/den
    w1 = ((c.y-a.y)*(pixel.x-c.x)+(a.x-c.x)*(pixel.y-c.y))/den
    w2 = 1-w0-w1
    p = points[0]*w0 + points[1]*w1 + points[2]*w2
    n = (normals[0]*w0 + normals[1]*w1 + normals[2]*w2).normalized()
    radial = Vector((p.x, 0, p.z-4))
    if n.dot(radial) < 0:
        n = -n
    p += n * offset
    # Blender to Unreal, centimetres, with the imported Y axis reversed.
    return ((p.x*100, -p.y*100, p.z*100), (n.x, -n.y, n.z))

# Three panes on each side. A narrow frame remains between the glass panels.
outline = [(31, 265), (40, 264), (60, 271), (79, 278), (98, 281),
           (102, 285), (102, 296), (98, 299), (82, 298), (63, 291),
           (46, 284), (32, 277)]
panes = [
    [(34, 267), (40, 266), (53, 270), (49, 280), (36, 275)],
    [(56, 271), (72, 277), (68, 287), (52, 281)],
    [(75, 278), (96, 282), (100, 286), (100, 295), (97, 297), (72, 289)],
]
sections = [[], []]
for shift in (0, 374):
    for section, polygons, offset in ((0, [outline], 0.018), (1, panes, 0.027)):
        for polygon in polygons:
            poly = [Vector((x, y+shift)) for x, y in polygon]
            # Fan triangulation also handles the gently concave frame outline.
            for i in range(1, len(poly)-1):
                subject = [poly[0], poly[i], poly[i+1]]
                for triangle in triangles:
                    clipped = clip(subject, triangle[0])
                    if len(clipped) < 3:
                        continue
                    vertices = [projected(p, triangle, offset) for p in clipped]
                    for j in range(1, len(vertices)-1):
                        sections[section].append((vertices[0], vertices[j], vertices[j+1]))

if min(map(len, sections)) < 12:
    raise RuntimeError("Insufficient cockpit projection coverage")

def literal(v):
    return "{" + ", ".join(f"{x:.5f}f" for x in v) + "}"

header = [
    "// Generated by tools/goal53/generate_a320_cockpit_glazing.py.",
    "// AMVLab A320, CC BY 4.0. Presentation-only surface overlays.",
    "#pragma once",
    "struct FRampLabCockpitVertex { float Position[3]; float Normal[3]; };",
    "struct FRampLabCockpitTriangle { FRampLabCockpitVertex Vertices[3]; };",
]
for section, name in zip(sections, ("Frame", "Glass")):
    header.append(f"static const FRampLabCockpitTriangle RampLabA320Cockpit{name}[] = {{")
    for triangle in section:
        header.append("    {{" + ", ".join("{" + literal(p) + ", " + literal(n) + "}"
                                           for p, n in triangle) + "}},")
    header.append("};")
OUTPUT.write_text("\n".join(header) + "\n", encoding="utf-8")
print("GOAL53_COCKPIT_TRIANGLES", *map(len, sections), OUTPUT)
