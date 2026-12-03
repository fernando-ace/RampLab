from pathlib import Path
import bpy, json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Intermediate/goal53-static-fbx'
OUT.mkdir(parents=True,exist_ok=True)
SOURCES=[
 ROOT/'tools/goal53/assets/airport-ground-ops-cc0/baggage-tug.glb',
 ROOT/'tools/goal53/assets/airport-ground-ops-cc0/baggage-cart.glb',
]
for source in SOURCES:
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=str(source))
 meshes=[obj for obj in bpy.context.scene.objects if obj.type=='MESH']
 if not meshes: raise RuntimeError(f'No mesh objects in {source}')
 bpy.ops.object.select_all(action='DESELECT')
 for obj in meshes: obj.select_set(True)
 bpy.context.view_layer.objects.active=meshes[0]
 bpy.ops.object.join(); obj=bpy.context.view_layer.objects.active
 obj.name='airport_ops_'+source.stem.replace('-','_')
 out=OUT/f"airport-ops-{source.stem}.fbx"
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 bpy.ops.export_scene.fbx(filepath=str(out),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_tspace=True,add_leaf_bones=False,path_mode='COPY',embed_textures=False)
 bpy.context.view_layer.update()
 corners=[obj.matrix_world@Vector(c) for c in obj.bound_box]
 dims=[max(p[i] for p in corners)-min(p[i] for p in corners) for i in range(3)]
 print('GOAL53_AIRPORT_OPS_STATIC_FBX',json.dumps({'source':str(source.relative_to(ROOT)),'output':str(out.relative_to(ROOT)),'bytes':out.stat().st_size,'meshes_joined':len(meshes),'materials':len(obj.data.materials),'dimensions_blender_m':[round(v,6) for v in dims]}))
