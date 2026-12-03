"""Build generic project-owned fuel tanker and baggage tractor FBX meshes."""

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


class MeshBuilder:
    def __init__(self, materials):
        self.materials = materials
        self.vertices = []
        self.faces = []
        self.material_ids = []
        self.smooth_faces = []

    def face(self, vertices, material, smooth=False):
        self.faces.append(tuple(vertices))
        self.material_ids.append(material)
        self.smooth_faces.append(smooth)

    def box(self, center, size, material):
        cx, cy, cz = center
        sx, sy, sz = (value * 0.5 for value in size)
        offset = len(self.vertices)
        self.vertices.extend((
            (cx - sx, cy - sy, cz - sz), (cx + sx, cy - sy, cz - sz),
            (cx + sx, cy + sy, cz - sz), (cx - sx, cy + sy, cz - sz),
            (cx - sx, cy - sy, cz + sz), (cx + sx, cy - sy, cz + sz),
            (cx + sx, cy + sy, cz + sz), (cx - sx, cy + sy, cz + sz),
        ))
        for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.face(tuple(offset + index for index in face), material)

    def ellipsoid(self, center, scale, material, rings=12, segments=20):
        cx, cy, cz = center
        sx, sy, sz = scale
        offset = len(self.vertices)
        for ring in range(rings + 1):
            phi = math.pi * ring / rings
            for segment in range(segments):
                theta = math.tau * segment / segments
                self.vertices.append((
                    cx + sx * math.sin(phi) * math.cos(theta),
                    cy + sy * math.sin(phi) * math.sin(theta),
                    cz + sz * math.cos(phi),
                ))
        for ring in range(rings):
            for segment in range(segments):
                a = offset + ring * segments + segment
                b = offset + ring * segments + (segment + 1) % segments
                c = offset + (ring + 1) * segments + (segment + 1) % segments
                d = offset + (ring + 1) * segments + segment
                self.face((a, b, c, d), material, smooth=True)

    def lathe_x(self, center_y, center_z, stations, material, segments=24, cap_material=None):
        offset = len(self.vertices)
        for x, radius_y, radius_z in stations:
            for segment in range(segments):
                angle = math.tau * segment / segments
                self.vertices.append((
                    x,
                    center_y + math.cos(angle) * radius_y,
                    center_z + math.sin(angle) * radius_z,
                ))
        for ring in range(len(stations) - 1):
            for segment in range(segments):
                a = offset + ring * segments + segment
                b = offset + ring * segments + (segment + 1) % segments
                c = offset + (ring + 1) * segments + (segment + 1) % segments
                d = offset + (ring + 1) * segments + segment
                self.face((a, b, c, d), material, smooth=True)
        if cap_material is not None:
            for ring in (0, len(stations) - 1):
                center = len(self.vertices)
                x, _, _ = stations[ring]
                self.vertices.append((x, center_y, center_z))
                start = offset + ring * segments
                for segment in range(segments):
                    a = start + segment
                    b = start + (segment + 1) % segments
                    self.face((center, b, a) if ring == 0 else (center, a, b), cap_material)

    def wheel(self, center, radius, width, rubber_material, hub_material, segments=20):
        cx, cy, cz = center
        offset = len(self.vertices)
        # A beveled tire section, revolved around the vehicle's lateral Y axis.
        profile = [(-width * 0.46, radius * 0.78), (-width * 0.50, radius * 0.9),
                   (-width * 0.40, radius), (width * 0.40, radius),
                   (width * 0.50, radius * 0.9), (width * 0.46, radius * 0.78)]
        for lateral, radial in profile:
            for segment in range(segments):
                angle = math.tau * segment / segments
                self.vertices.append((cx + math.cos(angle) * radial,
                    cy + lateral, cz + math.sin(angle) * radial))
        for ring in range(len(profile) - 1):
            for segment in range(segments):
                a = offset + ring * segments + segment
                b = offset + ring * segments + (segment + 1) % segments
                c = offset + (ring + 1) * segments + (segment + 1) % segments
                d = offset + (ring + 1) * segments + segment
                self.face((a, b, c, d), rubber_material, smooth=True)
        # Inner metallic hub on both outward-facing sides.
        for side in (-1.0, 1.0):
            start_y = cy + side * width * 0.49
            center_index = len(self.vertices)
            self.vertices.append((cx, start_y, cz))
            ring_start = offset + (0 if side < 0 else len(profile) - 1) * segments
            for segment in range(segments):
                a = ring_start + segment
                b = ring_start + (segment + 1) % segments
                self.face((center_index, b, a) if side < 0 else (center_index, a, b), hub_material)


