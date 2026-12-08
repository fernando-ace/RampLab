"""Capture the unchanged 12 Goal 53 views and a warmed Overview from a package."""
from __future__ import annotations

import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    package = Path(os.environ["RAMPLAB_GOAL53_CAPTURE_PACKAGE"]).resolve()
    label = os.environ["RAMPLAB_GOAL53_CAPTURE_LABEL"]
    output = Path(os.environ["RAMPLAB_GOAL53_CAPTURE_INDEX"]).resolve()
    build_log = Path(os.environ["RAMPLAB_GOAL53_BUILD_LOG"]).resolve()
    if not package.is_file():
        raise FileNotFoundError(package)
    if not build_log.is_file():
        raise FileNotFoundError(build_log)
    if output.exists():
        raise FileExistsError(output)

    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(package)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = label
    capture_cvars = os.environ.get("RAMPLAB_CAPTURE_CVARS", "").strip()
    os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_full_suite_capture_module")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    scenario = Path(capture["SCENARIO_OVERRIDE"]).resolve() if capture["SCENARIO_OVERRIDE"] else None
    views = [capture["capture"](view, commit) for view in capture["VIEWS"]]
    warm = capture["capture"](("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0), commit)

    game = package.parent / package.stem / "Binaries/Win64" / package.name
    if not game.is_file():
        game = package
    package_root = game.parents[2]
    package_payload = [game, *sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))]
    fps = [value for view in views for value in view["fps_samples_observed"]]
    stalls = [value for view in [*views, warm] for value in view["frames_over_500ms_samples"]]
    config = ROOT / "unreal/RampLabViewer/Config/DefaultEngine.ini"
    record = {
        "source_commit": commit,
        "working_tree_build": True,
        "runtime": "Packaged Win64 Development game",
        "graphics_rhi_override": capture["CAPTURE_RHI"],
        "runtime_cvars": capture_cvars or None,
        "requested_resolution": "1920x1200",
        "scenario_override": (str(scenario.relative_to(ROOT)).replace("\\", "/") if scenario else None),
        "scenario_sha256": (sha(scenario) if scenario else None),
        "audio_disabled_for_capture": capture["CAPTURE_NO_SOUND"],
        "package": str(package.relative_to(ROOT)).replace("\\", "/"),
        "package_payload": [
            {"path": str(path.relative_to(ROOT)).replace("\\", "/"),
             "bytes": path.stat().st_size, "sha256": sha(path)}
            for path in package_payload
        ],
        "project_config_sha256": sha(config),
        "project_scalability_config_sha256": sha(config.parent / "DefaultScalability.ini"),
        "build_log": {"path": str(build_log.relative_to(ROOT)).replace("\\", "/"),
                      "sha256": sha(build_log)},
        "summary": {
            "required_reference_views": 12,
            "captured_reference_views": len(views),
            "all_reference_views_1920x1200": all(v["resolution"] == "1920x1200" for v in views),
            "all_reference_views_have_simulation_state": all(v["simulation_state_captured"] for v in views),
            "reference_fps_min": min(fps) if fps else None,
            "reference_fps_max": max(fps) if fps else None,
            "reference_fps_gate_passed": bool(fps) and min(fps) >= 45.0,
            "warmed_overview_fps_samples": warm["fps_samples_observed"],
            "warmed_overview_fps_gate_passed": bool(warm["fps_samples_observed"])
                and min(warm["fps_samples_observed"]) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
            "visual_gate_review_required": True,
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "reference_views": views,
        "warmed_overview": warm,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record["summary"], indent=2))
    print(str(output))


if __name__ == "__main__":
    main()
