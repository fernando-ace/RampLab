import unreal

ASSET_PATH = '/Game/RampLab/Materials/M_AirportAsphaltColorProjected'
TEXTURE_PATH = '/Game/Goal53/Materials/Pavement/asphalt_01/asphalt_01_diff_1k'

texture = unreal.EditorAssetLibrary.load_asset(TEXTURE_PATH)
if not texture:
    raise RuntimeError('Goal 53 Asphalt 01 diffuse map is unavailable: ' + TEXTURE_PATH)

if unreal.EditorAssetLibrary.does_asset_exist(ASSET_PATH):
    if not unreal.EditorAssetLibrary.delete_asset(ASSET_PATH):
        raise RuntimeError('Existing asphalt color material could not be replaced')
material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    'M_AirportAsphaltColorProjected', '/Game/RampLab/Materials',
    unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError('Unable to create asphalt color material')

def expression(kind, x, y):
    node = unreal.MaterialEditingLibrary.create_material_expression(material, kind, x, y)
    if not node:
        raise RuntimeError('Unable to create material expression: ' + kind.__name__)
    return node

world = expression(unreal.MaterialExpressionWorldPosition, -900, 0)
xy = expression(unreal.MaterialExpressionComponentMask, -700, 0)
xy.set_editor_property('r', True)
xy.set_editor_property('g', True)
xy.set_editor_property('b', False)
xy.set_editor_property('a', False)
unreal.MaterialEditingLibrary.connect_material_expressions(world, '', xy, 'Input')

scale = expression(unreal.MaterialExpressionScalarParameter, -700, 230)
scale.set_editor_property('parameter_name', 'WorldUvPerCentimeter')
scale.set_editor_property('default_value', 0.0048)
uv = expression(unreal.MaterialExpressionMultiply, -470, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(xy, '', uv, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(scale, '', uv, 'B')

sample = expression(unreal.MaterialExpressionTextureSampleParameter2D, -230, 0)
sample.set_editor_property('parameter_name', 'SurfaceTexture')
sample.set_editor_property('texture', texture)
unreal.MaterialEditingLibrary.connect_material_expressions(uv, '', sample, 'Coordinates')

tint = expression(unreal.MaterialExpressionVectorParameter, -220, 240)
tint.set_editor_property('parameter_name', 'ColorTint')
tint.set_editor_property('default_value', unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
textured_color = expression(unreal.MaterialExpressionMultiply, 20, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(sample, 'RGB', textured_color, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(tint, '', textured_color, 'B')

flat_color = expression(unreal.MaterialExpressionVectorParameter, 20, 390)
flat_color.set_editor_property('parameter_name', 'SurfaceFlatColor')
flat_color.set_editor_property('default_value', unreal.LinearColor(0.12, 0.13, 0.14, 1.0))
texture_strength = expression(unreal.MaterialExpressionScalarParameter, 20, 550)
texture_strength.set_editor_property('parameter_name', 'SurfaceTextureStrength')
texture_strength.set_editor_property('default_value', 0.28)
mix = expression(unreal.MaterialExpressionLinearInterpolate, 270, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(flat_color, '', mix, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(textured_color, '', mix, 'B')
unreal.MaterialEditingLibrary.connect_material_expressions(texture_strength, '', mix, 'Alpha')

brightness = expression(unreal.MaterialExpressionScalarParameter, 20, 240)
brightness.set_editor_property('parameter_name', 'SurfaceBrightness')
brightness.set_editor_property('default_value', 1.0)
lit_color = expression(unreal.MaterialExpressionMultiply, 520, 0)
unreal.MaterialEditingLibrary.connect_material_expressions(mix, '', lit_color, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(brightness, '', lit_color, 'B')
unreal.MaterialEditingLibrary.connect_material_property(
    lit_color, '', unreal.MaterialProperty.MP_BASE_COLOR)

roughness = expression(unreal.MaterialExpressionScalarParameter, 520, 240)
roughness.set_editor_property('parameter_name', 'SurfaceRoughness')
roughness.set_editor_property('default_value', 0.9)
unreal.MaterialEditingLibrary.connect_material_property(
    roughness, '', unreal.MaterialProperty.MP_ROUGHNESS)

unreal.MaterialEditingLibrary.set_base_material_usage(
    material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
unreal.MaterialEditingLibrary.recompile_material(material)
unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False)
unreal.log('GOAL53_ASPHALT_COLOR_PROJECTED_READY texture=' + TEXTURE_PATH + ' normal_map=disabled')
