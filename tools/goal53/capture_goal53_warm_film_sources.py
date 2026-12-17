"""Capture warm packaged shots for the internship film using the live viewer."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SHOTS = {
    "establishing": ("CEO Establishing", 0, 10, 7, False),
    "equipment": ("Belt Loader Detail", 0, 10, 7, False),
    "taxi": ("Demo Taxi Follow", 510, 5, 10, False),
    "stand": ("Demo Stand Follow", 1400, 5, 7, False),
    "close_baggage": ("Demo Baggage Follow", 1280, 5, 10, True),
    "live_baggage": ("Demo Baggage Follow", 1280, 5, 10, False),
    "service_detail": ("Demo Service Follow", 1250, 5, 12, False),
    "context": ("Demo Service Context", 1250, 5, 12, False),
    "hero": ("CEO Hero", 1200, 10, 14, False),
    "departure": ("Demo Taxi Follow", 2720, 5, 14, False),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def display(path):
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--main", type=Path, required=True, help="Full warm packaged capture")
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_directory.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be new or empty")
    if not all(p.is_file() for p in (args.executable, args.scenario, args.main)):
        parser.error("Executable, scenario and main capture must exist")
    output.mkdir(parents=True, exist_ok=True)
    sources = {"main": {"path": display(args.main), "sha256": digest(args.main)}}
    for name, (camera, start, speed, duration, detail) in SHOTS.items():
        video = output / (name + ".mp4")
        command = [sys.executable, str(ROOT / "tools/goal53/record_goal53_packaged_demo.py"),
                   "--executable", str(args.executable.resolve()), "--scenario", str(args.scenario.resolve()),
                   "--output", str(video), "--camera", camera, "--start-second", str(start),
                   "--playback-speed", str(speed), "--duration", str(duration), "--fps", "30",
                   "--cinematic-light", "--preview"]
        if name in ("service_detail", "context"):
            command.extend(("--startup-settle-seconds", "10"))
        if detail:
            command.append("--baggage-detail")
        print("Capturing " + name, flush=True)
        subprocess.run(command, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        sources[name] = {"path": display(video), "sha256": digest(video)}
    sources["baggage"] = sources["live_baggage"]
    sources["baggage_detail"] = sources["close_baggage"]
    record = {"status": "Packaged warm-light source captures", "source_captures": sources,
              "scenario_sha256": digest(args.scenario), "spend_usd": 0}
    (output / "sources.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
