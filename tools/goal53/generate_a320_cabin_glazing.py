"""Generate presentation-only A320 cabin glazing from the attributed UV atlas.

Requires Blender 5.2 and Pillow in the invoking Python environment. The geometry
follows the same airframe transform as convert_amvlab_a320_with_cc0_gear.py.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/amvlab-aircraft-models/A320_nologo.glb"
ATLAS = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries/T_AmvlabA320Livery_Slate.png"
OUTPUT = ROOT / "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabA320Glazing.h"


def main():
    from PIL import Image
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", required=True, type=Path)
    args = parser.parse_args()
    image = Image.open(ATLAS).convert("RGB")
    if image.size != (1024, 1024):
        raise ValueError("Unexpected source atlas dimensions")
    centers = []
    for y in (297, 671):
        xs = [x for x in range(180, 771) if max(image.getpixel((x, y))) < 120]
        groups = []
        for x in xs:
            if not groups or x > groups[-1][-1] + 2:
                groups.append([])
            groups[-1].append(x)
        windows = [g for g in groups if 3 <= g[-1] - g[0] + 1 <= 7]
        if not 48 <= len(windows) <= 56:
            raise ValueError("Unexpected cabin window count")
        centers.extend((0.5 * (g[0] + g[-1]), y + 0.35) for g in windows)
    with tempfile.TemporaryDirectory(prefix="ramplab-glazing-") as temp:
        centers_path = Path(temp) / "centers.json"
        centers_path.write_text(json.dumps(centers), encoding="utf-8")
        subprocess.run([str(args.blender), "-b", "--python-exit-code", "1", "-P", str(Path(__file__).resolve()),
                        "--", str(SOURCE), str(centers_path), str(OUTPUT)], check=True)


def blender_project():
    import bpy
    from mathutils import Matrix, Vector

    source, centers, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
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
    triangles = []
    for tri in mesh.loop_triangles:
        a, b, c = [uv[i].uv.copy() for i in tri.loops]
        den = (b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y)
        if abs(den) < 1e-12:
            continue
        xyz = [plane.matrix_world @ mesh.vertices[i].co for i in tri.vertices]
        n = (xyz[1]-xyz[0]).cross(xyz[2]-xyz[0]).normalized()
        triangles.append((a, b, c, xyz, den, n))

    def project(x, y):
        u, v = x/1024, 1-y/1024
        hits = []
        for a, b, c, xyz, den, n in triangles:
            w0 = ((b.y-c.y)*(u-c.x)+(c.x-b.x)*(v-c.y))/den
            w1 = ((c.y-a.y)*(u-c.x)+(a.x-c.x)*(v-c.y))/den
            w2 = 1-w0-w1
            if min(w0, w1, w2) < -1e-6:
                continue
            p = xyz[0]*w0+xyz[1]*w1+xyz[2]*w2
            hits.append((p, n))
        if not hits:
            raise RuntimeError(f"Missing UV surface at {x}, {y}")
        p, n = max(hits, key=lambda h: abs(h[1].x)-0.15*abs(h[0].z-3.5))
        if n.x*p.x < 0:
            n = -n
        if abs(n.x) < 0.75:
            raise RuntimeError(f"UV sample is outside the cabin side: {p}")
        return p, n

    # Blender's Y-long airframe is imported into Unreal with its Y axis reversed.
    def vector(v, scale=1):
        return (v.x*scale, -v.y*scale, v.z*scale)

    def literal(v):
        return "{" + ", ".join(f"{x:.5f}f" for x in v) + "}"

    rows = []
    for x, y in json.loads(centers.read_text(encoding="utf-8")):
        p, n = project(x, y)
        left, _ = project(x-3.0, y)
        right, _ = project(x+3.0, y)
        top, _ = project(x, y-4.3)
        bottom, _ = project(x, y+4.3)
        horizontal = (right-left)*0.5
        vertical = (top-bottom)*0.5
        if not (0.03 < horizontal.length < 0.35 and 0.03 < vertical.length < 0.4):
            raise RuntimeError(f"Unexpected window dimensions at {x}, {y}")
        rows.append("    {" + ", ".join(literal(v) for v in (
            vector(p+n*0.012, 100), vector(horizontal, 100), vector(vertical, 100), vector(n))) + "},")
    # Project the painted waterline onto the same airframe. A narrow mesh
    # removes the visible stair steps of the 1K source atlas at close range.
    # The two strips sit below the separately projected window rims.
    stripes = []
    for window_y in (298, 675):
        for x in range(170, 771, 4):
            boundary = (window_y + 18 * max(0, (150-x)/130)**2
                        - 33 * max(0, (x-780)/190)**1.4)
            pair = []
            for offset in (2.8, 7.3, 8.1, 9.5):
                p, n = project(x, boundary + offset)
                pair.append("{" + literal(vector(p+n*0.006, 100)) + ", " + literal(vector(n)) + "}")
            stripes.append("    {{" + ", ".join(pair) + "}},")
        stripes.append("    {},")
    stripe_header = """// Generated by tools/goal53/generate_a320_cabin_glazing.py.
// Source A320 by AMVLab, CC BY 4.0. Presentation-only painted waterline.
#pragma once
struct FRampLabStripePoint { float Position[3]; float Normal[3]; };
struct FRampLabStripeSample { FRampLabStripePoint Edge[4]; };
static const FRampLabStripeSample RampLabA320Waterline[] = {
""" + "\n".join(stripes) + "\n};\n"
    output.with_name("RampLabA320Waterline.h").write_text(stripe_header, encoding="utf-8")
    header = """// Generated by tools/goal53/generate_a320_cabin_glazing.py.
// Source A320 by AMVLab, CC BY 4.0. Presentation-only surface overlays.
#pragma once

struct FRampLabCabinWindow
{
    float Center[3];
    float Horizontal[3];
    float Vertical[3];
    float Normal[3];
};

static const FRampLabCabinWindow RampLabA320CabinWindows[] = {
""" + "\n".join(rows) + "\n};\n"
    output.write_text(header, encoding="utf-8")
    print(f"Generated {len(rows)} projected A320 cabin windows")


if __name__ == "__main__":
    if "--" in sys.argv:
        blender_project()
    else:
        main()
