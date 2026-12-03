import unreal

MATERIAL_PATH = '/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV3'
GRASS_TEXTURE_PATH = '/Game/RampLab/Textures/T_AirportGrass_Field'
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
material = asset_tools.create_asset(
    'M_DemoAirportTerrainFieldsV3', '/Game/RampLab/Materials', unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError('Unable to create demo terrain material V3')

grass_texture = unreal.EditorAssetLibrary.load_asset(GRASS_TEXTURE_PATH)
if not grass_texture:
    raise RuntimeError('Unable to load airport grass detail texture: ' + GRASS_TEXTURE_PATH)

world_position = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionWorldPosition, -1200, 0)

def create_field_noise(scale, x, y):
    noise = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionNoise, x, y)
    noise.set_editor_property('noise_function', unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
    noise.set_editor_property('scale', scale)
    noise.set_editor_property('quality', 1)
    noise.set_editor_property('levels', 1)
    noise.set_editor_property('turbulence', False)
    noise.set_editor_property('output_min', 0.0)
    noise.set_editor_property('output_max', 1.0)
    unreal.MaterialEditingLibrary.connect_material_expressions(world_position, '', noise, 'Position')
    return noise

macro_noise = create_field_noise(0.00008, -960, -80)
detail_noise = create_field_noise(0.0003, -960, 80)
macro_weight = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionConstant, -720, 230)
macro_weight.set_editor_property('r', 0.72)
detail_weight = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionConstant, -720, 380)
detail_weight.set_editor_property('r', 0.28)
macro_component = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionMultiply, -500, -40)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_noise, '', macro_component, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(macro_weight, '', macro_component, 'B')
detail_component = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionMultiply, -500, 120)
unreal.MaterialEditingLibrary.connect_material_expressions(detail_noise, '', detail_component, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(detail_weight, '', detail_component, 'B')
field_mask = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionAdd, -300, 30)
unreal.MaterialEditingLibrary.connect_material_expressions(macro_component, '', field_mask, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(detail_component, '', field_mask, 'B')

low = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionVectorParameter, -720, 520)
low.set_editor_property('parameter_name', 'FieldColorLow')
low.set_editor_property('default_value', unreal.LinearColor(0.075, 0.115, 0.035, 1.0))
high = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionVectorParameter, -720, 690)
high.set_editor_property('parameter_name', 'FieldColorHigh')
high.set_editor_property('default_value', unreal.LinearColor(0.145, 0.17, 0.065, 1.0))
field_color = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionLinearInterpolate, -40, 50)
unreal.MaterialEditingLibrary.connect_material_expressions(low, '', field_color, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(high, '', field_color, 'B')
unreal.MaterialEditingLibrary.connect_material_expressions(field_mask, '', field_color, 'Alpha')

# Add the existing project-authored grass image only as fine, world-projected
# surface detail. The non-tiled two-scale field color remains the broad terrain
# treatment; UV projection does not depend on airport or simulator geometry.
xy = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionComponentMask, -950, 920)
xy.set_editor_property('r', True)
xy.set_editor_property('g', True)
xy.set_editor_property('b', False)
xy.set_editor_property('a', False)
unreal.MaterialEditingLibrary.connect_material_expressions(world_position, '', xy, 'Input')
uv_scale = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionScalarParameter, -720, 920)
uv_scale.set_editor_property('parameter_name', 'WorldUvPerCentimeter')
uv_scale.set_editor_property('default_value', 0.00018)
uv_multiply = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionMultiply, -500, 860)
unreal.MaterialEditingLibrary.connect_material_expressions(xy, '', uv_multiply, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(uv_scale, '', uv_multiply, 'B')
texture_sample = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionTextureSampleParameter2D, -280, 810)
texture_sample.set_editor_property('parameter_name', 'FieldTexture')
texture_sample.set_editor_property('texture', grass_texture)
unreal.MaterialEditingLibrary.connect_material_expressions(uv_multiply, '', texture_sample, 'Coordinates')
texture_tint = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionVectorParameter, -260, 990)
texture_tint.set_editor_property('parameter_name', 'FieldTextureTint')
texture_tint.set_editor_property('default_value', unreal.LinearColor(0.84, 0.86, 0.72, 1.0))
textured_color = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionMultiply, -40, 760)
unreal.MaterialEditingLibrary.connect_material_expressions(texture_sample, 'RGB', textured_color, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(texture_tint, '', textured_color, 'B')
texture_strength = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionScalarParameter, -40, 920)
texture_strength.set_editor_property('parameter_name', 'FieldDetailStrength')
texture_strength.set_editor_property('default_value', 0.45)
final_color = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionLinearInterpolate, 220, 110)
unreal.MaterialEditingLibrary.connect_material_expressions(field_color, '', final_color, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(textured_color, '', final_color, 'B')
unreal.MaterialEditingLibrary.connect_material_expressions(texture_strength, '', final_color, 'Alpha')
unreal.MaterialEditingLibrary.connect_material_property(
    final_color, '', unreal.MaterialProperty.MP_BASE_COLOR)

roughness = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionConstant, 220, 330)
roughness.set_editor_property('r', 0.98)
unreal.MaterialEditingLibrary.connect_material_property(
    roughness, '', unreal.MaterialProperty.MP_ROUGHNESS)
unreal.MaterialEditingLibrary.set_base_material_usage(
    material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
unreal.MaterialEditingLibrary.recompile_material(material)
unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
unreal.log('GOAL52_DEMO_TERRAIN_MATERIAL_READY path=' + MATERIAL_PATH
           + ' detail_texture=' + GRASS_TEXTURE_PATH + ' strength=0.45')
