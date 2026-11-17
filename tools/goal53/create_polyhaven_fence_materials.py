"""Create a CC0 fence wire material that preserves chain-link transparency."""

import json
from pathlib import Path

import unreal


MATERIAL_PATH = "/Game/Goal53/Environment/M_CC0PolyHavenFenceWireMasked"
MESH_PATH = "/Game/Goal53/Environment/SM_CC0PolyHavenFencePanel"
TEXTURE_ROOT = "/Game/Goal53/Environment"
POSTS_MATERIAL_PATH = "/Game/Goal53/Environment/modular_chainlink_fence_posts"
SOURCE_TEXTURE_ROOT = (Path(__file__).resolve().parent / "assets/environment/"
                       "modular_chainlink_fence/textures")
TEXTURE_NAMES = {
    "albedo": "modular_chainlink_fence_wire_diff_1k",
    "normal": "modular_chainlink_fence_wire_nor_gl_1k",
    "arm": "modular_chainlink_fence_wire_arm_1k",
}


def require_asset(path):
    value = unreal.EditorAssetLibrary.load_asset(path)
    if value is None:
        raise RuntimeError(f"Missing imported CC0 fence dependency: {path}")
    return value


for name in TEXTURE_NAMES.values():
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(SOURCE_TEXTURE_ROOT / f"{name}.jpg"))
    task.set_editor_property("destination_path", TEXTURE_ROOT)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
textures = {key: require_asset(f"{TEXTURE_ROOT}/{name}")
            for key, name in TEXTURE_NAMES.items()}
textures["normal"].set_editor_property(
    "compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
textures["normal"].set_editor_property("srgb", False)
textures["arm"].set_editor_property("srgb", False)

if unreal.EditorAssetLibrary.does_asset_exist(MATERIAL_PATH):
    if not unreal.EditorAssetLibrary.delete_asset(MATERIAL_PATH):
        raise RuntimeError(f"Could not replace generated material: {MATERIAL_PATH}")
material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    "M_CC0PolyHavenFenceWireMasked", "/Game/Goal53/Environment",
    unreal.Material, unreal.MaterialFactoryNew())
if material is None:
    raise RuntimeError("Unable to create masked fence material")
material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
material.set_editor_property("two_sided", True)
material.set_editor_property("opacity_mask_clip_value", 0.08)

editing = unreal.MaterialEditingLibrary


def expression(kind, x, y):
    node = editing.create_material_expression(material, kind, x, y)
    if node is None:
        raise RuntimeError(f"Could not create material expression {kind.__name__}")
    return node


uv = expression(unreal.MaterialExpressionTextureCoordinate, -900, 0)
albedo = expression(unreal.MaterialExpressionTextureSampleParameter2D, -650, 0)
albedo.set_editor_property("parameter_name", "FenceWireAlbedo")
albedo.set_editor_property("texture", textures["albedo"])
editing.connect_material_expressions(uv, "", albedo, "Coordinates")
editing.connect_material_property(albedo, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
editing.connect_material_property(albedo, "G", unreal.MaterialProperty.MP_OPACITY_MASK)

normal = expression(unreal.MaterialExpressionTextureSampleParameter2D, -650, 280)
normal.set_editor_property("parameter_name", "FenceWireNormal")
normal.set_editor_property("texture", textures["normal"])
normal.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
editing.connect_material_expressions(uv, "", normal, "Coordinates")
editing.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)

arm = expression(unreal.MaterialExpressionTextureSampleParameter2D, -650, 560)
arm.set_editor_property("parameter_name", "FenceWireAO_Roughness_Metallic")
arm.set_editor_property("texture", textures["arm"])
editing.connect_material_expressions(uv, "", arm, "Coordinates")
editing.connect_material_property(arm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
editing.connect_material_property(arm, "B", unreal.MaterialProperty.MP_METALLIC)

mesh = require_asset(MESH_PATH)
slots = mesh.get_editor_property("static_materials")
wire_index = next((i for i, slot in enumerate(slots)
                   if str(slot.get_editor_property("material_slot_name")) == "modular_chainlink_fence_wire"), None)
posts_index = next((i for i, slot in enumerate(slots)
                    if str(slot.get_editor_property("material_slot_name")) == "modular_chainlink_fence_posts"), None)
if wire_index is None or posts_index is None:
    raise RuntimeError("Imported fence mesh is missing its wire or posts material slot")
mesh.set_material(wire_index, material)
posts_material = require_asset(POSTS_MATERIAL_PATH)
mesh.set_material(posts_index, posts_material)

for path in (MATERIAL_PATH, MESH_PATH):
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Unable to save {path}")
errors = editing.recompile_material(material)
if errors:
    raise RuntimeError("Fence material compilation failed: " + "; ".join(str(x) for x in errors))
unreal.EditorAssetLibrary.save_asset(MATERIAL_PATH, only_if_is_dirty=False)

record = {
    "material": MATERIAL_PATH,
    "mesh": MESH_PATH,
    "posts_material": POSTS_MATERIAL_PATH,
    "license": "Poly Haven CC0 1.0",
    "wire_albedo": TEXTURE_NAMES["albedo"],
    "wire_mask_channel": "green channel of CC0 wire diffuse texture; masked blend, clip 0.08",
    "normal": TEXTURE_NAMES["normal"],
    "arm": TEXTURE_NAMES["arm"],
    "blend_mode": "masked",
    "two_sided": True,
    "material_compile_errors": [],
}
manifest_path = Path(unreal.Paths.project_dir()).resolve().parents[1] / (
    "tools/goal53/assets/environment/modular_chainlink_fence/fence-panel-provenance.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
manifest["unreal_wire_material"] = record
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
unreal.log("GOAL53_CC0_FENCE_MASKED_MATERIAL_READY " + json.dumps(record))
