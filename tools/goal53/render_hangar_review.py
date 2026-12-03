import bpy, math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'tools/goal53/assets/aircraft-hangar-innerscene-cc0.glb'
out=ROOT/'evidence/goal53/candidates/innerscene-aircraft-hangar-review.png'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(source))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('HANGAR_MESHES',len(meshes),'TRIS',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),'MATERIALS',sum(len(o.data.materials) for o in meshes))
bpy.ops.mesh.primitive_plane_add(size=180, location=(0,0,-.25))
floor=bpy.context.object; floor.name='Ground'; mat=bpy.data.materials.new('Ground'); mat.diffuse_color=(.12,.13,.14,1); floor.data.materials.append(mat)
bpy.ops.object.camera_add(location=(12,-110,44)); cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,10))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=100; bpy.context.scene.camera=cam
for loc,energy,size in [((-45,-48,80),120000,48),((50,40,55),80000,36)]:
 bpy.ops.object.light_add(type='AREA',location=loc); light=bpy.context.object;light.data.energy=energy;light.data.shape='DISK';light.data.size=size;light.rotation_euler=(Vector((0,0,8))-light.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=64;scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(out);scene.world.color=(.18,.2,.23);scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.view_settings.exposure=0;scene.view_settings.gamma=1
bpy.ops.render.render(write_still=True);print('RENDERED',out)
