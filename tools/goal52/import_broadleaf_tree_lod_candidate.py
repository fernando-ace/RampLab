"""Import the optimized project-owned broadleaf candidate for an A/B runtime capture."""

from pathlib import Path

import unreal


source = str((Path(unreal.Paths.project_dir()) / '../../tools/goal52/assets/SM_BroadleafTreeLOD.fbx').resolve())
destination = '/Game/RampLab/Environment'
asset_name = 'SM_BroadleafTreeLOD'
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
task.set_editor_property('filename', source)
task.set_editor_property('destination_path', destination)
task.set_editor_property('destination_name', asset_name)
task.set_editor_property('automated', True)
task.set_editor_property('replace_existing', True)
task.set_editor_property('save', True)
task.set_editor_property('options', options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

asset_path = destination + '/' + asset_name
mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
if not mesh:
    raise RuntimeError('Broadleaf LOD candidate import failed: ' + asset_path)
unreal.log('GOAL52_TREE_LOD_CANDIDATE_READY path={} materials={} bounds={}'.format(
    asset_path, len(mesh.get_editor_property('static_materials')), mesh.get_bounds()))
unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
