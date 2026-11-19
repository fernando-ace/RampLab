"""Refresh the readable dielectric GSE glazing material instance in Unreal."""
from __future__ import annotations

import json

import unreal


ASSET_PATH = "/Game/Goal53/GSE/PBR/MI_gse_smoked_laminated_glass"
TINT = unreal.LinearColor(0.12, 0.23, 0.27, 1.0)
METALLIC = 0.03
ROUGHNESS = 0.16


def main() -> None:
    instance = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
    if not instance:
        raise RuntimeError(f"Missing project-owned GSE glazing material instance: {ASSET_PATH}")
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        instance, "GSETint", TINT)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        instance, "GSEMetallic", METALLIC)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
        instance, "GSEBaseRoughness", ROUGHNESS / 0.86)
    if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save the GSE glazing material instance: {ASSET_PATH}")
    unreal.log("GOAL53_GSE_GLAZING_MATERIAL_UPDATED " + json.dumps({
        "asset": ASSET_PATH,
        "tint": [0.12, 0.23, 0.27],
        "metallic": METALLIC,
        "roughness": ROUGHNESS,
        "source": "Original project-owned dielectric laminated glass",
    }))


main()
