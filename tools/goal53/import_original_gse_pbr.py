"""Import original GSE detail maps and apply color-preserving PBR instances."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-gse/pbr"
DEST = "/Game/Goal53/GSE/PBR"
MASTER_PATH = DEST + "/M_GSE_SurfaceDetail"
MESH_PATHS = tuple(f"/Game/Goal53/GSE/{name}" for name in (
    "SM_RampLabBaggageTractor", "SM_RampLabBaggageTrailer",
    "SM_RampLabBaggageTractor_Variant1", "SM_RampLabBaggageTractor_Variant2",
    "SM_RampLabBaggageTractor_Variant3",
    "SM_RampLabBaggageTrailer_Variant1", "SM_RampLabBaggageTrailer_Variant2",
    "SM_RampLabBaggageTrailer_Variant3",
    "SM_RampLabBeltLoader", "SM_RampLabPushbackTractor",
    "SM_RampLabFuelServiceTruck"))

# Source names, linear base colors, metallic, and authored roughness from
# generate_original_gse.py. The new PBR maps preserve these material identities.
PALETTE = {
    "gse_safety_amber_enamel": ((0.92, 0.38, 0.035), 0.03, 0.42),
    "gse_deep_amber_panels": ((0.31, 0.105, 0.018), 0.03, 0.48),
    "gse_airline_services_blue_enamel": ((0.045, 0.18, 0.29), 0.04, 0.42),
    "gse_aviation_white_enamel": ((0.76, 0.74, 0.68), 0.03, 0.40),
    "gse_safety_red_enamel": ((0.62, 0.055, 0.022), 0.04, 0.42),
    "gse_molded_tire_rubber": ((0.022, 0.027, 0.029), 0.02, 0.86),
    # Readable dielectric glazing under the synthetic airport's restrained
    # reflection environment; avoid the near-black metallic cab treatment.
    "gse_smoked_laminated_glass": ((0.12, 0.23, 0.27), 0.03, 0.16),
    "gse_brushed_galvanized_steel": ((0.39, 0.43, 0.44), 0.72, 0.31),
    "gse_chassis_graphite": ((0.075, 0.09, 0.092), 0.55, 0.43),
    "gse_wheel_alloy": ((0.53, 0.56, 0.55), 0.78, 0.25),
    "gse_led_lens": ((1.0, 0.83, 0.48), 0.12, 0.19),
    "gse_tail_lamp": ((0.62, 0.025, 0.015), 0.08, 0.24),
    "gse_reflective_safety_tape": ((0.91, 0.83, 0.59), 0.10, 0.38),
    "gse_seat_vinyl": ((0.07, 0.083, 0.078), 0.02, 0.72),
    "trailer_graphite_weather_curtain": ((0.34, 0.39, 0.40), 0.06, 0.80),
    "baggage_navy_textile": ((0.035, 0.12, 0.24), 0.01, 0.82),
    "baggage_oxblood_textile": ((0.32, 0.055, 0.034), 0.01, 0.84),
    "baggage_canvas": ((0.48, 0.35, 0.19), 0.01, 0.88),
    "loader_reinforced_black_belt": ((0.04, 0.05, 0.05), 0.0, 0.82),
}


def safe_name(value: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", value.lower())).strip("_")


def import_texture(name: str, srgb: bool, compression: unreal.TextureCompressionSettings) -> unreal.Texture2D:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(SOURCE / f"{name}.png"))
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    path = f"{DEST}/{name}"
    texture = unreal.EditorAssetLibrary.load_asset(path)
    if not texture:
        raise RuntimeError(f"Texture import failed: {path}")
    texture.set_editor_property("srgb", srgb)
    texture.set_editor_property("compression_settings", compression)
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Texture save failed: {path}")
    return texture


def build_master(textures: dict[str, unreal.Texture2D]) -> unreal.Material:
    if unreal.EditorAssetLibrary.does_asset_exist(MASTER_PATH):
        if not unreal.EditorAssetLibrary.delete_asset(MASTER_PATH):
            raise RuntimeError(f"Could not replace {MASTER_PATH}")
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_GSE_SurfaceDetail", DEST, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError("Could not create GSE surface material")
    material.set_editor_property("used_with_instanced_static_meshes", True)

    editing = unreal.MaterialEditingLibrary

    def node(kind, name, texture, x, y, sampler=None):
        result = editing.create_material_expression(material, kind, x, y)
        if not result:
            raise RuntimeError(f"Could not create {name} material expression")
        result.set_editor_property("parameter_name", name)
        result.set_editor_property("texture", texture)
        if sampler is not None:
            result.set_editor_property("sampler_type", sampler)
        return result

    uv = editing.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    tint = editing.create_material_expression(material, unreal.MaterialExpressionVectorParameter, -650, 220)
    tint.set_editor_property("parameter_name", "GSETint")
    tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    albedo = node(unreal.MaterialExpressionTextureSampleParameter2D, "GSEMicroAlbedo",
                  textures["T_GSE_MicroAlbedo"], -650, 0)
    editing.connect_material_expressions(uv, "", albedo, "Coordinates")
    color = editing.create_material_expression(material, unreal.MaterialExpressionMultiply, -350, 0)
    editing.connect_material_expressions(albedo, "RGB", color, "A")
    editing.connect_material_expressions(tint, "", color, "B")
    editing.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)

    normal = node(unreal.MaterialExpressionTextureSampleParameter2D, "GSEMicroNormal",
                  textures["T_GSE_MicroNormal"], -650, 460,
                  unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    editing.connect_material_expressions(uv, "", normal, "Coordinates")
    editing.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)

    roughness = node(unreal.MaterialExpressionTextureSampleParameter2D, "GSEMicroRoughness",
                     textures["T_GSE_MicroRoughness"], -650, 700)
    editing.connect_material_expressions(uv, "", roughness, "Coordinates")
    roughness_scale = editing.create_material_expression(material, unreal.MaterialExpressionScalarParameter,
                                                         -650, 920)
    roughness_scale.set_editor_property("parameter_name", "GSEBaseRoughness")
    roughness_scale.set_editor_property("default_value", 1.0)
    scaled_roughness = editing.create_material_expression(material, unreal.MaterialExpressionMultiply, -350, 700)
    editing.connect_material_expressions(roughness, "R", scaled_roughness, "A")
    editing.connect_material_expressions(roughness_scale, "", scaled_roughness, "B")
    editing.connect_material_property(scaled_roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    metallic = editing.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -650, 1120)
    metallic.set_editor_property("parameter_name", "GSEMetallic")
    metallic.set_editor_property("default_value", 0.0)
    editing.connect_material_property(metallic, "", unreal.MaterialProperty.MP_METALLIC)
    errors = editing.recompile_material(material)
    if errors:
        raise RuntimeError("GSE material compile failed: " + "; ".join(str(error) for error in errors))
    if not unreal.EditorAssetLibrary.save_asset(MASTER_PATH, only_if_is_dirty=False):
        raise RuntimeError("Could not save GSE surface material")
    return material


def material_instance(name: str, parent: unreal.Material, tint: tuple[float, float, float],
                      metallic: float, roughness: float) -> unreal.MaterialInstanceConstant:
    path = f"{DEST}/MI_{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        f"MI_{name}", DEST, unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew())
    if not instance:
        raise RuntimeError(f"Could not create {path}")
    if name == "gse_smoked_laminated_glass":
        parent = glazing_parent(parent)
        tint = (0.22, 0.40, 0.46)
    instance.set_editor_property("parent", parent)
    editing = unreal.MaterialEditingLibrary
    editing.set_material_instance_vector_parameter_value(
        instance, "GSETint", unreal.LinearColor(*tint, 1.0))
    editing.set_material_instance_scalar_parameter_value(
        instance, "GSEMetallic", metallic)
    # The texture is authored around 0.86 mean roughness. This scalar rescales
    # it back to the physically distinct finish authored for each GSE part.
    editing.set_material_instance_scalar_parameter_value(
        instance, "GSEBaseRoughness", roughness / 0.86)
    if name == "gse_smoked_laminated_glass":
        editing.set_material_instance_scalar_parameter_value(instance, "GSEGlassOpacity", 0.48)
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {path}")
    return instance


def glazing_parent(opaque_parent: unreal.Material) -> unreal.Material:
    """Preserve translucent cab glass when regenerating the shared GSE palette."""
    path = f"{DEST}/M_GSE_Glazing"
    parent = unreal.EditorAssetLibrary.load_asset(path)
    if parent:
        return parent
    parent = unreal.EditorAssetLibrary.duplicate_asset(MASTER_PATH, path)
    if not parent:
        raise RuntimeError(f"Could not create dedicated GSE glazing parent: {path}")
    parent.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    parent.set_editor_property("two_sided", True)
    parent.set_editor_property("used_with_instanced_static_meshes", True)
    opacity = unreal.MaterialEditingLibrary.create_material_expression(
        parent, unreal.MaterialExpressionScalarParameter, 1120, 1500)
    opacity.set_editor_property("parameter_name", "GSEGlassOpacity")
    opacity.set_editor_property("default_value", 0.48)
    unreal.MaterialEditingLibrary.connect_material_property(
        opacity, "", unreal.MaterialProperty.MP_OPACITY)
    errors = unreal.MaterialEditingLibrary.recompile_material(parent)
    if errors:
        raise RuntimeError("GSE glazing material compile failed: " + "; ".join(map(str, errors)))
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save dedicated GSE glazing parent: {path}")
    return parent


def main() -> None:
    for name in ("T_GSE_MicroAlbedo", "T_GSE_MicroNormal", "T_GSE_MicroRoughness"):
        if not (SOURCE / f"{name}.png").is_file():
            raise FileNotFoundError(SOURCE / f"{name}.png")
    textures = {
        "T_GSE_MicroAlbedo": import_texture("T_GSE_MicroAlbedo", True, unreal.TextureCompressionSettings.TC_DEFAULT),
        "T_GSE_MicroNormal": import_texture("T_GSE_MicroNormal", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
        "T_GSE_MicroRoughness": import_texture("T_GSE_MicroRoughness", False, unreal.TextureCompressionSettings.TC_DEFAULT),
        "T_GSE_CurtainAlbedo": import_texture("T_GSE_CurtainAlbedo", True, unreal.TextureCompressionSettings.TC_DEFAULT),
        "T_GSE_CurtainNormal": import_texture("T_GSE_CurtainNormal", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
        "T_GSE_CurtainRoughness": import_texture("T_GSE_CurtainRoughness", False, unreal.TextureCompressionSettings.TC_DEFAULT),
    }
    parent = build_master(textures)
    instances = {key: material_instance(key, parent, color, metal, rough)
                 for key, (color, metal, rough) in PALETTE.items()}
    curtain = instances["trailer_graphite_weather_curtain"]
    for parameter, texture in (("GSEMicroAlbedo", textures["T_GSE_CurtainAlbedo"]),
                               ("GSEMicroNormal", textures["T_GSE_CurtainNormal"]),
                               ("GSEMicroRoughness", textures["T_GSE_CurtainRoughness"])):
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
            curtain, parameter, texture)
    if not unreal.EditorAssetLibrary.save_asset(curtain.get_path_name(), only_if_is_dirty=False):
        raise RuntimeError("Could not save the dedicated baggage-curtain material instance")

    planned_meshes = []
    for mesh_path in MESH_PATHS:
        mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
        if not mesh:
            source_name = mesh_path.rsplit("/", 1)[-1]
            if source_name in {
                "SM_RampLabBaggageTractor_Variant1",
                "SM_RampLabBaggageTractor_Variant2",
                "SM_RampLabBaggageTractor_Variant3",
            }:
                # Allow the reproducible two-step pipeline to create the new
                # paint MIs before the corresponding static meshes are imported.
                unreal.log(f"GOAL53_GSE_PBR_DEFERRED_MESH {mesh_path}")
                continue
            raise RuntimeError(f"Missing original static mesh: {mesh_path}")
        slots = list(mesh.get_editor_property("static_materials"))
        planned = []
        for slot in slots:
            source_material = slot.get_editor_property("material_interface")
            source_name = safe_name(source_material.get_name()) if source_material else ""
            try:
                slot_name = safe_name(str(slot.get_editor_property("material_slot_name")))
            except Exception:
                slot_name = ""
            candidates = [key for key in PALETTE
                          if source_name.startswith(key) or slot_name.startswith(key)]
            if candidates:
                planned.append((slot, instances[candidates[0]], slot_name or source_name))
        if not planned:
            names = []
            for slot in slots:
                material = slot.get_editor_property("material_interface")
                slot_name = slot.get_editor_property("material_slot_name")
                names.append({"material": safe_name(material.get_name()) if material else "<none>",
                              "slot": safe_name(str(slot_name))})
            raise RuntimeError(f"No generated GSE material slots matched palette: {mesh_path}; slots={names}")
        planned_meshes.append((mesh_path, mesh, slots, planned))

    assignments = []
    for mesh_path, mesh, slots, planned in planned_meshes:
        for slot, instance, _source in planned:
            slot.set_editor_property("material_interface", instance)
        mesh.set_editor_property("static_materials", slots)
        if not unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save material assignments for {mesh_path}")
        assignments.append({"mesh": mesh_path,
                            "slots": [{"source_material": source,
                                       "instance": instance.get_path_name()}
                                      for _slot, instance, source in planned]})

    pbr_dir = SOURCE
    result = {"material": MASTER_PATH,
              "maps": [{"file": name + ".png",
                        "sha256": hashlib.sha256((pbr_dir / (name + ".png")).read_bytes()).hexdigest().upper(),
                        "unreal_asset": f"{DEST}/{name}"}
                       for name in textures],
              "specialized_materials": [{
                  "instance": curtain.get_path_name(),
                  "texture_parameter_overrides": {
                      "GSEMicroAlbedo": "/Game/Goal53/GSE/PBR/T_GSE_CurtainAlbedo",
                      "GSEMicroNormal": "/Game/Goal53/GSE/PBR/T_GSE_CurtainNormal",
                      "GSEMicroRoughness": "/Game/Goal53/GSE/PBR/T_GSE_CurtainRoughness"},
                  "scope": "project-owned baggage-cart weather curtains only"}, {
                  "instance": instances["gse_smoked_laminated_glass"].get_path_name(),
                  "parent": f"{DEST}/M_GSE_Glazing",
                  "blend_mode": "translucent",
                  "two_sided": True,
                  "opacity": 0.48,
                  "scope": "original GSE operator-cab glazing only"}],
              "meshes": assignments,
              "rights": "Original project-owned procedural PBR detail maps; base material colors and asset geometry remain project-owned."}
    (pbr_dir / "unreal-import.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    unreal.log("GOAL53_ORIGINAL_GSE_PBR_READY " + json.dumps(result))


main()
