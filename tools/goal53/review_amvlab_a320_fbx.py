import bpy, sys
from pathlib import Path
from mathutils import Vector
p=sys.argv[-2]; output=sys.argv[-1]
bpy.ops.import_scene.fbx(filepath=p, use_image_search=True)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: raise RuntimeError('No mesh in converted FBX')
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)));hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)));dims=hi-lo
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.object.join();aircraft=bpy.context.view_layer.objects.active
bpy.ops.mesh.primitive_plane_add(size=130,location=(0,0,-0.15));ground=bpy.context.object
mat=bpy.data.materials.new('Neutral Ground');mat.diffuse_color=(.24,.26,.27,1);ground.data.materials.append(mat)
bpy.ops.object.camera_add(location=(65,-58,28));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=62
cam.rotation_euler=(Vector((0,0,5))-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.camera=cam
for loc,power,size in [((25,-20,55),5500,24),((-30,-5,28),3000,18),((0,40,26),2600,22)]:
 bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.rotation_euler=(Vector((0,0,5))-l.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=output;scene.view_settings.view_transform='AgX'
bpy.ops.render.render(write_still=True)
print('GOAL53_COMPOSITE_FBX_REVIEW','dimensions',list(dims),'materials',len(aircraft.data.materials),'meshparts',len(meshes))
