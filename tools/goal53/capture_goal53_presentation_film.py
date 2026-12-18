"""Capture short, normal-speed packaged shots for the Goal 53 presentation edit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RECORDER = ROOT / "tools/goal53/stream_goal53_packaged_viewport.py"
# Camera and start times follow the verified five-aircraft event fixture.
SHOTS = (
    ("establishing", "CEO Establishing", 0, 8, False),
    ("equipment", "Equipment Court", 0, 8, False),
    ("taxi", "Demo Taxi Follow", 510, 12, False),
    ("context", "Follow Vehicle", 1450, 12, False),
    ("stand", "Demo Stand Follow", 1400, 8, False),
    ("close_baggage", "Demo Baggage Follow", 1296, 12, True),
    ("live_baggage", "Demo Baggage Follow", 1280, 12, False),
    ("service_detail", "Demo Baggage Follow", 1345, 12, True),
    ("late_service", "Demo Baggage Follow", 2750, 15, True),
    ("late_hero", "CEO Hero", 2700, 12, False),
    ("departure", "Demo Taxi Follow", 3600, 15, False),
    ("hero", "CEO Hero", 1200, 15, False),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", required=True, type=Path)
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--output-directory", required=True, type=Path)
    args = parser.parse_args()
    executable, scenario, output = (p.resolve() for p in
                                    (args.executable, args.scenario, args.output_directory))
    if not executable.is_file() or not scenario.is_file():
        parser.error("Packaged executable and scenario must exist")
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for name, camera, start, duration, detail in SHOTS:
        video = output / f"{name}.mp4"
        metadata = video.with_suffix(".json")
        if video.exists() or metadata.exists():
            raise FileExistsError(f"Choose a new capture directory: {video}")
        command = [sys.executable, str(RECORDER), "--executable", str(executable),
                   "--scenario", str(scenario), "--output", str(video), "--duration",
                   str(duration), "--fps", "30", "--playback-speed", "1",
                   "--cinematic-light", "--camera", camera, "--start-second", str(start),
                   "--preview"]
        if detail:
            command.append("--baggage-detail")
        if camera == "Follow Vehicle":
            command += ["--follow-vehicle-id", "1", "--follow-distance-cm", "9500"]
        subprocess.run(command, check=True, cwd=ROOT)
        record = json.loads(metadata.read_text(encoding="utf-8"))
        records.append({"shot": name, "metadata": record,
                        "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest()})
    (output / "capture-plan.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
