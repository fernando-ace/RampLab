"""Record source, import, and packaged evidence for the open baggage-cart variant."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
ASSET_DIR = ROOT / "tools/goal53/assets/original-gse"
RUNTIME = ROOT / "evidence/goal53/runtime"
AFTER = ROOT / "evidence/goal53/after"
NAME = "SM_RampLabBaggageTrailer_Variant3"
SUFFIX = sys.argv[1].strip("-_") if len(sys.argv) > 1 else ""
TAG = f"-{SUFFIX}" if SUFFIX else ""
SOURCE_FBX = ASSET_DIR / f"{NAME}.fbx"
LOD_FBX = ASSET_DIR / "lods" / f"{NAME}.fbx"
UASSET = ROOT / "unreal/RampLabViewer/Content/Goal53/GSE" / f"{NAME}.uasset"
BLENDER_LOG = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-blender-20261128.log"
LOD_LOG = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-lods-20261128.log"
IMPORT_LOG = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-import-20261128.log"
INSPECTION = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-ue-inspection-20261128.json"
PACKAGE_LOG = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-package-20261128.log"
INDEX = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-full-capture-index-20261128.json"
CTEST = RUNTIME / "goal53-motion-blur-clear-simulator-ctest-20261128.log"
IMPORT_RECORD = ASSET_DIR / "SM_RampLabBaggageTrailer_Variant3-unreal-import.json"
ASSESSMENT = RUNTIME / f"goal53-gse-trailer-variant3{TAG}-assessment-20261128.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def main() -> None:
    build_text = PACKAGE_LOG.read_text(encoding="utf-8", errors="replace")
    import_text = IMPORT_LOG.read_text(encoding="utf-8", errors="replace")
    ctest_text = CTEST.read_text(encoding="utf-8", errors="replace")
    if "BUILD SUCCESSFUL" not in build_text:
        raise RuntimeError("Packaged Win64 build did not succeed")
    if "Python script executed successfully" not in import_text or "0 error(s)" not in import_text:
        raise RuntimeError("Unreal static-mesh import did not complete cleanly")
    if "100% tests passed out of 232" not in ctest_text:
        raise RuntimeError("The current simulator regression evidence is not 232/232")

    inspection = json.loads(INSPECTION.read_text(encoding="utf-8"))
    if inspection["asset"] != f"/Game/Goal53/GSE/{NAME}" or inspection["lod_count"] != 3:
        raise RuntimeError("Imported mesh path or LOD count does not match expected asset")
    if len(inspection["pbr_slots"]) != 11:
        raise RuntimeError("Expected all eleven project-owned GSE PBR slots")
    if any(not slot["material"].startswith("/Game/Goal53/GSE/PBR/MI_")
           for slot in inspection["pbr_slots"]):
        raise RuntimeError("Imported mesh has a non-project GSE material binding")

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    summary = index["summary"]
    if summary["captured_reference_views"] != 12 or not summary["all_reference_views_1920x1200"]:
        raise RuntimeError("Expected all twelve original 1920x1200 reference views")
    if not summary["all_reference_views_have_simulation_state"]:
        raise RuntimeError("Every packaged reference image must capture live simulator state")
    if not summary["all_sampled_frames_over_500ms_zero"]:
        raise RuntimeError("Packaged runtime has samples over the 500ms frame limit")

    import_record = {
        "asset": inspection["asset"],
        "generator": "tools/goal53/generate_original_gse.py",
        "rebuild_mode": "trailer-variant3",
        "generator_log": rel(BLENDER_LOG),
        "generator_sha256": sha(ROOT / "tools/goal53/generate_original_gse.py"),
        "lod_generator": "tools/goal53/prepare_original_gse_lods.py",
        "lod_log": rel(LOD_LOG),
        "source_fbx": {"path": rel(SOURCE_FBX), "bytes": SOURCE_FBX.stat().st_size,
                       "sha256": sha(SOURCE_FBX)},
        "lod_fbx": {"path": rel(LOD_FBX), "bytes": LOD_FBX.stat().st_size,
                    "sha256": sha(LOD_FBX)},
        "unreal_uasset": {"path": rel(UASSET), "bytes": UASSET.stat().st_size,
                          "sha256": sha(UASSET)},
        "import_log": rel(IMPORT_LOG),
        "license": "Original project-authored geometry and materials; no third-party geometry, branding, or textures.",
        "lod_count": inspection["lod_count"],
        "triangles_per_lod": inspection["triangles_per_lod"],
        "pbr_slots": inspection["pbr_slots"],
    }
    IMPORT_RECORD.write_text(json.dumps(import_record, indent=2) + "\n", encoding="utf-8")

    assessment = {
        "goal": "53",
        "candidate": "gse-trailer-variant3-visible-cargo",
        "result": "INCOMPLETE",
        "change": {
            "defect": "The GSE generator shadowed the trailer variant selector with the roof-bow mesh loop counter, so variant 3 never received its partially retracted roof.",
            "fix": "Preserve an explicit variant parameter and use separate loop-counter names; variant 3 now lowers its side curtains and retracts the roof to expose the load.",
            "packaged_observation": "The packaged Equipment Yard view shows a clearly exposed mixed-color luggage load in the open-sided variant while matching carts remain covered.",
            "asset_import_record": rel(IMPORT_RECORD),
        },
        "runtime": {
            "package_log": rel(PACKAGE_LOG),
            "package_log_sha256": sha(PACKAGE_LOG),
            "capture_index": rel(INDEX),
            "capture_index_sha256": sha(INDEX),
            "runtime_type": index["runtime"],
            "resolution": index["requested_resolution"],
            "reference_views": summary["captured_reference_views"],
            "all_views_have_live_simulation_state": summary["all_reference_views_have_simulation_state"],
            "fixed_fps_range": [summary["reference_fps_min"], summary["reference_fps_max"]],
            "fixed_fps_gate_minimum": 45.0,
            "fixed_fps_gate_passed": summary["reference_fps_gate_passed"],
            "warmed_overview_fps": summary["warmed_overview_fps_samples"],
            "warmed_overview_gate_passed": summary["warmed_overview_fps_gate_passed"],
            "sampled_frames_over_500ms_zero": summary["all_sampled_frames_over_500ms_zero"],
            "release_ctest": "232/232, carried forward from the motion-blur viewer package; simulator code unchanged",
            "ctest_log": rel(CTEST),
            "ctest_log_sha256": sha(CTEST),
        },
        "visual_review": {
            "baggage_visibility": "PASS as a local legibility subgate: mixed-color luggage is clearly visible above the lowered side curtains in the packaged Equipment Yard view.",
            "production_gse_bar": "FAIL: wider vehicle and airport composition still read below the original production-quality bar.",
            "three_view_portfolio": "FAIL: fewer than three fixed packaged views pass the original visual gate.",
        },
        "authority_and_scope": {
            "simulator_or_scenario_sources_changed": False,
            "safety_validation_changed": False,
            "airport_operational_geometry_changed": False,
            "original_cameras_or_acceptance_thresholds_changed": False,
            "cesium_enabled": True,
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "goal53_complete": False,
        "human_asset_action_required": False,
    }
    ASSESSMENT.write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(assessment, indent=2))


if __name__ == "__main__":
    main()
