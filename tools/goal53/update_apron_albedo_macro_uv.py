"""Separate broad apron albedo scale from micro PBR world UVs."""
from __future__ import annotations

import json
from pathlib import Path

import unreal


MATERIAL_PATH = "/Game/Goal53/Materials/M_RampLabApronConcretePBR"
PARAMETER = "SurfaceAlbedoWorldUvPerCentimeter"
VALUE = 1.0 / 102400.0  # one albedo repeat per 102.4 m; micro maps stay at 2.083 m


def parameter_expression(material, expression_type, parameter_name):
    for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
        if isinstance(expression, expression_type):
            if expression.get_editor_property("parameter_name") == parameter_name:
                return expression
    return None


def main() -> None:
    material = unreal.EditorAssetLibrary.load_asset(MATERIAL_PATH)
    if not material:
        raise RuntimeError(f"Missing apron material: {MATERIAL_PATH}")
    albedo = parameter_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, "SurfaceTexture")
    if not albedo:
        raise RuntimeError("Apron material has no SurfaceTexture albedo parameter")

    editing = unreal.MaterialEditingLibrary
    nodes = editing.get_material_expressions(material)
    scale = parameter_expression(material, unreal.MaterialExpressionScalarParameter, PARAMETER)
    if not scale:
        scale = editing.create_material_expression(
            material, unreal.MaterialExpressionScalarParameter, -1480, -40)
        scale.set_editor_property("parameter_name", PARAMETER)
    scale.set_editor_property("default_value", VALUE)

    world_position = next((node for node in nodes
                           if isinstance(node, unreal.MaterialExpressionWorldPosition)), None)
    if world_position is None:
        world_position = editing.create_material_expression(
            material, unreal.MaterialExpressionWorldPosition, -1480, -260)
    world_xy = next((node for node in nodes
                     if isinstance(node, unreal.MaterialExpressionComponentMask)
                     and node.get_editor_property("r")
                     and node.get_editor_property("g")
                     and not node.get_editor_property("b")), None)
    if world_xy is None:
        world_xy = editing.create_material_expression(
            material, unreal.MaterialExpressionComponentMask, -1280, -260)
        world_xy.set_editor_property("r", True)
        world_xy.set_editor_property("g", True)
        world_xy.set_editor_property("b", False)
        world_xy.set_editor_property("a", False)
    # Node pin inspection is not stable across Unreal Python versions. Use a
    # dedicated described multiply node and rewire the albedo input.
    uv = next((node for node in nodes
               if isinstance(node, unreal.MaterialExpressionMultiply)
               and node.get_editor_property("desc") == "GOAL53_SurfaceAlbedoWorldUV"), None)
    if not uv:
        uv = editing.create_material_expression(
            material, unreal.MaterialExpressionMultiply, -1080, -80)
        uv.set_editor_property("desc", "GOAL53_SurfaceAlbedoWorldUV")
    editing.connect_material_expressions(world_position, "", world_xy, "Input")
    editing.connect_material_expressions(world_xy, "", uv, "A")
    editing.connect_material_expressions(scale, "", uv, "B")
    editing.connect_material_expressions(uv, "", albedo, "Coordinates")

    errors = editing.recompile_material(material)
    if errors:
        raise RuntimeError("Apron material compile failed: " + "; ".join(map(str, errors)))
    if not unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save apron material: {MATERIAL_PATH}")
    record = {
        "asset": MATERIAL_PATH,
        "albedo_uv_parameter": PARAMETER,
        "albedo_repeat_m": 102.4,
        "albedo_texture": "Original RampLab project-authored seamless albedo",
        "albedo_provenance": "tools/goal53/assets/pavement/original-ramp-lab-concrete/provenance.json",
        "micro_uv_parameter": "WorldUvPerCentimeter",
        "micro_repeat_m": 2.083,
        "micro_channels": ["OpenGL tangent-space normal", "roughness"],
        "macro_texture": "/Game/Goal53/Materials/Pavement/apron_macro/T_ApronMacroVariation",
        "scope": "Synthetic Demo Airport apron material only; no geometry changes",
    }
    output = Path(unreal.Paths.project_dir()).resolve().parents[1] / "evidence/goal53/runtime/apron-albedo-macro-uv-material.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    unreal.log("GOAL53_APRON_ALBEDO_MACRO_UV " + json.dumps(record))


main()
