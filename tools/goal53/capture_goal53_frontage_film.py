"""Capture a coherent set of packaged-runtime shots for the Goal 53 film."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
STREAM = ROOT / "tools/goal53/stream_goal53_packaged_viewport.py"
# camera, simulation start, playback speed, wall duration, close baggage camera
SHOTS = {
    "main": (None, 0, 45, 80, False),
    "establishing": ("CEO Establishing", 0, 10, 7, False),
    "equipment": ("Equipment Court", 0, 5, 7, False),
    "taxi": ("Demo Taxi Follow", 510, 5, 10, False),
    "stand": ("Demo Stand Follow", 1400, 5, 7, False),
    "close_baggage": ("Demo Baggage Follow", 1280, 5, 10, True),
    "live_baggage": ("Demo Baggage Follow", 1280, 5, 10, False),
    "service_detail": ("Demo Service Follow", 1250, 5, 12, False),
    "context": ("Follow Vehicle", 1450, 5, 10, False),
    "hero": ("CEO Hero", 1200, 10, 14, False),
    "departure": ("Demo Taxi Follow", 3600, 24, 14, False),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    executable, scenario, output = (p.resolve() for p in
                                     (args.executable, args.scenario, args.output_directory))
    if not executable.is_file() or not scenario.is_file():
        parser.error("Packaged executable and scenario must exist")
    if not output.is_relative_to(ROOT):
        parser.error("Output directory must be inside the repository")
    binary_dir = executable.parent / "RampLabViewer/Binaries/Win64"
    binary = next((p for p in (binary_dir / "RampLabViewer-Win64-Shipping.exe",
                               binary_dir / "RampLabViewer.exe") if p.is_file()), None)
    if binary is None:
        parser.error("Packaged game binary is missing")
    binary_hash = digest(binary)
    output.mkdir(parents=True, exist_ok=True)
    sources = {}
    for name, (camera, start, speed, duration, detail) in SHOTS.items():
        video = output / (name + ".mp4")
        metadata = video.with_suffix(".json")
        if metadata.is_file() and video.is_file():
            record = json.loads(metadata.read_text(encoding="utf-8"))
            if (record["video_sha256"] != digest(video)
                    or record["scenario_sha256"] != digest(scenario)
                    or record["runtime_executable_sha256"] != binary_hash
                    or (name == "context" and record.get("follow_vehicle_id") != 1)
                    or record["baggage_detail_camera"] != detail
                    or not record["cinematic_light"]
                    or record["camera"] != camera or record["simulation_start_second"] != start
                    or record["playback_speed"] != speed
                    or record["viewport_manifest"]["frame_count"] != duration * 30):
                raise RuntimeError("Existing capture does not match: " + name)
        else:
            if video.exists() or metadata.exists():
                raise RuntimeError("Incomplete capture: " + name)
            command = [sys.executable, str(STREAM), "--executable", str(executable),
                       "--scenario", str(scenario), "--output", str(video),
                       "--start-second", str(start), "--playback-speed", str(speed),
                       "--duration", str(duration), "--fps", "30", "--cinematic-light"]
            if camera:
                command += ["--camera", camera, "--preview"]
            if name == "context":
                command += ["--follow-vehicle-id", "1", "--follow-distance-cm", "9500"]
            if detail:
                command += ["--baggage-detail"]
            print("Capturing", name, flush=True)
            subprocess.run(command, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
            record = json.loads(metadata.read_text(encoding="utf-8"))
        sources[name] = {"path": video.relative_to(ROOT).as_posix(), "sha256": digest(video),
                         "capture": record}
    sources["baggage"] = sources["live_baggage"]
    sources["baggage_detail"] = sources["close_baggage"]
    record = {"status": "Packaged cinematic showcase captures", "source_captures": sources,
              "scenario_sha256": digest(scenario), "service_detail_start": 0,
              "context_start": 4, "spend_usd": 0}
    manifest = output / "sources.json"
    if manifest.exists():
        raise RuntimeError("Source manifest already exists")
    manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print("Saved", manifest, flush=True)


if __name__ == "__main__":
    main()
