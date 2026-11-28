import unreal
from pathlib import Path
import json
import re
root=Path(unreal.Paths.project_dir()).resolve().parents[1]
fbx=root/'Intermediate/goal53-static-fbx'
GSE_PBR_KEYS=(
 'gse_safety_amber_enamel','gse_deep_amber_panels','gse_molded_tire_rubber',
 'gse_airline_services_blue_enamel','gse_aviation_white_enamel','gse_safety_red_enamel',
 'gse_smoked_laminated_glass','gse_brushed_galvanized_steel','gse_chassis_graphite',
 'gse_wheel_alloy','gse_led_lens','gse_tail_lamp','gse_reflective_safety_tape',
 'gse_seat_vinyl','trailer_graphite_weather_curtain','baggage_navy_textile',
 'baggage_oxblood_textile','baggage_canvas','loader_reinforced_black_belt')
items=[
 ('flightgear-goldhofert-pushback-tug-static','SM_GPL2GoldhofertPushback','/Game/Goal53/GSE'),
 ('flightgear-gpl3-volvo-fuel-truck','SM_GPL3VolvoFuelTruck','/Game/Goal53/GSE'),
 ('flightgear-gpl2-catering-truck','SM_GPL2CateringTruck','/Game/Goal53/GSE'),
 ('flightgear-gpl2-baggage-cart-train','SM_GPL2BaggageCartTrain','/Game/Goal53/GSE'),
 ('3dassets-narrow-body-twinjet-airliner','SM_CC0NarrowBodyAirliner','/Game/Goal53/Aircraft'),
 ('regional-turboprop-airliner','SM_CC0RegionalTurbopropAirliner','/Game/Goal53/Aircraft'),
 ('TwinTurbopropCommuter','SM_CC0TwinTurbopropCommuter','/Game/Goal53/Aircraft'),
 ('RegionalJetAirliner','SM_CC0RegionalJetAirliner','/Game/Goal53/Aircraft'),
 ('MidsizeBusinessJet','SM_CC0MidsizeBusinessJet','/Game/Goal53/Aircraft'),
 ('amvlab-a320-with-cc0-gear','SM_AmvlabA320WithCC0Gear','/Game/Goal53/Aircraft'),
 ('aircraft-hangar-innerscene-cc0','SM_CC0AircraftHangar','/Game/Goal53/Environment'),
 ('innerscene-airport-terminal','SM_CC0AirportTerminal','/Game/Goal53/Environment'),
 ('modular_chainlink_fence','SM_CC0ModularChainlinkFence','/Game/Goal53/Environment'),
 ('baggage-tug-stylized-cc0','SM_CC0BaggageTug','/Game/Goal53/GSE'),
 ('baggage-cart-stylized-cc0','SM_CC0BaggageCart','/Game/Goal53/GSE'),
 ('aircraft-tug-with-tow-bar','SM_Cc0AircraftTug','/Game/Goal53/GSE'),
 ('aviation-fuel-bowser','SM_CC0FuelBowser','/Game/Goal53/GSE'),
 ('ground-power-unit-cart','SM_CC0GroundPowerUnit','/Game/Goal53/GSE'),
 ('polyfork-control-tower-c95a65','SM_PolyforkControlTower','/Game/Goal53/Environment'),
 ('polyfork-windsock-d5df79','SM_PolyforkWindsock','/Game/Goal53/Environment'),
 ('airfield-bulk-fuel-store','SM_CC0BulkFuelStore','/Game/Goal53/Environment'),
 ('hangar-arch-bay-module','SM_CC0HangarArchBay','/Game/Goal53/Environment'),
 ('hangar-rear-wall','SM_CC0HangarRearWall','/Game/Goal53/Environment'),
 ('hangar-sliding-door-wall','SM_CC0HangarSlidingDoors','/Game/Goal53/Environment'),
 ('papi-approach-light-unit','SM_CC0PapiArray','/Game/Goal53/Environment'),
 ('perimeter-fence-bay','SM_CC0FenceBay','/Game/Goal53/Environment'),
 ('runway-hold-short-sign','SM_CC0HoldShortSign','/Game/Goal53/Environment'),
 ('t-hangar-row','SM_CC0THangarRow','/Game/Goal53/Environment'),
 ('airport-ops-baggage-tug','SM_CC0AirportOpsBaggageTug','/Game/Goal53/GSE'),
 ('airport-ops-baggage-cart','SM_CC0AirportOpsBaggageCart','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTractor','SM_RampLabBaggageTractor','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTractor_Variant1','SM_RampLabBaggageTractor_Variant1','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTractor_Variant2','SM_RampLabBaggageTractor_Variant2','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTractor_Variant3','SM_RampLabBaggageTractor_Variant3','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTrailer','SM_RampLabBaggageTrailer','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTrailer_Variant1','SM_RampLabBaggageTrailer_Variant1','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTrailer_Variant2','SM_RampLabBaggageTrailer_Variant2','/Game/Goal53/GSE'),
 ('SM_RampLabBaggageTrailer_Variant3','SM_RampLabBaggageTrailer_Variant3','/Game/Goal53/GSE'),
 ('SM_RampLabBeltLoader','SM_RampLabBeltLoader','/Game/Goal53/GSE'),
 ('SM_RampLabPushbackTractor','SM_RampLabPushbackTractor','/Game/Goal53/GSE'),
 ('SM_RampLabFuelServiceTruck','SM_RampLabFuelServiceTruck','/Game/Goal53/GSE'),
 ('gse-depot-canopy','SM_RampLabGseDepotCanopy','/Game/Goal53/Environment'),
]
command_line=unreal.SystemLibrary.get_command_line()
asset_filter=[]
if '-Goal53Assets=' in command_line:
 asset_filter=command_line.split('-Goal53Assets=',1)[1].split()[0].split(',')
 if asset_filter: items=[item for item in items if item[0] in asset_filter]
