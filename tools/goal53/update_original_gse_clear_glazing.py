"""Create a clearer GSE cab-glass instance and bind it to imported glass slots.

This targeted import leaves the existing smoked-glass material and every other
GSE material untouched. It is safe to rerun and records exact changed slots.
Run with UnrealEditor-Cmd.exe -ExecutePythonScript.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
DEST = "/Game/Goal53/GSE/PBR"
PARENT_PATH = f"{DEST}/M_GSE_Glazing"
INSTANCE_PATH = f"{DEST}/MI_gse_clear_laminated_glass"
MESH_NAMES = (
    "SM_RampLabBaggageTractor",
    "SM_RampLabBaggageTractor_Variant1",
    "SM_RampLabBaggageTractor_Variant2",
    "SM_RampLabBaggageTractor_Variant3",
    "SM_RampLabPushbackTractor",
    "SM_RampLabFuelServiceTruck",
)
command_line = unreal.SystemLibrary.get_command_line()
mesh_filter = []
if "-Goal53GlazingMeshes=" in command_line:
    mesh_filter = command_line.split("-Goal53GlazingMeshes=", 1)[1].split()[0].split(",")
    unknown = set(mesh_filter).difference(MESH_NAMES)
    if unknown:
        raise ValueError("Unknown GSE glazing mesh(es): " + ", ".join(sorted(unknown)))
selected_meshes = tuple(name for name in MESH_NAMES if not mesh_filter or name in mesh_filter)
SOURCE_SLOT_FRAGMENT = "smoked_laminated_glass"
SEAT_SLOT_FRAGMENT = "seat_vinyl"
TINT = unreal.LinearColor(0.94, 0.98, 1.0, 1.0)
OPACITY = 0.08
ROUGHNESS = 0.20
# Medium-charcoal work-vehicle upholstery stays readable through the clear
# glazing at the fixed packaged-runtime views while remaining non-emissive.
SEAT_TINT = unreal.LinearColor(0.30, 0.32, 0.31, 1.0)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def create_instance(parent: unreal.Material) -> unreal.MaterialInstanceConstant:
    instance = unreal.EditorAssetLibrary.load_asset(INSTANCE_PATH)
    if not instance:
        instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_gse_clear_laminated_glass", DEST,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
    if not instance:
        raise RuntimeError(f"Could not create {INSTANCE_PATH}")
    instance.set_editor_property("parent", parent)
    editing = unreal.MaterialEditingLibrary
    editing.set_material_instance_vector_parameter_value(instance, "GSETint", TINT)
    editing.set_material_instance_scalar_parameter_value(instance, "GSEMetallic", 0.03)
    editing.set_material_instance_scalar_parameter_value(
        instance, "GSEBaseRoughness", ROUGHNESS / 0.86)
    editing.set_material_instance_scalar_parameter_value(
        instance, "GSEGlassOpacity", OPACITY)
    if not unreal.EditorAssetLibrary.save_asset(INSTANCE_PATH, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {INSTANCE_PATH}")
    return instance


def create_seat_instance(parent: unreal.Material) -> unreal.MaterialInstanceConstant:
    path = f"{DEST}/MI_gse_operator_seat_graphite"
    instance = unreal.EditorAssetLibrary.load_asset(path)
    if not instance:
        instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_gse_operator_seat_graphite", DEST,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
    if not instance:
        raise RuntimeError(f"Could not create {path}")
    instance.set_editor_property("parent", parent)
    editing = unreal.MaterialEditingLibrary
    editing.set_material_instance_vector_parameter_value(instance, "GSETint", SEAT_TINT)
    editing.set_material_instance_scalar_parameter_value(instance, "GSEMetallic", 0.02)
    editing.set_material_instance_scalar_parameter_value(instance, "GSEBaseRoughness", 0.78 / 0.86)
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {path}")
    return instance


def main() -> None:
    parent = unreal.EditorAssetLibrary.load_asset(PARENT_PATH)
    if not parent:
        raise RuntimeError(f"Missing translucent parent material: {PARENT_PATH}")
    if parent.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_TRANSLUCENT:
        raise RuntimeError("GSE glazing parent is not translucent")
    opaque_parent = unreal.EditorAssetLibrary.load_asset(f"{DEST}/M_GSE_SurfaceDetail")
    if not opaque_parent:
        raise RuntimeError("Missing opaque GSE PBR parent material")
    instance = create_instance(parent)
    seat_instance = create_seat_instance(opaque_parent)
    updated = []
    for mesh_name in selected_meshes:
        mesh_path = f"/Game/Goal53/GSE/{mesh_name}"
        mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
        if not mesh:
            unreal.log_warning(f"GOAL53_GSE_CLEAR_GLAZING_MESH_MISSING path={mesh_path}")
            continue
        slots = mesh.get_editor_property("static_materials")
        bound = []
        for index, slot in enumerate(slots):
            slot_name = str(slot.get_editor_property("material_slot_name")).lower()
            material = slot.get_editor_property("material_interface")
            material_name = material.get_name().lower() if material else ""
            if SOURCE_SLOT_FRAGMENT in slot_name or SOURCE_SLOT_FRAGMENT in material_name:
                selected = instance
                role = "glass"
            elif SEAT_SLOT_FRAGMENT in slot_name or SEAT_SLOT_FRAGMENT in material_name:
                selected = seat_instance
                role = "seat"
            else:
                continue
            mesh.set_material(index, selected)
            bound.append({"index": index, "source_slot": slot_name, "role": role})
        if bound:
            if not unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save glass-slot binding on {mesh_path}")
            updated.append({"mesh": mesh_path, "slots": bound})
    if not updated:
        raise RuntimeError("No imported GSE glass slots were found to rebind")

    asset_file = ROOT / "tools/goal53/assets/original-gse/pbr/clear-glazing-unreal-import.json"
    asset_file.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "material_instance": INSTANCE_PATH,
        "parent": PARENT_PATH,
        "source_slot_identities": [SOURCE_SLOT_FRAGMENT, SEAT_SLOT_FRAGMENT],
        "tint_linear": [0.94, 0.98, 1.0],
        "opacity": OPACITY,
        "roughness": ROUGHNESS,
        "seat_material_instance": f"{DEST}/MI_gse_operator_seat_graphite",
        "seat_tint_linear": [0.30, 0.32, 0.31],
        "seat_roughness": 0.78,
        "blend_mode": "translucent",
        "scope": "existing project-owned GSE glass material slots only",
        "mesh_filter": list(selected_meshes),
        "mesh_bindings": updated,
        "rights": "Original RampLab-authored material parameters; uses existing project-owned shader and CC0 microdetail maps.",
        "zero_spend": True,
    }
    asset_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    record["record_sha256"] = sha256(asset_file)
    unreal.log("GOAL53_GSE_CLEAR_GLAZING_IMPORT " + json.dumps(record))


main()
