"""Capture the Goal 53 views from Shipping using opt-in runtime receipts."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

from capture_goal53_packaged_runtime import ROOT, VIEWS, png_dimensions
from capture_goal53_packaged_suite import VIEW_OVERRIDES


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_samples(path: Path) -> list[dict]:
    samples = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        wall, fps, stalls, maximum, camera = line.split("\t", 4)
        samples.append({"wall_seconds": float(wall), "fps": float(fps),
                        "frames_over_500ms": int(stalls), "maximum_frame_delta_seconds": float(maximum),
                        "camera": camera})
    return samples


def capture(executable: Path, scenario: Path, label: str, view: tuple, *,
            vehicle_focus_only: bool = False, fixed_camera: bool = False,
            vehicle_distance_cm: float | None = None) -> dict:
    name, camera, delay, debug, speed, *override = view
    delay, vehicle = VIEW_OVERRIDES.get(name, (delay, ""))
    image = ROOT / "evidence/goal53/after" / f"{label}-{name}.png"
    receipt = ROOT / "evidence/goal53/runtime" / f"{label}-{name}.tsv"
    marker = Path(str(receipt) + ".capture")
    if any(path.exists() for path in (image, receipt, marker)):
        raise FileExistsError(f"Capture outputs already exist for {name}")
    # Quote values individually for Unreal's command-line parser on Windows.
    command = (f'"{executable}" -windowed -ForceRes -ResX=1920 -ResY=1200 -NoSplash '
               f'-RampLabDemoAirport -RampLabScenarioFile="{scenario}" '
               f'-RampLabPlaybackSpeed={speed:g} -RampLabScreenshot="{image}" '
               f'-RampLabScreenshotDelaySeconds={delay:g} -RampLabScreenshotSettleSeconds=1.5 '
               f'-RampLabCameraPreset="{camera}" -RampLabHideControlPanel -nosound '
               f'-NoTraceServer -DisablePlugins=UdpMessaging,TcpMessaging '
               f'-RampLabPerformanceReceipt="{receipt}"')
    if debug:
        command += " -RampLabDebug"
    if vehicle:
        command += f" -RampLabFollowVehicleId={vehicle}"
    distance = vehicle_distance_cm if vehicle_distance_cm is not None else (override[1] if len(override) > 1 else None)
    if distance is not None:
        command += f" -RampLabFollowVehicleDistanceCm={distance}"
    if vehicle_focus_only:
        command += " -RampLabFollowVehicleFocusOnly"
    if fixed_camera:
        command += " -RampLabFixedCamera"
    process = subprocess.Popen(command, executable=str(executable), cwd=executable.parent)
    try:
        deadline = time.monotonic() + max(120, delay + 90)
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Shipping exited {process.returncode} during {name}")
            if image.is_file() and marker.is_file() and receipt.is_file():
                # Match the existing suite's five-second post-capture window.
                time.sleep(5)
                break
            time.sleep(0.25)
        else:
            raise TimeoutError(f"Missing Shipping capture or receipt for {name}")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
    actual_camera, simulation_seconds = marker.read_text(encoding="utf-8-sig").strip().split("\t", 1)
    samples = read_samples(receipt)
    if actual_camera != camera or not samples or png_dimensions(image) != (1920, 1200):
        raise RuntimeError(f"Invalid camera, telemetry or resolution for {name}: {actual_camera}")
    return {"id": name, "camera": camera, "mode": "debug" if debug else "presentation",
            "simulation_seconds_at_capture": int(simulation_seconds), "playback_speed": speed,
            "screenshot_delay_seconds": delay, "follow_vehicle_id": vehicle or None,
            "vehicle_focus_only": vehicle_focus_only, "fixed_camera": fixed_camera,
            "vehicle_distance_cm": distance,
            "image": str(image.relative_to(ROOT)), "image_sha256": digest(image),
            "receipt": str(receipt.relative_to(ROOT)), "receipt_sha256": digest(receipt),
            "capture_receipt": str(marker.relative_to(ROOT)), "capture_receipt_sha256": digest(marker),
            "samples": samples}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", required=True, type=Path, help="Actual Shipping game binary")
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--view", action="append", help="Limit to a view ID")
    parser.add_argument("--warmed-overview", action="store_true")
    parser.add_argument("--vehicle-focus-only", action="store_true", help="Supplemental vehicle side view")
    parser.add_argument("--fixed-camera", action="store_true", help="Hold the requested camera preset")
    parser.add_argument("--vehicle-distance-cm", type=float, help="Supplemental vehicle camera distance")
    args = parser.parse_args()
    executable, scenario = args.executable.resolve(), args.scenario.resolve()
    if not executable.is_file() or not scenario.is_file() or not args.label.replace("-", "").isalnum():
        parser.error("Expected existing executable, scenario and an alphanumeric label")
    ids = {view[0] for view in VIEWS}
    if args.view and set(args.view) - ids:
        parser.error("Unknown view ID")
    if args.vehicle_distance_cm is not None and not 1500 <= args.vehicle_distance_cm <= 260000:
        parser.error("Vehicle distance must be between 1500 and 260000 cm")
    if (args.vehicle_focus_only or args.fixed_camera or args.vehicle_distance_cm is not None) and not args.view:
        parser.error("Supplemental camera options require an explicit --view")
    index = ROOT / "evidence/goal53/runtime" / f"{args.label}-index.json"
    if index.exists():
        raise FileExistsError(index)
    views = [view for view in VIEWS if not args.view or view[0] in args.view]
    if args.warmed_overview:
        views.append(("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0))
    results = []
    for view in views:
        result = capture(executable, scenario, args.label, view, vehicle_focus_only=args.vehicle_focus_only,
                         fixed_camera=args.fixed_camera, vehicle_distance_cm=args.vehicle_distance_cm)
        results.append(result)
        print(f"Captured {result['id']}", flush=True)
    failures = {r["id"]: min(s["fps"] for s in r["samples"]) for r in results
                if min(s["fps"] for s in r["samples"]) < 45}
    stalls = sum(max(s["frames_over_500ms"] for s in r["samples"]) for r in results)
    report = {"runtime": "Packaged Win64 Shipping", "source_commit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "executable_sha256": digest(executable), "scenario_sha256": digest(scenario),
        "scenario": str(scenario.relative_to(ROOT)), "resolution": "1920x1200",
        "complete_fixed_suite": not args.view, "warmed_overview_requested": args.warmed_overview,
        "views_below_45_fps": failures, "frames_over_500ms": stalls, "views": results}
    if args.warmed_overview:
        warm = results[-1]
        report["warmed_overview_fps_gate_passed"] = min(s["fps"] for s in warm["samples"]) >= 45
    index.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Index: {index}; below 45 FPS: {failures}; frames over 500 ms: {stalls}")


if __name__ == "__main__":
    main()
