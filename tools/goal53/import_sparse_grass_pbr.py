"""Import Poly Haven Sparse Grass and derive a PBR terrain master from V3."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/pavement/sparse_grass"
DEST = "/Game/Goal53/Materials/Pavement/sparse_grass"
SOURCE_MATERIAL = "/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV3"
DEST_MATERIAL = "/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV4"
MAPS = (
    ("sparse_grass_diff_2k", True, unreal.TextureCompressionSettings.TC_DEFAULT),
    ("sparse_grass_nor_gl_2k", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
    ("sparse_grass_rough_2k", False, unreal.TextureCompressionSettings.TC_DEFAULT),
)


def asset_path(name: str) -> str:
    return f"{DEST}/{name}"


def import_map(name: str, srgb: bool, compression: unreal.TextureCompressionSettings) -> unreal.Texture2D:
    source = SOURCE / f"{name}.jpg"
    if not source.is_file():
        raise FileNotFoundError(source)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(asset_path(name))
    if not texture:
        raise RuntimeError(f"Texture import failed: {asset_path(name)}")
    texture.set_editor_property("srgb", srgb)
    texture.set_editor_property("compression_settings", compression)
    unreal.EditorAssetLibrary.save_asset(asset_path(name), only_if_is_dirty=False)
    return texture


def texture_parameter_exists(material: unreal.Material, name: str) -> bool:
    return any(
        type(expression).__name__ == "MaterialExpressionTextureSampleParameter2D"
        and expression.get_editor_property("parameter_name") == name
        for expression in unreal.MaterialEditingLibrary.get_material_expressions(material)
    )


def add_world_sample(material: unreal.Material, parameter: str, texture: unreal.Texture2D,
                     uv_scale: float, x: int, y: int, sampler: unreal.MaterialSamplerType | None = None):
    editing = unreal.MaterialEditingLibrary
    position = editing.create_material_expression(material, unreal.MaterialExpressionWorldPosition, x - 640, y)
    xy = editing.create_material_expression(material, unreal.MaterialExpressionComponentMask, x - 450, y)
    xy.set_editor_property("r", True)
    xy.set_editor_property("g", True)
    xy.set_editor_property("b", False)
    xy.set_editor_property("a", False)
    editing.connect_material_expressions(position, "", xy, "Input")
    scale = editing.create_material_expression(material, unreal.MaterialExpressionScalarParameter, x - 440, y + 190)
    scale.set_editor_property("parameter_name", parameter + "WorldUvPerCentimeter")
    scale.set_editor_property("default_value", uv_scale)
    multiply = editing.create_material_expression(material, unreal.MaterialExpressionMultiply, x - 210, y)
    editing.connect_material_expressions(xy, "", multiply, "A")
    editing.connect_material_expressions(scale, "", multiply, "B")
    sample = editing.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, x + 20, y)
    sample.set_editor_property("parameter_name", parameter)
    sample.set_editor_property("texture", texture)
    if sampler is not None:
        sample.set_editor_property("sampler_type", sampler)
    editing.connect_material_expressions(multiply, "", sample, "Coordinates")
    return sample


def main() -> None:
    textures = {name: import_map(name, srgb, compression) for name, srgb, compression in MAPS}
    if not unreal.EditorAssetLibrary.does_asset_exist(DEST_MATERIAL):
        material = unreal.EditorAssetLibrary.duplicate_asset(SOURCE_MATERIAL, DEST_MATERIAL)
    else:
        material = unreal.EditorAssetLibrary.load_asset(DEST_MATERIAL)
    if not material:
        raise RuntimeError(f"Unable to duplicate/load terrain material: {DEST_MATERIAL}")

    editing = unreal.MaterialEditingLibrary
    if not texture_parameter_exists(material, "SparseGrassNormal"):
        normal = add_world_sample(
            material, "SparseGrassNormal", textures["sparse_grass_nor_gl_2k"], 0.005, -430, -430,
            unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        editing.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    if not texture_parameter_exists(material, "SparseGrassRoughness"):
        roughness = add_world_sample(
            material, "SparseGrassRoughness", textures["sparse_grass_rough_2k"], 0.005, -430, -880)
        editing.connect_material_property(roughness, "R", unreal.MaterialProperty.MP_ROUGHNESS)

    errors = editing.recompile_material(material)
    if errors:
        raise RuntimeError("Terrain PBR material compile failed: " + "; ".join(str(item) for item in errors))
    if not unreal.EditorAssetLibrary.save_asset(DEST_MATERIAL, only_if_is_dirty=False):
        raise RuntimeError(f"Unable to save terrain material: {DEST_MATERIAL}")

    records = []
    for name, _srgb, _compression in MAPS:
        path = SOURCE / f"{name}.jpg"
        records.append({"name": name, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper(),
                        "asset": asset_path(name), "bytes": path.stat().st_size})
    result = {"material_source": SOURCE_MATERIAL, "material": DEST_MATERIAL, "maps": records,
              "normal_world_uv_per_centimeter": 0.005, "roughness_world_uv_per_centimeter": 0.005}
    (SOURCE / "unreal-import.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    unreal.log("GOAL53_SPARSE_GRASS_PBR_READY " + json.dumps(result))


main()
