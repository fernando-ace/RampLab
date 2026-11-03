import unreal

CONTENT_ROOT = unreal.Paths.project_content_dir() + 'RampLab/Textures/'
ASSET_PATH = '/Game/RampLab/Textures/T_AirportGrass_Field'
SOURCE_PATH = CONTENT_ROOT + 'T_AirportGrass_Field.png'

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
task = unreal.AssetImportTask()
task.set_editor_property('filename', SOURCE_PATH)
task.set_editor_property('destination_path', '/Game/RampLab/Textures')
task.set_editor_property('destination_name', 'T_AirportGrass_Field')
task.set_editor_property('automated', True)
task.set_editor_property('replace_existing', True)
task.set_editor_property('save', True)
asset_tools.import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
if texture is None:
    raise RuntimeError('Unable to import the generated synthetic field-grass texture')
texture.set_editor_property('srgb', True)
texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
texture.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
texture.set_editor_property('address_x', unreal.TextureAddress.TA_WRAP)
texture.set_editor_property('address_y', unreal.TextureAddress.TA_WRAP)
unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False)
unreal.log('GOAL52_SYNTHETIC_FIELD_GRASS_READY path=' + ASSET_PATH
    + ' dimensions=' + str(texture.blueprint_get_size_x()) + 'x' + str(texture.blueprint_get_size_y())
    + ' srgb=true address=wrap wrap; generated synthetic tile, no external asset license')
