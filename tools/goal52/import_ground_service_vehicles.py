"""Import the project-authored collision-free ground-service vehicle meshes."""

from pathlib import Path

import unreal


SOURCE_DIR = Path(unreal.Paths.project_dir()) / '../../tools/goal52/assets'
DESTINATION = '/Game/RampLab/Vehicles'
ASSET_NAMES = ('SM_FuelServiceTruck', 'SM_BaggageTractor')


for asset_name in ASSET_NAMES:
    source = str((SOURCE_DIR / (asset_name + '.fbx')).resolve())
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
    task.set_editor_property('destination_path', DESTINATION)
    task.set_editor_property('destination_name', asset_name)
    task.set_editor_property('automated', True)
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('save', True)
    task.set_editor_property('options', options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    asset_path = DESTINATION + '/' + asset_name
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not mesh:
        raise RuntimeError('Ground-service mesh import failed: ' + asset_path)
    materials = mesh.get_editor_property('static_materials')
    for index, material in enumerate(materials):
        slot = material.get_editor_property('material_slot_name')
        unreal.log('GOAL52_SERVICE_VEHICLE_SLOT asset={} index={} name={}'.format(asset_name, index, slot))
    bounds = mesh.get_bounds()
    unreal.log('GOAL52_SERVICE_VEHICLE_BOUNDS asset={} origin={} extent={} radius={}'.format(
        asset_name, bounds.origin, bounds.box_extent, bounds.sphere_radius))
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
    unreal.log('GOAL52_SERVICE_VEHICLE_READY path={} material_slots={}'.format(asset_path, len(materials)))
