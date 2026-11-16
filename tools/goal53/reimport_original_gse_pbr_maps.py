"""Refresh existing Unreal PBR texture assets after deterministic map edits."""
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/original-gse/pbr"
DEST = "/Game/Goal53/GSE/PBR"
MAPS = (
    ("T_GSE_MicroAlbedo", True, unreal.TextureCompressionSettings.TC_DEFAULT),
    ("T_GSE_MicroNormal", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
    ("T_GSE_MicroRoughness", False, unreal.TextureCompressionSettings.TC_DEFAULT),
)

for name, srgb, compression in MAPS:
    source = SOURCE / f"{name}.png"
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
    asset = unreal.EditorAssetLibrary.load_asset(f"{DEST}/{name}")
    if not asset:
        raise RuntimeError(f"Texture reimport failed: {name}")
    asset.set_editor_property("srgb", srgb)
    asset.set_editor_property("compression_settings", compression)
    if not unreal.EditorAssetLibrary.save_asset(f"{DEST}/{name}", only_if_is_dirty=False):
        raise RuntimeError(f"Texture save failed: {name}")
    unreal.log(f"GOAL53_ORIGINAL_GSE_PBR_MAP_UPDATED {name} {source.stat().st_size}")