def make_material(name, color, metallic=0.15, roughness=0.42):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    return material


def create_fuel_truck():
    materials = [
        make_material('FuelTruckBodySafetyRed', (0.55, 0.11, 0.035), 0.18),
        make_material('FuelTankPearlAluminum', (0.78, 0.82, 0.80), 0.58, 0.26),
        make_material('FuelTruckGlassDeepBlue', (0.018, 0.075, 0.105), 0.35, 0.18),
        make_material('FuelTruckRubber', (0.012, 0.015, 0.018), 0.0, 0.72),
        make_material('FuelTruckMetalGraphite', (0.10, 0.13, 0.14), 0.65, 0.32),
        make_material('FuelTruckSafetyAmber', (0.98, 0.43, 0.035), 0.12, 0.34),
    ]
    body, tank, glass, rubber, metal, amber = range(6)
    mesh = MeshBuilder(materials)
    # Vehicle +X is forward; local Z=-0.85 m is the tire contact plane.
    mesh.box((-0.35, 0.0, -0.27), (6.0, 2.15, 0.46), metal)
    mesh.box((-0.35, 0.0, -0.02), (5.55, 1.9, 0.22), body)
    mesh.lathe_x(0.0, 0.68, [(-2.55, 0.10, 0.12), (-2.35, 0.73, 0.70),
        (-2.05, 0.91, 0.88), (1.05, 0.91, 0.88), (1.34, 0.78, 0.78),
        (1.52, 0.18, 0.20)], tank, cap_material=metal)
    for x in (-1.9, 0.9):
        mesh.lathe_x(0.0, 0.68, [(x - 0.10, 0.93, 0.90), (x + 0.10, 0.93, 0.90)], amber, segments=24)
    # Cab with front windshield, dark side glass and amber roof beacons.
    mesh.box((2.0, 0.0, 0.32), (1.72, 2.0, 1.25), body)
    mesh.box((2.58, 0.0, 0.55), (0.12, 1.54, 0.69), glass)
    for sign in (-1.0, 1.0):
        mesh.box((1.95, sign * 1.015, 0.52), (0.88, 0.07, 0.66), glass)
        mesh.box((2.0, sign * 1.04, -0.02), (0.72, 0.09, 0.07), amber)
    mesh.box((1.96, 0.0, 1.02), (0.30, 0.38, 0.10), amber)
    mesh.box((2.89, 0.0, -0.22), (0.12, 1.55, 0.24), metal)
    # Three axles per side; tires and hubs remain part of the one moving mesh.
    for x in (-2.05, -0.18, 1.62):
        for y in (-1.10, 1.10):
            mesh.wheel((x, y, -0.43), 0.42, 0.30, rubber, metal)
    # A hose reel and delivery line on the driver's side add operational detail.
    mesh.ellipsoid((-2.15, -1.01, 0.28), (0.28, 0.16, 0.31), metal, rings=8, segments=14)
    mesh.lathe_x(-1.02, 0.28, [(-2.22, 0.18, 0.18), (-2.10, 0.18, 0.18)], amber, segments=16)
    return mesh


