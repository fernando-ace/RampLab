"""Import RampLab's generated seamless concrete albedo into the Unreal project."""
from pathlib import Path
import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/pavement/original-ramp-lab-concrete/albedo.png"
DESTINATION = "/Game/Goal53/Materials/Pavement/original-ramp-lab-concrete"
OBJECT_PATH = DESTINATION + "/T_RampLabConcreteAlbedo"

if not SOURCE.is_file():
    raise FileNotFoundError(str(SOURCE))
task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", DESTINATION)
task.set_editor_property("destination_name", "T_RampLabConcreteAlbedo")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
texture = unreal.EditorAssetLibrary.load_asset(OBJECT_PATH)
if not texture:
    raise RuntimeError("Generated concrete albedo import failed: " + OBJECT_PATH)
texture.set_editor_property("srgb", True)
texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
unreal.EditorAssetLibrary.save_asset(OBJECT_PATH, only_if_is_dirty=False)
unreal.log("GOAL53_ORIGINAL_CONCRETE_IMPORTED " + OBJECT_PATH)
