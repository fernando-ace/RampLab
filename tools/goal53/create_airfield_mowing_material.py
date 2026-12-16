"""Add subtle runway-aligned mowing variation to the synthetic terrain material."""
import json
from pathlib import Path

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = "/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV6"
DEST = "/Game/RampLab/Materials/M_DemoAirportTerrainMowing"
OUTPUT = ROOT / "tools/goal53/assets/pavement/terrain-mowing/unreal-import.json"
editing = unreal.MaterialEditingLibrary
material = (unreal.EditorAssetLibrary.load_asset(DEST)
            if unreal.EditorAssetLibrary.does_asset_exist(DEST)
            else unreal.EditorAssetLibrary.duplicate_asset(SOURCE, DEST))
if not material:
    raise RuntimeError(f"Cannot create {DEST}")

nodes = editing.get_material_expressions(material)
already_connected = any(type(n).__name__ == "MaterialExpressionScalarParameter"
                        and str(n.get_editor_property("parameter_name")) == "MowContrast" for n in nodes)
if not already_connected:
    base = editing.get_material_property_input_node(material, unreal.MaterialProperty.MP_BASE_COLOR)
    if not base:
        raise RuntimeError("Source terrain has no base color input")
    output_name = editing.get_material_property_input_node_output_name(material, unreal.MaterialProperty.MP_BASE_COLOR)

    def node(kind, x, y):
        return editing.create_material_expression(material, kind, x, y)

    position = node(unreal.MaterialExpressionWorldPosition, -1000, 1400)
    lateral = node(unreal.MaterialExpressionComponentMask, -800, 1400)
    lateral.set_editor_property("r", False)
    lateral.set_editor_property("g", True)
    lateral.set_editor_property("b", False)
    lateral.set_editor_property("a", False)
    if not editing.connect_material_expressions(position, "", lateral, ""):
        raise RuntimeError("Could not connect world position to lateral mask")
    scale = node(unreal.MaterialExpressionConstant, -800, 1570)
    scale.set_editor_property("r", 1.0 / 2400.0)
    phase = node(unreal.MaterialExpressionMultiply, -590, 1400)
    editing.connect_material_expressions(lateral, "", phase, "A")
    editing.connect_material_expressions(scale, "", phase, "B")
    wave = node(unreal.MaterialExpressionSine, -400, 1400)
    wave.set_editor_property("period", 1.0)
    if not editing.connect_material_expressions(phase, "", wave, ""):
        raise RuntimeError("Could not connect phase to sine")
    contrast = node(unreal.MaterialExpressionScalarParameter, -400, 1580)
    contrast.set_editor_property("parameter_name", "MowContrast")
    contrast.set_editor_property("default_value", 0.025)
    amount = node(unreal.MaterialExpressionMultiply, -190, 1400)
    editing.connect_material_expressions(wave, "", amount, "A")
    editing.connect_material_expressions(contrast, "", amount, "B")
    factor = node(unreal.MaterialExpressionAdd, 20, 1400)
    one = node(unreal.MaterialExpressionConstant, -190, 1580)
    one.set_editor_property("r", 1.0)
    editing.connect_material_expressions(amount, "", factor, "A")
    editing.connect_material_expressions(one, "", factor, "B")
    color = node(unreal.MaterialExpressionMultiply, 250, 1200)
    editing.connect_material_expressions(base, str(output_name), color, "A")
    editing.connect_material_expressions(factor, "", color, "B")
    editing.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
else:
    # Older editor versions expose unary material pins as unnamed inputs.
    wave = next(n for n in nodes if type(n).__name__ == "MaterialExpressionSine")
    if not any(editing.get_inputs_for_material_expression(material, wave)):
        phase = next(n for n in nodes if n.get_name() == "MaterialExpressionMultiply_6")
        lateral = editing.get_inputs_for_material_expression(material, phase)[0]
        position = editing.create_material_expression(material, unreal.MaterialExpressionWorldPosition, -1000, 1400)
        if not editing.connect_material_expressions(position, "", lateral, ""):
            raise RuntimeError("Could not repair lateral mask input")
        if not editing.connect_material_expressions(phase, "", wave, ""):
            raise RuntimeError("Could not repair sine input")

contrast = next(n for n in editing.get_material_expressions(material)
                if type(n).__name__ == "MaterialExpressionScalarParameter"
                and str(n.get_editor_property("parameter_name")) == "MowContrast")
contrast.set_editor_property("default_value", 0.025)

errors = editing.recompile_material(material)
if errors:
    raise RuntimeError("Terrain material compilation failed: " + str(errors))
if not unreal.EditorAssetLibrary.save_asset(DEST, only_if_is_dirty=False):
    raise RuntimeError("Could not save terrain material")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
record = {"source": SOURCE, "material": DEST, "period_m": 24.0,
          "relative_brightness_amplitude": 0.025, "texture_samples_added": 0,
          "license": "Original RampLab material graph with existing CC0 PBR inputs",
          "purpose": "Visual-only mowing direction across synthetic airfield turf"}
OUTPUT.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_AIRFIELD_MOWING_READY " + json.dumps(record))
