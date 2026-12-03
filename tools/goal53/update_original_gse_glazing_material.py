"""Build a readable translucent PBR material for original GSE cab glazing."""
from __future__ import annotations

import json

import unreal


ASSET_PATH = "/Game/Goal53/GSE/PBR/MI_gse_smoked_laminated_glass"
OPAQUE_PARENT_PATH = "/Game/Goal53/GSE/PBR/M_GSE_SurfaceDetail"
GLASS_PARENT_PATH = "/Game/Goal53/GSE/PBR/M_GSE_Glazing"
TINT = unreal.LinearColor(0.22, 0.40, 0.46, 1.0)
METALLIC = 0.03
ROUGHNESS = 0.16
OPACITY = 0.48


def glazing_parent() -> unreal.Material:
    parent = unreal.EditorAssetLibrary.load_asset(GLASS_PARENT_PATH)
    created = parent is None
    if not parent:
        parent = unreal.EditorAssetLibrary.duplicate_asset(
            OPAQUE_PARENT_PATH, GLASS_PARENT_PATH)
    if not parent:
        raise RuntimeError(f"Could not duplicate PBR GSE parent: {OPAQUE_PARENT_PATH}")

    if created:
        parent.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        parent.set_editor_property("two_sided", True)
        opacity = unreal.MaterialEditingLibrary.create_material_expression(
            parent, unreal.MaterialExpressionScalarParameter, 1120, 1500)
        opacity.set_editor_property("parameter_name", "GSEGlassOpacity")
        opacity.set_editor_property("default_value", OPACITY)
        unreal.MaterialEditingLibrary.connect_material_property(
            opacity, "", unreal.MaterialProperty.MP_OPACITY)
        errors = unreal.MaterialEditingLibrary.recompile_material(parent)
        if errors:
            raise RuntimeError("GSE glazing material compile failed: " + "; ".join(map(str, errors)))
        if not unreal.EditorAssetLibrary.save_asset(GLASS_PARENT_PATH, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save GSE glazing parent: {GLASS_PARENT_PATH}")
    return parent


def main() -> None:
    instance = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
    if not instance:
        raise RuntimeError(f"Missing project-owned GSE glazing material instance: {ASSET_PATH}")
    parent = glazing_parent()
    instance.set_editor_property("parent", parent)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        instance, "GSETint", TINT)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        instance, "GSEMetallic", METALLIC)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        instance, "GSEBaseRoughness", ROUGHNESS / 0.86)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        instance, "GSEGlassOpacity", OPACITY)
    if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save the GSE glazing material instance: {ASSET_PATH}")
    unreal.log("GOAL53_GSE_GLAZING_MATERIAL_UPDATED " + json.dumps({
        "asset": ASSET_PATH,
        "tint": [0.22, 0.40, 0.46],
        "metallic": METALLIC,
        "roughness": ROUGHNESS,
        "opacity": OPACITY,
        "parent": GLASS_PARENT_PATH,
        "source": "Original project-owned translucent dielectric laminated glass",
    }))


main()
