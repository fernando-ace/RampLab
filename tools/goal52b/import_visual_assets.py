"""Import Goal 52B source FBX/PNG assets into the existing runtime asset paths."""

from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE_DIR = ROOT / "tools/goal52b/assets"
CONTENT_TEXTURE_DIR = Path(unreal.Paths.project_content_dir()) / "RampLab/Textures"
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

FBX_ASSETS = (
    ("SM_GenericRegionalJet_G52B_v1.fbx", "/Game/RampLab/Aircraft", "SM_GenericRegionalJet"),
    ("SM_FuelServiceTruck.fbx", "/Game/RampLab/Vehicles", "SM_FuelServiceTruck"),
    ("SM_BaggageTractor.fbx", "/Game/RampLab/Vehicles", "SM_BaggageTractor"),
)

for filename, destination, name in FBX_ASSETS:
    source = SOURCE_DIR / filename
    if not source.is_file():
        raise FileNotFoundError(str(source))
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    static_data = options.get_editor_property("static_mesh_import_data")
    static_data.set_editor_property("combine_meshes", True)
    static_data.set_editor_property("auto_generate_collision", False)
    static_data.set_editor_property("generate_lightmap_u_vs", True)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", destination)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", options)
    ASSET_TOOLS.import_asset_tasks([task])
    mesh = unreal.EditorAssetLibrary.load_asset(destination + "/" + name)
    if not mesh:
        raise RuntimeError("Static mesh import failed: " + destination + "/" + name)
    materials = mesh.get_editor_property("static_materials")
    for index, material in enumerate(materials):
        slot = material.get_editor_property("material_slot_name")
        unreal.log("GOAL52B_MESH_SLOT asset={} index={} name={}".format(name, index, slot))
    bounds = mesh.get_bounds()
    unreal.log("GOAL52B_MESH_BOUNDS asset={} origin={} extent={}".format(name, bounds.origin, bounds.box_extent))

for name in ("T_AirportConcrete", "T_AirportAsphalt"):
    source = CONTENT_TEXTURE_DIR / (name + ".png")
    if not source.is_file():
        raise FileNotFoundError(str(source))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", "/Game/RampLab/Textures")
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    ASSET_TOOLS.import_asset_tasks([task])
    asset_path = "/Game/RampLab/Textures/" + name
    texture = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not texture:
        raise RuntimeError("Texture import failed: " + asset_path)
    texture.set_editor_property("srgb", True)
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
    unreal.log("GOAL52B_TEXTURE_READY path={} dimensions={}x{} srgb=true".format(
        asset_path, texture.get_editor_property("blueprint_width"), texture.get_editor_property("blueprint_height")))

unreal.log("GOAL52B_VISUAL_ASSET_IMPORT_COMPLETE")
