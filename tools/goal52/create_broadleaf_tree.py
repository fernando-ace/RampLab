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

    def leaf(self, center, direction, length, width, material):
        """Add a pointed, double-sided leaf card with a shallow center ridge."""
        center = Vector(center)
        axis = Vector(direction).normalized()
        reference = Vector((0.0, 0.0, 1.0)) if abs(axis.z) < 0.88 else Vector((0.0, 1.0, 0.0))
        side = axis.cross(reference).normalized()
        normal = side.cross(axis).normalized()
        half_length = length * 0.5
        half_width = width * 0.5
        front_points = (
            center - axis * half_length,
            center - axis * 0.04 - side * half_width,
            center + axis * half_length,
            center - axis * 0.04 + side * half_width,
            center - axis * 0.04 + normal * 0.003,
        )
        faces = ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))
        front_offset = len(self.vertices)
        self.vertices.extend(tuple(point) for point in front_points)
        for face in faces:
            self.face(tuple(front_offset + index for index in face), material)

        # Duplicate and offset the reverse side so its normal cannot cancel
        # the front face normal during FBX tangent generation.
        back_offset = len(self.vertices)
        back_points = tuple(point - normal * 0.006 for point in front_points)
        self.vertices.extend(tuple(point) for point in back_points)
        for face in faces:
            self.face(tuple(back_offset + index for index in reversed(face)), material)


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

    # Fine branch sprays bridge the heavy limbs to an irregular canopy of
    # individually modeled leaves instead of smoothed foliage blobs.
    for index in range(54):
        angle = rng.uniform(0.0, math.tau)
        height = rng.uniform(6.3, 10.8)
        reach = rng.uniform(1.6, 4.5)
        start = (math.cos(angle) * 0.45, math.sin(angle) * 0.45, height - 0.8)
        end = (math.cos(angle) * reach, math.sin(angle) * reach, height + rng.uniform(0.1, 1.8))
        mesh.tapered_branch(start, end, rng.uniform(0.035, 0.065), 0.012,
                            material=0, segments=5, rings=3)

    for index in range(7500):
        direction = Vector((rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0),
                            rng.gauss(0.0, 1.0))).normalized()
        radius = rng.random() ** (1.0 / 3.0)
        center = (direction.x * 4.9 * radius, direction.y * 4.6 * radius,
                  9.2 + direction.z * 4.2 * radius)
        if center[2] < 6.1:
            continue
        leaf_direction = (rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0),
                          rng.uniform(-0.8, 1.0))
        foliage = rng.choices((1, 2, 3), weights=(5, 3, 2))[0]
        mesh.leaf(center, leaf_direction, rng.uniform(0.35, 0.55),
                  rng.uniform(0.12, 0.22), foliage)

    materials = []
    for name, color in (
        ('Bark', (0.16, 0.075, 0.035, 1)),
        ('FoliageMid', (0.045, 0.17, 0.052, 1)),
        ('FoliageShadow', (0.028, 0.105, 0.036, 1)),
        ('FoliageSunlit', (0.075, 0.22, 0.065, 1)),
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
        ('SM_BroadleafTree_FoliageMid', {1}, materials[1]),
        ('SM_BroadleafTree_FoliageShadow', {2}, materials[2]),
        ('SM_BroadleafTree_FoliageSunlit', {3}, materials[3]),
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
        uv_layer = data.uv_layers.new(name='UVMap')
        for polygon in data.polygons:
            polygon.material_index = 0
            # Double-sided leaf faces must keep flat normals per polygon.
            # Smoothing across the reversed triangles cancels their normals.
            polygon.use_smooth = name == 'SM_BroadleafTree_Bark'
            if len(polygon.vertices) < 3:
                continue
            origin = data.vertices[polygon.vertices[0]].co
            tangent = (data.vertices[polygon.vertices[1]].co - origin).normalized()
            normal = polygon.normal.normalized()
            bitangent = normal.cross(tangent).normalized()
            if tangent.length_squared < 1e-8 or bitangent.length_squared < 1e-8:
                continue
            for loop_index in polygon.loop_indices:
                point = data.vertices[data.loops[loop_index].vertex_index].co - origin
                uv_layer.data[loop_index].uv = (point.dot(tangent), point.dot(bitangent))
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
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
    if len(args) not in (1, 2):
        raise SystemExit('Usage: blender --background --python create_broadleaf_tree.py -- <output.fbx> [preview.png]')
    output = Path(args[0]).resolve()
    preview = Path(args[1]).resolve() if len(args) == 2 else None
    output.parent.mkdir(parents=True, exist_ok=True)
    if preview is not None:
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
    if preview is not None:
        render_preview(tree_parts, preview)
    print('GOAL52_TREE_EXPORT', output, 'vertices', sum(len(part.data.vertices) for part in tree_parts),
          'faces', sum(len(part.data.polygons) for part in tree_parts), 'materials', len(tree_parts))


if __name__ == '__main__':
    main()
