"""Build a static logo-free A320 presentation mesh with CC0 landing gear."""
from __future__ import annotations
import json
import math
import os
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
AMV=ROOT/'tools/goal53/assets/amvlab-aircraft-models/A320_nologo.glb'
CC0=ROOT/'tools/goal53/assets/3dassets-narrow-body-twinjet-airliner.glb'
OUT=Path(os.environ.get('GOAL53_AMV_A320_OUTPUT',
    str(ROOT/'Intermediate/goal53-static-fbx/amvlab-a320-with-cc0-gear.fbx'))).resolve()
OUT.parent.mkdir(parents=True,exist_ok=True)
if not AMV.is_file() or not CC0.is_file(): raise FileNotFoundError('A320 or CC0 gear source missing')
# Airbus A320-200 airport-planning references: 7.590 m main-gear track and
# 12.640 m nose-to-main wheelbase. The donor gear is reused as static visual
# geometry, but its original narrow-body footprint is not assumed to match the
# AMVLab A320. Fit the donor assemblies to these public plan dimensions.
A320_MAIN_TRACK_M=7.590
A320_WHEELBASE_M=12.640
for obj in list(bpy.data.objects): bpy.data.objects.remove(obj,do_unlink=True)
# Import and detach only the three undercarriage groups from the detailed CC0 aircraft.
bpy.ops.import_scene.gltf(filepath=str(CC0))
gear=[]
for obj in list(bpy.context.scene.objects):
    if obj.type=='MESH' and obj.name.startswith((
            'gear-main-right/','gear-main-left/','gear-nose/',
            'bay-right','bay-left','bay-nose')):
        world=obj.matrix_world.copy()
        obj.parent=None
        obj.matrix_world=world
        gear.append(obj)
if len(gear)!=12: raise RuntimeError(f'Expected nine detailed gear meshes and three matching bay shells, found {len(gear)}')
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
# Center in plan and raise the airframe above the donor's ground-level gear.
move=Vector((-((lo.x+hi.x)*0.5),-((lo.y+hi.y)*0.5),1.8-lo.z))
airframe.matrix_world=Matrix.Translation(move)@airframe.matrix_world
# Fit the donor assemblies to the A320 plan footprint before bridging their
# upper strut mounts to the A320 underside. Wheels are centered from the alloy
# and tire meshes, not from a guessed object origin.
def world_bounds_center(objects):
    points=[obj.matrix_world@Vector(corner) for obj in objects for corner in obj.bound_box]
    return Vector(tuple((min(p[i] for p in points)+max(p[i] for p in points))*0.5
                        for i in range(3)))

main_groups={side:[obj for obj in gear if obj.name.startswith((
                 f'gear-main-{side}/',f'bay-{side}'))]
             for side in ('right','left')}
main_axles={side:world_bounds_center([obj for obj in group if obj.name.endswith(('/alloy','/dark'))])
            for side,group in main_groups.items()}
nose_axle=world_bounds_center([obj for obj in gear if obj.name.startswith('gear-nose/')
                               and obj.name.endswith(('/alloy','/dark'))])
target_main_y=nose_axle.y+A320_WHEELBASE_M
target_half_track=A320_MAIN_TRACK_M*0.5
fit_measurements=[]
for side,group in main_groups.items():
    sign=1.0 if side=='right' else -1.0
    axle=main_axles[side]
    delta=Vector((sign*target_half_track-axle.x,target_main_y-axle.y,0.0))
    for obj in group:
        obj.matrix_world=Matrix.Translation(delta)@obj.matrix_world
    fit_measurements.append({
        'gear':f'main-{side}',
        'source_axle_xy_m':[round(axle.x,3),round(axle.y,3)],
        'target_axle_xy_m':[round(axle.x+delta.x,3),round(axle.y+delta.y,3)],
        'translation_xy_m':[round(delta.x,3),round(delta.y,3)]})
bpy.context.view_layer.update()
fitted_axles={side:world_bounds_center([obj for obj in group
                                        if obj.name.endswith(('/alloy','/dark'))])
              for side,group in main_groups.items()}
measured_track=abs(fitted_axles['right'].x-fitted_axles['left'].x)
measured_wheelbase=((fitted_axles['right'].y+fitted_axles['left'].y)*0.5)-nose_axle.y
if abs(measured_track-A320_MAIN_TRACK_M)>0.01:
    raise RuntimeError(f'A320 main-gear track fit failed: {measured_track:.3f} m')
if abs(measured_wheelbase-A320_WHEELBASE_M)>0.01:
    raise RuntimeError(f'A320 gear wheelbase fit failed: {measured_wheelbase:.3f} m')
