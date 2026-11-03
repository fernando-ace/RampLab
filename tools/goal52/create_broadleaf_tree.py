"""Generate a reusable, project-owned broadleaf tree mesh for the synthetic airport."""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


class TreeMeshBuilder:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.material_ids = []

    def face(self, vertices, material):
        self.faces.append(tuple(vertices))
        self.material_ids.append(material)

    def ellipsoid(self, center, scale, material, seed, rings=10, segments=14):
        vertices = []
        rng = random.Random(seed)
        phase = rng.random() * math.tau
        for ring in range(rings + 1):
            phi = math.pi * ring / rings
            for segment in range(segments):
                theta = math.tau * segment / segments
                radial = 1.0 + 0.055 * math.sin(theta * 3 + phase) * math.sin(phi)
                radial += 0.035 * math.sin(phi * 5 + phase * 1.7)
                vertices.append((
                    center[0] + scale[0] * math.sin(phi) * math.cos(theta) * radial,
                    center[1] + scale[1] * math.sin(phi) * math.sin(theta) * radial,
                    center[2] + scale[2] * math.cos(phi) * radial,
                ))
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        for ring in range(rings):
            for segment in range(segments):
                a = offset + ring * segments + segment
                b = offset + ring * segments + (segment + 1) % segments
                c = b + segments
                d = a + segments
                self.face((a, b, c, d), material)

    def tapered_branch(self, start, end, base_radius, tip_radius, material=0, segments=8, rings=7):
        start = Vector(start)
        end = Vector(end)
        axis = end - start
        direction = axis.normalized()
        reference = Vector((0, 1, 0)) if abs(direction.y) < 0.9 else Vector((1, 0, 0))
        right = direction.cross(reference).normalized()
        forward = direction.cross(right).normalized()
        offset = len(self.vertices)
        for ring in range(rings + 1):
            amount = ring / rings
            center = start.lerp(end, amount)
            radius = base_radius * (1.0 - amount) + tip_radius * amount
            bend = math.sin(amount * math.pi) * 0.04
            center += right * bend
            for segment in range(segments):
                angle = math.tau * segment / segments
                point = center + (right * math.cos(angle) + forward * math.sin(angle)) * radius
                self.vertices.append(tuple(point))
        for ring in range(rings):
            for segment in range(segments):
                a = offset + ring * segments + segment
                b = offset + ring * segments + (segment + 1) % segments
                self.face((a, b, b + segments, a + segments), material)
        self.face(tuple(offset + segment for segment in reversed(range(segments))), material)
        tip_start = offset + rings * segments
        self.face(tuple(tip_start + segment for segment in range(segments)), material)


