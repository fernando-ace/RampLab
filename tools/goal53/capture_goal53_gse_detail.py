"""Capture one supplementary GSE-detail image from a packaged Win64 runtime.

This evidence is additional to, and never replaces, the unchanged 12-view suite.
"""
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
    if not package.is_file() or not build_log.is_file():
        raise FileNotFoundError("Packaged executable and build log are both required")
    if output.exists():
        raise FileExistsError(output)

    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(package)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = label
    os.environ.pop("RAMPLAB_CAPTURE_CVARS", None)
    os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
    camera = os.environ.get("RAMPLAB_GSE_DETAIL_CAMERA", "Equipment Detail")
    view_id = os.environ.get("RAMPLAB_GSE_DETAIL_VIEW_ID", "equipment-detail")
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_supplemental_capture_module")
    source_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    view = capture["capture"]((view_id, camera, 8.0, False, 10.0), source_commit)

    game = package.parent / package.stem / "Binaries/Win64" / package.name
    if not game.is_file():
        game = package
    package_root = game.parents[2]
    package_payload = [game, *sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))]
    config = ROOT / "unreal/RampLabViewer/Config/DefaultEngine.ini"
    result = {
        "source_commit": source_commit,
        "working_tree_build": True,
        "runtime": "Packaged Win64 Development game",
        "requested_resolution": "1920x1200",
        "package": str(package.relative_to(ROOT)).replace("\\", "/"),
        "package_payload": [
            {"path": str(path.relative_to(ROOT)).replace("\\", "/"),
             "bytes": path.stat().st_size, "sha256": sha(path)}
            for path in package_payload
        ],
        "project_config_sha256": sha(config),
        "build_log": {"path": str(build_log.relative_to(ROOT)).replace("\\", "/"),
                      "sha256": sha(build_log)},
        "supplemental_view": view,
        "acceptance_scope": "supplemental only; unchanged 12-view reference suite remains authoritative",
        "zero_spend": True,
        "kauo_status": "DATA_BLOCKED",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
