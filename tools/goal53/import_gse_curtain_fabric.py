"""Import and bind the project-authored baggage-curtain PBR maps in Unreal."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-gse/pbr"
DESTINATION = "/Game/Goal53/GSE/PBR"
INSTANCE_PATH = DESTINATION + "/MI_trailer_graphite_weather_curtain"
MAPS = (
    ("T_GSE_CurtainAlbedo", True, unreal.TextureCompressionSettings.TC_DEFAULT, "GSEMicroAlbedo"),
    ("T_GSE_CurtainNormal", False, unreal.TextureCompressionSettings.TC_NORMALMAP, "GSEMicroNormal"),
    ("T_GSE_CurtainRoughness", False, unreal.TextureCompressionSettings.TC_DEFAULT, "GSEMicroRoughness"),
)
# Keep coated baggage covers in a weathered graphite/slate range under the
# bright synthetic apron lighting, while retaining the authored fabric maps.
CURTAIN_TINT = (0.20, 0.24, 0.25)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def import_texture(name: str, srgb: bool, compression: unreal.TextureCompressionSettings) -> unreal.Texture2D:
    source = SOURCE / f"{name}.png"
    if not source.is_file():
        raise FileNotFoundError(source)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", DESTINATION)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset_path = f"{DESTINATION}/{name}"
    texture = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not texture:
        raise RuntimeError(f"Could not import curtain texture {asset_path}")
    texture.set_editor_property("srgb", srgb)
    texture.set_editor_property("compression_settings", compression)
    if not unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save curtain texture {asset_path}")
    return texture


def main() -> None:
    instance = unreal.EditorAssetLibrary.load_asset(INSTANCE_PATH)
    if not instance:
        raise RuntimeError(f"Missing existing baggage-curtain material instance {INSTANCE_PATH}")

    records = []
    imported = []
    for name, srgb, compression, parameter in MAPS:
        texture = import_texture(name, srgb, compression)
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(instance, parameter, texture)
        imported.append((parameter, texture))
        records.append({
            "file": name + ".png",
            "sha256": sha256(SOURCE / (name + ".png")),
            "unreal_asset": texture.get_path_name(),
            "parameter": parameter,
        })

    getter = getattr(unreal.MaterialEditingLibrary, "get_material_instance_texture_parameter_value", None)
    if getter is None:
        raise RuntimeError("Unreal MaterialEditingLibrary cannot verify texture-parameter overrides")
    for parameter, expected in imported:
        actual = getter(instance, parameter)
        if actual is None or actual.get_path_name() != expected.get_path_name():
            raise RuntimeError(f"Curtain texture override failed for {parameter}")

    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        instance, "GSETint", unreal.LinearColor(*CURTAIN_TINT, 1.0))
    tint_getter = getattr(unreal.MaterialEditingLibrary, "get_material_instance_vector_parameter_value", None)
    if tint_getter is None:
        raise RuntimeError("Unreal MaterialEditingLibrary cannot verify the curtain tint override")
    actual_tint = tint_getter(instance, "GSETint")
    if actual_tint is None or any(abs(actual - expected) > 1e-3 for actual, expected in zip(
            (actual_tint.r, actual_tint.g, actual_tint.b), CURTAIN_TINT)):
        raise RuntimeError(f"Curtain tint override failed: {actual_tint}")

    if not unreal.EditorAssetLibrary.save_asset(INSTANCE_PATH, only_if_is_dirty=False):
        raise RuntimeError("Could not save the baggage-curtain material instance")

    result = {
        "material_instance": INSTANCE_PATH,
        "textures": records,
        "scope": "Project-owned baggage-cart curtains; other GSE material instances and simulator assets are unchanged.",
        "tint": list(CURTAIN_TINT),
        "rights": "Original deterministic project-authored texture maps; no source imagery or third-party texture data.",
    }
    output = SOURCE / "curtain-fabric-unreal-import.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    unreal.log("GOAL53_CURTAIN_FABRIC_IMPORTED " + json.dumps(result))


main()
