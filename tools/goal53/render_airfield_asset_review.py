import bpy, json, math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
assets=sorted((ROOT/'tools/goal53/assets/3dassets-airfield').glob('*.glb'))
out=ROOT/'evidence/goal53/candidates/3dassets-airfield-review.png'
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
rows=[]
for i,path in enumerate(assets):
 before=set(bpy.context.scene.objects)
 bpy.ops.import_scene.gltf(filepath=str(path))
 new=[o for o in bpy.context.scene.objects if o not in before and o.type=='MESH']
 if not new: print('EMPTY',path.name); continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in new:o.select_set(True)
 bpy.context.view_layer.objects.active=new[0]
 bpy.ops.object.join(); obj=bpy.context.view_layer.objects.active
 bpy.context.view_layer.update()
 corners=[obj.matrix_world@Vector(c) for c in obj.bound_box]
 mn=Vector(tuple(min(v[j] for v in corners) for j in range(3))); mx=Vector(tuple(max(v[j] for v in corners) for j in range(3)))
 dims=mx-mn; center=(mx+mn)*.5
 obj.location -= center
 scale=2.5/max(dims)
 obj.scale=(scale,scale,scale)
 col=i%4; row=i//4
 obj.location.x += (col-1.5)*4.2; obj.location.y += (1-row)*4.0
 obj.name=path.stem
 rows.append({'file':path.name,'dims_blender_units':[round(x,3) for x in dims],'triangles':sum(len(p.vertices)-2 for p in obj.data.polygons),'materials':len(obj.data.materials)})
 # Label object
 cu=bpy.data.curves.new('label','FONT'); cu.body=path.stem.replace('-',' '); cu.size=.22; cu.align_x='CENTER'
 ob=bpy.data.objects.new('label',cu); bpy.context.collection.objects.link(ob); ob.location=(obj.location.x,obj.location.y-1.75,0); ob.rotation_euler=(0,0,0)
 # default font lies in XY plane, camera above
floor_mat=bpy.data.materials.new('ReviewFloor'); floor_mat.diffuse_color=(.055,.075,.10,1)
bpy.ops.mesh.primitive_plane_add(size=24, location=(0,0,-1.3)); floor=bpy.context.object; floor.data.materials.append(floor_mat)
# Camera looking down at assembled 4 x 3 tiles
bpy.ops.object.camera_add(location=(0,-13,16)); cam=bpy.context.object
cam.rotation_euler=(math.radians(38),0,0)
# point camera toward center
cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'; cam.data.ortho_scale=18; bpy.context.scene.camera=cam
for loc,power,size in [((-4,-6,12),2600,9),((6,4,9),1800,8)]:
 bpy.ops.object.light_add(type='AREA', location=loc); l=bpy.context.object; l.data.energy=power; l.data.shape='DISK'; l.data.size=size; l.rotation_euler=(Vector((0,0,0))-l.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene; scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=32
scene.render.resolution_x=1920; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(out)
scene.world.color=(.22,.22,.22); bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'evidence/goal53/candidates/3dassets-airfield-review.blend'))
bpy.ops.render.render(write_still=True)
print('ASSET_REVIEW',json.dumps(rows)); print('RENDERED',out)
