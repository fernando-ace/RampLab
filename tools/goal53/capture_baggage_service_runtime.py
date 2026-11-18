"""Capture the packaged viewer during simulator-authored baggage service."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-moving-trailer-variants-package/Windows/RampLabViewer.exe"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=DEFAULT_PACKAGE)
    parser.add_argument("--label", default="goal53-baggage-service-runtime")
    parser.add_argument("--delay", type=float, default=8.8,
                        help="Screenshot delay in simulation seconds at the selected playback speed")
    parser.add_argument("--playback-speed", type=float, default=10.0)
    parser.add_argument("--vehicle-id", type=int,
                        help="Optional simulator vehicle ID for the viewer-only Follow Vehicle camera")
    parser.add_argument("--vehicle-focus-only", action="store_true",
                        help="Frame the selected simulator vehicle only; supplementary camera override")
    parser.add_argument("--camera-distance-cm", type=float,
                        help="Optional viewer-only Follow Vehicle distance in centimeters (1500–260000)")
    args = parser.parse_args()

    if args.vehicle_id is not None and args.vehicle_id <= 0:
        parser.error("--vehicle-id must be positive")
    if args.vehicle_focus_only and args.vehicle_id is None:
        parser.error("--vehicle-focus-only requires --vehicle-id")
    if args.camera_distance_cm is not None and not 1500.0 <= args.camera_distance_cm <= 260000.0:
        parser.error("--camera-distance-cm must be between 1500 and 260000")

    launcher = args.package.resolve()
    game = launcher.parent / launcher.stem / "Binaries" / "Win64" / launcher.name
    if not game.is_file():
        raise FileNotFoundError(f"Packaged game binary not found: {game}")

    image = ROOT / "evidence/goal53/after" / f"{args.label}.png"
    log = ROOT / "evidence/goal53/runtime" / f"{args.label}.log"
    record_path = ROOT / "evidence/goal53/runtime" / f"{args.label}.json"
    for output in (image, log, record_path):
        if output.exists():
            raise FileExistsError(f"Refusing to overwrite existing evidence: {output}")
    image.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)

    command = (
        f'"{game}" -windowed -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport '
        f'-RampLabPlaybackSpeed={args.playback_speed:g} -abslog="{log}" -RampLabScreenshot="{image}" '
        f'-RampLabCameraPreset="Follow Vehicle" -RampLabScreenshotDelaySeconds={args.delay:g} '
        f'{f"-RampLabFollowVehicleId={args.vehicle_id} " if args.vehicle_id is not None else ""}'
        f'{"-RampLabFollowVehicleFocusOnly " if args.vehicle_focus_only else ""}'
        f'{f"-RampLabFollowVehicleDistanceCm={args.camera_distance_cm:g} " if args.camera_distance_cm is not None else ""}'
        '-RampLabScreenshotSettleSeconds=1.5 -RampLabHideControlPanel -RampLabCameraDiagnostics'
    )
    process = subprocess.Popen(command, executable=str(game), cwd=game.parent)
    try:
        deadline = time.monotonic() + max(180.0, args.delay / max(0.1, args.playback_speed) + 150.0)
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Packaged runtime exited early with code {process.returncode}")
            log_text = log.read_text(errors="replace") if log.exists() else ""
            if image.is_file() and "Requested Goal 52 reference screenshot:" in log_text:
                break
            time.sleep(0.25)
        else:
            raise TimeoutError("Timed out waiting for packaged baggage-service screenshot")
        time.sleep(2.0)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)

    log_text = log.read_text(errors="replace")
    if "name='Follow Vehicle'" not in log_text:
        raise RuntimeError("Runtime did not apply the Follow Vehicle camera")
    if not image.is_file() or image.stat().st_size < 10_000:
        raise RuntimeError("Packaged game did not produce a valid screenshot")
    png_header = image.read_bytes()[:24]
    if len(png_header) != 24 or png_header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("Screenshot does not have a valid PNG header")
    fps = []
    stalls = []
    for line in log_text.splitlines():
        if "approximate_fps=" in line:
            try:
                fps.append(float(line.split("approximate_fps=", 1)[1].split()[0]))
            except ValueError:
                pass
        if "frames_over_500ms=" in line:
            try:
                stalls.append(int(line.split("frames_over_500ms=", 1)[1].split()[0]))
            except ValueError:
                pass
    state = next((line.split("Goal 52 screenshot state:", 1)[1].strip()
                  for line in log_text.splitlines() if "Goal 52 screenshot state:" in line), None)
    diagnostics = [line.split("Goal52 Follow Vehicle probe:", 1)[1].strip()
                   for line in log_text.splitlines() if "Goal52 Follow Vehicle probe:" in line]
    record = {
        "runtime": "Packaged Win64 Development game",
        "package": str(launcher.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": sha(launcher),
        "camera": "Follow Vehicle",
        "playback_speed": args.playback_speed,
        "follow_vehicle_id_override": args.vehicle_id,
        "follow_vehicle_focus_only_override": args.vehicle_focus_only,
        "follow_vehicle_distance_cm_override": args.camera_distance_cm,
        "image": str(image.relative_to(ROOT)).replace("\\", "/"),
        "image_sha256": sha(image),
        "resolution": f"{int.from_bytes(png_header[16:20], 'big')}x{int.from_bytes(png_header[20:24], 'big')}",
        "runtime_log": str(log.relative_to(ROOT)).replace("\\", "/"),
        "runtime_log_sha256": sha(log),
        "live_simulator_state": state,
        "follow_vehicle_diagnostics": diagnostics,
        "fps_samples": fps,
        "sampled_frames_over_500ms": stalls,
        "acceptance_scope": "Supplementary service-camera evidence; does not replace the fixed Goal 52/53 reference suite.",
    }
    record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
