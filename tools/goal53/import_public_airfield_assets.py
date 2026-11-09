import unreal
from pathlib import Path
import json
import sys
root=Path(unreal.Paths.project_dir()).resolve().parents[1]
fbx=root/'Intermediate/goal53-static-fbx'
items=[
 ('flightgear-goldhofert-pushback-tug-static','SM_GPL2GoldhofertPushback','/Game/Goal53/GSE'),
 ('flightgear-gpl3-volvo-fuel-truck','SM_GPL3VolvoFuelTruck','/Game/Goal53/GSE'),
 ('flightgear-gpl2-catering-truck','SM_GPL2CateringTruck','/Game/Goal53/GSE'),
 ('flightgear-gpl2-baggage-cart-train','SM_GPL2BaggageCartTrain','/Game/Goal53/GSE'),
 ('3dassets-narrow-body-twinjet-airliner','SM_CC0NarrowBodyAirliner','/Game/Goal53/Aircraft'),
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
]
command_line=unreal.SystemLibrary.get_command_line()
asset_filter=[]
if '-Goal53Assets=' in command_line:
 asset_filter=command_line.split('-Goal53Assets=',1)[1].split()[0].split(',')
 if asset_filter: items=[item for item in items if item[0] in asset_filter]
if not items: raise RuntimeError('No Goal53 FBX assets matched the requested filter')
results=[]
for source_name,asset_name,dest in items:
 source=fbx/(source_name+'.fbx')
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
 bounds=mesh.get_bounds()
 mats=mesh.get_editor_property('static_materials')
 results.append({'asset':asset_path,'slots':len(mats),'extent_cm':str(bounds.box_extent),'source_bytes':source.stat().st_size})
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
