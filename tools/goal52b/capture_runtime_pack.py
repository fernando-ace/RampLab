"""Capture the matched eight-view Goal 52B runtime quality pack."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "unreal" / "RampLabViewer" / "RampLabViewer.uproject"
EDITOR = Path(r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
PACKAGED_GAME = Path(os.environ["RAMPLAB_CAPTURE_EXECUTABLE"]) if os.environ.get("RAMPLAB_CAPTURE_EXECUTABLE") else None
SOURCE_COMMIT = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2], text=True
).strip()
CAPTURE_LABEL = os.environ.get("RAMPLAB_CAPTURE_LABEL", f"goal52b-{SOURCE_COMMIT[:7]}-nozen")
OUTPUT_DIR = ROOT / "evidence" / "goal52b" / "runtime-after"

VIEWS = [
    ("overview", "Airport Overview", 212.9, False),
    ("active-service", "Cinematic", 5.7, False),
    ("equipment-yard", "Equipment Yard", 46.5, False),
    ("taxiing", "Follow Aircraft", 56.5, False),
    ("runway-taxiway", "Runway", 56.5, False),
    ("cinematic", "Cinematic", 56.4, False),
    ("debug", "Cinematic", 56.5, True),
    ("presentation", "Cinematic", 56.4, False),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def log_tail(path: Path) -> str:
    try:
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - 65536))
            return stream.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def capture(view_id: str, camera: str, delay: float, debug: bool,
            label: str = CAPTURE_LABEL) -> dict[str, object]:
    stem = f"{label}-{view_id}"
    image = OUTPUT_DIR / f"{stem}.png"
    log = OUTPUT_DIR / f"{stem}.log"
    for output in (image, log):
        if output.exists():
            raise FileExistsError(f"Refusing to overwrite prior evidence: {output}")

    # Pass the native command line verbatim. Popen(list) doubles embedded quotes
    # on Windows, which makes Unreal strip multiword preset values to empty.
    executable = PACKAGED_GAME or EDITOR
    working_directory = PACKAGED_GAME.parent.parent.parent if PACKAGED_GAME else ROOT
    project_argument = f' "{PROJECT}" -game -DDC=NoZenLocalFallback' if PACKAGED_GAME is None else ""
    command_line = (
        f'"{executable}"{project_argument} -windowed -ResX=1280 -ResY=800 -NoSplash '
        f'-RampLabDemoAirport -RampLabPlaybackSpeed=10 -abslog={log} '
        f'-RampLabScreenshot={image} -RampLabCameraPreset="{camera}" '
        f'-RampLabScreenshotDelaySeconds={delay} -RampLabScreenshotSettleSeconds=1.5 '
        f'-RampLabHideControlPanel{" -RampLabDebug" if debug else ""}'
    )
    process = subprocess.Popen(command_line, executable=str(executable), cwd=working_directory)
    try:
        deadline = time.monotonic() + max(5400.0, delay + 180.0)
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Unreal exited with code {process.returncode}: {view_id}")
            tail = log_tail(log)
            if image.is_file() and "Requested Goal 52 reference screenshot:" in tail:
                time.sleep(10.0)
                break
            time.sleep(0.25)
        else:
            raise TimeoutError(f"Timed out waiting for {view_id} screenshot")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8.0)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=8.0)

    text = log_tail(log)
    applied_camera = None
    for line in reversed(text.splitlines()):
        if "Camera preset applied:" in line and "name='" in line:
            applied_camera = line.split("name='", 1)[1].split("'", 1)[0]
            break
    if applied_camera != camera:
        raise RuntimeError(f"Invalid {view_id} capture: requested {camera!r}, applied {applied_camera!r}")
    marker = "Goal 52 screenshot state: simulation_seconds="
    simulation_seconds = None
    if marker in text:
        after = text.split(marker, 1)[1]
        simulation_seconds = int(after.split()[0])
    fps = []
    stalls = []
    for line in text.splitlines():
        fps_marker = "approximate_fps="
        stall_marker = "frames_over_500ms="
        if fps_marker in line:
            try:
                fps.append(float(line.split(fps_marker, 1)[1].split()[0]))
            except ValueError:
                pass
        if stall_marker in line:
            try:
                stalls.append(int(line.split(stall_marker, 1)[1].split()[0]))
            except ValueError:
                pass
    if not image.is_file() or not log.is_file():
        raise RuntimeError(f"Capture evidence is incomplete: {view_id}")
    result = {
        "id": view_id,
        "source_revision": label,
        "camera": camera,
        "mode": "debug" if debug else "presentation",
        "simulation_seconds": simulation_seconds,
        "image": str(image.relative_to(ROOT)).replace("\\", "/"),
        "image_sha256": sha256(image),
        "runtime_log": str(log.relative_to(ROOT)).replace("\\", "/"),
        "runtime_log_sha256": sha256(log),
        "fps_samples_observed": fps,
        "telemetry_samples_observed": text.count("Goal29 runtime telemetry:"),
        "frames_over_500ms_samples": stalls,
    }
    print(json.dumps(result), flush=True)
    return result


def main() -> None:
    if not PROJECT.is_file() or (PACKAGED_GAME is not None and not PACKAGED_GAME.is_file()) \
            or (PACKAGED_GAME is None and not EDITOR.is_file()):
        raise FileNotFoundError("Unreal editor/project or packaged RampLabViewer executable is unavailable")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    requested_views = set(sys.argv[1:])
    selected_views = [view for view in VIEWS if not requested_views or view[0] in requested_views]
    if requested_views and len(selected_views) != len(requested_views):
        raise ValueError(f"Unknown view IDs requested: {sorted(requested_views - {view[0] for view in selected_views})}")
    output = OUTPUT_DIR / f"{CAPTURE_LABEL}-reference-pack.json"
    prior_results = []
    if output.is_file():
        previous = json.loads(output.read_text(encoding="utf-8"))
        if previous.get("source_commit") != SOURCE_COMMIT:
            raise RuntimeError("Existing pack belongs to a different source commit")
        prior_results = previous.get("views", [])
    captured_ids = {result["id"] for result in prior_results}
    results = prior_results + [capture(*view) for view in selected_views if view[0] not in captured_ids]
    output.write_text(json.dumps({"source_commit": SOURCE_COMMIT, "resolution": "1280x800", "views": results},
                                 indent=2) + "\n", encoding="utf-8")
    print(f"Pack: {output}", flush=True)


if __name__ == "__main__":
    main()
