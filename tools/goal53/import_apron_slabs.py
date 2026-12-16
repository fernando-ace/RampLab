"""Import the original apron slab texture for packaged visual review."""
from pathlib import Path
import unreal

root = Path(unreal.Paths.project_dir()).resolve().parents[1]
source = root / "tools/goal53/assets/pavement/apron-slabs/apron_slabs.png"
destination = "/Game/Goal53/Materials/Pavement/apron-slabs"
asset_path = destination + "/T_RampLabApronSlabs"
if not source.is_file():
    raise FileNotFoundError(source)
task = unreal.AssetImportTask()
for key, value in (("filename", str(source)), ("destination_path", destination),
                   ("destination_name", "T_RampLabApronSlabs"), ("automated", True),
                   ("replace_existing", True), ("save", True)):
    task.set_editor_property(key, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(asset_path)
if not texture:
    raise RuntimeError(f"Import failed for {asset_path}")
texture.set_editor_property("srgb", True)
texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
if not unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False):
    raise RuntimeError(f"Save failed for {asset_path}")
unreal.log(f"GOAL53_APRON_SLABS_IMPORTED {asset_path}")