if not items: raise RuntimeError('No Goal53 FBX assets matched the requested filter')
results=[]
for source_name,asset_name,dest in items:
 original_gse=root/'tools/goal53/assets/original-gse'
 is_original_gse=source_name.startswith('SM_RampLab')
 if source_name=='gse-depot-canopy':
  original_structures=root/'tools/goal53/assets/original-structures'
  lod_source=original_structures/'lods'/'SM_RampLabGseDepotCanopy.fbx'
  source=lod_source if lod_source.is_file() else original_structures/'SM_RampLabGseDepotCanopy.fbx'
  has_source_lods=lod_source.is_file()
 else:
  lod_source=original_gse/'lods'/(source_name+'.fbx')
  source=(lod_source if is_original_gse and lod_source.is_file() else original_gse/(source_name+'.fbx')) if is_original_gse else fbx/(source_name+'.fbx')
  has_source_lods=is_original_gse and lod_source.is_file() or source_name in {
   'regional-turboprop-airliner','TwinTurbopropCommuter','RegionalJetAirliner','MidsizeBusinessJet'}
 if not source.is_file(): raise FileNotFoundError(str(source))
 options=unreal.FbxImportUI()
 options.set_editor_property('import_mesh',True)
 options.set_editor_property('import_as_skeletal',False)
 options.set_editor_property('import_materials',True)
 options.set_editor_property('import_textures',True)
 options.set_editor_property('mesh_type_to_import',unreal.FBXImportType.FBXIT_STATIC_MESH)
 mesh_data=options.get_editor_property('static_mesh_import_data')
 mesh_data.set_editor_property('combine_meshes',True)
 mesh_data.set_editor_property('auto_generate_collision',False)
 mesh_data.set_editor_property('generate_lightmap_u_vs',True)
 if source_name=='SM_RampLabFuelServiceTruck':
  # The authored mesh has clean triangle geometry and UVs. Use Unreal's
  # built-in tangent generator for this multi-LOD tanker because MikkTSpace
  # still reports isolated zero-binormal vertices after LOD decimation.
  mesh_data.set_editor_property('normal_import_method',unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS)
  mesh_data.set_editor_property('normal_generation_method',unreal.FBXNormalGenerationMethod.BUILT_IN)
 if has_source_lods:
  mesh_data.set_editor_property('import_mesh_lods',True)
 task=unreal.AssetImportTask()
 task.set_editor_property('filename',str(source))
 task.set_editor_property('destination_path',dest)
 task.set_editor_property('destination_name',asset_name)
 task.set_editor_property('automated',True)
 task.set_editor_property('replace_existing',True)
 task.set_editor_property('save',True)
 task.set_editor_property('options',options)
 unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
 asset_path=dest+'/'+asset_name
 mesh=unreal.EditorAssetLibrary.load_asset(asset_path)
 if not mesh: raise RuntimeError('Static mesh import failed: '+asset_path)
 if is_original_gse:
  # FBX replace imports can create fresh source materials and detach the
  # project-owned PBR instances. Rebind by the stable authored slot identity.
  slots=list(mesh.get_editor_property('static_materials'))
  assignments=[]
  for slot in slots:
   source_material=slot.get_editor_property('material_interface')
   names=[]
   if source_material: names.append(re.sub(r"_+","_",re.sub(r"[^a-z0-9]+","_",source_material.get_name().lower())).strip("_"))
   try: names.append(re.sub(r"_+","_",re.sub(r"[^a-z0-9]+","_",str(slot.get_editor_property('material_slot_name')).lower())).strip("_"))
   except Exception: pass
   key=next((candidate for candidate in GSE_PBR_KEYS if any(name.startswith(candidate) for name in names)),None)
   if key is None: raise RuntimeError('No project PBR identity for imported GSE slot: '+str(names))
   material=unreal.EditorAssetLibrary.load_asset('/Game/Goal53/GSE/PBR/MI_'+key)
   if not material: raise RuntimeError('Missing project GSE PBR instance: MI_'+key)
   slot.set_editor_property('material_interface',material)
   assignments.append({'slot':str(slot.get_editor_property('material_slot_name')),'instance':material.get_path_name()})
  mesh.set_editor_property('static_materials',slots)
  if not unreal.EditorAssetLibrary.save_asset(asset_path,only_if_is_dirty=False):
   raise RuntimeError('Could not save project PBR assignments: '+asset_path)
  unreal.log('GOAL53_GSE_PBR_REBOUND '+json.dumps({'asset':asset_path,'slots':assignments}))
 if source_name=='amvlab-a320-with-cc0-gear':
  texture_source=root/'Intermediate/goal53-static-fbx/amvlab-a320-textures/UV_1KLM_random01_no_logo.png'
  texture_dest='/Game/Goal53/Aircraft'
  texture_task=unreal.AssetImportTask()
  texture_task.set_editor_property('filename',str(texture_source))
  texture_task.set_editor_property('destination_path',texture_dest)
  texture_task.set_editor_property('destination_name','T_AmvlabA320NoLogo')
  texture_task.set_editor_property('automated',True)
  texture_task.set_editor_property('replace_existing',True)
  texture_task.set_editor_property('save',True)
  unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([texture_task])
  texture=unreal.EditorAssetLibrary.load_asset(texture_dest+'/T_AmvlabA320NoLogo')
  if not texture: raise RuntimeError('CC-BY A320 livery texture import failed')
  material_path='/Game/Goal53/Aircraft/M_AmvlabA320Livery'
  material=unreal.EditorAssetLibrary.load_asset(material_path)
  if not material:
   material=unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    'M_AmvlabA320Livery','/Game/Goal53/Aircraft',unreal.Material,unreal.MaterialFactoryNew())
  if not material: raise RuntimeError('CC-BY A320 material creation failed')
  texture_sample=unreal.MaterialEditingLibrary.create_material_expression(
   material,unreal.MaterialExpressionTextureSample,-360,0)
  texture_sample.set_editor_property('texture',texture)
  unreal.MaterialEditingLibrary.connect_material_property(
   texture_sample,'RGB',unreal.MaterialProperty.MP_BASE_COLOR)
  roughness=unreal.MaterialEditingLibrary.create_material_expression(
   material,unreal.MaterialExpressionConstant,-360,180)
  roughness.set_editor_property('r',0.43)
  unreal.MaterialEditingLibrary.connect_material_property(
   roughness,'',unreal.MaterialProperty.MP_ROUGHNESS)
  unreal.MaterialEditingLibrary.recompile_material(material)
  mesh.set_material(0,material)
  unreal.EditorAssetLibrary.save_asset(material_path,only_if_is_dirty=False)
  unreal.EditorAssetLibrary.save_asset(asset_path,only_if_is_dirty=False)
  unreal.log('GOAL53_AMV_A320_LIVERY_BOUND '+json.dumps({'mesh':asset_path,'material':material_path,'texture':texture_dest+'/T_AmvlabA320NoLogo'}))
 bounds=mesh.get_bounds()
 mats=mesh.get_editor_property('static_materials')
 lod_count=mesh.get_num_lods()
 results.append({'asset':asset_path,'slots':len(mats),'extent_cm':str(bounds.box_extent),'source_bytes':source.stat().st_size,'lod_count':lod_count})
 unreal.log('GOAL53_ASSET_IMPORTED '+json.dumps(results[-1]))