# The donor bay shells are flat open panels from a different airframe. Their
# horizontal orientation leaves conspicuous floating plates in the A320 view.
# Keep the fitted wheel and strut assemblies and omit those donor panels.
for obj in list(gear):
    if obj.name.startswith(('bay-right', 'bay-left', 'bay-nose')):
        gear.remove(obj)
        bpy.data.objects.remove(obj, do_unlink=True)

# The donor gear geometry is well detailed but its original aircraft has a
# lower belly than this A320. Bridge the measured gap with authored oleo struts
# so the donated wheels attach to the A320 instead of hanging below it.
bpy.context.view_layer.update()
steel=next((mat for obj in gear for mat in obj.data.materials
            if mat is not None and 'steel' in mat.name.lower()),None)
if steel is None: raise RuntimeError('Could not find donor landing-gear steel material')
inverse=airframe.matrix_world.inverted()
world_up=Vector((0.0,0.0,1.0))

def airframe_underside_z(x: float, y: float) -> float:
    origin_world=Vector((x,y,-1.0))
    origin_local=inverse@origin_world
    direction_local=(inverse.to_3x3()@world_up).normalized()
    hit, location, _normal, _face=airframe.ray_cast(origin_local,direction_local)
    if not hit: raise RuntimeError(f'No A320 underside found above gear point ({x:.3f}, {y:.3f})')
    return (airframe.matrix_world@location).z

def make_cylinder_between(name: str, start: Vector, end: Vector, radius: float, sides: int = 16) -> bpy.types.Object:
    """Create a smooth, correctly oriented steel tube between two fittings."""
    delta=end-start
    if delta.length < 0.02: raise RuntimeError(f'Unreasonably short support member: {name}')
    rotation=delta.to_track_quat('Z','Y')
    vertices=[]
    for z in (-delta.length*0.5,delta.length*0.5):
        for index in range(sides):
            angle=2.0*math.pi*index/sides
            local=Vector((radius*math.cos(angle),radius*math.sin(angle),z))
            vertices.append((rotation@local+(start+end)*0.5)[:])
    faces=[tuple(range(sides-1,-1,-1)),tuple(range(sides,2*sides))]
    for index in range(sides):
        nxt=(index+1)%sides
        faces.append((index,nxt,sides+nxt,sides+index))
    mesh=bpy.data.meshes.new(name+'Mesh')
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(steel)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    for polygon in mesh.polygons:
        if len(polygon.vertices)==4: polygon.use_smooth=True
    return obj

def make_collar(name: str, x: float, y: float, z: float, radius: float, height: float) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=height, location=(x,y,z))
    obj=bpy.context.object
    obj.name=name
    obj.data.materials.append(steel)
    for polygon in obj.data.polygons:
        if len(polygon.vertices)==4: polygon.use_smooth=True
    bevel=obj.modifiers.new('Machined edge radii','BEVEL')
    bevel.width=min(0.018,height*0.16)
    bevel.segments=2
    obj.modifiers.new('Weighted machined normals','WEIGHTED_NORMAL')
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    bpy.ops.object.modifier_apply(modifier='Weighted machined normals')
    return obj

def make_oleo_extension(name: str, x: float, y: float, lower_z: float, upper_z: float, is_nose: bool = False) -> list[bpy.types.Object]:
    """Bridge the donor gear to the A320 with telescoping oleo and drag braces.

    Dimensions are fitted to the measured underside and donor axle assembly,
    not stretched from an unrelated model.  The body-side drag brace restores
    the characteristic triangulated mechanical silhouette at apron distance.
    """
    z0=lower_z-0.08
    z1=upper_z-0.06
    gap=z1-z0
    if gap < 0.8: raise RuntimeError(f'Unexpectedly short landing-gear extension for {name}: {gap:.3f}m')
    objects=[]
    mid=z0+gap*0.56
    objects.append(make_cylinder_between(name+'_chrome_piston',Vector((x,y,z0)),Vector((x,y,mid+0.12)),0.078,20))
    objects.append(make_cylinder_between(name+'_outer_oleo_barrel',Vector((x,y,mid-0.12)),Vector((x,y,z1-0.13)),0.145,24))
    objects.append(make_collar(name+'_lower_gland',x,y,mid,0.164,0.10))
    objects.append(make_collar(name+'_upper_mount_collar',x,y,z1-0.20,0.176,0.12))
    # Main gears use the paired fore/aft drag-brace links. The nose gear's
    # folded drag brace is represented as a single triangulated A-frame pair.
    brace_z=z0+gap*0.61
    brace_offset=0.40 if not is_nose else 0.28
    root_offset=0.12 if not is_nose else 0.10
    for side in (-1.0,1.0):
        body=Vector((x,y+side*brace_offset,z1-0.10))
        knee=Vector((x,y+side*root_offset,brace_z))
        objects.append(make_cylinder_between(name+f'_drag_brace_{int(side)}',body,knee,0.052 if not is_nose else 0.042,16))
        objects.append(make_collar(name+f'_brace_pivot_{int(side)}',knee.x,knee.y,knee.z,0.075 if not is_nose else 0.060,0.095))
    # Exposed axle-side torque links: two short scissor arms on the forward
    # face of the strut, hinged at their overlap above the wheel bogie.
    torque_y=y-0.20
    torque_bottom=z0+gap*0.15
    torque_top=z0+gap*0.29
    torque_x=x+(0.13 if x>=0.0 else -0.13)
    pivot=Vector((torque_x,torque_y-0.035,(torque_bottom+torque_top)*0.5))
    torque_pairs=[
        (Vector((torque_x-0.10,torque_y,torque_bottom)),Vector((torque_x+0.10,torque_y,torque_top))),
        (Vector((torque_x+0.10,torque_y,torque_bottom)),Vector((torque_x-0.10,torque_y,torque_top))),
    ]
    for i,(a,b) in enumerate(torque_pairs):
        objects.append(make_cylinder_between(name+f'_torque_link_{i}',a,b,0.027,12))
    objects.append(make_collar(name+'_torque_link_hinge',pivot.x,pivot.y,pivot.z,0.052,0.075))
    return objects

