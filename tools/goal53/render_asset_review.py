import bpy
import sys
from mathutils import Vector
from pathlib import Path
arguments = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if len(arguments) != 2:
    raise SystemExit('Usage: blender -b --python render_asset_review.py -- <source.glb|fbx|stl> <review.png>')
src = Path(arguments[0]).resolve()
out = Path(arguments[1]).resolve()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
if src.suffix.lower() == '.glb':
    bpy.ops.import_scene.gltf(filepath=str(src))
elif src.suffix.lower() == '.stl':
    bpy.ops.wm.stl_import(filepath=str(src))
elif src.suffix.lower() == '.fbx':
    bpy.ops.import_scene.fbx(filepath=str(src))
else:
    raise SystemExit(f'Unsupported review source format: {src.suffix}')
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
c=(lo+hi)/2; size=max(hi-lo)
def aim(obj, target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
cam_data=bpy.data.cameras.new('ReviewCamera'); cam=bpy.data.objects.new('ReviewCamera',cam_data); bpy.context.collection.objects.link(cam)
cam.location=c+Vector((size*1.45,-size*1.8,size*1.15)); aim(cam,c); cam_data.lens=52; bpy.context.scene.camera=cam
for name, loc, power, scale in [('Key',c+Vector((size*0.8,-size*1.0,size*2.0)),6000,size*1.5),('Fill',c+Vector((-size*1.6,-size*0.4,size*0.8)),3000,size*1.2),('Rim',c+Vector((size*0.2,size*1.4,size*1.5)),5000,size*1.0)]:
 d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.shape='DISK'; d.size=scale; o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o); o.location=loc; aim(o,c)
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16
scene.render.resolution_x=1280; scene.render.resolution_y=800; scene.render.resolution_percentage=100
scene.world.color=(0.12,0.14,0.18); scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(out); scene.camera.data.dof.use_dof=False
bpy.ops.render.render(write_still=True)
print('BOUNDS_M', tuple(round(v,3) for v in hi-lo), 'MESHES',len(meshes),'TRIS',sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons))