def create_baggage_tractor():
    materials = [
        make_material('BaggageTractorBlue', (0.015, 0.17, 0.30), 0.16),
        make_material('BaggageTractorGlass', (0.018, 0.075, 0.105), 0.32, 0.18),
        make_material('BaggageRubber', (0.012, 0.015, 0.018), 0.0, 0.74),
        make_material('BaggageMetal', (0.17, 0.21, 0.22), 0.65, 0.34),
        make_material('BaggageCartLuggage', (0.88, 0.35, 0.025), 0.06, 0.48),
        make_material('BaggageSafetyYellow', (0.95, 0.65, 0.06), 0.1, 0.4),
    ]
    body, glass, rubber, metal, cargo, safety = range(6)
    mesh = MeshBuilder(materials)
    # Tractor faces +X; twin luggage dollies trail behind on a low hitch.
    mesh.box((0.20, 0.0, -0.29), (2.15, 1.28, 0.42), metal)
    mesh.box((0.52, 0.0, 0.22), (1.22, 1.34, 0.96), body)
    mesh.box((0.96, 0.0, 0.43), (0.10, 1.08, 0.48), glass)
    for sign in (-1.0, 1.0):
        mesh.box((0.43, sign * 0.69, 0.40), (0.72, 0.07, 0.55), glass)
        mesh.box((1.16, sign * 0.63, -0.12), (0.16, 0.08, 0.11), safety)
    mesh.box((1.31, 0.0, -0.31), (0.46, 0.10, 0.10), metal)
    mesh.box((1.34, 0.0, 0.02), (0.12, 1.05, 0.27), metal)
    for side in (-1.0, 1.0):
        mesh.ellipsoid((1.42, side * 0.43, 0.24), (0.10, 0.16, 0.10), safety, rings=7, segments=12)
    for x in (-0.45, 0.85):
        for y in (-0.66, 0.66):
            mesh.wheel((x, y, -0.56), 0.29, 0.23, rubber, metal)
    # Low open dollies with perimeter rails and individual rounded-looking
    # luggage cases read as baggage equipment rather than opaque cargo cubes.
    for dolly_index, center_x in enumerate((-1.35, -3.05)):
        mesh.box((center_x, 0.0, -0.48), (1.48, 1.10, 0.18), metal)
        mesh.box((center_x, 0.0, -0.18), (1.30, 0.98, 0.10), metal)
        for side in (-1.0, 1.0):
            mesh.box((center_x, side * 0.48, 0.08), (1.30, 0.075, 0.52), safety)
        for end in (-1.0, 1.0):
            mesh.box((center_x + end * 0.61, 0.0, 0.08), (0.075, 0.92, 0.52), safety)
        luggage_material = cargo if dolly_index == 0 else body
        mesh.box((center_x - 0.27, -0.20, 0.03), (0.46, 0.38, 0.43), luggage_material)
        mesh.box((center_x + 0.22, 0.18, 0.03), (0.51, 0.40, 0.38), cargo)
        mesh.box((center_x - 0.01, 0.03, 0.42), (0.39, 0.35, 0.25), safety)
        mesh.box((center_x - 0.27, -0.20, 0.27), (0.24, 0.045, 0.055), metal)
        mesh.box((center_x + 0.22, 0.18, 0.25), (0.26, 0.045, 0.055), metal)
    for x in (-1.75, -2.55, -3.45):
        for y in (-0.62, 0.62):
            mesh.wheel((x, y, -0.63), 0.22, 0.18, rubber, metal)
    # Dolly crossbars and reflectors keep the train legible at overview scale.
    for x in (-0.62, -2.03, -3.73):
        mesh.box((x, 0.0, -0.20), (0.13, 1.15, 0.12), safety)
    return mesh


def create_object(name, builder):
    data = bpy.data.meshes.new(name + 'Mesh')
    data.from_pydata(builder.vertices, [], builder.faces)
    data.update()
    for material in builder.materials:
        data.materials.append(material)
    for polygon, material_id, smooth in zip(data.polygons, builder.material_ids, builder.smooth_faces):
        polygon.material_index = material_id
        polygon.use_smooth = smooth
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    bevel = obj.modifiers.new('ManufacturedEdgeRadius', 'BEVEL')
    bevel.width = 0.055
    bevel.segments = 2
    bevel.limit_method = 'ANGLE'
    bevel.angle_limit = math.radians(45.0)
    normals = obj.modifiers.new('WeightedHardSurfaceNormals', 'WEIGHTED_NORMAL')
    normals.keep_sharp = True
    return obj


def export_fbx(obj, path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, global_scale=1.0,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
        bake_space_transform=False, use_mesh_modifiers=True, add_leaf_bones=False,
        path_mode='AUTO', embed_textures=False, use_custom_props=False)
    print('GOAL52_SERVICE_VEHICLE_EXPORT', path, 'vertices', len(obj.data.vertices),
        'faces', len(obj.data.polygons), 'materials', len(obj.data.materials))


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) != 2:
        raise SystemExit('Usage: blender --background --python create_ground_service_vehicles.py -- <output-dir> <preview.png>')
    output = Path(args[0]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    fuel = create_object('SM_FuelServiceTruck', create_fuel_truck())
    baggage = create_object('SM_BaggageTractor', create_baggage_tractor())
    export_fbx(fuel, output / 'SM_FuelServiceTruck.fbx')
    export_fbx(baggage, output / 'SM_BaggageTractor.fbx')
    preview = Path(args[1]).resolve()
    baggage.location.y = 5.5
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    bpy.ops.object.select_all(action='DESELECT')
    fuel.select_set(True)
    baggage.select_set(True)
    bpy.context.view_layer.objects.active = fuel
    bpy.ops.object.camera_add(location=(9.0, -14.0, 8.0))
    camera = bpy.context.object
    direction = Vector((0.0, 2.5, 0.0)) - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 50
    scene.camera = camera
    bpy.ops.object.light_add(type='AREA', location=(1.0, -4.0, 10.0))
    light = bpy.context.object
    light.data.energy = 1800
    light.data.shape = 'DISK'
    light.data.size = 8
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(preview)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
