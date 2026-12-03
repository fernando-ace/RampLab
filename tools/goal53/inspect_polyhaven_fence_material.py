"""Inspect imported fence material assignment for packaged transparency debugging."""

import unreal

mesh = unreal.EditorAssetLibrary.load_asset("/Game/Goal53/Environment/SM_CC0PolyHavenFencePanel")
unreal.log("FENCE_EDITING_INPUT_APIS " + repr([name for name in dir(unreal.MaterialEditingLibrary)
    if "input" in name.lower() and "material" in name.lower()]))
for index, slot in enumerate(mesh.get_editor_property("static_materials")):
    material = slot.get_editor_property("material_interface")
    unreal.log(f"FENCE_SLOT index={index} slot={slot.get_editor_property('material_slot_name')} "
               f"material={material.get_path_name() if material else 'NONE'}")
    if isinstance(material, unreal.Material):
        unreal.log(f"FENCE_MATERIAL blend={material.get_editor_property('blend_mode')} "
                   f"clip={material.get_editor_property('opacity_mask_clip_value')} "
                   f"two_sided={material.get_editor_property('two_sided')}")
        getter = getattr(unreal.MaterialEditingLibrary, "get_material_property_input_node", None)
        if getter:
            for prop in (unreal.MaterialProperty.MP_BASE_COLOR, unreal.MaterialProperty.MP_OPACITY_MASK):
                node = getter(material, prop)
                output_getter = getattr(unreal.MaterialEditingLibrary,
                    "get_material_property_input_node_output_name", None)
                output = output_getter(material, prop) if output_getter else "UNAVAILABLE"
                unreal.log(f"FENCE_PROPERTY {prop} connection={node} output={output}")
        for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
            if isinstance(expression, unreal.MaterialExpressionTextureSampleParameter2D):
                unreal.log(f"FENCE_TEXTURE {expression.get_editor_property('parameter_name')} "
                           f"asset={expression.get_editor_property('texture').get_path_name()}")
