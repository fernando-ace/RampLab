"""Capture a focused packaged-runtime comparison for the seamless apron albedo."""
from __future__ import annotations
import json
import os
import runpy
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(os.environ.get(
    "RAMPLAB_APRON_SPOTCHECK_PACKAGE",
    ROOT / "artifacts/goal53/seamless-apron-albedo-20261120/Windows/RampLabViewer.exe")).resolve()
BUILD_LOG = Path(os.environ.get(
    "RAMPLAB_APRON_SPOTCHECK_BUILD_LOG",
    ROOT / "evidence/goal53/runtime/goal53-seamless-apron-albedo-package-20261120.log")).resolve()
LABEL = os.environ.get("RAMPLAB_APRON_SPOTCHECK_LABEL", "goal53-seamless-apron-albedo-spotcheck-20261120")
INDEX = ROOT / f"evidence/goal53/runtime/{LABEL}-index.json"

if not PACKAGE.is_file() or "BUILD SUCCESSFUL" not in BUILD_LOG.read_text(encoding="utf-8", errors="replace"):
    raise RuntimeError("Expected successful fresh package before runtime capture")
if INDEX.exists():
    raise FileExistsError(INDEX)
os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
os.environ["RAMPLAB_CAPTURE_NO_SOUND"] = "1"
os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                         run_name="goal53_apron_spotcheck_capture_module")
commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
views = [capture["capture"](view, commit) for view in capture["VIEWS"][:2]]
INDEX.parent.mkdir(parents=True, exist_ok=True)
record = {
    "source_commit": commit,
    "working_tree_build": True,
    "runtime": "Fresh packaged Win64 Development game",
    "package": PACKAGE.relative_to(ROOT).as_posix(),
    "build_log": BUILD_LOG.relative_to(ROOT).as_posix(),
    "material_change": "The apron uses the project-authored seamless concrete albedo, CC0 normal/roughness detail, and macro variation. All PBR channels sample shared world XY coordinates; the apron projection is 0.0012 UV per cm (about 8.3 m per texture repeat).",
    "simulator_authority_changed": False,
    "safety_checks_changed": False,
    "airport_geometry_changed": False,
    "camera_preset_definitions_changed": False,
    "kauo_status": "DATA_BLOCKED",
    "zero_spend": True,
    "views": views,
}
INDEX.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"index": INDEX.relative_to(ROOT).as_posix(), "views": len(views)}, indent=2))


