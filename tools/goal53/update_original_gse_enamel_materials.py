"""Apply physically grounded dielectric enamel values to existing GSE paint MIs."""
from __future__ import annotations

import json
from pathlib import Path

import unreal


ROOT = Path(unreal.Paths.project_dir()).resolve().parents[1]
DEST = "/Game/Goal53/GSE/PBR"
# (metallic, roughness), kept in sync with generate_original_gse.py and
# import_original_gse_pbr.py. The shared master scales roughness from a 0.86 mean.
FINISHES = {
    "gse_safety_amber_enamel": (0.03, 0.42),
    "gse_deep_amber_panels": (0.03, 0.48),
    "gse_airline_services_blue_enamel": (0.04, 0.42),
    "gse_aviation_white_enamel": (0.03, 0.40),
    "gse_safety_red_enamel": (0.04, 0.42),
}


def main() -> None:
    results = []
    for name, (metallic, roughness) in FINISHES.items():
        path = f"{DEST}/MI_{name}"
        instance = unreal.EditorAssetLibrary.load_asset(path)
        if not instance:
            raise RuntimeError(f"Missing existing GSE enamel material instance: {path}")
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
            instance, "GSEMetallic", metallic)
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
            instance, "GSEBaseRoughness", roughness / 0.86)
        if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save GSE enamel material instance: {path}")
        results.append({"asset": path, "metallic": metallic,
                        "roughness": roughness,
                        "roughness_parameter": roughness / 0.86})
    record = {
        "generator": "tools/goal53/update_original_gse_enamel_materials.py",
        "finish": "painted steel enamel as a dielectric coating",
        "materials": results,
        "scope": "five original GSE enamel material instances only",
    }
    target = ROOT / "tools/goal53/assets/original-gse/pbr/enamel-finish-import.json"
    target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    unreal.log("GOAL53_GSE_ENAMEL_FINISH_UPDATED " + json.dumps(record))


main()
