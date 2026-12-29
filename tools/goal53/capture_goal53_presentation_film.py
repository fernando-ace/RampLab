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
    ("equipment", "Equipment Yard", 0, 8, False),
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
    parser.add_argument("--resume", action="store_true", help="Reuse completed, hash-verified shots")
    parser.add_argument("--panorama-opening", action="store_true", help="Open on the busy apron and terminal in the five-aircraft replay")
    parser.add_argument("--contextual-service", action="store_true",
                        help="Use terminal-context and alternate service-side compositions")
    parser.add_argument("--compact-final-shots", action="store_true",
                        help="Capture only the 12 seconds used by the edit for departure and hero")
    parser.add_argument("--ready-hero", action="store_true", help="Capture the hero after the recorded readiness event at 2749 seconds")
    parser.add_argument("--film-body-only", action="store_true", help="Skip the separately recorded panorama and recovery chapters")
    args = parser.parse_args()
    executable, scenario, output = (p.resolve() for p in
                                    (args.executable, args.scenario, args.output_directory))
    if not executable.is_file() or not scenario.is_file():
        parser.error("Packaged executable and scenario must exist")
    output.mkdir(parents=True, exist_ok=True)
    records = []
    binary = executable.parent / "RampLabViewer/Binaries/Win64/RampLabViewer-Win64-Shipping.exe"
    binary_hash = hashlib.sha256(binary.read_bytes()).hexdigest() if binary.is_file() else None
    scenario_hash = hashlib.sha256(scenario.read_bytes()).hexdigest()
    shots = (("establishing", "CEO Apron Panorama", 2700, 8, False),) + SHOTS[1:] if args.panorama_opening else SHOTS
    if args.ready_hero:
        shots = tuple(("late_hero", "CEO Hero", 2750, 8, False) if shot[0] == "late_hero" else shot for shot in shots)
    if args.contextual_service:
        replacements = {
            "service_detail": ("service_detail", "Demo Service Context", 1345, 12, False),
            "late_service": ("late_service", "Demo Service Follow", 2395, 15, False),
        }
        shots = tuple(replacements.get(shot[0], shot) for shot in shots)
    if args.compact_final_shots:
        shots = tuple((name, camera, start, min(duration, 12) if name in ("departure", "hero") else duration, detail)
                      for name, camera, start, duration, detail in shots)
    if args.film_body_only:
        shots = tuple(shot for shot in shots if shot[0] not in ("establishing", "close_baggage", "live_baggage"))
    for name, camera, start, duration, detail in shots:
        video = output / f"{name}.mp4"
        metadata = video.with_suffix(".json")
        if args.resume and video.is_file() and metadata.is_file():
            record = json.loads(metadata.read_text(encoding="utf-8"))
            if (record.get("video_sha256") != hashlib.sha256(video.read_bytes()).hexdigest()
                    or record.get("runtime_executable_sha256") != binary_hash
                    or record.get("scenario_sha256") != scenario_hash
                    or record.get("camera") != camera
                    or record.get("simulation_start_second") != start
                    or record.get("baggage_detail_camera") != detail
                    or record.get("viewport_manifest", {}).get("frame_count") != duration * 30):
                raise ValueError(f"Capture does not match requested shot: {video}")
            records.append({"shot": name, "metadata": record, "video_sha256": record["video_sha256"]})
            continue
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
