"""Import the selected Poly Haven CC0 Asphalt 01 maps into the Goal 53 project."""
import json
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/pavement/asphalt_01"
DESTINATION = "/Game/Goal53/Materials/Pavement/asphalt_01"
MAPS = [
    ("asphalt_01_diff_1k.jpg", True, unreal.TextureCompressionSettings.TC_DEFAULT),
    ("asphalt_01_nor_gl_1k.exr", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
    ("asphalt_01_rough_1k.jpg", False, unreal.TextureCompressionSettings.TC_DEFAULT),
]

results = []
for filename, srgb, compression in MAPS:
    source = SOURCE / filename
    if not source.is_file():
        raise FileNotFoundError(str(source))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", DESTINATION)
    task.set_editor_property("destination_name", source.stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset_path = f"{DESTINATION}/{source.stem}"
    texture = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not texture:
        raise RuntimeError(f"Texture import failed: {asset_path}")
    texture.set_editor_property("srgb", srgb)
    texture.set_editor_property("compression_settings", compression)
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
    results.append({"asset": asset_path, "bytes": source.stat().st_size, "srgb": srgb})

unreal.log("GOAL53_ASPHALT01_IMPORTED " + json.dumps(results))
