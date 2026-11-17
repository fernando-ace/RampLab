"""Capture the unchanged Goal 53 views for the masked CC0 fence package."""

from __future__ import annotations

import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(os.environ.get("RAMPLAB_GOAL53_CAPTURE_PACKAGE",
    str(ROOT / "unreal/RampLabViewer/Intermediate/goal53-fence-alpha-package/Windows/RampLabViewer.exe")))
LABEL = os.environ.get("RAMPLAB_GOAL53_CAPTURE_LABEL", "goal53-fence-alpha-full-20261117")
INDEX = Path(os.environ.get("RAMPLAB_GOAL53_CAPTURE_INDEX",
    str(ROOT / "evidence/goal53/runtime/goal53-fence-alpha-full-capture-index.json")))
BASE_COMMIT = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_fence_alpha_capture_module")
    views = [capture["capture"](view, BASE_COMMIT) for view in capture["VIEWS"]]
    warm = capture["capture"](("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0),
                               BASE_COMMIT)
    game_binary = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = game_binary.parents[2]
    package_files = [game_binary] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    samples = [value for view in [*views, warm] for value in view["fps_samples_observed"]]
    stalls = [value for view in [*views, warm] for value in view["frames_over_500ms_samples"]]
    logs = [
        "goal53-open-yard-package.log",
        "goal53-fence-masked-material-2.log",
        "goal53-fence-material-inspection-4.log",
        "goal53-fence-yard-simulator-ctest.log",
    ]
    evidence_logs = [{"path": f"evidence/goal53/runtime/{name}",
                      "sha256": sha(ROOT / "evidence/goal53/runtime" / name)} for name in logs]
    record = {
        "source_commit": BASE_COMMIT,
        "working_tree_build": True,
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_files": [{"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                           "bytes": path.stat().st_size, "sha256": sha(path)}
                          for path in [PACKAGE, *package_files]],
        "build_evidence_logs": evidence_logs,
        "summary": {
            "required_views": 12,
            "captured_views": len(views),
            "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in views),
            "all_views_have_live_state": all(view["simulation_state_captured"] for view in views),
            "reference_fps_sample_count": sum(len(view["fps_samples_observed"]) for view in views),
            "reference_fps_min": min(value for view in views for value in view["fps_samples_observed"]),
            "reference_fps_max": max(value for view in views for value in view["fps_samples_observed"]),
            "reference_fps_gate_passed": min(value for view in views
                                              for value in view["fps_samples_observed"]) >= 45.0,
            "warmed_overview_fps_samples": warm["fps_samples_observed"],
            "warmed_overview_fps_gate_passed": bool(warm["fps_samples_observed"])
                and min(warm["fps_samples_observed"]) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "views": views,
        "warmed_overview": warm,
        "visual_review": {
            "direct_packaged_review_required": True,
            "gse_yard_alpha_mask_correction": "The wire material uses the CC0 diffuse green channel as opacity mask.",
            "airport_wide_visual_gate_passed": False,
            "three_portfolio_views_passed": False,
        },
    }
    INDEX.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record["summary"], indent=2))
    print(str(INDEX))


if __name__ == "__main__":
    main()
