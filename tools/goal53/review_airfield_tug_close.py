import bpy
from pathlib import Path
from mathutils import Vector
root=Path.cwd(); asset=root/'tools/goal53/assets/3dassets-aircraft-fleet-and-airfield-review/aircraft-tug.glb'; out=root/'evidence/goal53/asset-research-review/aircraft-tug-close.png'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(asset)); bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; lo=Vector(tuple(min(p[i] for p in pts) for i in range(3))); hi=Vector(tuple(max(p[i] for p in pts) for i in range(3))); center=(lo+hi)*.5; span=hi-lo
floor=bpy.data.materials.new('Neutral floor'); floor.diffuse_color=(.12,.14,.16,1); bpy.ops.mesh.primitive_plane_add(size=max(span.x,span.y)*5,location=(center.x,center.y,lo.z-.015)); bpy.context.object.data.materials.append(floor)
for loc,power,size in [(center+Vector((-span.x*2,-span.y*2,span.z*2)),2200,5),(center+Vector((span.x*2,span.y,span.z*1.5)),1500,4)]:
 bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.data.energy=power; l.data.shape='DISK'; l.data.size=size; l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=center+Vector((span.x*2,-span.y*2.3,span.z*1.7))); cam=bpy.context.object; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=max(span.x,span.y,span.z)*1.5
scene=bpy.context.scene; scene.camera=cam; scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=48; scene.render.resolution_x=1600; scene.render.resolution_y=1200; scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(out); scene.view_settings.view_transform='AgX'; bpy.ops.render.render(write_still=True)
print('ASSET_BOUNDS',tuple(round(v,3) for v in span),'TRIANGLES',sum(sum(max(0,len(p.vertices)-2) for p in o.data.polygons) for o in meshes))