extensions=[]
support_measurements=[]
for side in ('right','left'):
    # The donor main strut retracts far inboard on its original airframe.
    # Build the extended A320 leg over the fitted axle instead of retaining
    # that long diagonal arm. Keep the detailed donor tires and hubs.
    strut=next(obj for obj in gear if obj.name==f'gear-main-{side}/steel')
    wheel_center=fitted_axles[side]
    attach_x,attach_y=wheel_center.x,wheel_center.y
    underside=airframe_underside_z(attach_x,attach_y)
    axle_z=wheel_center.z
    gear.remove(strut)
    bpy.data.objects.remove(strut,do_unlink=True)
    # The donor has one tire per main leg. Preserve the measured track at
    # the midpoint of each paired-wheel assembly.
    wheels=[obj for obj in gear if obj.name.startswith(f'gear-main-{side}/') and obj.name.endswith(('/alloy','/dark'))]
    if len(wheels)!=2: raise RuntimeError(f'Expected tire and hub for main gear {side}')
    for obj in wheels:
        twin=obj.copy()
        twin.data=obj.data.copy()
        bpy.context.scene.collection.objects.link(twin)
        twin.name=obj.name+'_paired'
        twin.matrix_world=Matrix.Translation(Vector((0.23,0,0)))@obj.matrix_world
        obj.matrix_world=Matrix.Translation(Vector((-0.23,0,0)))@obj.matrix_world
        gear.append(twin)
    support_measurements.append({
        'gear':f'main-{side}','x_m':round(attach_x,3),'y_m':round(attach_y,3),
        'axle_m':round(axle_z,3),'airframe_underside_m':round(underside,3),
        'connector_m':round(underside-axle_z,3)})
    extensions.extend(make_oleo_extension(
        f'A320_MainGear_{side}',attach_x,attach_y,axle_z,underside))
    extensions.append(make_cylinder_between(f'A320_MainGear_{side}_axle',
        Vector((attach_x-0.55,attach_y,axle_z)),
        Vector((attach_x+0.55,attach_y,axle_z)),0.105,20))
# The donor nose wheel is a single tire. The A320 uses paired nose
# wheels. Keep the donor's detailed tire and alloy surfaces on each side
# of the centered strut and add a visual axle between them.
nose_wheels=[obj for obj in gear if obj.name in ('gear-nose/alloy','gear-nose/dark')]
if len(nose_wheels)!=2: raise RuntimeError('Expected one donor nose tire and alloy mesh')
for obj in nose_wheels:
    twin=obj.copy()
    twin.data=obj.data.copy()
    bpy.context.scene.collection.objects.link(twin)
    twin.name=obj.name+'_right'
    twin.matrix_world=Matrix.Translation(Vector((0.22,0,0)))@obj.matrix_world
    obj.matrix_world=Matrix.Translation(Vector((-0.22,0,0)))@obj.matrix_world
    gear.append(twin)
extensions.append(make_cylinder_between(
    'A320_NoseGear_paired_wheel_axle',
    Vector((nose_axle.x-0.42,nose_axle.y,nose_axle.z)),
    Vector((nose_axle.x+0.42,nose_axle.y,nose_axle.z)),0.075,20))
if 2*0.22<=0.291: raise RuntimeError('Nose wheel assemblies overlap')

