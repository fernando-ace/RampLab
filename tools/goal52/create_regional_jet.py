"""Build a project-owned twin-engine regional aircraft mesh and FBX source.

The mesh is intentionally generic and carries no real airline livery or third-
party asset content. Dimensions are in metres; the actor transform remains owned
by the simulator mirror in Unreal.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


BODY, GLASS, ACCENT, METAL, RUBBER, GEAR = range(6)
BODY_Z = -1.25


class MeshBuilder:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.material_ids = []

    def face(self, vertices, material):
        self.faces.append(tuple(vertices))
        self.material_ids.append(material)

    def append_mesh(self, vertices, faces, material):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        for face in faces:
            self.face([offset + index for index in face], material)

    def ellipsoid(self, center, scale, material, rings=8, segments=14):
        vertices = []
        faces = []
        for ring in range(rings + 1):
            phi = math.pi * ring / rings
            for segment in range(segments):
                theta = math.tau * segment / segments
                vertices.append((
                    center[0] + scale[0] * math.sin(phi) * math.cos(theta),
                    center[1] + scale[1] * math.sin(phi) * math.sin(theta),
                    center[2] + scale[2] * math.cos(phi),
                ))
        for ring in range(rings):
            for segment in range(segments):
                a = ring * segments + segment
                b = ring * segments + (segment + 1) % segments
                c = (ring + 1) * segments + (segment + 1) % segments
                d = (ring + 1) * segments + segment
                faces.append((a, b, c, d))
        self.append_mesh(vertices, faces, material)

    def lathe_x(self, center_y, center_z, stations, material, segments=20, cap_material=None):
        vertices = []
        faces = []
        for x, radius in stations:
            for segment in range(segments):
                theta = math.tau * segment / segments
                vertices.append((x, center_y + math.cos(theta) * radius,
                    center_z + math.sin(theta) * radius))
        for ring in range(len(stations) - 1):
            for segment in range(segments):
                a = ring * segments + segment
                b = ring * segments + (segment + 1) % segments
                c = (ring + 1) * segments + (segment + 1) % segments
                d = (ring + 1) * segments + segment
                faces.append((a, b, c, d))
        self.append_mesh(vertices, faces, material)
        if cap_material is not None:
            for ring in (0, len(stations) - 1):
                center = len(self.vertices)
                x, radius = stations[ring]
                self.vertices.append((x, center_y, center_z))
                start = ring * segments
                for segment in range(segments):
                    a = start + segment
                    b = start + (segment + 1) % segments
                    if ring == 0:
                        self.face((center, b, a), cap_material)
                    else:
                        self.face((center, a, b), cap_material)

    def cylinder_between(self, start, end, radius, material, segments=10):
        start = Vector(start)
        end = Vector(end)
        axis = (end - start).normalized()
        helper = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((0, 1, 0))
        tangent = axis.cross(helper).normalized()
        bitangent = axis.cross(tangent).normalized()
        vertices = []
        for point in (start, end):
            for segment in range(segments):
                angle = math.tau * segment / segments
                offset = tangent * math.cos(angle) * radius + bitangent * math.sin(angle) * radius
                vertices.append(tuple(point + offset))
        faces = []
        for segment in range(segments):
            a = segment
            b = (segment + 1) % segments
            faces.append((a, b, segments + b, segments + a))
        faces.append(tuple(reversed(range(segments))))
        faces.append(tuple(segments + segment for segment in range(segments)))
        self.append_mesh(vertices, faces, material)

    def tire(self, center, outer_radius, inner_radius, width):
        segments = 20
        vertices = []
        # Each ring lies in an XZ plane; its axis is the aircraft's lateral Y axis.
        for y, radius in ((center[1] - width * 0.5, outer_radius),
                          (center[1] + width * 0.5, outer_radius),
                          (center[1] - width * 0.5, inner_radius),
                          (center[1] + width * 0.5, inner_radius)):
            for segment in range(segments):
                angle = math.tau * segment / segments
                vertices.append((center[0] + math.cos(angle) * radius, y,
                    center[2] + math.sin(angle) * radius))
        faces = []
        ids = []
        for segment in range(segments):
            nxt = (segment + 1) % segments
            faces.append((segment, nxt, segments + nxt, segments + segment)); ids.append(RUBBER)
            faces.append((2 * segments + segment, 3 * segments + segment,
                3 * segments + nxt, 2 * segments + nxt)); ids.append(GEAR)
            faces.append((segment, 2 * segments + segment, 2 * segments + nxt, nxt)); ids.append(RUBBER)
            faces.append((segments + segment, segments + nxt, 3 * segments + nxt, 3 * segments + segment)); ids.append(RUBBER)
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        for face, material in zip(faces, ids): self.face([offset + index for index in face], material)

    def swept_wing(self, stations, material=BODY):
        """Create a smooth tapered airfoil loft from root to tip sections."""
        chord_steps = (0.0, 0.08, 0.22, 0.42, 0.66, 0.84, 0.95, 1.0)
        for sign in (-1.0, 1.0):
            vertices = []
            for y, leading, trailing, thickness, z in stations:
                for surface in (1.0, -0.72):
                    for chord_fraction in chord_steps:
                        x = leading + (trailing - leading) * chord_fraction
                        camber = math.sin(math.pi * chord_fraction) * thickness * 0.08
                        profile = math.sin(math.pi * chord_fraction) ** 0.72 * thickness * 0.46
                        vertices.append((x, sign * y, z + camber + surface * profile))
            per_section = len(chord_steps) * 2
            faces = []
            for section in range(len(stations) - 1):
                start = section * per_section
                next_start = (section + 1) * per_section
                for surface_index in range(2):
                    row = surface_index * len(chord_steps)
                    for chord_index in range(len(chord_steps) - 1):
                        a = start + row + chord_index
                        b = a + 1
                        c = next_start + row + chord_index + 1
                        d = next_start + row + chord_index
                        # The outward top surface needs +Z normals on both halves;
                        # the underside needs -Z normals so Unreal renders both.
                        bReverse = (sign > 0 and surface_index == 0) or (sign < 0 and surface_index == 1)
                        faces.append((d, c, b, a) if bReverse else (a, b, c, d))
                # Leading/trailing edge closes the top and bottom surfaces.
                for chord_index in (0, len(chord_steps) - 1):
                    a = start + chord_index
                    b = start + len(chord_steps) + chord_index
                    c = next_start + len(chord_steps) + chord_index
                    d = next_start + chord_index
                    faces.append((a, b, c, d))
            # Close the root and tip airfoil profiles.
            for section in (0, len(stations) - 1):
                start = section * per_section
                for chord_index in range(len(chord_steps) - 1):
                    a = start + chord_index
                    b = a + 1
                    c = start + len(chord_steps) + chord_index + 1
                    d = c - 1
                    faces.append((a, b, c, d))
            self.append_mesh(vertices, faces, material)


def make_material(name, color, metallic, roughness):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    return material


def build_mesh():
    materials = [
        make_material('AircraftBodyPearl', (0.78, 0.84, 0.86), 0.48, 0.28),
        make_material('AircraftGlassDeepBlue', (0.018, 0.09, 0.14), 0.40, 0.18),
        make_material('AircraftLiveryNavy', (0.018, 0.12, 0.20), 0.36, 0.30),
        make_material('AircraftEngineAluminum', (0.30, 0.36, 0.39), 0.72, 0.25),
        make_material('AircraftTireRubber', (0.012, 0.015, 0.018), 0.0, 0.76),
        make_material('AircraftLandingGear', (0.44, 0.50, 0.52), 0.82, 0.28),
    ]
    mesh = MeshBuilder()

    # A tapered passenger fuselage, with closely spaced rings through the cabin.
    stations = [
        (-15.8, 0.06, 0.08), (-15.3, 0.31, 0.32), (-14.1, 0.70, 0.66),
        (-12.6, 1.04, 0.91), (-10.0, 1.34, 1.15), (-6.0, 1.50, 1.31),
        (0.0, 1.53, 1.34), (5.5, 1.47, 1.30), (9.5, 1.34, 1.19),
        (12.4, 1.08, 0.98), (14.6, 0.66, 0.65), (15.7, 0.18, 0.22),
        (16.0, 0.035, 0.05),
    ]
    # Smoothly interpolate the sparse control rings to avoid a faceted body.
    smooth_stations = []
    for index in range(len(stations) - 1):
        a, b = stations[index], stations[index + 1]
        for substep in range(4):
            t = substep / 4.0
            smooth_stations.append(tuple(a[axis] * (1.0 - t) + b[axis] * t for axis in range(3)))
    smooth_stations.append(stations[-1])
    fuselage_vertices = []
    fuselage_faces = []
    sides = 28
    for x, radius_y, radius_z in smooth_stations:
        for side in range(sides):
            angle = math.tau * side / sides
            fuselage_vertices.append((x, radius_y * math.cos(angle), BODY_Z + radius_z * math.sin(angle)))
    for ring in range(len(smooth_stations) - 1):
        for side in range(sides):
            a = ring * sides + side
            b = ring * sides + (side + 1) % sides
            c = (ring + 1) * sides + (side + 1) % sides
            d = (ring + 1) * sides + side
            fuselage_faces.append((a, b, c, d))
    mesh.append_mesh(fuselage_vertices, fuselage_faces, BODY)

    # Swept low wing and smaller tailplane. The profile has a rounded airfoil section.
    mesh.swept_wing([
        (0.0, 2.8, -5.6, 0.55, BODY_Z + 0.12),
        (5.5, 1.0, -5.6, 0.42, BODY_Z + 0.10),
        (10.5, -1.2, -6.0, 0.28, BODY_Z + 0.06),
        (15.4, -3.15, -6.35, 0.16, BODY_Z + 0.02),
        (16.3, -3.55, -6.30, 0.12, BODY_Z + 0.02),
    ], BODY)
    mesh.swept_wing([
        (0.0, -12.0, -15.3, 0.24, BODY_Z + 0.68),
        (2.5, -12.45, -15.4, 0.18, BODY_Z + 0.72),
        (5.5, -13.15, -15.5, 0.11, BODY_Z + 0.76),
    ], BODY)

    # Vertical tail, thin tip winglets, and shallow blue livery bands on both sides.
    fin_outline = [(-14.4, BODY_Z + 0.30), (-11.9, BODY_Z + 0.58),
        (-12.8, BODY_Z + 4.25), (-14.6, BODY_Z + 4.0)]
    fin_vertices = []
    for y in (-0.25, 0.25):
        fin_vertices.extend((x, y, z) for x, z in fin_outline)
    fin_faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
        (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh.append_mesh(fin_vertices, fin_faces, ACCENT)
    for sign in (-1.0, 1.0):
        # small upturned winglet at each tip
        winglet = [(-6.3, sign * 15.8, BODY_Z - 0.02), (-6.7, sign * 16.45, BODY_Z - 0.02),
            (-6.55, sign * 16.35, BODY_Z + 1.45), (-5.7, sign * 15.9, BODY_Z + 0.95)]
        mesh.append_mesh(winglet, [(0, 1, 2, 3)], ACCENT)

        # Cabin glazing and a continuous narrow cheatline follow the round shell.
        for window in range(17):
            x = -9.0 + window * 1.06
            y = sign * 1.31
            z = BODY_Z + 0.31
            mesh.ellipsoid((x, y, z), (0.26, 0.095, 0.18), GLASS, rings=6, segments=12)
        # Follow the fuselage's faceted side instead of placing this band on a
        # fixed-Y plane. A fixed offset sits inside the wider cabin section and
        # makes the livery disappear in Unreal's runtime material override.
        stripe_vertices = []
        for x, radius_y, radius_z in smooth_stations:
            if not -10.2 <= x <= 10.5:
                continue
            for angle in (0.06, -0.42):
                stripe_vertices.append((
                    x,
                    sign * radius_y * math.cos(angle) * 1.012,
                    BODY_Z + radius_z * math.sin(angle) * 1.012,
                ))
        stripe_faces = []
        for point in range(len(stripe_vertices) // 2 - 1):
            start = point * 2
            stripe_faces.append((start, start + 2, start + 3, start + 1) if sign < 0
                else (start + 1, start + 3, start + 2, start))
        mesh.append_mesh(stripe_vertices, stripe_faces, ACCENT)

        # Navigation lamps at both wingtips.
        mesh.ellipsoid((-5.95, sign * 16.10, BODY_Z + 0.18), (0.18, 0.18, 0.12), ACCENT, rings=6, segments=10)

    # Paired windshields and side panes for a dark cockpit band.
    for sign in (-1.0, 1.0):
        mesh.ellipsoid((12.45, sign * 0.50, BODY_Z + 0.91), (0.72, 0.37, 0.27), GLASS)
        mesh.ellipsoid((11.45, sign * 0.98, BODY_Z + 0.73), (0.64, 0.24, 0.27), GLASS)

    # Twin under-wing turbofan nacelles with dark intakes and metallic outer shells.
    for sign in (-1.0, 1.0):
        y = sign * 5.25
        z = BODY_Z - 1.12
        mesh.lathe_x(y, z, [(-4.25, 0.55), (-3.85, 0.78), (-3.3, 0.88),
            (0.45, 0.82), (1.15, 0.70), (1.42, 0.66)], METAL, segments=24, cap_material=GLASS)
        mesh.lathe_x(y, z, [(1.43, 0.50), (1.48, 0.13)], GEAR, segments=16, cap_material=GEAR)
        mesh.ellipsoid((-2.85, y, z), (0.34, 0.26, 0.75), ACCENT, rings=7, segments=12)

    # Landing gear struts, brakes, and three clearly readable rubber tyres.
    for sign in (-1.0, 1.0):
        wheel_y = sign * 1.42
        wheel = (-1.65, wheel_y, -3.92)
        mesh.cylinder_between((-1.65, sign * 1.34, BODY_Z - 0.70),
            (-1.65, sign * 1.35, -3.50), 0.085, GEAR)
        mesh.cylinder_between((-1.65, sign * 1.20, -3.28),
            (-1.65, sign * 1.20, -3.90), 0.06, METAL)
        mesh.tire(wheel, 0.43, 0.19, 0.27)
        mesh.ellipsoid((-1.65, sign * 1.58, -3.92), (0.18, 0.045, 0.18), METAL, rings=7, segments=12)
    mesh.cylinder_between((8.5, 0.0, BODY_Z - 0.52), (8.5, 0.0, -3.55), 0.075, GEAR)
    mesh.tire((8.62, 0.0, -3.83), 0.32, 0.14, 0.21)

    # Anti-collision beacons and wing root landing lights.
    mesh.ellipsoid((-1.0, 0.0, BODY_Z + 1.39), (0.16, 0.16, 0.11), ACCENT, rings=6, segments=12)
    mesh.ellipsoid((10.0, 0.0, BODY_Z + 1.10), (0.12, 0.13, 0.09), GLASS, rings=6, segments=10)

    data = bpy.data.meshes.new('GenericRegionalJetMesh')
    data.from_pydata(mesh.vertices, [], mesh.faces)
    data.update()
    for material in materials: data.materials.append(material)
    for polygon, material_id in zip(data.polygons, mesh.material_ids):
        polygon.material_index = material_id
        polygon.use_smooth = True
    obj = bpy.data.objects.new('SM_GenericRegionalJet', data)
    bpy.context.collection.objects.link(obj)
    return obj


def setup_preview(obj, preview_path):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.world.color = (0.12, 0.16, 0.20)

    def aim_at(camera, point):
        direction = Vector(point) - camera.location
        camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    bpy.ops.object.camera_add(location=(35.0, -43.0, 24.0))
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 43.0
    aim_at(camera, (0.0, 0.0, -0.8))
    scene.camera = camera

    def area_light(name, location, power, size):
        bpy.ops.object.light_add(type='AREA', location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.shape = 'DISK'
        light.data.size = size
        aim_at(light, (0.0, 0.0, -0.8))

    area_light('Key', (6.0, -18.0, 25.0), 4200.0, 18.0)
    area_light('Fill', (-14.0, 15.0, 14.0), 2600.0, 16.0)
    area_light('Rim', (-5.0, 3.0, 22.0), 3400.0, 12.0)
    scene.view_settings.view_transform = 'AgX'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(preview_path)
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) != 2:
        raise SystemExit('Usage: blender --background --python create_regional_jet.py -- <output.fbx> <preview.png>')
    output = Path(args[0]).resolve()
    preview = Path(args[1]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    preview.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    obj = build_mesh()
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(output), use_selection=True, global_scale=1.0,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
        bake_space_transform=False, use_mesh_modifiers=True, add_leaf_bones=False,
        path_mode='AUTO', embed_textures=False, use_custom_props=False)
    setup_preview(obj, preview)
    print('GOAL52_AIRCRAFT_EXPORT', str(output), 'vertices', len(obj.data.vertices), 'faces', len(obj.data.polygons))


if __name__ == '__main__':
    main()
