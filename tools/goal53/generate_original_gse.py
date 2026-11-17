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
    "paint": material("GSE | safety amber enamel", (0.92, 0.38, 0.035), .28, .32),
    "paint_dark": material("GSE | deep amber panels", (0.31, .105, .018), .25, .4),
    "rubber": material("GSE | molded tire rubber", (.022, .027, .029), .02, .86),
    "glass": material("GSE | smoked laminated glass", (.035, .105, .125), .48, .2),
    "metal": material("GSE | brushed galvanized steel", (.39, .43, .44), .72, .31),
    "darkmetal": material("GSE | chassis graphite", (.075, .09, .092), .55, .43),
    "rim": material("GSE | wheel alloy", (.53, .56, .55), .78, .25),
    "light": material("GSE | LED lens", (1.0, .83, .48), .12, .19),
    "red": material("GSE | tail lamp", (.62, .025, .015), .08, .24),
    "white": material("GSE | reflective safety tape", (.91, .83, .59), .1, .38),
    "seat": material("GSE | seat vinyl", (.07, .083, .078), .02, .72),
    "curtain": material("Trailer | graphite weather curtain", (.13, .17, .17), .06, .77),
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
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat, bevel)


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
                crown = .018 * math.sin(math.pi * u) * math.sin(math.pi * v)
                folds = .006 * math.cos(u * math.tau * 9.0) * math.sin(math.pi * v) ** 2
                edge_sag = -.012 * math.sin(math.pi * u) * (1.0 - v) ** 3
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
    torus(name + " | sidewall bead", (x, y-width*.51, z), radius*.80, radius*.055, M["rubber"])
    cyl(name + " | alloy dish", (x,y-width*.53,z), radius*.53, width*.08, M["rim"], "Y", 32, .008)
    cyl(name + " | hub", (x,y-width*.59,z), radius*.19, width*.1, M["metal"], "Y", 24, .006)
    # Separate raised shoulder blocks make the rubber read as a working tire at close range.
    for side in (-1, 1):
        for i in range(18):
            a = math.tau * i / 18
            xx, zz = x + math.sin(a)*(radius*.99), z + math.cos(a)*(radius*.99)
            tread = box(name + " | tread", (xx, y+side*width*.24, zz),
                        (radius*.18, width*.48, radius*.075), M["rubber"], .008)
            tread.rotation_euler[1] = -a
    for i in range(8):
        a = math.tau * i/8
        cyl(name + " | lug", (x+math.sin(a)*radius*.36,y-width*.59,z+math.cos(a)*radius*.36),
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
    for face in root.data.polygons:
        face.use_smooth = len(face.vertices) <= 4
    bpy.ops.export_scene.fbx(filepath=str(destination), use_selection=True,
        object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, path_mode="AUTO", embed_textures=False)
    bpy.ops.object.delete(use_global=False)
    return destination.stat().st_size


def build_tractor(name="SM_RampLabBaggageTractor", scale=1.0, color="paint"):
    made=[]
    add=lambda obj: made.append(obj) or obj
    # Low center of gravity, pressed frame and a tapered formed hood shell.
    add(box("Ladder chassis", (-.10,0,.49),(2.55,.91,.20),M["darkmetal"],.055))
    add(profile_prism("Tapered engine hood",[
        (-.22,.58),(-.17,.84),(-.05,1.04),(.18,1.105),
        (.76,1.105),(1.01,1.025),(1.16,.82),(1.14,.58)],
        0,.88,M[color],.035))
    add(profile_prism("Cast rear counterweight",[
        (-1.23,.56),(-1.20,.88),(-1.08,.99),(-.72,.99),
        (-.62,.85),(-.62,.57)],0,.96,M["paint_dark"],.035))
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
        add(raised_text("Cab fleet number stencil","04",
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
    for x,z,r,w in ((.77,.40,.36,.20),(-.82,.40,.34,.24)):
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
    beam("Steering column",(.13,0,.87),(.34,0,1.22),.032,M["metal"])
    torus("Steering wheel",(.34,0,1.22),.12,.017,M["darkmetal"],"Y")
    # Front and side glazing with dark seals; operator cabin intentionally open-sided.
    add(box("Front laminated windscreen",(.01,0,1.39),(.045,.78,.52),M["glass"],.012))
    for side in (-1,1):
        add(profile_prism("Sloped cab side glazing",[
            (-.77,1.255),(-.72,1.615),(-.27,1.635),(-.18,1.255)],
            side*.412,.035,M["glass"],.012))
        beam("Window upright",(-.78,side*.43,1.19),(-.78,side*.43,1.68),.026,M["metal"])
        beam("Canopy post",(-.19,side*.43,1.19),(-.19,side*.43,1.72),.035,M["metal"])
    add(profile_prism("Rounded operator canopy",[
        (-.94,1.69),(-.90,1.765),(-.82,1.815),(-.20,1.815),
        (-.10,1.77),(-.05,1.69)],0,1.02,M[color],.022))
    # Lamps, mirror arms, safety beacon, exhaust, hitch and receiver.
    for side in (-1,1):
        y=side*.35
        add(box("Recessed headlamp bezel",(1.12,y,.88),(.055,.20,.14),M["darkmetal"],.018))
        add(box("LED headlamp lens",(1.153,y,.88),(.018,.15,.09),M["light"],.018))
        add(box("Tail lamp",(-1.22,y,.80),(.045,.12,.14),M["red"],.018))
        beam("Mirror stalk",(.02,side*.42,1.55),(.19,side*.72,1.63),.014,M["metal"])
        add(box("Mirror housing",(.20,side*.73,1.63),(.15,.035,.11),M["darkmetal"],.025))
        add(box("Mirror reflective face",(.20,side*.753,1.63),(.105,.008,.065),M["glass"],.012))
    cyl("Amber rotating beacon base",(-.48,0,1.825),.10,.035,M["darkmetal"],"Z",24,.006)
    cyl("Amber rotating beacon lens",(-.48,0,1.88),.075,.09,M["light"],"Z",24,.02)
    cyl("Exhaust stack",(.59,.28,1.21),.045,.34,M["darkmetal"],"Z",18,.008)
    beam("Rear drawbar tongue",(-1.13,0,.55),(-1.66,0,.48),.07,M["metal"])
    cyl("Tow coupling eye",(-1.68,0,.48),.105,.10,M["darkmetal"],"Y",24,.012)
    cyl("Front tow pin",(1.25,0,.50),.065,.10,M["metal"],"Z",20,.01)
    out=[]
    for obj in made:
        obj.location *= scale
        obj.dimensions *= scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        out.append(obj)
    return out


def build_cart(index=1):
    made=[]; add=lambda obj: made.append(obj) or obj
    # Road-going baggage cart with steel chassis, one steering axle and authentic tongue.
    add(box("Welded cart chassis",(-.03,0,.38),(1.94,1.22,.16),M["darkmetal"],.035))
    add(box("Raised aluminium deck",(-.02,0,.49),(1.90,1.18,.055),M["metal"],.018))
    for side in (-1,1):
        y=side*.60
        add(weather_curtain("Folded graphite weather curtain",-.96,.86,.495,1.065,
                            side,.60,M["curtain"]))
        for x in (-.88,-.56,-.24,.08,.40,.72):
            add(box("Curtain retaining rib",(x,y+side*.041,.78),(.025,.018,.52),M["metal"],.006))
        beam("Curtain upper hem rail",(-.96,y,1.065),(.86,y,1.065),.019,M["metal"])
        beam("Curtain lower hem rail",(-.96,y,.51),(.86,y,.51),.024,M["metal"])
        for x in (-.82,-.26,.30,.78):
            add(box("Curtain tension strap",(x,y+side*.048,.79),(.035,.012,.46),M["darkmetal"],.009))
            add(box("Curtain strap buckle",(x,y+side*.057,.58),(.052,.018,.045),M["metal"],.008))
        add(box("Amber reflective conspicuity tape",(-.08,y+side*.052,.57),(1.68,.015,.045),M["white"],.01))
        add(box("Rear red reflector",(-1.01,y+side*.05,.63),(.07,.018,.10),M["red"],.01))
    add(box("Front weather curtain",(.91,0,.78),(.07,1.18,.58),M["curtain"],.025))
    add(box("Rear gate panel",(-.98,0,.78),(.075,1.18,.58),M["paint_dark"],.025))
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
    for x,y,z,dims,mat in loads[(index - 1) % len(loads)]:
        add(box("Strapped transit case",(x,y,z),dims,M[mat],.075))
        add(box("Case handle",(x,y,z+dims[2]*.5+.014),(.13,.045,.022),M["darkmetal"],.009))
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
    return made


def build_loader():
    made=[]; add=lambda o: made.append(o) or o
    add(box("Loader underframe",(0,0,.58),(3.75,1.06,.22),M["darkmetal"],.07))
    for x in (-1.25,.95):
        for side in (-1,1):
            tire("Loader pneumatic wheel",x,side*.60,.42,.34,.19)
    # Scissor lift legs and hydraulics.
    for side in (-1,1):
        y=side*.43
        beam("Lift crossed arm A",(-.48,y,.73),(.77,y,1.62),.055,M["paint"])
        beam("Lift crossed arm B",(.77,y,.73),(-.48,y,1.62),.055,M["metal"])
        cyl("Scissor pivot",(.14,y*1.02,1.16),.10,.13,M["darkmetal"],"Y",20,.01)
        beam("Hydraulic ram",(-.42,y,.79),(.30,y,1.26),.05,M["metal"])
        for x in (-.12,.30,.72): beam("Conveyor side rail",(x,y,1.61),(x+.40,y,2.47),.045,M["metal"])
        for i in range(14):
            t=i/13
            x=-.14+t*1.55; z=1.70+t*.74
            cyl("Conveyor idler roller",(x,y,z),.035,.96,M["metal"],"Y",12,.004)
        add(box("Conveyor edge guard",(.58,y,2.52),(.20,.045,.10),M["paint"],.018))
    # A long, visibly textured belt and discharge hood.
    belt=box("Inclined black conveyor belt",(.35,0,2.00),(1.77,.79,.055),M["belt"],.025)
    belt.rotation_euler[1]=-.43; add(belt)
    add(box("Conveyor intake pan",(-.72,0,1.60),(.55,1.05,.12),M["paint"],.04))
    for side in (-1,1):
        y=side*.56
        add(box("Operator platform",(-.76,y,.93),(.65,.22,.07),M["metal"],.018))
        beam("Handrail upright",(-.99,y,1.0),(-.99,y,1.38),.018,M["paint"])
        beam("Handrail upright",(-.52,y,1.0),(-.52,y,1.38),.018,M["paint"])
        beam("Handrail top",(-.99,y,1.38),(-.52,y,1.38),.018,M["paint"])
    add(box("Rear control housing",(-1.51,0,.91),(.48,.76,.53),M["paint"],.055))
    add(box("Hydraulic reservoir",(-.92,0,.74),(.45,.66,.30),M["metal"],.04))
    beam("Towbar",(-1.60,0,.48),(-2.05,0,.42),.045,M["metal"])
    cyl("Tow eye",(-2.08,0,.42),.08,.07,M["darkmetal"],"Y",20,.01)
    for side in (-1,1):
        add(box("Rear work lamp",(-1.73,side*.31,1.13),(.04,.12,.10),M["light"],.015))
    return made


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
if rebuild_only == "tractor":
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
    for variant in range(1, 4):
        cart=build_cart(variant)
        name=f"SM_RampLabBaggageTrailer_Variant{variant}"
        merge_export(name,cart,OUT/(name+".fbx"),scale=(1.70,.96,1.30))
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
    # The pushback variant is heavier and taller, with its own fleet color.
    # Scale the assembled vehicle as one mesh. Scaling independent components
    # before joining displaced rotated details such as axles, mirror arms, and
    # drawbars away from the chassis in the exported pushback variant.
    tractor_objects=build_tractor("SM_RampLabPushbackTractor",scale=1.0,color="paint_dark")
    merge_export("SM_RampLabPushbackTractor",tractor_objects,OUT/"SM_RampLabPushbackTractor.fbx",
                 scale=(1.52,1.52,1.52))
else:
    expected=("SM_RampLabBaggageTractor", "SM_RampLabBaggageTrailer",
              "SM_RampLabBeltLoader", "SM_RampLabPushbackTractor")
    missing=[name for name in expected if not (OUT/(name+".fbx")).is_file()]
    if missing: raise FileNotFoundError("Missing reusable exports: "+", ".join(missing))
# The preview is intentionally skipped for focused trailer rebuilds; importing
# and rendering the full set is expensive in headless software-rendered CI.
if rebuild_only not in ("trailers", "tractor"):
    review=[]
    for filename, location in (("SM_RampLabBaggageTractor.fbx",(0,0,0)),
                               ("SM_RampLabBaggageTrailer.fbx",(4.0,0,0)),
                               ("SM_RampLabPushbackTractor.fbx",(-4.0,1.5,0)),
                               ("SM_RampLabBeltLoader.fbx",(8.0,1.5,0))):
        bpy.ops.import_scene.fbx(filepath=str(OUT/filename), use_image_search=False)
        imported=list(bpy.context.selected_objects)
        for obj in imported:
            obj.location += Vector(location)
            review.append(obj)
    create_preview(review)
print("GOAL53_ORIGINAL_GSE_EXPORTED", {"assets":7,
      "preview":str(OUT/"original-gse-preview.png") if rebuild_only not in ("trailers", "tractor") else "unchanged"})

models=[]
for name in ("SM_RampLabBaggageTractor", "SM_RampLabBaggageTrailer",
             "SM_RampLabBaggageTrailer_Variant1", "SM_RampLabBaggageTrailer_Variant2",
             "SM_RampLabBaggageTrailer_Variant3",
             "SM_RampLabBeltLoader", "SM_RampLabPushbackTractor"):
    path=OUT/(name+".fbx")
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    models.append({"asset":name,"file":path.name,"bytes":path.stat().st_size,"sha256":digest,
                   "license":"Original project-owned geometry and materials; no third-party mesh or texture.",
                   "units":"metres; +X forward, +Z up"})
(OUT/"provenance.json").write_text(json.dumps({
    "generator":"tools/goal53/generate_original_gse.py",
    "generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "blender_version":bpy.app.version_string,
    "asset_rights":"Original RampLab project-authored geometry and material definitions. No external models, textures, brand marks, or copied drawings.",
    "reference_use":"Non-redistributed visual and dimensional references informed proportions only.",
    "references":[
      {"title":"Airport Passenger Terminal Planning and Design, ACRP Report 25, Vol. 1","url":"https://crp.trb.org/acrpwebresource2/wp-content/themes/acrp-child/documents/005/original/acrp_rpt_025v1.pdf","use":"Published baggage tug and cart scale ranges."},
      {"title":"SPS BW-06 baggage cart data sheet","url":"https://sps.aero/wp-content/uploads/2025/10/BW-06_DataSheet_SPS_2025_GSE_11.pdf","use":"Cart/trailer proportions, tow-bar and conspicuity details."},
      {"title":"AES-GSE TLD NBL belt loader","url":"https://www.aes-gse.com/our-services/gse-fleet/nbl-11/","use":"Belt-loader equipment configuration and safety details."}
    ],"assets":models},indent=2)+"\n",encoding="utf-8")
