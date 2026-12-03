"""Read back the imported GSE glass/seat assignments and material settings."""
from __future__ import annotations

import json

import unreal


DEST = "/Game/Goal53/GSE/PBR"
MESHES = (
    "SM_RampLabBaggageTractor",
    "SM_RampLabBaggageTractor_Variant1",
    "SM_RampLabBaggageTractor_Variant2",
    "SM_RampLabBaggageTractor_Variant3",
    "SM_RampLabPushbackTractor",
    "SM_RampLabFuelServiceTruck",
)


def path(asset):
    return asset.get_path_name() if asset else None


def scalar_values(instance):
    result = {}
    for entry in instance.get_editor_property("scalar_parameter_values"):
        info = entry.get_editor_property("parameter_info")
        result[str(info.get_editor_property("name"))] = float(entry.get_editor_property("parameter_value"))
    return result


def vector_values(instance):
    result = {}
    for entry in instance.get_editor_property("vector_parameter_values"):
        info = entry.get_editor_property("parameter_info")
        value = entry.get_editor_property("parameter_value")
        result[str(info.get_editor_property("name"))] = [
            float(value.r), float(value.g), float(value.b), float(value.a)]
    return result


def main() -> None:
    records = []
    for name in MESHES:
        asset_path = f"/Game/Goal53/GSE/{name}"
        mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not mesh:
            raise RuntimeError(f"Missing GSE mesh {asset_path}")
        slots = []
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            material = slot.get_editor_property("material_interface")
            if not material:
                continue
            material_path = path(material)
            if any(token in material_path.lower() for token in ("glass", "glaz", "seat")):
                parent = material.get_editor_property("parent") if hasattr(material, "get_editor_property") else None
                slots.append({
                    "index": index,
                    "slot": str(slot.get_editor_property("material_slot_name")),
                    "material": material_path,
                    "parent": path(parent),
                    "parent_blend_mode": str(parent.get_editor_property("blend_mode")) if parent else None,
                    "scalar_overrides": scalar_values(material) if parent else {},
                    "vector_overrides": vector_values(material) if parent else {},
                })
        records.append({"mesh": asset_path, "slots": slots})
    result = {
        "glass_parent": path(unreal.EditorAssetLibrary.load_asset(f"{DEST}/M_GSE_Glazing")),
        "meshes": records,
    }
    unreal.log("GOAL53_GSE_GLASS_BINDING_READBACK " + json.dumps(result))


main()
