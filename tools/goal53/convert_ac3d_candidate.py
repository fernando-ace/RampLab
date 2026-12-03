"""Convert an AC3D poly model into a textured glTF for visual review."""
import bpy
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1 :]
if len(args) < 3:
    raise SystemExit("Usage: blender -b --python convert_ac3d_candidate.py -- <model.ac> <texture.png> <out.glb|out.fbx> [--center-ground-origin] [--include-object-prefix PREFIX] [--texture-map-xml file.xml]")
source, texture_path, output = map(lambda value: Path(value).resolve(), args[:3])
texture_map_xml = None
if "--texture-map-xml" in args[3:]:
    map_index = args.index("--texture-map-xml", 3)
    texture_map_xml = Path(args[map_index + 1]).resolve()
include_object_prefix = None
if "--include-object-prefix" in args[3:]:
    prefix_index = args.index("--include-object-prefix", 3)
    include_object_prefix = args[prefix_index + 1]
center_ground_origin = "--center-ground-origin" in args[3:]
if "rotate-x-90" in args[3:] or "rotate-x-minus-90" in args[3:]:
    raise SystemExit("Legacy rotate-x options are not supported; the GLB round-trip handles FBX axes")
texture_overrides = {}
if texture_map_xml is not None:
    for animation in ET.parse(texture_map_xml).iter("animation"):
        if animation.findtext("type") != "material":
            continue
        texture_name = animation.findtext("texture")
        if texture_name:
            for object_name in animation.findall("object-name"):
                if object_name.text:
                    texture_overrides[object_name.text] = texture_name
lines = source.read_text(encoding="utf-8", errors="replace").splitlines()

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
materials = []
material_re = re.compile(r'^MATERIAL\s+"([^"]+)"\s+rgb\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+).*?trans\s+([-+\deE.]+)')
for line in lines:
    match = material_re.match(line)
    if not match:
        if line.startswith("OBJECT world"):
            break
        continue
    name, red, green, blue, alpha = match.groups()
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (float(red), float(green), float(blue), 1.0 - float(alpha))
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = 0.62
    if name.lower() == "windows":
        shader.inputs["Metallic"].default_value = 0.05
        shader.inputs["Roughness"].default_value = 0.2
        shader.inputs["Alpha"].default_value = 0.62
        mat.surface_render_method = "DITHERED"
    materials.append(mat)

texture_cache = {}
material_cache = {}

def textured_material(base, texture_name):
    key = (base.name, texture_name or "")
    if key in material_cache:
        return material_cache[key]
    mat = base.copy()
    if texture_name and base.name.lower() != "windows":
        candidate = source.parent / texture_name
        image_path = candidate if candidate.is_file() else texture_path
        if image_path not in texture_cache:
            texture_cache[image_path] = bpy.data.images.load(str(image_path), check_existing=True)
        image_node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        image_node.image = texture_cache[image_path]
        mat.node_tree.links.new(image_node.outputs["Color"], mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    material_cache[key] = mat
    return mat

index = 0
while index < len(lines):
    if lines[index].strip() != "OBJECT poly":
        index += 1
        continue
    index += 1
    name = "AC3D mesh"
    texture_name = None
    while index < len(lines) and not lines[index].startswith("numvert "):
        line = lines[index]
        if line.startswith("name "):
            name = line.split('"', 2)[1]
        elif line.startswith("texture "):
            texture_name = line.split('"', 2)[1]
        index += 1
    texture_name = texture_overrides.get(name, texture_name)
    if index >= len(lines):
        raise ValueError(f"{name}: missing numvert")
    vertex_count = int(lines[index].split()[1]); index += 1
    vertices = [tuple(map(float, lines[index + offset].split()[:3])) for offset in range(vertex_count)]
    index += vertex_count
    if not lines[index].startswith("numsurf "):
        raise ValueError(f"{name}: missing numsurf")
    surface_count = int(lines[index].split()[1]); index += 1
    faces, face_materials, face_uvs = [], [], []
    for _ in range(surface_count):
        while index < len(lines) and not lines[index].startswith("SURF "):
            index += 1
        index += 1
        material_index = 0
        while index < len(lines) and not lines[index].startswith("refs "):
            if lines[index].startswith("mat "):
                material_index = int(lines[index].split()[1])
            index += 1
        reference_count = int(lines[index].split()[1]); index += 1
        refs = []
        for _ in range(reference_count):
            values = lines[index].split(); index += 1
            refs.append((int(values[0]), (float(values[1]), float(values[2]))))
        for corner in range(1, len(refs) - 1):
            tri = (refs[0], refs[corner], refs[corner + 1])
            faces.append(tuple(entry[0] for entry in tri))
            face_uvs.append(tuple(entry[1] for entry in tri))
            face_materials.append(material_index)
    if include_object_prefix and not name.startswith(include_object_prefix):
        while index < len(lines) and not lines[index].startswith("OBJECT "):
            index += 1
        continue
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.clear()
    for mat in materials:
        mesh.materials.append(textured_material(mat, texture_name))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for poly, material_index in zip(mesh.polygons, face_materials):
        poly.material_index = min(material_index, max(0, len(materials) - 1))
    if texture_name and mesh.loops:
        uv_layer = mesh.uv_layers.new(name="UVMap")
        loop_index = 0
        for face_uv in face_uvs:
            for uv in face_uv:
                uv_layer.data[loop_index].uv = uv
                loop_index += 1
    print(f"Imported {name}: vertices={len(vertices)} triangles={len(faces)} texture={texture_name}")
    while index < len(lines) and not lines[index].startswith("OBJECT "):
        index += 1

bpy.context.scene.render.engine = "BLENDER_EEVEE"
if output.suffix.lower() == ".fbx":
    # Round-trip through glTF so Blender applies the source axis metadata
    # before FBX export; Unreal still needs a viewer-side orientation adapter.
    stage_glb = output.with_suffix(".stage.glb")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.export_scene.gltf(
        filepath=str(stage_glb), export_format="GLB", export_image_format="AUTO", export_yup=False
    )
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(stage_glb))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    active_mesh = bpy.context.view_layer.objects.active
    if center_ground_origin:
        corners = [active_mesh.matrix_world @ Vector(corner) for corner in active_mesh.bound_box]
        center_x = (min(point.x for point in corners) + max(point.x for point in corners)) * 0.5
        center_y = (min(point.y for point in corners) + max(point.y for point in corners)) * 0.5
        ground_z = min(point.z for point in corners)
        bpy.context.scene.cursor.location = (center_x, center_y, ground_z)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        active_mesh.location = (0.0, 0.0, 0.0)
        print(f"CENTER_GROUND_ORIGIN center=({center_x:.6f},{center_y:.6f},{ground_z:.6f})")
    active_mesh.name = "SM_AC3DStaticCandidate"
    bpy.ops.export_scene.fbx(
        filepath=str(output),
        use_selection=True,
        object_types={"MESH"},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        # Export in the FBX orientation expected by Unreal. The old Z-up/Y-forward
        # pair left the AC3D-derived trucks on their sides after UE import.
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        path_mode="COPY",
        embed_textures=True,
    )
    stage_glb.unlink(missing_ok=True)
    print(f"FBX={output} triangles={sum(len(p.vertices) - 2 for p in bpy.context.view_layer.objects.active.data.polygons)}")
elif output.suffix.lower() == ".glb":
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB", export_image_format="AUTO", export_yup=False)
    print(f"GLB={output}")
else:
    raise SystemExit(f"Unsupported output format: {output.suffix}")
