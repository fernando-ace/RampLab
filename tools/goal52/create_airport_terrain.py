"""Generate a broad synthetic landscape around the flat operational airport."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def smoothstep(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def terrain_height(x, y):
    # Preserve a level airport and landside access corridor, then blend rolling
    # relief into the surrounding fields just beyond the runway ends and road.
    # This keeps all simulator surfaces and the terminal road on grade while
    # making the rural horizon legible from the existing low airside cameras.
    side_distance = max(abs(x) - 900.0, 0.0)
    end_distance = max(abs(y) - 1600.0, 0.0)
    landscape_distance = math.hypot(side_distance, end_distance)
    relief = smoothstep(landscape_distance / 2600.0)
    broad = math.sin(x * 0.00024 + 1.1 * math.cos(y * 0.00016))
    broad *= math.cos(y * 0.00021 + 0.7 * math.sin(x * 0.00012))
    secondary = math.sin((x + y * 0.58) * 0.00068 + 0.6)
    secondary *= math.cos((y - x * 0.34) * 0.00058)
    fine = math.sin((x - y * 0.31) * 0.00135 + 0.8) * math.cos((y + x * 0.27) * 0.0011)
    elevation = max(5.0, 82.0 + broad * 50.0 + secondary * 20.0 + fine * 8.0)
    edge_x = 1.0 - smoothstep((abs(x) / 30000.0 - 0.82) / 0.18)
    edge_y = 1.0 - smoothstep((abs(y) / 25000.0 - 0.82) / 0.18)
    return relief * elevation * edge_x * edge_y


def build_terrain():
    # 200 m sampling supports broad, rolling background hills over a 50 x 60 km
    # area while keeping the airport core and nearby tree line level.
    columns, rows = 301, 251
    min_x, max_x = -30000.0, 30000.0
    min_y, max_y = -25000.0, 25000.0
    vertices = []
    faces = []
    for row in range(rows):
        y = min_y + (max_y - min_y) * row / (rows - 1)
        for column in range(columns):
            x = min_x + (max_x - min_x) * column / (columns - 1)
            vertices.append((x, y, terrain_height(x, y)))
    for row in range(rows - 1):
        for column in range(columns - 1):
            a = row * columns + column
            b = a + 1
            d = (row + 1) * columns + column
            c = d + 1
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new('DemoAirportTerrainMesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    material_colors = (
        (0.13, 0.18, 0.07, 1.0), (0.14, 0.19, 0.075, 1.0),
        (0.15, 0.20, 0.08, 1.0), (0.16, 0.21, 0.085, 1.0),
        (0.17, 0.22, 0.09, 1.0), (0.18, 0.23, 0.095, 1.0),
        (0.16, 0.21, 0.09, 1.0), (0.14, 0.19, 0.08, 1.0),
    )
    thresholds = (10.0, 25.0, 45.0, 70.0, 100.0, 135.0, 175.0)
    for index, color in enumerate(material_colors):
        material = bpy.data.materials.new('SyntheticTurf_{}'.format(index))
        material.diffuse_color = color
        mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
        mean_height = sum(mesh.vertices[vertex].co.z for vertex in polygon.vertices) / len(polygon.vertices)
        polygon.material_index = sum(mean_height >= threshold for threshold in thresholds)
    obj = bpy.data.objects.new('SM_DemoAirportTerrain', mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def render_preview(obj, path):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 650
    scene.render.resolution_percentage = 100
    scene.world.color = (0.18, 0.22, 0.28)
    bpy.ops.object.camera_add(location=(8500, -10500, 7600))
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 14500
    camera.rotation_euler = (Vector((0, 0, 6)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = camera
    bpy.ops.object.light_add(type='AREA', location=(5000, -4000, 10000))
    light = bpy.context.object
    light.data.energy = 8000000
    light.data.shape = 'DISK'
    light.data.size = 5000
    light.rotation_euler = (Vector((0, 0, 0)) - light.location).to_track_quat('-Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) != 2:
        raise SystemExit('Usage: blender --background --python create_airport_terrain.py -- <output.fbx> <preview.png>')
    output, preview = Path(args[0]).resolve(), Path(args[1]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    preview.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    terrain = build_terrain()
    bpy.ops.object.select_all(action='DESELECT')
    terrain.select_set(True)
    bpy.context.view_layer.objects.active = terrain
    bpy.ops.export_scene.fbx(filepath=str(output), use_selection=True, global_scale=1.0,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
        bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='SMOOTH_GROUP', add_leaf_bones=False,
        path_mode='AUTO', embed_textures=False, use_custom_props=False)
    render_preview(terrain, preview)
    print('GOAL52_TERRAIN_EXPORT', output, 'vertices', len(terrain.data.vertices),
          'faces', len(terrain.data.polygons), 'extent_m', max_x_extent(terrain))


def max_x_extent(obj):
    bounds = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(round(max(v[axis] for v in bounds) - min(v[axis] for v in bounds), 2) for axis in range(3))


if __name__ == '__main__':
    main()
