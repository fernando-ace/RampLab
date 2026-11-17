"""Import the extracted CC0 fence panel as a three LOD Unreal static mesh."""

from pathlib import Path
import hashlib
import json
import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
SOURCE = ROOT / "tools/goal53/assets/environment/modular_chainlink_fence/lods/SM_CC0PolyHavenFencePanel.fbx"
ASSET_PATH = "/Game/Goal53/Environment/SM_CC0PolyHavenFencePanel"
MANIFEST_PATH = ROOT / "tools/goal53/assets/environment/modular_chainlink_fence/fence-panel-provenance.json"

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_as_skeletal", False)
options.set_editor_property("import_materials", False)
options.set_editor_property("import_textures", False)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
mesh_options = options.get_editor_property("static_mesh_import_data")
mesh_options.set_editor_property("combine_meshes", True)
mesh_options.set_editor_property("auto_generate_collision", False)
mesh_options.set_editor_property("generate_lightmap_u_vs", True)
mesh_options.set_editor_property("import_mesh_lods", True)

task = unreal.AssetImportTask()
task.set_editor_property("filename", str(SOURCE))
task.set_editor_property("destination_path", "/Game/Goal53/Environment")
task.set_editor_property("destination_name", "SM_CC0PolyHavenFencePanel")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("options", options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

mesh = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
if mesh is None or mesh.get_num_lods() != 3:
    raise RuntimeError(f"Expected 3-LOD static mesh import: {ASSET_PATH}")

for slot in mesh.get_editor_property("static_materials"):
    slot_name = slot.get_editor_property("material_slot_name")
    material_path = f"/Game/Goal53/Environment/{slot_name}"
    material = unreal.EditorAssetLibrary.load_asset(material_path)
    if material is None:
        raise RuntimeError(f"Missing already-imported CC0 material {material_path}")
    slot.set_editor_property("material_interface", material)

unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False)
manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
manifest["unreal_import"] = {
    "asset": ASSET_PATH,
    "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
    "lod_count": mesh.get_num_lods(),
    "material_slots": [str(slot.get_editor_property("material_slot_name"))
                        for slot in mesh.get_editor_property("static_materials")],
    "bounds_cm": [mesh.get_bounds().box_extent.x * 2,
                   mesh.get_bounds().box_extent.y * 2,
                   mesh.get_bounds().box_extent.z * 2],
}
MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_CC0_FENCE_PANEL_IMPORTED " + json.dumps(manifest["unreal_import"]))
