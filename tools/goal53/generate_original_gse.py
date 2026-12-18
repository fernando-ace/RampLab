"""Generate RampLab-owned airport GSE and preview from procedural Blender geometry.

All dimensions are metres, with +X forward and +Z up. Geometry and material
colors are original; there are no third-party meshes, textures, logos, or marks.
Run with Blender 5.2 background mode. FBX outputs are intended for Unreal's
static-mesh importer and are split by vehicle to preserve simulator transforms.
"""

from pathlib import Path
import math
import hashlib
import json
import os
import bmesh
import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-gse"
OUT.mkdir(parents=True, exist_ok=True)


def material(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


M = {
    # Factory enamel is a dielectric coating over steel; high metallic values
    # made finished vehicles read as shiny plastic in Unreal's daylight.
    "paint": material("GSE | safety amber enamel", (0.92, 0.38, 0.035), .03, .42),
    "paint_dark": material("GSE | deep amber panels", (0.31, .105, .018), .03, .48),
    "paint_blue": material("GSE | airline services blue enamel", (0.045, .18, .29), .04, .42),
    "paint_white": material("GSE | aviation white enamel", (.76, .74, .68), .03, .40),
    "paint_red": material("GSE | safety red enamel", (.62, .055, .022), .04, .42),
    "rubber": material("GSE | molded tire rubber", (.022, .027, .029), .02, .86),
    # Keep the glazed cab readable in the low-reflection synthetic apron.
    # Real automotive glass is dielectric; the former metallic, near-black
    # tint made the cab render as a solid placeholder panel in packaged views.
    "glass": material("GSE | smoked laminated glass", (.12, .23, .27), .03, .16),
    "metal": material("GSE | brushed galvanized steel", (.39, .43, .44), .72, .31),
    "darkmetal": material("GSE | chassis graphite", (.075, .09, .092), .55, .43),
    "rim": material("GSE | wheel alloy", (.53, .56, .55), .78, .25),
    "light": material("GSE | LED lens", (1.0, .83, .48), .12, .19),
    "red": material("GSE | tail lamp", (.62, .025, .015), .08, .24),
    "white": material("GSE | reflective safety tape", (.91, .83, .59), .1, .38),
    "seat": material("GSE | seat vinyl", (.07, .083, .078), .02, .72),
    "curtain": material("Trailer | graphite weather curtain", (.34, .39, .40), .06, .80),
    "bag_blue": material("Baggage | navy textile", (.035, .12, .24), .01, .82),
    "bag_red": material("Baggage | oxblood textile", (.32, .055, .034), .01, .84),
    "bag_sand": material("Baggage | canvas", (.48, .35, .19), .01, .88),
    "belt": material("Loader | reinforced black belt", (.045, .054, .051), .02, .8),
}


def finish(obj, name, mat, bevel=0.0):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Radiused formed edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.affect = "EDGES"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.modifiers.new("Weighted panel normals", "WEIGHTED_NORMAL")
    return obj


def box(name, loc, dims, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, min(bevel, min(dims) * .22) if bevel else 0)


def profile_prism(name, outline, center_y, depth, mat, bevel=.02):
    """Extrude an authored X/Z body profile across Y for a formed vehicle panel."""
    count = len(outline)
    half = depth * .5
    vertices = [(x, center_y-half, z) for x, z in outline]
    vertices += [(x, center_y+half, z) for x, z in outline]
    faces = [tuple(range(count)), tuple(range(count, count*2))[::-1]]
    for i in range(count):
        nxt = (i + 1) % count
        faces.append((i, nxt, count+nxt, count+i))
    mesh = bpy.data.meshes.new(name + "_Shell")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(clean_customdata=True)
    # Profiles may be authored clockwise or counterclockwise. Orient the
    # closed shell outward before beveling so backface culling cannot expose
    # the chassis through the cab and bonnet.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat, bevel)


def lofted_rounded_hull(name, stations, mat, segments=24, exponent=4.2):
    """Build a smooth formed body from X stations and rounded Y/Z sections.

    Each station is (x, bottom_z, top_z, half_width). The superelliptic
    section preserves a broad roof and side face while rolling their edges;
    using several longitudinal stations keeps the hood nose and rear shoulder
    tapered instead of relying on a single extruded polygon.
    """
    vertices = []
    for x, bottom, top, half_width in stations:
        center_z = (bottom + top) * 0.5
        half_height = (top - bottom) * 0.5
        for index in range(segments):
            angle = math.tau * index / segments
            c, s = math.cos(angle), math.sin(angle)
            y = half_width * math.copysign(abs(c) ** (2.0 / exponent), c)
            z = center_z + half_height * math.copysign(abs(s) ** (2.0 / exponent), s)
            vertices.append((x, y, z))

    faces = [tuple(range(segments - 1, -1, -1))]
    for station_index in range(len(stations) - 1):
        start = station_index * segments
        next_start = (station_index + 1) * segments
        for index in range(segments):
            nxt = (index + 1) % segments
            faces.append((start + index, start + nxt, next_start + nxt, next_start + index))
    last = (len(stations) - 1) * segments
    faces.append(tuple(last + index for index in range(segments)))

    mesh = bpy.data.meshes.new(name + "_LoftMesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(clean_customdata=True)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return obj


def wheel_arch(name, x, y, z, radius, depth, mat):
    """Model a pressed semicircular wheel arch with a rolled outer lip."""
    steps = 24
    inner, outer = radius + .025, radius + .10
    y0, y1 = y - depth*.5, y + depth*.5
    vertices = []
    for i in range(steps+1):
        angle = -math.pi*.5 + math.pi*i/steps
        for radial, yy in ((inner,y0),(outer,y0),(inner,y1),(outer,y1)):
            vertices.append((x+math.sin(angle)*radial, yy,
                             z+math.cos(angle)*radial))
    faces = []
    for i in range(steps):
        a, b = i*4, (i+1)*4
        faces.extend(((a,b,b+1,a+1),(a+2,a+3,b+3,b+2),
                      (a,a+2,b+2,b),(a+1,b+1,b+3,a+3)))
    mesh = bpy.data.meshes.new(name + "_FormedMesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(clean_customdata=True)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat, .012)


def weather_curtain(name, x0, x1, z0, z1, side, ybase, mat):
    """Build a thin, softly crowned vinyl baggage-cart curtain with real folds."""
    nx, nz = 40, 12
    vertices = []
    # Two joined cloth surfaces keep the panel visible from both sides and give
    # the hem a thin physical edge after Unreal imports the static FBX.
    for layer in (0, 1):
        depth = .016 if layer == 0 else -.008
        for iz in range(nz + 1):
            v = iz / nz
            for ix in range(nx + 1):
                u = ix / nx
                x = x0 + (x1 - x0) * u
                z = z0 + (z1 - z0) * v
                crown = .045 * math.sin(math.pi * u) * math.sin(math.pi * v)
                folds = .028 * math.cos(u * math.tau * 9.0) * math.sin(math.pi * v) ** 2
                edge_sag = -.026 * math.sin(math.pi * u) * (1.0 - v) ** 3
                vertices.append((x, side * (ybase + depth + crown + folds), z + edge_sag))
    layer_size = (nx + 1) * (nz + 1)
    faces = []
    for iz in range(nz):
        for ix in range(nx):
            a = iz * (nx + 1) + ix
            b = a + 1
            d = a + nx + 1
            c = d + 1
            front = (a, b, c, d)
            back = tuple(index + layer_size for index in reversed(front))
            # The face orientation follows the outward normal on each side.
            if side > 0:
                front = tuple(reversed(front))
                back = tuple(reversed(back))
            faces.extend((front, back))
    # Close top, bottom, and both ends so the curtain is a single manifold shell.
    boundary = []
    boundary.extend(range(0, nx + 1))
    boundary.extend(iz * (nx + 1) + nx for iz in range(1, nz + 1))
    boundary.extend(nz * (nx + 1) + ix for ix in range(nx - 1, -1, -1))
    boundary.extend(iz * (nx + 1) for iz in range(nz - 1, 0, -1))
    for index, current in enumerate(boundary):
        nxt = boundary[(index + 1) % len(boundary)]
        faces.append((current, nxt, nxt + layer_size, current + layer_size))
    mesh = bpy.data.meshes.new(name + "_FoldedShell")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(clean_customdata=True)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def cyl(name, loc, radius, depth, mat, axis="Z", verts=32, bevel=.008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    if axis == "Y": obj.rotation_euler[0] = math.pi / 2
    if axis == "X": obj.rotation_euler[1] = math.pi / 2
    return finish(obj, name, mat, bevel)


def sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat)


def beam(name, start, end, radius, mat):
    a, b = Vector(start), Vector(end)
    delta = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=delta.length,
                                        location=(a+b)/2)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return finish(obj, name, mat, min(radius*.35, .012))


def torus(name, loc, major, minor, mat, axis="Y"):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=32, minor_segments=10, location=loc)
    obj = bpy.context.object
    if axis == "Y": obj.rotation_euler[0] = math.pi/2
    return finish(obj, name, mat)


def raised_text(name, body, loc, size, mat, side):
    """Create shallow, generic fleet lettering oriented toward a vehicle side."""
    bpy.ops.object.text_add(location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.data.body = body
    obj.data.size = size
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.extrude = .0015
    obj.data.bevel_depth = .0006
    if side > 0:
        # The far side needs a half-turn about the decal normal to keep its
        # baseline upright while still facing outward.
        obj.rotation_euler = (math.pi * .5, 0.0, math.pi)
    else:
        obj.rotation_euler[0] = math.pi * .5
    bpy.ops.object.convert(target="MESH")
    return finish(bpy.context.object, name, mat)


def tire(name, x, y, z, radius, width):
    cyl(name + " | carcass", (x,y,z), radius, width, M["rubber"], "Y", 40, .014)
    # Outboard wheel faces are visible on both sides of a vehicle. A
    # centered steer wheel exposes both faces.
    faces = (-1, 1) if abs(y) < 1e-6 else ((-1,) if y < 0 else (1,))
    for face in faces:
        torus(name + " | sidewall bead", (x,y+face*width*.51,z), radius*.80, radius*.055, M["rubber"])
        cyl(name + " | alloy dish", (x,y+face*width*.53,z), radius*.53, width*.08, M["rim"], "Y", 32, .008)
        cyl(name + " | hub", (x,y+face*width*.59,z), radius*.19, width*.1, M["metal"], "Y", 24, .006)
    for side in (-1, 1):
        for i in range(18):
            a = math.tau * i / 18
            xx, zz = x + math.sin(a)*(radius*.99), z + math.cos(a)*(radius*.99)
            tread = box(name + " | tread", (xx, y+side*width*.24, zz),
                        (radius*.18, width*.48, radius*.075), M["rubber"], .008)
            tread.rotation_euler[1] = -a
    for face in faces:
        for i in range(8):
            a = math.tau * i/8
            cyl(name + " | lug", (x+math.sin(a)*radius*.36, y+face*width*.59, z+math.cos(a)*radius*.36),
                radius*.045, width*.04, M["darkmetal"], "Y", 10, .002)


def merge_export(name, objects, destination, scale=(1.0, 1.0, 1.0)):
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in objects if o and o.type == "MESH"]
    for obj in meshes: obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    root = bpy.context.object
    root.name = name
    root.data.name = name + "_Geometry"
    if name in {"SM_RampLabBaggageTractor", "SM_RampLabPushbackTractor"}:
        # Match the open-cab tractor envelope to TLD's published JST drawing:
        # 2.985 m long, 1.44 m wide, 1.60 m tall. The previous source measured
        # 3.10 x 1.49 x 1.926 m, leaving the guard canopy conspicuously tall.
        # Preserve ground contact and the round tire geometry while lowering
        # only the superstructure above the chassis/hood datum.
        horizontal_scale = (2.985 / 3.10, 1.44 / 1.49)
        z_datum = 0.80
        z_upper_scale = (1.60 - z_datum) / (1.926 - z_datum)
        inverse_world = root.matrix_world.inverted()
        for vertex in root.data.vertices:
            world = root.matrix_world @ vertex.co
            world.x *= horizontal_scale[0]
            world.y *= horizontal_scale[1]
            if world.z > z_datum:
                world.z = z_datum + (world.z - z_datum) * z_upper_scale
            vertex.co = inverse_world @ world
        root.data.update()
    # Some formed vehicle panels and text helpers contain n-gons. Triangulate
    # those before UV projection so FBX's later n-gon tessellation cannot
    # collapse multiple generated triangle UVs and produce invalid MikkTSpace
    # tangent/binormal bases in Unreal.
    bm = bmesh.new()
    bm.from_mesh(root.data)
    ngons = [face for face in bm.faces if len(face.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.to_mesh(root.data)
    bm.free()
    root.data.update()
    # The custom formed panels and extruded profiles do not all inherit Blender
    # primitive UVs. A coherent smart unwrap keeps every original GSE surface
    # compatible with the project-owned PBR detail maps and Unreal FBX import.
    if root.data.uv_layers.active is None:
        root.data.uv_layers.new(name="GSE_SurfaceUV")
    bpy.context.view_layer.objects.active = root
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.018)
    bpy.ops.object.mode_set(mode="OBJECT")
    if scale != (1.0, 1.0, 1.0):
        root.dimensions = tuple(root.dimensions[i] * scale[i] for i in range(3))
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.context.view_layer.update()
    print("GOAL53_ORIGINAL_GSE_ENVELOPE_M", name,
          tuple(round(value, 4) for value in root.dimensions))
    for face in root.data.polygons:
        face.use_smooth = len(face.vertices) <= 4
    bpy.ops.export_scene.fbx(filepath=str(destination), use_selection=True,
        object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, path_mode="AUTO", embed_textures=False)
    bpy.ops.object.delete(use_global=False)
    return destination.stat().st_size


def build_tractor(name="SM_RampLabBaggageTractor", scale=1.0, color="paint", fleet_number="04",
                  enclosed_cab=False):
    existing_objects = set(bpy.data.objects)
    made=[]
    add=lambda obj: made.append(obj) or obj
    # Low center of gravity, pressed frame and a tapered formed hood shell.
    add(box("Ladder chassis", (-.10,0,.49),(2.55,.91,.20),M["darkmetal"],.055))
    add(lofted_rounded_hull("Tapered formed engine hood",[
        (-.22,.58,.84,.34),(-.17,.58,.91,.40),(-.05,.58,1.04,.43),
        (.18,.58,1.095,.44),(.58,.58,1.095,.44),(.78,.58,1.075,.43),
        (.94,.58,1.025,.40),(1.07,.58,.94,.34),(1.16,.58,.82,.20)],
        M[color]))
    add(lofted_rounded_hull("Rounded cast rear counterweight",[
        (-1.23,.56,.74,.40),(-1.20,.56,.86,.46),(-1.12,.56,.96,.48),
        (-1.02,.56,.99,.48),(-.77,.56,.99,.48),(-.69,.56,.91,.47),
        (-.62,.56,.80,.42)], M["paint_dark"]))
    add(box("Recessed radiator grille surround",(1.145,0,.755),(.045,.64,.265),M["darkmetal"],.025))
    # Broad cooling grille with separated horizontal steel louvres.
    for i in range(6):
        add(box("Radiator horizontal louvre",(1.171,0,.66+i*.038),(.025,.52,.014),M["metal"],.006))
    for side in (-1,1):
        y=side*.455
        add(profile_prism("Stamped hood service panel",[
            (-.06,.70),(-.02,.94),(.18,1.025),(.72,1.025),
            (.91,.94),(1.02,.75),(.98,.69)],side*.455,.022,M["paint_dark"],.012))
        add(box("Hood pin",(.05,side*.475,.965),(.035,.018,.035),M["metal"],.01))
        add(box("Hood reflective stripe",(.47,side*.47,1.075),(.38,.014,.018),M["white"],.007))
        # A small fleet badge and operational stencils break up the large
        # enamel panels. The lettering is generic and carries no third-party
        # identity or trade dress.
        add(box("Hood fleet badge backing",(.48,side*.478,.815),(.76,.018,.17),M["darkmetal"],.022))
        add(raised_text("Embossed RAMP OPS fleet stencil","RAMP OPS",
                        (.48,side*.491,.815),.105,M["white"],side))
        add(box("Cab fleet number backing",(-.48,side*.472,1.13),(.37,.014,.12),M["paint_dark"],.015))
        add(raised_text("Cab fleet number stencil",fleet_number,
                        (-.48,side*.483,1.13),.085,M["white"],side))
        # Recessed-looking service ventilation and fastener rails add scale
        # cues to the engine cover without changing its real-world envelope.
        for vent in range(5):
            add(box("Engine service vent",(.20+vent*.085,side*.481,.735),
                    (.045,.012,.105),M["darkmetal"],.012))
            add(box("Vent highlight",(.20+vent*.085,side*.489,.735),
                    (.012,.008,.085),M["metal"],.004))
        add(box("Reflective side marker lens",(.99,side*.482,.795),
                (.075,.018,.045),M["light"],.012))
        # Pressed wheel arches follow the tire radius instead of a flat cap.
        for x in (-.82,.77):
            radius = .34 if x < 0 else .36
            wheel_arch("Rolled wheel arch",x,side*.525,.40,radius,.065,M[color])
            add(box("Front and rear marker",(x+(.31 if x>0 else -.31),side*.56,.77),(.10,.018,.035),M["light"],.009))
    # Work wheels, axle housings and visible steering links.
    for x,z,r,w in ((.77,.40,.39,.22),(-.82,.40,.37,.26)):
        for side in (-1,1): tire("Drive tire" if x<0 else "Steer tire",x,side*.47,z,r,w)
        cyl("Transverse axle",(x,0,.39),.105,1.04,M["darkmetal"],"Y",20,.018)
    for side in (-1,1):
        y=side*.47
        beam("Steering knuckle",(.78,y,.40),(.49,y,.49),.043,M["metal"])
        # Side step, perforated anti-slip tread and grab rail.
        add(box("Cab access step",(-.04,side*.62,.43),(.63,.25,.075),M["metal"],.02))
        for i in range(7): add(box("Step grip",(-.30+i*.085,side*.62,.474),(.025,.16,.012),M["darkmetal"],.003))
        beam("Cab grab handle",(-.42,side*.59,.98),(-.38,side*.59,1.30),.018,M["metal"])
        beam("Grab handle return",(-.38,side*.59,1.30),(-.14,side*.59,1.30),.018,M["metal"])
        # Lower cab door closes the open side and carries a recessed pull handle.
        add(box("Cab lower door shell",(-.48,side*.438,1.105),(.49,.048,.33),M[color],.035))
        add(box("Cab door kick panel",(-.48,side*.465,.99),(.34,.012,.055),M["paint_dark"],.008))
        add(box("Cab door pull handle",(-.26,side*.468,1.19),(.09,.014,.025),M["darkmetal"],.008))
        beam("Cab door trailing seam",(-.76,side*.466,.97),(-.76,side*.466,1.34),.008,M["darkmetal"])
    # Open operator station and overhead protective canopy, with framed glazed windscreen.
    add(box("Operator floor pan",(-.46,0,.82),(.88,.82,.12),M["darkmetal"],.025))
    add(box("Seat pedestal",(-.48,0,.99),(.24,.28,.25),M["metal"],.025))
    add(box("Suspension seat cushion",(-.48,0,1.15),(.48,.47,.15),M["seat"],.055))
    add(box("Seat back",(-.71,0,1.40),(.15,.47,.47),M["seat"],.055))
    # The laminated pane sits at X=0.052 m. Keep all operator controls on
    # the cabin side of it so the seat and steering station read through glass.
    beam("Steering column",(-.31,0,.87),(-.09,0,1.22),.032,M["metal"])
    torus("Steering wheel",(-.09,0,1.22),.10,.016,M["darkmetal"],"Y")
    # Open-cab configuration: keep the protective canopy and strong windscreen
    # frame rails, but leave the front aperture open so the controls and seat
    # remain legible at apron viewing distances without a glass shader.
    beam("Front windscreen header",(.045,-.415,1.665),(.045,.415,1.665),.035,M["metal"])
    beam("Front windscreen lower rail",(.045,-.415,1.145),(.045,.415,1.145),.027,M["darkmetal"])
    # Driver-facing instrument pod, steering controls, and low-profile wiper.
    add(profile_prism("Instrument panel brow",[
        (-.485,1.105),(-.270,1.105),(-.20,1.225),(-.39,1.255),(-.49,1.22)],
        0,.70,M["darkmetal"],.018))
    add(box("Instrument display glass",(-.25,0,1.205),(.012,.30,.105),M["glass"],.008))
    for side in (-1,1):
        # This is the common open-cab baggage-tractor configuration. Keep the
        # upper side aperture genuinely open so the operator station reads in
        # the real-time viewer; the lower door shell remains a hip guard.
        beam("Open cab upper side rail",(-.73,side*.438,1.625),(-.22,side*.438,1.645),.024,M["metal"])
        beam("Open cab rear side rail",(-.77,side*.438,1.245),(-.72,side*.438,1.615),.021,M["metal"])
        beam("Open cab forward side rail",(-.18,side*.438,1.245),(-.27,side*.438,1.615),.021,M["metal"])
        beam("Rear cab pillar",(-.79,side*.445,1.18),(-.79,side*.445,1.68),.043,M["metal"])
        beam("Forward cab pillar",(-.145,side*.445,1.18),(-.145,side*.445,1.72),.043,M["metal"])
        beam("Cab lower glazing seal",(-.75,side*.444,1.245),(-.17,side*.444,1.245),.021,M["darkmetal"])
        beam("Cab upper glazing seal",(-.73,side*.444,1.625),(-.22,side*.444,1.645),.018,M["darkmetal"])
    if enclosed_cab:
        # Closed-cab depot variants use formed laminated panes inside the
        # existing operator station. The actively simulated base tractor keeps
        # its open-cab configuration; these variants are static yard dressing.
        add(box("Cab laminated front windshield",(.045,0,1.405),(.016,.79,.47),M["glass"],.008))
        add(box("Cab laminated rear windshield",(-.79,0,1.435),(.016,.75,.36),M["glass"],.008))
        for side in (-1,1):
            add(profile_prism("Cab laminated side glazing",[
                (-.75,1.265),(-.17,1.265),(-.245,1.615),(-.72,1.615)],
                side*.442,.014,M["glass"],.006))
        beam("Windshield wiper arm",(.031,-.19,1.245),(.031,-.02,1.34),.012,M["darkmetal"])
        beam("Windshield wiper blade",(.031,-.23,1.245),(.031,.13,1.245),.014,M["darkmetal"])
    add(profile_prism("Rounded operator canopy",[
        (-.94,1.69),(-.90,1.765),(-.82,1.815),(-.20,1.815),
        (-.10,1.77),(-.05,1.69)],0,1.02,M[color],.022))
    # Lamps, mirror arms, safety beacon, exhaust, hitch and receiver.
    for side in (-1,1):
        y=side*.35
        add(box("Recessed headlamp bezel",(1.12,y,.88),(.055,.20,.14),M["darkmetal"],.018))
        add(box("LED headlamp lens",(1.153,y,.88),(.018,.15,.09),M["light"],.018))
        add(box("Tail lamp",(-1.22,y,.80),(.045,.12,.14),M["red"],.018))
        # Mirrors mount to the forward cab pillar with a compact two-point
        # bracket, avoiding the detached outboard stalk in the prior mesh.
        beam("Mirror upper bracket",(-.08,side*.445,1.57),(.06,side*.585,1.60),.018,M["metal"])
        beam("Mirror lower brace",(-.08,side*.445,1.51),(.06,side*.585,1.60),.012,M["darkmetal"])
        add(box("Mirror housing",(.075,side*.60,1.60),(.16,.045,.12),M["darkmetal"],.028))
        add(box("Mirror reflective face",(.075,side*.628,1.60),(.115,.009,.075),M["glass"],.014))
    cyl("Amber rotating beacon base",(-.48,0,1.825),.10,.035,M["darkmetal"],"Z",24,.006)
    cyl("Amber rotating beacon lens",(-.48,0,1.88),.075,.09,M["light"],"Z",24,.02)
    cyl("Exhaust stack",(.59,.28,1.21),.045,.34,M["darkmetal"],"Z",18,.008)
    beam("Rear drawbar tongue",(-1.13,0,.55),(-1.66,0,.48),.07,M["metal"])
    cyl("Tow coupling eye",(-1.68,0,.48),.105,.10,M["darkmetal"],"Y",24,.012)
    cyl("Front tow pin",(1.25,0,.50),.065,.10,M["metal"],"Z",20,.01)
    # Helpers such as tire(), beam(), cyl(), and wheel_arch() create scene
    # objects without passing through add(). Include the whole builder scope so
    # they are joined into the FBX instead of silently remaining in Blender.
    created = [obj for obj in bpy.data.objects if obj not in existing_objects]
    for obj in created:
        obj.location *= scale
        obj.scale *= scale
    return created


def build_fuel_truck():
    """Create an original mid-capacity aircraft refueller with real GSE cues."""
    existing_objects = set(bpy.data.objects)
    made = []
    add = lambda obj: made.append(obj) or obj

    # Six-wheel rigid chassis: +X forward, grounded at z=0.
    add(box("Refueller ladder-frame chassis", (-.15, 0, .78), (7.35, 1.04, .26), M["darkmetal"], .06))
    add(box("Forward cab chassis crossmember", (2.52, 0, .67), (1.02, 1.30, .18), M["darkmetal"], .045))
    for x in (-2.75, -1.45, 2.45):
        radius = .53 if x < 0 else .57
        z = radius
        for side in (-1, 1):
            y = side * .78
            tire("Aircraft refueller road tire", x, y, z, radius, .30)
            wheel_arch("Aircraft refueller pressed fender", x, y, z, radius, .22, M["paint_white"])
        cyl("Refueller axle", (x, 0, z), .14, 1.48, M["darkmetal"], "Y", 24, .02)
        add(box("Axle suspension leaf pack", (x, 0, z-.25), (.92, 1.15, .13), M["metal"], .025))

    # Tank shell: ~5.6 m long, 1.72 m diameter, with rounded formed end caps.
    tank_center_x, tank_center_z, tank_radius = -.92, 1.77, .82
    cyl("Aluminium aircraft fuel tank shell", (tank_center_x, 0, tank_center_z),
        tank_radius, 5.25, M["paint_white"], "X", 64, .025)
    for end in (-1, 1):
        sphere("Fuel tank spun end cap", (tank_center_x + end*2.60, 0, tank_center_z),
               (.30, tank_radius, tank_radius), M["paint_white"])
    for x in (-2.42, -1.85, -.10, .50):
        cyl("Tank circumferential retaining band", (x, 0, tank_center_z),
            tank_radius+.012, .045, M["metal"], "X", 64, .008)
    add(box("Tank lower saddle cradle", (tank_center_x, 0, .98), (4.60, 1.18, .20), M["darkmetal"], .045))
    add(box("Tank side safety stripe left", (tank_center_x, -.828, 1.84), (4.72, .018, .11), M["paint_blue"], .012))
    add(box("Tank side safety stripe right", (tank_center_x, .828, 1.84), (4.72, .018, .11), M["paint_blue"], .012))
    add(raised_text("Generic aircraft fuel service stencil", "AIRFIELD FUEL",
                    (-1.10, -.842, 2.12), .18, M["darkmetal"], -1))
    add(raised_text("Generic tanker fleet stencil", "RAMP OPS 08",
                    (-1.10, .842, 2.12), .16, M["darkmetal"], 1))

    # Cab and bonnet are distinct formed panels ahead of the tank.
    add(box("Refueller cab lower shell", (2.20, 0, 1.38), (1.52, 1.54, 1.05), M["paint_white"], .13))
    add(profile_prism("Refueller cab formed upper shell", [
        (1.42,1.80),(1.58,2.55),(1.82,2.86),(2.55,2.86),(2.86,2.55),(2.96,1.80)],
        0, 1.48, M["paint_white"], .04))
    add(profile_prism("Refueller sloped bonnet", [
        (2.86,1.28),(2.98,1.65),(3.20,1.77),(3.96,1.77),(4.15,1.55),(4.15,1.28)],
        0, 1.50, M["paint_white"], .04))
    # Windscreen, side glass, seals, door hardware and mirrors.
    add(profile_prism("Refueller laminated front windscreen", [
        (2.88,1.90),(2.77,2.54),(2.52,2.73),(2.14,2.73),(2.14,1.90)],
        0, 1.25, M["glass"], .012))
    for side in (-1, 1):
        y = side*.765
        add(profile_prism("Refueller cab side glazing", [
            (1.76,1.91),(1.88,2.68),(2.47,2.68),(2.51,1.91)], y, .024, M["glass"], .01))
        beam("Refueller mirror arm", (2.60, side*.72, 2.18), (2.77, side*1.02, 2.26), .024, M["metal"])
        add(box("Refueller mirror housing", (2.77, side*1.04, 2.27), (.16,.08,.25), M["darkmetal"], .025))
        add(box("Refueller cab door", (1.91, side*.783, 1.43), (.53,.027,.70), M["paint_white"], .035))
        add(box("Refueller door pull", (2.06, side*.807, 1.55), (.10,.018,.025), M["darkmetal"], .007))
        add(box("Refueller side indicator", (2.85, side*.79, 1.52), (.14,.02,.07), M["light"], .012))
        add(box("Refueller lower reflective tape", (-.95, side*.846, 1.12), (3.80,.018,.09), M["white"], .012))
        add(box("Refueller side step", (2.10, side*.91, .75), (.92,.35,.09), M["metal"], .025))
        for i in range(6):
            add(box("Refueller step anti-slip rib", (1.72+i*.14, side*.91, .80), (.025,.26,.012), M["darkmetal"], .003))

    # Front fascia, grille, lamps, bumper and rear underride protection.
    add(box("Refueller radiator grille", (4.18,0,1.48), (.035,.86,.42), M["darkmetal"], .025))
    for i in range(9):
        add(box("Refueller grille louvre", (4.207, -.37+i*.092, 1.31), (.018,.018,.32), M["metal"], .004))
    for side in (-1, 1):
        add(box("Refueller headlamp housing", (4.18,side*.54,1.64), (.08,.29,.20), M["darkmetal"], .035))
        add(box("Refueller LED headlamp lens", (4.225,side*.54,1.64), (.03,.22,.13), M["light"], .03))
        add(box("Refueller rear lamp", (-3.86,side*.52,1.03), (.10,.18,.25), M["red"], .025))
    add(box("Refueller front bumper", (4.26,0,.96), (.27,1.92,.22), M["metal"], .06))
    add(box("Refueller rear underride guard", (-3.94,0,.77), (.18,1.86,.19), M["metal"], .04))

    # Aviation refuelling system: raised service deck, reel, filter vessel,
    # meter/pump cabinet, bonding reels, pipework and hose/nozzle assembly.
    add(box("Refueller rear service deck", (-3.13,0,2.70), (.98,1.48,.12), M["metal"], .04))
    for side in (-1,1):
        y=side*.68
        beam("Service deck guardrail stanchion",(-3.48,y,2.73),(-3.48,y,3.15),.022,M["metal"])
        beam("Service deck guardrail stanchion",(-2.82,y,2.73),(-2.82,y,3.15),.022,M["metal"])
        beam("Service deck guardrail upper rail",(-3.48,y,3.15),(-2.82,y,3.15),.022,M["metal"])
        beam("Service deck guardrail mid rail",(-3.48,y,2.94),(-2.82,y,2.94),.016,M["metal"])
    add(box("Fuel filter vessel", (-3.30,-.35,2.18), (.52,.39,.72), M["metal"], .09))
    add(box("Meter pump cabinet", (-2.70,-.39,2.20), (.50,.42,.63), M["paint_blue"], .055))
    add(box("Flow meter screen", (-2.66,-.612,2.31), (.23,.018,.12), M["glass"], .014))
    for side in (-1,1):
        y=side*.52
        cyl("Fuel hose reel drum", (-3.52,y,2.20), .28,.12,M["metal"],"Y",32,.012)
        torus("Fuel hose coiled outer turn",(-3.52,y-side*.075,2.20),.225,.035,M["darkmetal"])
        beam("Fuel delivery pipe",(-3.24,y,2.24),(-2.80,y,2.24),.045,M["metal"])
        beam("Fuel hose drop",(-3.52,y,2.04),(-3.30,y,1.40),.035,M["darkmetal"])
    # Top access ladder, manway and vent fittings are visible from overview.
    cyl("Tank manway base", (-.85,0,2.61), .24,.10,M["metal"],"Z",40,.018)
    cyl("Tank vent cap", (-.85,0,2.78), .12,.18,M["darkmetal"],"Z",28,.012)
    for side in (-1,1):
        beam("Tank access ladder rail",(-2.75,side*.66,1.12),(-2.98,side*.66,2.92),.026,M["metal"])
    for i in range(8):
        z=1.30+i*.20
        beam("Tank access ladder rung",(-2.77,-.70,z),(-2.94,.70,z),.018,M["metal"])
    # Contrasting, generic aviation hazard panels and inspection labels.
    for side in (-1,1):
        add(box("Aviation fuel hazard placard",(-2.82,side*.84,1.95),(.42,.025,.34),M["paint_red"],.025))
        add(box("Fuel placard reflective inset",(-2.82,side*.858,1.95),(.28,.012,.20),M["white"],.01))
    # Helper objects (including mesh-converted text) must all be exported.
    return [obj for obj in bpy.data.objects if obj not in existing_objects]


def build_cart(variant=1):
    existing_objects = set(bpy.data.objects)
    made=[]; add=lambda obj: made.append(obj) or obj
    curtain_bottom = .495
    curtain_top = .70 if variant == 3 else 1.065
    curtain_height = curtain_top - curtain_bottom
    curtain_mid = (curtain_top + curtain_bottom) * .5
    # Road-going baggage cart with steel chassis, one steering axle and authentic tongue.
    add(box("Welded cart chassis",(-.03,0,.38),(1.94,1.22,.16),M["darkmetal"],.035))
    add(box("Raised aluminium deck",(-.02,0,.49),(1.90,1.18,.055),M["metal"],.018))
    for side in (-1,1):
        y=side*.60
        add(weather_curtain("Folded graphite weather curtain",-.96,.86,curtain_bottom,curtain_top,
                            side,.60,M["curtain"]))
        for x in (-.88,-.56,-.24,.08,.40,.72):
            add(box("Curtain retaining rib",(x,y+side*.041,curtain_mid),
                    (.025,.018,curtain_height),M["metal"],.006))
        beam("Curtain upper hem rail",(-.96,y,curtain_top),(.86,y,curtain_top),.019,M["metal"])
        beam("Curtain lower hem rail",(-.96,y,.51),(.86,y,.51),.024,M["metal"])
        for x in (-.82,-.26,.30,.78):
            add(box("Curtain tension strap",(x,y+side*.048,curtain_mid),
                    (.035,.012,max(.10,curtain_height-.05)),M["darkmetal"],.009))
            add(box("Curtain strap buckle",(x,y+side*.057,.53),(.052,.018,.045),M["metal"],.008))
        if variant == 3:
            # A real fabric roll shows where the side cover has been opened to
            # reveal the load. Keep the upper eave structure in place.
            cyl("Rolled graphite side curtain",(0,y,curtain_top+.055),.055,1.82,
                M["curtain"],"X",32,.01)
        add(box("Amber reflective conspicuity tape",(-.08,y+side*.052,.57),(1.68,.015,.045),M["white"],.01))
        add(box("Rear red reflector",(-1.01,y+side*.05,.63),(.07,.018,.10),M["red"],.01))
    add(box("Front weather curtain",(.91,0,curtain_mid),
            (.07,1.18,curtain_height),M["curtain"],.025))
    add(box("Rear gate panel",(-.98,0,.78),(.075,1.18,.58),M["paint_dark"],.025))
    # Airport baggage carts use removable weather covers. Model a restrained
    # roll-back canopy with real bows and hems rather than a flat lid: the
    # forward two-thirds stays covered while the open rear still exposes the
    # luggage load for legibility in the apron and equipment views.
    # The third matching cart has its roll-back cover gathered farther forward.
    # Keep the same chassis and structural eave. Variant 3 rolls back its side
    # curtains and roof farther to make the loaded bed legible in close views.
    canopy_x0, canopy_x1 = (.30 if variant == 3 else -.30), .86
    canopy_half_width = .60
    roof_edge_z, roof_crown_z = 1.075, 1.315
    bow_x = tuple(canopy_x0 + (canopy_x1 - canopy_x0) * segment
                  for segment in (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0))

    def canopy_z(y_fraction, x, sag=True):
        across = 1.0 - abs(y_fraction) ** 2.0
        span_sag = (0.014 * across * math.sin(
            math.pi * (x-canopy_x0)/(canopy_x1-canopy_x0))) if sag else 0.0
        return roof_edge_z + (roof_crown_z-roof_edge_z)*across - span_sag

    # Galvanized semicircular bows sit just below the fabric at each roof bay.
    for x in bow_x:
        for segment in range(12):
            y0 = -canopy_half_width + 2.0*canopy_half_width*segment/12
            y1 = -canopy_half_width + 2.0*canopy_half_width*(segment+1)/12
            beam("Canopy galvanized roof bow",
                 (x,y0,canopy_z(y0/canopy_half_width,x,False)),
                 (x,y1,canopy_z(y1/canopy_half_width,x,False)),
                 .014,M["metal"])
    for side in (-1,1):
        rail_y = side*canopy_half_width
        beam("Canopy longitudinal eave rail",(canopy_x0,rail_y,roof_edge_z),
             (canopy_x1,rail_y,roof_edge_z),.018,M["metal"])

    # Sewn, shallowly sagging canvas roof. Explicit UVs keep the existing
    # canvas PBR detail at a predictable scale after the static FBX import.
    roof_rows, roof_columns = 17, 13
    roof_vertices=[]
    for row in range(roof_rows):
        u=row/(roof_rows-1)
        x=canopy_x0+(canopy_x1-canopy_x0)*u
        for column in range(roof_columns):
            v=column/(roof_columns-1)
            fraction=2.0*v-1.0
            roof_vertices.append((x,fraction*canopy_half_width,
                                  canopy_z(fraction,x,True)))
    roof_faces=[]
    for row in range(roof_rows-1):
        for column in range(roof_columns-1):
            a=row*roof_columns+column
            roof_faces.append((a,a+roof_columns,a+roof_columns+1,a+1))
    roof_mesh=bpy.data.meshes.new("Weather cover arched canvas mesh")
    roof_mesh.from_pydata(roof_vertices,[],roof_faces)
    roof_mesh.materials.append(M["curtain"])
    roof_mesh.update()
    roof=bpy.data.objects.new("Partially retracted graphite canvas weather cover",roof_mesh)
    bpy.context.scene.collection.objects.link(roof)
    uv_layer=roof_mesh.uv_layers.new(name="WeatherCoverUV")
    for polygon in roof_mesh.polygons:
        for loop_index in polygon.loop_indices:
            vertex_index=roof_mesh.loops[loop_index].vertex_index
            row,column=divmod(vertex_index,roof_columns)
            uv_layer.data[loop_index].uv=(row/(roof_rows-1),column/(roof_columns-1))
        polygon.use_smooth=True
    # Reinforced seams follow the cross-bows. They remain sewn into the fabric
    # profile and do not float above it as detached decorative rods.
    for x in bow_x[1:-1]:
        for segment in range(12):
            y0 = -canopy_half_width + 2.0*canopy_half_width*segment/12
            y1 = -canopy_half_width + 2.0*canopy_half_width*(segment+1)/12
            beam("Weather-cover sewn cross seam",
                 (x,y0,canopy_z(y0/canopy_half_width,x,True)+.003),
                 (x,y1,canopy_z(y1/canopy_half_width,x,True)+.003),
                 .006,M["darkmetal"])
    # Canvas roll and end brackets show the open rear as a deliberately
    # retracted weather cover, not a missing roof panel.
    cyl("Retracted baggage-cart canvas roll",(canopy_x0,0,1.12),.075,
        1.18,M["curtain"],"Y",32,.012)
    for side in (-1,1):
        bracket_y=side*.575
        beam("Canvas roll end bracket",(canopy_x0,bracket_y,.99),
             (canopy_x0,bracket_y,1.17),.018,M["metal"])
        add(box("Canvas roll locking buckle",(canopy_x0,side*.61,1.04),
                (.075,.025,.045),M["darkmetal"],.008))
        # Tension webbing descends to the side hem at the retracted edge.
        beam("Canopy tie-down strap",(canopy_x0,side*.58,1.18),
             (canopy_x0,side*.62,.63),.012,M["darkmetal"])
    # The depot has three dimension-matched load variants. Moving and recoloring
    # the same luggage pieces avoids a repeated train silhouette while keeping
    # the trailer chassis, running gear, and attachment points identical.
    loads = (
        ((.40,-.31,.69,(.42,.34,.36),"bag_blue"),(.39,.16,.70,(.35,.38,.39),"bag_sand"),
         (-.10,-.19,.70,(.40,.33,.40),"bag_red"),(-.12,.25,.69,(.34,.34,.36),"bag_blue"),
         (-.54,-.20,.69,(.36,.34,.39),"bag_sand"),(-.53,.22,.68,(.39,.35,.35),"bag_red")),
        ((.42,-.18,.70,(.36,.38,.35),"bag_sand"),(.38,.26,.69,(.43,.32,.37),"bag_red"),
         (-.06,-.30,.69,(.34,.34,.38),"bag_blue"),(-.09,.15,.70,(.40,.36,.37),"bag_sand"),
         (-.55,-.16,.69,(.38,.39,.35),"bag_red"),(-.50,.29,.68,(.35,.32,.39),"bag_blue")),
        ((.39,-.28,.69,(.40,.35,.39),"bag_red"),(.43,.18,.70,(.38,.35,.35),"bag_blue"),
         (-.09,-.20,.70,(.35,.38,.37),"bag_sand"),(-.13,.27,.69,(.42,.32,.38),"bag_red"),
         (-.54,-.29,.69,(.34,.36,.35),"bag_blue"),(-.51,.17,.68,(.40,.37,.39),"bag_sand")),
    )
    for case_index,(x,y,z,dims,mat) in enumerate(loads[(variant - 1) % len(loads)]):
        sx,sy,sz=dims
        if case_index in (1, 4):
            # Mix proper soft-sided holdalls into each load. A UV sphere with
            # flattened ends gives the canvas body a sewn, rounded silhouette;
            # raised piping, zipper, and twin carry handles keep it readable
            # from the elevated apron camera without adding rigid case corners.
            duffel_z = .655 if case_index == 1 else .645
            add(sphere("Soft-sided canvas holdall",(x,y,duffel_z),
                       (sx*.63,sy*.51,sz*.43),M[mat]))
            for side in (-1,1):
                beam("Holdall end piping",(x+sx*.52,y-side*sy*.20,duffel_z),
                     (x+sx*.52,y+side*sy*.20,duffel_z),.009,M["darkmetal"])
            beam("Holdall zipper track",(x-sx*.45,y,duffel_z+sz*.39),
                 (x+sx*.45,y,duffel_z+sz*.39),.006,M["metal"])
            for handle_x in (x-sx*.18,x+sx*.18):
                beam("Holdall carry handle",(handle_x,y-.035,duffel_z+sz*.39),
                     (handle_x,y+.035,duffel_z+sz*.39),.012,M["darkmetal"])
        else:
            add(box("Molded transit case",(x,y,z),dims,M[mat],.072))
        # Case hardware is modeled at the real contact faces, giving the mixed
        # cargo stack a readable soft-sided/rolling-luggage character in close views.
        if case_index not in (1, 4):
            front=y-sy*.5-.006
            for side in (-1,1):
                for end in (-1,1):
                    add(box("Reinforced luggage corner",(x+end*(sx*.5-.025),front,z+side*(sz*.5-.025)),
                            (.045,.016,.045),M["darkmetal"],.012))
                beam("Case front piping",(x-sx*.5+.035,front,z-sz*.5+.035),
                     (x+sx*.5-.035,front,z-sz*.5+.035),.008,M["darkmetal"])
            beam("Case zipper track",(x-sx*.5+.035,front,z-sz*.5+.045),
                 (x-sx*.5+.035,front,z+sz*.5-.045),.006,M["metal"])
            add(box("Zipper pull",(x-sx*.5+.045,front-.012,z+.015),(.026,.016,.038),M["metal"],.007))
            add(box("Top carry handle",(x,y,z+sz*.5+.014),(.13,.045,.022),M["darkmetal"],.009))
            for side in (-1,1):
                add(box("Recessed side grip",(x+sx*.5+.008,y,z+side*.015),(.014,.105,.055),M["darkmetal"],.012))
            # Four compact swivel casters lift wheeled cases above the cart deck.
            for dx in (-1,1):
                for dy in (-1,1):
                    wx=x+dx*(sx*.5-.035); wy=y+dy*(sy*.5-.035); wz=z-sz*.5-.027
                    add(box("Case caster fork",(wx,wy,wz+.019),(.028,.026,.035),M["metal"],.007))
                    cyl("Case caster wheel",(wx,wy+dy*.014,wz),.026,.018,M["rubber"],"Y",16,.004)
        beam("Cargo restraint",(x-.15,y-.18,.91),(x-.15,y+.18,.91),.012,M["white"])
    # Expose the road wheels outside the cargo body. The earlier inset wheel
    # centers sat inside the deep chassis and curtain planes, hiding most of
    # the tire in the packaged oblique camera. Full outboard assemblies match
    # the real single-axle baggage-cart stance and read at apron distance.
    cyl("Cart axle",(-.53,0,.31),.065,1.78,M["darkmetal"],"Y",24,.01)
    for side in (-1,1):
        wheel_y=side*.86
        tire("Outboard baggage-cart tire",-.53,wheel_y,.31,.29,.19)
        wheel_arch("Formed baggage-cart wheel arch",-.53,wheel_y,.31,.29,.21,M["metal"])
        cyl("Cart brake drum",(-.53,side*.752,.31),.145,.06,M["darkmetal"],"Y",24,.008)
        # Axle-to-frame hanger, stop block, and rolled side rub rail remain
        # visible between the chassis and the outboard wheel assembly.
        beam("Axle spring hanger",(-.53,side*.56,.37),(-.53,side*.73,.37),.035,M["metal"])
        add(box("Curtain lower rub rail",(-.05,side*.653,.53),(1.78,.035,.055),M["metal"],.014))
        add(box("Rear lamp housing",(-1.015,side*.645,.66),(.085,.035,.13),M["darkmetal"],.014))
        add(box("Rear combination lamp",(-1.066,side*.666,.66),(.022,.014,.085),M["red"],.008))
    # A real cart train needs both a front drawbar and a rear receiver. This
    # formed bumper carries the pintle so the next cart's lunette can couple.
    add(box("Rear impact crossmember",(-1.02,0,.36),(.13,1.25,.14),M["darkmetal"],.035))
    beam("Rear coupling receiver",(-1.06,0,.34),(-1.42,0,.30),.045,M["metal"])
    cyl("Rear pintle boss",(-1.43,0,.30),.075,.105,M["darkmetal"],"Y",24,.01)
    cyl("Rear pintle pin",(-1.43,0,.30),.031,.14,M["metal"],"Z",20,.006)
    beam("Triangulated drawbar",(.86,0,.38),(1.57,0,.32),.045,M["metal"])
    beam("Drawbar brace",(.62,-.48,.39),(1.25,0,.33),.025,M["darkmetal"])
    beam("Drawbar brace",(.62,.48,.39),(1.25,0,.33),.025,M["darkmetal"])
    cyl("Drawbar lunette",(1.60,0,.32),.085,.08,M["metal"],"Y",20,.01)
    # Include helper-created wheels, axles, drawbars, piping, and cargo hardware
    # that were not explicitly wrapped by add().
    return [obj for obj in bpy.data.objects if obj not in existing_objects]


def build_loader():
    existing_objects = set(bpy.data.objects)
    made=[]; add=lambda o: made.append(o) or o
    # Compact airport belt loader informed by the public TLD RBL configuration:
    # three-wheel steering, stand-on tiller controls, electric power and a 6 m
    # guarded boom reaching the regional/narrow-body 2.7 m sill envelope. All
    # geometry and styling are independently authored. Dimensions are metres;
    # +X points toward the aircraft cargo door.
    add(profile_prism("Welded low-deck chassis",[
        (-1.82,.39),(-1.70,.63),(-1.42,.77),(.95,.77),(1.47,.64),
        (1.67,.48),(1.55,.37),(-1.62,.37)],0,1.20,M["paint_white"],.045))
    add(box("Underframe torsion crossmember",(-.10,0,.49),(2.62,1.30,.18),M["metal"],.035))
    add(box("Front bumper and push pad",(1.62,0,.53),(.20,1.25,.23),M["darkmetal"],.05))
    for side in (-1,1):
        y=side*.615
        # A single steerable rear wheel and paired drive wheels at the nose
        # distinguish the compact electric RBL-style running gear.
        x=1.00
        wheel_arch("Loader rolled front wheel arch",x,y,.43,.34,.16,M["paint_white"])
        tire("Loader front pneumatic tire",x,side*.67,.43,.34,.22)
        cyl("Loader front brake hub",(x,side*.80,.43),.15,.07,M["darkmetal"],"Y",28,.008)
        cyl("Loader front alloy wheel cover",(x,side*.845,.43),.105,.035,M["metal"],"Y",28,.006)
        # Pressed side skirts, service access panel, latch and vent grille.
        add(profile_prism("Power-unit side fairing",[
            (-1.62,.57),(-1.52,.76),(-1.28,.83),(-.80,.81),(-.59,.70),
            (-.63,.53),(-1.52,.51)],side*.58,.035,M["paint_white"],.018))
        add(box("Power-unit service door",(-1.14,side*.607,.68),(.43,.025,.23),M["paint_dark"],.018))
        for vent in range(6):
            add(box("Power-unit cooling louvre",(-1.34+vent*.065,side*.625,.68),
                    (.028,.012,.14),M["darkmetal"],.008))
        add(box("Service door latch",(-.86,side*.626,.68),(.035,.018,.09),M["metal"],.006))
        raised_text("Loader fleet stencil", "RAMP OPS", (-1.17,side*.610,.67), .075,
                    M["darkmetal"], side)
        add(box("Amber side marker",(.75,side*.63,.70),(.10,.04,.055),M["light"],.015))
        add(box("Red rear combination lamp",(-1.68,side*.63,.66),(.05,.04,.12),M["red"],.012))
        # Scissor carriage is built as paired steel arms with pinned joints,
        # diagonal braces, and paired hydraulic rams on both sides.
        y=side*.445
        beam("Scissor arm outer",(-.55,y,.79),(.78,y,1.60),.067,M["paint_white"])
        beam("Scissor arm inner",(.78,y,.79),(-.55,y,1.60),.060,M["metal"])
        beam("Lift stabilizer brace",(-.34,y*1.06,.83),(.53,y*1.06,1.39),.035,M["darkmetal"])
        cyl("Scissor pivot sleeve",(.115,y*1.03,1.195),.115,.16,M["darkmetal"],"Y",28,.014)
        cyl("Scissor pivot pin",(.115,y*1.10,1.195),.052,.035,M["metal"],"Y",20,.006)
        beam("Hydraulic cylinder barrel",(-.46,y,.83),(.16,y,1.24),.072,M["metal"])
        beam("Hydraulic polished rod",(.16,y,1.24),(.49,y,1.46),.031,M["rim"])
        # Hose pairs follow the lift arm and terminate at a valve block.
        beam("Hydraulic hose lower",(-.84,y*1.04,.72),(-.39,y*1.04,1.03),.012,M["rubber"])
        beam("Hydraulic hose upper",(-.39,y*1.04,1.03),(.18,y*1.04,1.39),.012,M["rubber"])
        # A long formed boom brace transfers the conveyor load to the chassis;
        # a paired hydraulic lift link and hard-stop pin make the extension read
        # as a supported machine rather than a floating inclined panel.
        beam("Extended boom load brace",(.84,y*.94,.79),(5.06,y*.94,2.34),.073,M["metal"])
        beam("Boom lift hydraulic barrel",(.72,y*.82,.72),(1.55,y*.82,1.25),.082,M["darkmetal"])
        beam("Boom lift polished ram",(1.55,y*.82,1.25),(2.08,y*.82,1.45),.036,M["rim"])
        cyl("Boom hinge pin",(.84,y*1.04,.82),.092,.18,M["darkmetal"],"Y",24,.012)
    # The rear steer wheel is centered under the battery/controls section.
    wheel_arch("Loader centered rear wheel arch",-1.18,0,.43,.34,.16,M["paint"])
    tire("Loader single rear pneumatic tire",-1.18,0,.43,.34,.22)
    cyl("Loader rear steer hub",(-1.18,0,.43),.15,.25,M["darkmetal"],"Y",28,.008)
    cyl("Loader rear alloy wheel cover",(-1.18,0,.43),.105,.27,M["metal"],"Y",28,.006)
    # The conveyor rollers span the belt; transverse ribs provide a visible
    # material cue and a real mechanical rhythm instead of a plain tilted box.
    belt_slope=.30
    belt_angle=-math.atan(belt_slope)
    belt_start_x=-.50
    belt_length=6.00
    belt_start_z=.88
    belt_center_x=belt_start_x+belt_length*.5
    belt_center_z=belt_start_z+belt_slope*belt_length*.5
    belt=box("Inclined reinforced conveyor belt",(belt_center_x,0,belt_center_z),
             (belt_length,.76,.045),M["belt"],.018)
    belt.rotation_euler[1]=belt_angle; add(belt)
    for i in range(31):
        t=(i+.5)/31
        x=belt_start_x+belt_length*t
        z=belt_start_z+belt_slope*belt_length*t
        roller=cyl("Conveyor return idler roller",(x,0,z-.085),.037,1.02,M["metal"],"Y",16,.005)
        add(roller)
    for i in range(24):
        t=(i+.5)/24
        x=belt_start_x+belt_length*t
        z=belt_start_z+belt_slope*belt_length*t+.032
        cleat=box("Raised transverse belt cleat",(x,0,z),(.035,.73,.035),M["belt"],.008)
        cleat.rotation_euler[1]=belt_angle; add(cleat)
    # Long formed channels, toe guards, cross ties and uprights frame the belt.
    for side in (-1,1):
        y=side*.47
        beam("Conveyor formed side channel",(belt_start_x,y,belt_start_z+.06),
             (belt_start_x+belt_length,y,belt_start_z+belt_slope*belt_length+.06),.058,M["metal"])
        beam("Conveyor yellow edge guard",(belt_start_x,y+side*.045,belt_start_z+.14),
             (belt_start_x+belt_length,y+side*.045,belt_start_z+belt_slope*belt_length+.14),.027,M["paint"])
        beam("Conveyor lower toe strip",(belt_start_x,y,belt_start_z+.12),
             (belt_start_x+belt_length,y,belt_start_z+belt_slope*belt_length+.12),.022,M["darkmetal"])
        for t in (.08,.25,.42,.59,.76,.93):
            x=belt_start_x+belt_length*t
            z=belt_start_z+belt_slope*belt_length*t
            beam("Guard rail stanchion",(x,y,z+.10),(x,y,z+.38),.022,M["paint"])
        beam("Conveyor upper handrail",(belt_start_x+.38,y,belt_start_z+belt_slope*.38+.43),
             (belt_start_x+belt_length-.38,y,belt_start_z+belt_slope*(belt_length-.38)+.43),.027,M["paint"])
        for x in (-.38,.85,2.08,3.31,4.54):
            beam("Conveyor cross tie",(x,-.45,belt_start_z+belt_slope*(x-belt_start_x)),
                 (x,.45,belt_start_z+belt_slope*(x-belt_start_x)),.028,M["darkmetal"])
    # Intake roller, end drum, fold-out guides and service access platform.
    for x,z in ((belt_start_x,belt_start_z),(belt_start_x+belt_length,belt_start_z+belt_slope*belt_length)):
        cyl("Conveyor end drum",(x,0,z),.064,.84,M["darkmetal"],"Y",32,.01)
    add(box("Wide baggage intake tray",(-.66,0,.94),(.60,1.12,.12),M["paint_white"],.035))
    for side in (-1,1):
        beam("Intake tray flare",(-.94,side*.52,.99),(-.49,side*.46,.99),.025,M["metal"])
        y=side*.71
        add(box("Operator anti-slip platform",(-.79,y,.88),(.76,.22,.075),M["metal"],.022))
        for x in (-1.08,-.76,-.45):
            add(box("Platform traction rib",(x,y,.923),(.028,.18,.014),M["darkmetal"],.004))
        beam("Platform safety rail upright",(-1.07,y,.93),(-1.07,y,1.39),.025,M["paint"])
        beam("Platform safety rail upright",(-.48,y,.93),(-.48,y,1.39),.025,M["paint"])
        beam("Platform upper safety rail",(-1.07,y,1.39),(-.48,y,1.39),.026,M["paint"])
        beam("Platform mid safety rail",(-1.07,y,1.16),(-.48,y,1.16),.020,M["metal"])
    # Sealed 48 V battery enclosure and service disconnect replace a diesel
    # engine/exhaust. The loader remains static, non-operational airport dressing.
    add(profile_prism("Rear electric battery enclosure",[
        (-1.72,.76),(-1.68,1.12),(-1.54,1.22),(-1.08,1.22),
        (-.92,1.07),(-.91,.77)],0,.88,M["paint_white"],.035))
    add(box("Battery side access cover",(-1.35,-.466,.98),(.43,.024,.25),M["paint_dark"],.024))
    for rib in range(5):
        add(box("Battery cover cooling rib",(-1.49+rib*.07,-.49,.98),(.025,.018,.18),M["metal"],.006))
    add(box("High voltage service disconnect",(-.99,-.49,.98),(.08,.04,.12),M["red"],.012))
    add(box("Charging port surround",(-1.63,.33,.86),(.10,.08,.14),M["darkmetal"],.018))
    cyl("Charging port cap",(-1.63,.382,.86),.045,.018,M["metal"],"Y",24,.004)
    beam("Tiller control stem",(-1.12,.73,1.04),(-1.05,.73,1.39),.032,M["metal"])
    beam("Operator tiller crossbar",(-1.05,.52,1.39),(-1.05,.94,1.39),.035,M["darkmetal"])
    add(box("Tiller throttle pod",(-1.05,.92,1.42),(.18,.09,.08),M["paint_dark"],.018))
    add(box("Operator control console",(-.97,.49,1.16),(.22,.12,.26),M["darkmetal"],.022))
    for i,color in enumerate((M["light"],M["red"],M["white"])):
        add(box("Conveyor control button",(-1.03+i*.055,.56,1.19),(.035,.022,.035),color,.009))
    add(box("Emergency stop button",(-.91,.56,1.28),(.065,.035,.065),M["red"],.018))
    cyl("Amber safety beacon base",(-1.48,0,1.26),.09,.035,M["darkmetal"],"Z",24,.006)
    cyl("Amber safety beacon lens",(-1.48,0,1.31),.067,.07,M["light"],"Z",24,.014)
    add(box("Hydraulic reservoir",(-.64,0,.73),(.44,.72,.30),M["metal"],.045))
    for side in (-1,1):
        y=side*.35
        add(box("Rear work lamp bezel",(-1.79,y,1.12),(.04,.13,.12),M["darkmetal"],.014))
        add(box("Rear work lamp lens",(-1.815,y,1.12),(.018,.085,.075),M["light"],.012))
        add(box("Reflective rear marker",(-1.78,y,.78),(.025,.10,.16),M["white"],.008))
    beam("Loader towbar",(-1.70,0,.48),(-2.08,0,.42),.045,M["metal"])
    cyl("Loader tow eye",(-2.11,0,.42),.078,.08,M["darkmetal"],"Y",24,.01)
    # Include helper-created pneumatic wheels, hydraulic parts, and structural
    # rails alongside the explicitly added panels and conveyor pieces.
    return [obj for obj in bpy.data.objects if obj not in existing_objects]


def create_preview(objects):
    # A neutral three-point preview aids review; it is not acceptance evidence.
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE"
    scene.render.resolution_x=1400; scene.render.resolution_y=900; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.world.color=(.12,.12,.12)
    bpy.ops.object.camera_add(location=(9.5,-15.0,9.0))
    camera=bpy.context.object; camera.data.lens=54
    direction=Vector((2.0,0,1.0))-camera.location
    camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    for loc,power,size in (((1,-4,7),1800,5),((-5,1,5),1300,4),((4,5,4),900,3)):
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object; light.data.energy=power; light.data.shape="DISK"; light.data.size=size
        light.rotation_euler=(-light.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(OUT/"original-gse-preview.png")
    bpy.ops.render.render(write_still=True)


rebuild_only=os.environ.get("GOAL53_REBUILD_ONLY", "")
if rebuild_only == "tractor-fleet":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    tractor = build_tractor()
    merge_export("SM_RampLabBaggageTractor", tractor, OUT/"SM_RampLabBaggageTractor.fbx")
    tractor_variants = (("Variant1", "paint_blue", "11"),
                        ("Variant2", "paint_white", "23"),
                        ("Variant3", "paint_red", "37"))
    for suffix, color, fleet_number in tractor_variants:
        name = f"SM_RampLabBaggageTractor_{suffix}"
        merge_export(name, build_tractor(name, color=color, fleet_number=fleet_number,
                                        enclosed_cab=True),
                     OUT / f"{name}.fbx", scale=(1.01, 1.107, 1.19))
elif rebuild_only == "tractor-variants":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    tractor_variants = (("Variant1", "paint_blue", "11"),
                        ("Variant2", "paint_white", "23"),
                        ("Variant3", "paint_red", "37"))
    for suffix, color, fleet_number in tractor_variants:
        name = f"SM_RampLabBaggageTractor_{suffix}"
        merge_export(name, build_tractor(name, color=color, fleet_number=fleet_number,
                                        enclosed_cab=True),
                     OUT / f"{name}.fbx", scale=(1.01, 1.107, 1.19))
elif rebuild_only == "tractor":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    tractor=build_tractor()
    merge_export("SM_RampLabBaggageTractor",tractor,OUT/"SM_RampLabBaggageTractor.fbx")
elif rebuild_only == "open-cab-envelope":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    tractor=build_tractor()
    merge_export("SM_RampLabBaggageTractor",tractor,OUT/"SM_RampLabBaggageTractor.fbx")
elif rebuild_only == "trailer":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    cart=build_cart()
    # Bring the enclosed baggage cart to a realistic ~3.4 m road length while
    # keeping the galvanized trailer width and full-height weather curtain.
    merge_export("SM_RampLabBaggageTrailer",cart,OUT/"SM_RampLabBaggageTrailer.fbx",
                 scale=(1.70,.96,1.30))
elif rebuild_only == "trailers":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    cart=build_cart(1)
    merge_export("SM_RampLabBaggageTrailer",cart,OUT/"SM_RampLabBaggageTrailer.fbx",
                 scale=(1.70,.96,1.30))
    for variant in range(1, 4):
        cart=build_cart(variant)
        name=f"SM_RampLabBaggageTrailer_Variant{variant}"
        merge_export(name,cart,OUT/(name+".fbx"),scale=(1.70,.96,1.30))
elif rebuild_only == "trailer-variant3":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    name="SM_RampLabBaggageTrailer_Variant3"
    cart=build_cart(3)
    merge_export(name,cart,OUT/(name+".fbx"),scale=(1.70,.96,1.30))
elif rebuild_only == "loader":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    loader=build_loader()
    merge_export("SM_RampLabBeltLoader",loader,OUT/"SM_RampLabBeltLoader.fbx")
elif rebuild_only == "fuel-truck":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    merge_export("SM_RampLabFuelServiceTruck",build_fuel_truck(),
                 OUT/"SM_RampLabFuelServiceTruck.fbx")
elif rebuild_only == "pushback":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    tractor_objects=build_tractor("SM_RampLabPushbackTractor",scale=1.0,color="paint_dark")
    merge_export("SM_RampLabPushbackTractor",tractor_objects,OUT/"SM_RampLabPushbackTractor.fbx",
                 scale=(1.52,1.52,1.52))
elif os.environ.get("GOAL53_REUSE_ORIGINAL_GSE") != "1":
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    tractor=build_tractor()
    merge_export("SM_RampLabBaggageTractor",tractor,OUT/"SM_RampLabBaggageTractor.fbx")
    cart=build_cart(1)
    merge_export("SM_RampLabBaggageTrailer",cart,OUT/"SM_RampLabBaggageTrailer.fbx",
                 scale=(1.70,.96,1.30))
    for variant in range(2, 4):
        cart=build_cart(variant)
        name=f"SM_RampLabBaggageTrailer_Variant{variant}"
        merge_export(name,cart,OUT/(name+".fbx"),scale=(1.70,.96,1.30))
    loader=build_loader()
    merge_export("SM_RampLabBeltLoader",loader,OUT/"SM_RampLabBeltLoader.fbx")
    fuel_truck=build_fuel_truck()
    merge_export("SM_RampLabFuelServiceTruck",fuel_truck,
                 OUT/"SM_RampLabFuelServiceTruck.fbx")
    # The pushback variant is heavier and taller, with its own fleet color.
    # Scale the assembled vehicle as one mesh. Scaling independent components
    # before joining displaced rotated details such as axles, mirror arms, and
    # drawbars away from the chassis in the exported pushback variant.
    tractor_objects=build_tractor("SM_RampLabPushbackTractor",scale=1.0,color="paint_dark")
    merge_export("SM_RampLabPushbackTractor",tractor_objects,OUT/"SM_RampLabPushbackTractor.fbx",
                 scale=(1.52,1.52,1.52))
else:
    expected=("SM_RampLabBaggageTractor", "SM_RampLabBaggageTrailer",
              "SM_RampLabBaggageTractor_Variant1", "SM_RampLabBaggageTractor_Variant2",
              "SM_RampLabBaggageTractor_Variant3",
              "SM_RampLabBeltLoader", "SM_RampLabPushbackTractor",
              "SM_RampLabFuelServiceTruck")
    missing=[name for name in expected if not (OUT/(name+".fbx")).is_file()]
    if missing: raise FileNotFoundError("Missing reusable exports: "+", ".join(missing))
# The preview is intentionally skipped for focused trailer rebuilds; importing
# and rendering the full set is expensive in headless software-rendered CI.
if rebuild_only not in ("trailers", "trailer-variant3", "tractor", "open-cab-envelope", "tractor-fleet", "tractor-variants", "loader", "pushback", "fuel-truck"):
    review=[]
    for filename, location in (("SM_RampLabBaggageTractor.fbx",(0,0,0)),
                               ("SM_RampLabBaggageTrailer.fbx",(4.0,0,0)),
                               ("SM_RampLabPushbackTractor.fbx",(-4.0,1.5,0)),
                               ("SM_RampLabBeltLoader.fbx",(8.0,1.5,0)),
                               ("SM_RampLabFuelServiceTruck.fbx",(-10.0,2.0,0))):
        bpy.ops.import_scene.fbx(filepath=str(OUT/filename), use_image_search=False)
        imported=list(bpy.context.selected_objects)
        for obj in imported:
            obj.location += Vector(location)
            review.append(obj)
    create_preview(review)
print("GOAL53_ORIGINAL_GSE_EXPORTED", {"assets":11,
      "preview":str(OUT/"original-gse-preview.png") if rebuild_only not in ("trailers", "trailer-variant3", "tractor", "tractor-fleet", "tractor-variants", "loader", "pushback", "fuel-truck") else "unchanged"})

models=[]
for name in ("SM_RampLabBaggageTractor", "SM_RampLabBaggageTrailer",
             "SM_RampLabBaggageTractor_Variant1", "SM_RampLabBaggageTractor_Variant2",
             "SM_RampLabBaggageTractor_Variant3",
             "SM_RampLabBaggageTrailer_Variant1", "SM_RampLabBaggageTrailer_Variant2",
             "SM_RampLabBaggageTrailer_Variant3",
             "SM_RampLabBeltLoader", "SM_RampLabPushbackTractor",
             "SM_RampLabFuelServiceTruck"):
    path=OUT/(name+".fbx")
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    model={"asset":name,"file":path.name,"bytes":path.stat().st_size,"sha256":digest,
           "license":"Original project-owned geometry and materials; no third-party mesh or texture.",
           "units":"metres; +X forward, +Z up"}
    if name in {"SM_RampLabBaggageTractor_Variant1",
                "SM_RampLabBaggageTractor_Variant2",
                "SM_RampLabBaggageTractor_Variant3"}:
        model["configuration"]="closed-cab static depot fleet tractor"
        model["envelope_m"]=[3.131,1.649,2.292]
        model["dimension_reference"]="MULAG Comet 4 D official approximate product dimensions; proportions only"
    elif name == "SM_RampLabBaggageTractor":
        model["configuration"]="open-cab active baggage tractor"
        model["envelope_m"]=[2.985,1.44,1.60]
        model["dimension_reference"]="TLD JST Series published open-cab dimension drawing; envelope only"
    elif name == "SM_RampLabBeltLoader":
        model["configuration"]="original compact three-wheel electric belt loader with six-metre conveyor"
        model["envelope_m"]=[7.752,1.8275,2.9386]
        model["working_sill_height_m"]=2.68
        model["dimension_reference"]="TLD RBL public product page: three-wheel layout, six-metre boom, and up to 2.7 m doorsill; generic proportions only"
    models.append(model)
(OUT/"provenance.json").write_text(json.dumps({
    "generator":"tools/goal53/generate_original_gse.py",
    "generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "blender_version":bpy.app.version_string,
    "asset_rights":"Original RampLab project-authored geometry and material definitions. No external models, textures, brand marks, or copied drawings.",
    "reference_use":"Non-redistributed visual and dimensional references informed proportions only.",
    "references":[
      {"title":"Airport Passenger Terminal Planning and Design, ACRP Report 25, Vol. 1","url":"https://crp.trb.org/acrpwebresource2/wp-content/themes/acrp-child/documents/005/original/acrp_rpt_025v1.pdf","use":"Published baggage tug and cart scale ranges."},
      {"title":"SPS BW-06 baggage cart data sheet","url":"https://sps.aero/wp-content/uploads/2025/10/BW-06_DataSheet_SPS_2025_GSE_11.pdf","use":"Cart/trailer proportions, tow-bar and conspicuity details."},
      {"title":"SPS BW-05 baggage cargo cart data sheet","url":"https://sps.aero/wp-content/uploads/2025/10/BW-05_DataSheet_SPS_2025_GSE_12.pdf","use":"Road-going cart envelope, tow-bar, four-wheel layout, and side-canvas reference."},
      {"title":"TLD JET-16 baggage tractor","url":"https://www.tld-group.com/products/baggage-tractors/jet-16/","use":"Official product photographs and broad tractor form/proportion cues; no visual material copied."},
      {"title":"TLD JST Series airport cargo and baggage tractor brochure","url":"https://sbiaa.org/wp-content/uploads/2025/07/2024-05-22-Packet.pdf","use":"Published 2.985 x 1.44 x 1.60 m open-cab envelope and general mechanical proportions; geometry is independently authored."},
      {"title":"MULAG Comet 4 D towing tractor product overview","url":"https://www.mulag.de/fileadmin/content/media/01_flughafenfahrzeuge/produkte/mulag_gbf_product_overview_dok0219_447en.pdf","use":"Official closed-cab baggage tractor reference and approximate 3.13 x 1.65 x 2.29 m envelope; no image, geometry, brand, or trade dress copied."},
      {"title":"TUG Endurance baggage tractor sell sheet","url":"https://textrongse.txtsv.com/sites/default/files/_images/content/GSE_TUG_Endurance_Sell_Sheet.pdf","use":"Open-cab with hip-guard configuration as a precedent for the exposed operator station; no image, geometry, brand, or trade dress copied."},
      {"title":"AES-GSE TLD NBL belt loader","url":"https://www.aes-gse.com/our-services/gse-fleet/nbl-11/","use":"Belt-loader equipment configuration and safety details."},
      {"title":"Aircraft refueller equipment layouts and 10,000-gallon tanker reference","url":"https://www.aviationpros.com/ground-support-worldwide/gse/fueling-equipment-accessories/article/21162381/a-customizable-fueling-experience","use":"Tank/chassis proportions, multiple axles, raised service deck, hose and refuelling-equipment placement. No model, image, brand, or trade dress copied."}
    ],"assets":models},indent=2)+"\n",encoding="utf-8")
