import unreal

MATERIAL_PATH = '/Game/RampLab/Materials/M_DemoAirportTerrainFields'
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

material = asset_tools.create_asset(
    'M_DemoAirportTerrainFields', '/Game/RampLab/Materials', unreal.Material, unreal.MaterialFactoryNew())
if not material:
    raise RuntimeError('Unable to create demo terrain material')

world_position = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionWorldPosition, -900, 0)
noise = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionNoise, -650, 0)
noise.set_editor_property('noise_function', unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
noise.set_editor_property('scale', 0.0003)
noise.set_editor_property('quality', 1)
noise.set_editor_property('levels', 1)
noise.set_editor_property('turbulence', False)
noise.set_editor_property('output_min', 0.0)
noise.set_editor_property('output_max', 1.0)
unreal.MaterialEditingLibrary.connect_material_expressions(world_position, '', noise, 'Position')

low = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionVectorParameter, -650, 230)
low.set_editor_property('parameter_name', 'FieldColorLow')
low.set_editor_property('default_value', unreal.LinearColor(0.075, 0.115, 0.035, 1.0))
high = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionVectorParameter, -650, 410)
high.set_editor_property('parameter_name', 'FieldColorHigh')
high.set_editor_property('default_value', unreal.LinearColor(0.145, 0.17, 0.065, 1.0))
blend = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionLinearInterpolate, -300, 80)
unreal.MaterialEditingLibrary.connect_material_expressions(low, '', blend, 'A')
unreal.MaterialEditingLibrary.connect_material_expressions(high, '', blend, 'B')
unreal.MaterialEditingLibrary.connect_material_expressions(noise, '', blend, 'Alpha')
unreal.MaterialEditingLibrary.connect_material_property(
    blend, '', unreal.MaterialProperty.MP_BASE_COLOR)

roughness = unreal.MaterialEditingLibrary.create_material_expression(
    material, unreal.MaterialExpressionConstant, -300, 300)
roughness.set_editor_property('r', 0.98)
unreal.MaterialEditingLibrary.connect_material_property(
    roughness, '', unreal.MaterialProperty.MP_ROUGHNESS)
unreal.MaterialEditingLibrary.set_base_material_usage(
    material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
unreal.MaterialEditingLibrary.recompile_material(material)
unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
unreal.log('GOAL52_DEMO_TERRAIN_MATERIAL_READY path=' + MATERIAL_PATH)
