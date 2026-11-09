"""Build a static logo-free A320 presentation mesh with CC0 landing gear."""
from __future__ import annotations
import json
import math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
AMV=ROOT/'tools/goal53/assets/amvlab-aircraft-models/A320_nologo.glb'
CC0=ROOT/'tools/goal53/assets/3dassets-narrow-body-twinjet-airliner.glb'
OUT=ROOT/'Intermediate/goal53-static-fbx/amvlab-a320-with-cc0-gear.fbx'
OUT.parent.mkdir(parents=True,exist_ok=True)
if not AMV.is_file() or not CC0.is_file(): raise FileNotFoundError('A320 or CC0 gear source missing')
for obj in list(bpy.data.objects): bpy.data.objects.remove(obj,do_unlink=True)
# Import and detach only the three undercarriage groups from the detailed CC0 aircraft.
bpy.ops.import_scene.gltf(filepath=str(CC0))
gear=[]
for obj in list(bpy.context.scene.objects):
    if obj.type=='MESH' and obj.name.startswith(('gear-main-right/','gear-main-left/','gear-nose/')):
        world=obj.matrix_world.copy()
        obj.parent=None
        obj.matrix_world=world
        gear.append(obj)
if len(gear)!=9: raise RuntimeError(f'Expected nine detailed gear meshes, found {len(gear)}')
for obj in list(bpy.context.scene.objects):
    if obj not in gear: bpy.data.objects.remove(obj,do_unlink=True)
# Import the no-logo CC-BY A320 body; discard the publisher's stray helper cube.
bpy.ops.import_scene.gltf(filepath=str(AMV))
planes=[o for o in bpy.context.scene.objects if o.type=='MESH' and 'airplane' in o.name.lower()]
if len(planes)!=1: raise RuntimeError(f'Expected one A320 airframe mesh, found {[o.name for o in planes]}')
airframe=planes[0]
# Unreal Interchange needs an explicit texture payload; material images in the
# source GLB are embedded but have no filesystem path until exported here.
texture_dir=OUT.parent/'amvlab-a320-textures'
texture_dir.mkdir(parents=True,exist_ok=True)
for image in bpy.data.images:
    if image.source!='FILE' or image.size[0]==0 or image.size[1]==0: continue
    texture_path=texture_dir/(image.name.replace('\\','_')+'.png')
    image.filepath=str(texture_path)
    image.file_format='PNG'
    image.save()
    if not texture_path.is_file() or texture_path.stat().st_size==0:
        raise RuntimeError(f'Could not extract embedded source texture {image.name}')
    print('GOAL53_A320_TEXTURE_EXTRACTED',json.dumps({'name':image.name,'path':str(texture_path),'bytes':texture_path.stat().st_size}))
for obj in list(bpy.context.scene.objects):
    if obj.type=='MESH' and obj is not airframe and obj not in gear: bpy.data.objects.remove(obj,do_unlink=True)
# Convert A320's X-long body to the existing Y-long, nose-negative convention.
bpy.context.view_layer.update()
points=[airframe.matrix_world@Vector(c) for c in airframe.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
center=(lo+hi)*0.5
rot=Matrix.Rotation(-math.pi/2,4,'Z')
airframe.matrix_world=Matrix.Translation(center)@rot@Matrix.Translation(-center)@airframe.matrix_world
bpy.context.view_layer.update()
points=[airframe.matrix_world@Vector(c) for c in airframe.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
# Center in plan and leave 1.8 m for the transferred nose/main gear beneath the body.
move=Vector((-((lo.x+hi.x)*0.5),-((lo.y+hi.y)*0.5),1.8-lo.z))
airframe.matrix_world=Matrix.Translation(move)@airframe.matrix_world
# Preserve all world positions as joined mesh geometry, including original source materials.
for obj in [*gear,airframe]:
    world=obj.matrix_world.copy()
    obj.data.transform(world)
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
# Join only the nine CC0 gear meshes and A320 body into one static-mesh FBX.
bpy.ops.object.select_all(action='DESELECT')
for obj in [*gear,airframe]: obj.select_set(True)
bpy.context.view_layer.objects.active=airframe
bpy.ops.object.join()
mesh=bpy.context.view_layer.objects.active
mesh.name='SM_AmvlabA320WithCC0Gear'
for poly in mesh.data.polygons: poly.use_smooth=True
bpy.ops.export_scene.fbx(filepath=str(OUT),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_tspace=True,add_leaf_bones=False,path_mode='COPY',embed_textures=True)
if not OUT.is_file() or OUT.stat().st_size==0: raise RuntimeError('FBX export failed')
bpy.context.view_layer.update()
points=[mesh.matrix_world@Vector(c) for c in mesh.bound_box]
dims=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
print('GOAL53_AMV_A320_COMPOSITE_EXPORTED',json.dumps({'fbx':str(OUT),'bytes':OUT.stat().st_size,'mesh_objects_joined':10,'materials':len(mesh.data.materials),'dimensions_blender_m':[round(v,4) for v in dims],'modifications':['removed stray 2m helper cube','rotated and grounded A320 static mesh','added nose and main landing gear from the existing CC0 3DAssets.dev airliner']}))
