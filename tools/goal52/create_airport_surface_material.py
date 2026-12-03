import unreal

ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
CONTENT_ROOT = unreal.Paths.project_content_dir() + 'RampLab/Textures/'
TEXTURE_PATHS = {
    'T_AirportConcrete': '/Game/RampLab/Textures/T_AirportConcrete',
    'T_AirportAsphalt': '/Game/RampLab/Textures/T_AirportAsphalt',
    'T_AirportGrass': '/Game/RampLab/Textures/T_AirportGrass',
}
MATERIAL_PATH = '/Game/RampLab/Materials/M_AirportSurfacePbr'

textures = {}
for name, asset_path in TEXTURE_PATHS.items():
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', CONTENT_ROOT + name + '.png')
    task.set_editor_property('destination_path', '/Game/RampLab/Textures')
    task.set_editor_property('destination_name', name)
    task.set_editor_property('automated', True)
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('save', True)
    ASSET_TOOLS.import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not texture:
        raise RuntimeError('Unable to import airport surface source: ' + name)
    texture.set_editor_property('srgb', True)
    texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
    textures[name] = texture

if unreal.EditorAssetLibrary.does_asset_exist(MATERIAL_PATH):
    material = unreal.EditorAssetLibrary.load_asset(MATERIAL_PATH)
    if not material:
        raise RuntimeError('Existing airport surface material could not be loaded')
    unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
    unreal.log('GOAL52_SURFACE_MATERIAL_USAGE_ENABLED ' + MATERIAL_PATH)
else:
    material = ASSET_TOOLS.create_asset('M_AirportSurfacePbr', '/Game/RampLab/Materials', unreal.Material,
        unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError('Unable to create M_AirportSurfacePbr')

    world_position = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionWorldPosition, -900, 0)
    xy = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionComponentMask, -680, 0)
    xy.set_editor_property('r', True)
    xy.set_editor_property('g', True)
    xy.set_editor_property('b', False)
    xy.set_editor_property('a', False)
    unreal.MaterialEditingLibrary.connect_material_expressions(world_position, '', xy, 'Input')

    uv_scale = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, -660, 230)
    uv_scale.set_editor_property('parameter_name', 'WorldUvPerCentimeter')
    uv_scale.set_editor_property('default_value', 0.0004)
    uv_scale.set_editor_property('slider_min', 0.0001)
    uv_scale.set_editor_property('slider_max', 0.002)
    uv_multiply = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, -430, 0)
    unreal.MaterialEditingLibrary.connect_material_expressions(xy, '', uv_multiply, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(uv_scale, '', uv_multiply, 'B')

    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -170, 0)
    sample.set_editor_property('parameter_name', 'SurfaceTexture')
    sample.set_editor_property('texture', textures['T_AirportConcrete'])
    unreal.MaterialEditingLibrary.connect_material_expressions(uv_multiply, '', sample, 'Coordinates')

    tint = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionVectorParameter, -160, 220)
    tint.set_editor_property('parameter_name', 'ColorTint')
    tint.set_editor_property('default_value', unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    color_multiply = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 100, 0)
    unreal.MaterialEditingLibrary.connect_material_expressions(sample, 'RGB', color_multiply, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(tint, '', color_multiply, 'B')
    brightness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, 360, 220)
    brightness.set_editor_property('parameter_name', 'SurfaceBrightness')
    brightness.set_editor_property('default_value', 1.0)
    intensity_multiply = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 360, 0)
    unreal.MaterialEditingLibrary.connect_material_expressions(color_multiply, '', intensity_multiply, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(brightness, '', intensity_multiply, 'B')
    unreal.MaterialEditingLibrary.connect_material_property(
        intensity_multiply, '', unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, 360, 220)
    roughness.set_editor_property('parameter_name', 'SurfaceRoughness')
    roughness.set_editor_property('default_value', 0.86)
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness, '', unreal.MaterialProperty.MP_ROUGHNESS)

    unreal.MaterialEditingLibrary.set_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
    unreal.log('GOAL52_SURFACE_MATERIAL_READY textures=' + ','.join(TEXTURE_PATHS.values()) + ' material=' + MATERIAL_PATH)

expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
if not any(type(expression).__name__ == 'MaterialExpressionScalarParameter'
           and expression.get_editor_property('parameter_name') == 'SurfaceTextureStrength'
           for expression in expressions):
    color_tint = next(expression for expression in expressions
        if type(expression).__name__ == 'MaterialExpressionVectorParameter'
        and expression.get_editor_property('parameter_name') == 'ColorTint')
    surface_texture = next(expression for expression in expressions
        if type(expression).__name__ == 'MaterialExpressionTextureSampleParameter2D'
        and expression.get_editor_property('parameter_name') == 'SurfaceTexture')
    surface_brightness = next(expression for expression in expressions
        if type(expression).__name__ == 'MaterialExpressionScalarParameter'
        and expression.get_editor_property('parameter_name') == 'SurfaceBrightness')

    textured_color = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 100, 0)
    unreal.MaterialEditingLibrary.connect_material_expressions(surface_texture, 'RGB', textured_color, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(color_tint, '', textured_color, 'B')

    flat_color = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionVectorParameter, 100, 360)
    flat_color.set_editor_property('parameter_name', 'SurfaceFlatColor')
    flat_color.set_editor_property('default_value', unreal.LinearColor(0.1302, 0.1564, 0.0237, 1.0))
    detail_strength = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, 100, 520)
    detail_strength.set_editor_property('parameter_name', 'SurfaceTextureStrength')
    detail_strength.set_editor_property('default_value', 1.0)
    detail_mix = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionLinearInterpolate, 390, 40)
    unreal.MaterialEditingLibrary.connect_material_expressions(flat_color, '', detail_mix, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(textured_color, '', detail_mix, 'B')
    unreal.MaterialEditingLibrary.connect_material_expressions(detail_strength, '', detail_mix, 'Alpha')
    final_color = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 640, 40)
    unreal.MaterialEditingLibrary.connect_material_expressions(detail_mix, '', final_color, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(surface_brightness, '', final_color, 'B')
    unreal.MaterialEditingLibrary.connect_material_property(
        final_color, '', unreal.MaterialProperty.MP_BASE_COLOR)

unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
unreal.MaterialEditingLibrary.recompile_material(material)
unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
unreal.log('GOAL52_SURFACE_DETAIL_BLEND_READY strength_parameter=SurfaceTextureStrength')

# The CC0 asphalt master uses the same world projection for its authored
# tangent-space normal and scalar roughness maps. RampLab supplies these through
# dynamic material instances only for asphalt surfaces.
normal_parameter = 'SurfaceNormalTexture'
roughness_parameter = 'SurfaceRoughnessTexture'
expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
parameter_names = {
    expression.get_editor_property('parameter_name')
    for expression in expressions
    if type(expression).__name__ == 'MaterialExpressionTextureSampleParameter2D'
}
asphalt_normal = unreal.EditorAssetLibrary.load_asset(
    '/Game/Goal53/Materials/Pavement/asphalt_01/asphalt_01_nor_gl_1k')
asphalt_roughness = unreal.EditorAssetLibrary.load_asset(
    '/Game/Goal53/Materials/Pavement/asphalt_01/asphalt_01_rough_1k')
if not asphalt_normal or not asphalt_roughness:
    raise RuntimeError('Goal 53 CC0 asphalt normal/roughness maps are unavailable')

def create_world_map(parameter_name, texture, x, y):
    position = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionWorldPosition, x - 500, y)
    xy = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionComponentMask, x - 320, y)
    xy.set_editor_property('r', True)
    xy.set_editor_property('g', True)
    xy.set_editor_property('b', False)
    xy.set_editor_property('a', False)
    unreal.MaterialEditingLibrary.connect_material_expressions(position, '', xy, 'Input')
    scale = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, x - 300, y + 180)
    scale.set_editor_property('parameter_name', 'WorldUvPerCentimeter')
    scale.set_editor_property('default_value', 0.0048)
    multiply_uv = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, x - 100, y)
    unreal.MaterialEditingLibrary.connect_material_expressions(xy, '', multiply_uv, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(scale, '', multiply_uv, 'B')
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, x + 120, y)
    sample.set_editor_property('parameter_name', parameter_name)
    sample.set_editor_property('texture', texture)
    unreal.MaterialEditingLibrary.connect_material_expressions(multiply_uv, '', sample, 'Coordinates')
    return sample

if normal_parameter not in parameter_names:
    normal_sample = create_world_map(normal_parameter, asphalt_normal, -400, -420)
    unreal.MaterialEditingLibrary.connect_material_property(
        normal_sample, 'RGB', unreal.MaterialProperty.MP_NORMAL)
if roughness_parameter not in parameter_names:
    roughness_sample = create_world_map(roughness_parameter, asphalt_roughness, -400, -820)
    scalar_roughness = next(expression for expression in expressions
        if type(expression).__name__ == 'MaterialExpressionScalarParameter'
        and expression.get_editor_property('parameter_name') == 'SurfaceRoughness')
    roughness_mix = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 100, -760)
    unreal.MaterialEditingLibrary.connect_material_expressions(scalar_roughness, '', roughness_mix, 'A')
    unreal.MaterialEditingLibrary.connect_material_expressions(roughness_sample, 'R', roughness_mix, 'B')
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness_mix, '', unreal.MaterialProperty.MP_ROUGHNESS)

unreal.MaterialEditingLibrary.recompile_material(material)
unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)
unreal.log('GOAL53_PAVEMENT_PBR_MAPS_READY normal=SurfaceNormalTexture roughness=SurfaceRoughnessTexture')