nose_strut=next(obj for obj in gear if obj.name=='gear-nose/steel')
nose_points=[nose_strut.matrix_world@vertex.co for vertex in nose_strut.data.vertices]
nose_top=max(point.z for point in nose_points)
nose_top_points=[point for point in nose_points if point.z>=nose_top-0.03]
nose_x=sum(point.x for point in nose_top_points)/len(nose_top_points)
nose_y=sum(point.y for point in nose_top_points)/len(nose_top_points)
nose_underside=airframe_underside_z(nose_x,nose_y)
support_measurements.append({
    'gear':'nose','x_m':round(nose_x,3),'y_m':round(nose_y,3),
    'donor_top_m':round(nose_top,3),'airframe_underside_m':round(nose_underside,3),
    'connector_m':round(nose_underside-nose_top,3)})
extensions.extend(make_oleo_extension(
    'A320_NoseGear',nose_x,nose_y,nose_top,nose_underside,True))
print('GOAL53_A320_GEAR_ADAPTER',json.dumps({
    'extensions':[{'name':obj.name,'vertices':len(obj.data.vertices)} for obj in extensions],
    'support_measurements':support_measurements,
    'airbus_a320_plan_fit':{
        'source':'Airbus Aircraft Characteristics — Airport and Maintenance Planning, A320-200 landing-gear footprint and dimensions',
        'url':'https://www.aircraft.airbus.com/sites/g/files/jlcbta126/files/2025-07/AC_A320_20250715.pdf',
        'target_main_gear_track_m':A320_MAIN_TRACK_M,
        'measured_main_gear_track_m':round(measured_track,3),
        'target_nose_to_main_wheelbase_m':A320_WHEELBASE_M,
        'measured_nose_to_main_wheelbase_m':round(measured_wheelbase,3),
        'donor_main_axle_adjustments':fit_measurements},
    'license':'original RampLab-authored connection geometry; donor gear remains CC0; mismatched bay shells omitted'}))
# Preserve all world positions as joined mesh geometry, including original source materials.
for obj in [*gear,*extensions,airframe]:
    world=obj.matrix_world.copy()
    obj.data.transform(world)
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
# Join the CC0 gear, measured original extensions, and A320 body into one static mesh.
bpy.ops.object.select_all(action='DESELECT')
for obj in [*gear,*extensions,airframe]: obj.select_set(True)
bpy.context.view_layer.objects.active=airframe
bpy.ops.object.join()
mesh=bpy.context.view_layer.objects.active
mesh.name='LOD0_SM_AmvlabA320WithCC0Gear'
print('GOAL53_A320_MATERIAL_SLOTS',json.dumps([
    {'index':index,'name':material.name if material else None}
    for index,material in enumerate(mesh.data.materials)]))
for poly in mesh.data.polygons: poly.use_smooth=True
lod_objects=[mesh]
lod_stats=[{'lod':0,'triangles':len(mesh.data.polygons),'vertices':len(mesh.data.vertices)}]
for lod_index,ratio in ((1,0.40),(2,0.15)):
    lod=mesh.copy()
    lod.data=mesh.data.copy()
    lod.name=f'LOD{lod_index}_SM_AmvlabA320WithCC0Gear'
    mesh.users_collection[0].objects.link(lod)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=lod
    lod.select_set(True)
    modifier=lod.modifiers.new(f'Aircraft LOD{lod_index} quadric reduction','DECIMATE')
    modifier.decimate_type='COLLAPSE'
    modifier.ratio=ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    # Preserve a stable tangent basis on the reduced, multi-material aircraft.
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=0.015)
    bpy.ops.object.mode_set(mode='OBJECT')
    lod_objects.append(lod)
    lod_stats.append({'lod':lod_index,'target_ratio':ratio,
                      'triangles':len(lod.data.polygons),'vertices':len(lod.data.vertices)})
bpy.ops.object.select_all(action='DESELECT')
for lod in lod_objects: lod.select_set(True)
bpy.context.view_layer.objects.active=mesh
bpy.ops.export_scene.fbx(filepath=str(OUT),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_tspace=True,add_leaf_bones=False,path_mode='COPY',embed_textures=True)
if not OUT.is_file() or OUT.stat().st_size==0: raise RuntimeError('FBX export failed')
bpy.context.view_layer.update()
points=[mesh.matrix_world@Vector(c) for c in mesh.bound_box]
dims=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
print('GOAL53_AMV_A320_COMPOSITE_EXPORTED',json.dumps({'fbx':str(OUT),'bytes':OUT.stat().st_size,'mesh_objects_joined':len(gear)+len(extensions)+1,'materials':len(mesh.data.materials),'lods':lod_stats,'dimensions_blender_m':[round(v,4) for v in dims],'modifications':['removed stray 2m helper cube','rotated and grounded A320 static mesh','fitted CC0 landing gear to the published A320 7.590 m main track and 12.640 m wheelbase; omitted mismatched horizontal donor bay shells','replaced inboard donor main struts with axle-aligned telescoping oleo cylinders, collars, drag braces and torque links','paired donor main and nose tires and alloy hubs with centered axles','added two authored real-time LOD meshes']}))