if not asset_filter:
 # Import CC0 pavement maps. Normal and scalar maps are marked linear and assigned suitable compression.
 texture_dir=root/'tools/goal53/assets/pavement'
 for asset_id in ['asphalt_01','asphalt_02','concrete_floor_01']:
  for path in sorted((texture_dir/asset_id).iterdir()):
   if not path.is_file(): continue
   dest='/Game/Goal53/Materials/Pavement/'+asset_id
   task=unreal.AssetImportTask()
   task.set_editor_property('filename',str(path))
   task.set_editor_property('destination_path',dest)
   task.set_editor_property('destination_name',path.stem)
   task.set_editor_property('automated',True)
   task.set_editor_property('replace_existing',True)
   task.set_editor_property('save',True)
   unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
   object_path=dest+'/'+path.stem
   tex=unreal.EditorAssetLibrary.load_asset(object_path)
   if not tex: raise RuntimeError('Texture import failed: '+object_path)
   if '_nor_gl_' in path.name:
    tex.set_editor_property('srgb',False)
    tex.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_NORMALMAP)
   elif '_rough_' in path.name:
    tex.set_editor_property('srgb',False)
   unreal.EditorAssetLibrary.save_asset(object_path,only_if_is_dirty=False)
   unreal.log('GOAL53_TEXTURE_IMPORTED '+object_path)
 # Verify every imported mesh and texture has a saved object.
 if len(results)!=len(items): raise RuntimeError('Imported asset count mismatch')
 unreal.log('GOAL53_TARGET_ASSET_IMPORT_COMPLETE '+json.dumps({'mesh_count':len(results),'texture_count':6}))
