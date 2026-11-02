"""Import the project-generated FBX as a collision-free Unreal static mesh."""

import unreal

SOURCE = unreal.Paths.project_dir() + '../../tools/goal52/assets/SM_GenericRegionalJet.fbx'
DESTINATION = '/Game/RampLab/Aircraft'
ASSET_NAME = 'SM_GenericRegionalJet'

options = unreal.FbxImportUI()
options.set_editor_property('import_mesh', True)
options.set_editor_property('import_as_skeletal', False)
options.set_editor_property('import_materials', False)
options.set_editor_property('import_textures', False)
options.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_STATIC_MESH)
static_data = options.get_editor_property('static_mesh_import_data')
static_data.set_editor_property('combine_meshes', True)
static_data.set_editor_property('auto_generate_collision', False)
static_data.set_editor_property('generate_lightmap_u_vs', True)

task = unreal.AssetImportTask()
task.set_editor_property('filename', SOURCE)
task.set_editor_property('destination_path', DESTINATION)
task.set_editor_property('destination_name', ASSET_NAME)
task.set_editor_property('automated', True)
task.set_editor_property('replace_existing', True)
task.set_editor_property('save', True)
task.set_editor_property('options', options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

asset_path = DESTINATION + '/' + ASSET_NAME
mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
if not mesh:
    raise RuntimeError('Regional jet static mesh import failed: ' + asset_path)
materials = mesh.get_editor_property('static_materials')
for index, material in enumerate(materials):
    interface = material.get_editor_property('material_interface')
    slot = material.get_editor_property('material_slot_name')
    unreal.log('GOAL52_AIRCRAFT_SLOT index={} name={} material={}'.format(index, slot, interface))
try:
    bounds = mesh.get_bounds()
    unreal.log('GOAL52_AIRCRAFT_BOUNDS origin={} extent={} radius={}'.format(
        bounds.origin, bounds.box_extent, bounds.sphere_radius))
except Exception as error:
    unreal.log_warning('Regional jet bounds API unavailable: ' + str(error))
unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
unreal.log('GOAL52_AIRCRAFT_MESH_READY path={} material_slots={}'.format(asset_path, len(materials)))
