"""Generate low-relief synthetic terrain outside the flat operational airport."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def smoothstep(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def terrain_height(x, y):
    # Keep all simulator-authored surfaces and the tree boundary on the same
    # level grade. Relief begins well outside the airport perimeter.
    normalized = math.sqrt((x / 1450.0) ** 2 + (y / 1300.0) ** 2)
    relief = smoothstep((normalized - 0.92) / 0.62)
    broad = math.sin(x * 0.0010 + 1.1 * math.cos(y * 0.00065))
    broad *= math.cos(y * 0.00082 + 0.7 * math.sin(x * 0.00048))
    secondary = math.sin((x + y * 0.58) * 0.0021 + 0.6)
    secondary *= math.cos((y - x * 0.34) * 0.0018)
    elevation = max(1.5, 27.0 + broad * 20.0 + secondary * 6.0)
    return relief * elevation


def build_terrain():
    columns, rows = 121, 101
    min_x, max_x = -6000.0, 6000.0
    min_y, max_y = -5000.0, 5000.0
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
    material = bpy.data.materials.new('SyntheticTurf')
    material.diffuse_color = (0.13, 0.18, 0.07, 1.0)
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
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