def build_tree():
    mesh = TreeMeshBuilder()
    # A gently tapering trunk, with low roots and nine raised limbs.
    mesh.tapered_branch((0.0, 0.0, 0.0), (0.12, -0.05, 6.3), 0.44, 0.19, segments=12, rings=10)
    rng = random.Random(52052)
    for index in range(5):
        angle = math.tau * index / 5 + 0.17
        root_end = (math.cos(angle) * 0.92, math.sin(angle) * 0.92, 0.18 + rng.random() * 0.12)
        mesh.tapered_branch((0, 0, 0.65), root_end, 0.25, 0.09, segments=7, rings=4)

    branch_tips = []
    for index in range(9):
        angle = math.tau * index / 9 + 0.31
        level = 3.2 + (index % 3) * 0.88
        reach = 3.3 + rng.random() * 1.5
        tip = (math.cos(angle) * reach, math.sin(angle) * reach, level + 1.3 + rng.random() * 1.0)
        start = (math.cos(angle) * 0.18, math.sin(angle) * 0.18, level)
        mesh.tapered_branch(start, tip, 0.21 - 0.025 * (index % 3), 0.055, segments=7, rings=6)
        branch_tips.append(tip)

    # Overlapping, softly irregular leaf masses create a layered crown silhouette.
    mesh.ellipsoid((0.0, 0.0, 9.4), (3.8, 3.65, 3.85), 1, 712, rings=12, segments=16)
    # Smaller masses overlap more deeply so the crown reads as one canopy
    # with subtle scalloping instead of a row of oversized spheres.
    for index, tip in enumerate(branch_tips):
        for subcluster in range(3):
            angle = math.atan2(tip[1], tip[0]) + (subcluster - 1) * 0.62
            radius = 2.8 + rng.random() * 1.35
            height = 7.0 + rng.random() * 4.2
            spread = 1.35 + rng.random() * 0.38
            center = (math.cos(angle) * radius, math.sin(angle) * radius, height)
            mesh.ellipsoid(center, (spread * 1.08, spread, spread * (1.1 + rng.random() * 0.22)),
                           1 if (index + subcluster) % 4 else 2,
                           1000 + index * 4 + subcluster, rings=8, segments=10)

    # A broken outer ring gives the crown an irregular edge in overhead views.
    for index in range(13):
        angle = math.tau * index / 13 + rng.uniform(-0.12, 0.12)
        radius = 3.7 + rng.random() * 1.1
        height = 8.0 + rng.random() * 4.8
        scale = 1.25 + rng.random() * 0.45
        mesh.ellipsoid((math.cos(angle) * radius, math.sin(angle) * radius, height),
                       (scale * 1.1, scale, scale * 1.2), 2 if index % 4 == 0 else 1,
                       2000 + index, rings=8, segments=10)

    materials = []
    for name, color in (
        ('Bark', (0.16, 0.075, 0.035, 1)),
        ('Foliage', (0.045, 0.15, 0.05, 1)),
    ):
        material = bpy.data.materials.new(name)
        material.diffuse_color = color
        material.use_nodes = True
        shader = material.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Roughness'].default_value = 0.82
        materials.append(material)

    objects = []
    for name, allowed_material_ids, slot_material in (
        ('SM_BroadleafTree_Bark', {0}, materials[0]),
        ('SM_BroadleafTree_Foliage', {1, 2}, materials[1]),
    ):
        remap = {}
        vertices = []
        faces = []
        for face, material_id in zip(mesh.faces, mesh.material_ids):
            if material_id not in allowed_material_ids:
                continue
            remapped_face = []
            for old_index in face:
                if old_index not in remap:
                    remap[old_index] = len(vertices)
                    vertices.append(mesh.vertices[old_index])
                remapped_face.append(remap[old_index])
            faces.append(tuple(remapped_face))
        data = bpy.data.meshes.new(name + 'Mesh')
        data.from_pydata(vertices, [], faces)
        data.update()
        data.materials.append(slot_material)
        for polygon in data.polygons:
            polygon.material_index = 0
            polygon.use_smooth = True
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        if 'Foliage' in name:
            remesh = obj.modifiers.new('FuseLeafMasses', 'REMESH')
            remesh.mode = 'VOXEL'
            remesh.voxel_size = 0.31
            remesh.use_smooth_shade = True
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=remesh.name)
            smooth = obj.modifiers.new('SoftenCanopy', 'SMOOTH')
            smooth.factor = 0.8
            smooth.iterations = 6
            bpy.ops.object.modifier_apply(modifier=smooth.name)
        objects.append(obj)
    return objects


def render_preview(objects, path):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 20
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.world.color = (0.12, 0.16, 0.12)
    bpy.ops.object.camera_add(location=(24, -31, 21))
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 26
    camera.rotation_euler = (Vector((0, 0, 7)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = camera
    for name, location, power, size in (
        ('Key', (8, -14, 24), 3200, 12),
        ('Fill', (-14, 8, 13), 1800, 10),
        ('Rim', (4, 14, 18), 2400, 8),
    ):
        bpy.ops.object.light_add(type='AREA', location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.shape = 'DISK'
        light.data.size = size
        light.rotation_euler = (Vector((0, 0, 7)) - light.location).to_track_quat('-Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) != 2:
        raise SystemExit('Usage: blender --background --python create_broadleaf_tree.py -- <output.fbx> <preview.png>')
    output, preview = Path(args[0]).resolve(), Path(args[1]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    preview.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    tree_parts = build_tree()
    bpy.ops.object.select_all(action='DESELECT')
    for part in tree_parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = tree_parts[0]
    bpy.ops.export_scene.fbx(filepath=str(output), use_selection=True, global_scale=1.0,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
        bake_space_transform=False, use_mesh_modifiers=True, add_leaf_bones=False,
        path_mode='AUTO', embed_textures=False, use_custom_props=False)
    render_preview(tree_parts, preview)
    print('GOAL52_TREE_EXPORT', output, 'vertices', sum(len(part.data.vertices) for part in tree_parts),
          'faces', sum(len(part.data.polygons) for part in tree_parts), 'materials', 2)


if __name__ == '__main__':
    main()
