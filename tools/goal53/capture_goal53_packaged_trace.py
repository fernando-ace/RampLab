"""Capture a fixed-view packaged runtime with Unreal Insights CPU/GPU events."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_IMAGES = ROOT / "evidence" / "goal53" / "after"
OUTPUT_LOGS = ROOT / "evidence" / "goal53" / "runtime"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", required=True, type=Path,
                        help="Packaged Win64 RampLabViewer.exe (launcher or game binary)")
    parser.add_argument("--label", required=True,
                        help="Unique evidence filename prefix")
    parser.add_argument("--duration", type=float, default=35.0,
                        help="Total trace recording time in seconds; default: 35")
    parser.add_argument("--exec-cvars", default="",
                        help="Optional Unreal console commands for a diagnostic configuration trial")
    args = parser.parse_args()

    if args.duration < 15:
        parser.error("--duration must be at least 15 seconds to capture warmed frames")
    if any(ch in args.exec_cvars for ch in '\"\r\n'):
        parser.error("--exec-cvars may not contain quotes or newlines")
    if not args.label or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in args.label):
        parser.error("--label may contain only letters, numbers, hyphens, and underscores")

    requested = args.executable.resolve()
    game = requested.parent / requested.stem / "Binaries" / "Win64" / requested.name
    if not game.is_file():
        game = requested
    if not game.is_file():
        parser.error(f"Packaged executable not found: {game}")

    OUTPUT_IMAGES.mkdir(parents=True, exist_ok=True)
    OUTPUT_LOGS.mkdir(parents=True, exist_ok=True)
    image = OUTPUT_IMAGES / f"{args.label}-airport-overview.png"
    log = OUTPUT_LOGS / f"{args.label}-airport-overview.log"
    trace = OUTPUT_LOGS / f"{args.label}-airport-overview.utrace"
    manifest = OUTPUT_LOGS / f"{args.label}-index.json"
    for path in (image, log, trace, manifest):
        if path.exists():
            parser.error(f"Refusing to overwrite existing evidence: {path}")

    command = (
        f'"{game}" -windowed -ForceRes -ResX=1920 -ResY=1200 -NoSplash '
        f'-RampLabDemoAirport -RampLabPlaybackSpeed=10 '
        f'-abslog="{log}" -RampLabScreenshot="{image}" '
        f'-RampLabCameraPreset="Airport Overview" '
        f'-RampLabScreenshotDelaySeconds=8 '
        f'-RampLabScreenshotSettleSeconds=1.5 -RampLabHideControlPanel '
        f'-trace=cpu,gpu,frame,log,bookmark -statnamedevents '
        f'-tracefile="{trace}"'
    )
    if args.exec_cvars:
        command += f' -ExecCmds="{args.exec_cvars}"'
    process = subprocess.Popen(command, executable=str(game), cwd=game.parent)
    start = time.monotonic()
    try:
        screenshot_deadline = start + 600
        while time.monotonic() < screenshot_deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Packaged runtime exited {process.returncode} before screenshot")
            if image.is_file() and log.is_file() and "Requested Goal 52 reference screenshot:" in log.read_text(errors="replace"):
                break
            time.sleep(0.25)
        else:
            raise TimeoutError("Timed out waiting for packaged Overview screenshot")

        remaining = args.duration - (time.monotonic() - start)
        if remaining > 0:
            time.sleep(remaining)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)

    if not image.is_file() or image.stat().st_size < 10_000:
        raise RuntimeError("Packaged runtime screenshot is missing or invalid")
    if not trace.is_file() or trace.stat().st_size < 1024:
        raise RuntimeError("Unreal did not write a usable trace file")

    log_text = log.read_text(errors="replace")
    if "Camera preset applied: name='Airport Overview'" not in log_text:
        raise RuntimeError("Packaged runtime did not apply the requested Overview camera")
    if "Goal 52 screenshot state:" not in log_text:
        raise RuntimeError("Packaged screenshot did not capture simulator state")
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

    result = {
        "runtime": "packaged Win64 Development game",
        "source_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "camera": "Airport Overview",
        "playback_speed": 10.0,
        "resolution": "1920x1200",
        "recording_seconds": round(time.monotonic() - start, 2),
        "executable": str(game.relative_to(ROOT)).replace("\\", "/"),
        "executable_sha256": sha(game),
        "image": str(image.relative_to(ROOT)).replace("\\", "/"),
        "image_sha256": sha(image),
        "runtime_log": str(log.relative_to(ROOT)).replace("\\", "/"),
        "runtime_log_sha256": sha(log),
        "trace": str(trace.relative_to(ROOT)).replace("\\", "/"),
        "trace_sha256": sha(trace),
        "trace_size_bytes": trace.stat().st_size,
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
        "simulation_state_captured": True,
        "trace_channels": ["cpu", "gpu", "frame", "log", "bookmark"],
        "exec_cvars": args.exec_cvars or None,
    }
    manifest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
