"""Capture and rebuild a 75-second internship review film from packaged runs.

The v881 shot plan supplies camera and simulator times. Each shot is recorded
again from the supplied Shipping package. Existing verified shots can be reused
after an interrupted capture. Output stays in a new local artifacts directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "tools/goal53"
PLAN = ROOT / "evidence/goal53/runtime/v881-film-capture-plan.json"
SCENARIO = ROOT / "scenarios/internship_cinematic_showcase.yaml"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(*args):
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def frame_count(video):
    sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
    import imageio_ffmpeg
    result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-progress", "pipe:1",
                             "-nostats", "-i", str(video), "-map", "0:v:0", "-c", "copy",
                             "-f", "null", "NUL"], capture_output=True, text=True, check=True)
    counts = re.findall(r"^frame=(\d+)", result.stdout, re.MULTILINE)
    if not counts:
        raise ValueError("Could not count captured frames")
    return int(counts[-1])


def archive_partial(video, rejected):
    files = [video, video.with_suffix(".json"), video.with_suffix(".camera.png"),
             video.with_suffix(".ffmpeg.log"), video.with_suffix(".runtime.log")]
    existing = [path for path in files if path.is_file()]
    if existing:
        rejected.mkdir(exist_ok=True)
        destination = Path(tempfile.mkdtemp(prefix=video.stem + "-", dir=rejected))
        for path in existing:
            shutil.move(str(path), str(destination / path.name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--plan", type=Path, default=PLAN, help="Capture plan for the selected edit")
    parser.add_argument("--capture-only", action="store_true")
    args = parser.parse_args()
    launcher, output = args.launcher.resolve(), args.output_directory.resolve()
    binary = launcher.parent / "RampLabViewer/Binaries/Win64/RampLabViewer-Win64-Shipping.exe"
    if not launcher.is_file() or not binary.is_file():
        parser.error("A packaged Shipping launcher and binary are required")
    output.mkdir(parents=True, exist_ok=True)
    shots = output / "shots"
    shots.mkdir(exist_ok=True)
    binary_hash = digest(binary)
    sources = {}
    for entry in json.loads(args.plan.read_text(encoding="utf-8-sig")):
        name, meta = entry["shot"], entry["metadata"]
        if meta["scenario"].replace("\\", "/") != SCENARIO.relative_to(ROOT).as_posix():
            raise ValueError("Unexpected source scenario")
        video = shots / (name + ".mp4")
        receipt = video.with_suffix(".json")
        duration = meta["viewport_manifest"]["frame_count"] / meta["target_fps"]
        expected = round(duration * meta["target_fps"])
        def valid_capture():
            if not (video.is_file() and receipt.is_file()):
                return False
            try:
                actual = json.loads(receipt.read_text(encoding="utf-8"))
                return (actual["runtime_executable_sha256"] == binary_hash
                        and actual["camera"] == meta["camera"]
                        and (ROOT / actual["scenario"]).resolve() == SCENARIO
                        and actual["cinematic_light"] is True
                        and actual["baggage_detail_camera"] == meta["baggage_detail_camera"]
                        and actual["target_fps"] == meta["target_fps"]
                        and actual["playback_speed"] == 1
                        and actual["simulation_preroll_seconds"] == meta["simulation_start_second"]
                        and frame_count(video) >= expected - 1)
            except (ValueError, KeyError, subprocess.CalledProcessError):
                return False

        command = [sys.executable, SCRIPTS / "record_goal53_packaged_demo.py",
                       "--executable", launcher, "--scenario", SCENARIO, "--output", video,
                       "--camera", meta["camera"], "--start-second", meta["simulation_start_second"],
                       "--playback-speed", 1, "--duration", duration, "--fps", meta["target_fps"],
                       "--startup-settle-seconds", meta["capture_delay_seconds"],
                       "--cinematic-light", "--preview"]
        if meta["baggage_detail_camera"]:
            command.append("--baggage-detail")
        for attempt in range(3):
            if valid_capture():
                break
            archive_partial(video, output / "rejected")
            print("Recording", name, "attempt", attempt + 1, flush=True)
            try:
                subprocess.run([str(arg) for arg in command], cwd=ROOT,
                               stdout=subprocess.DEVNULL, check=True)
            except subprocess.CalledProcessError as error:
                print("Capture failed", name, error.returncode, flush=True)
        if not valid_capture():
            raise RuntimeError("Capture remains incomplete: " + name)
        actual = json.loads(receipt.read_text(encoding="utf-8"))
        if actual["runtime_executable_sha256"] != binary_hash or actual["camera"] != meta["camera"]:
            raise ValueError("Capture does not match the requested build or camera: " + name)
        if actual["playback_speed"] != 1 or actual["simulation_preroll_seconds"] != meta["simulation_start_second"]:
            raise ValueError("Capture timing mismatch: " + name)
        sources[name] = {"path": str(video.relative_to(ROOT)) if video.is_relative_to(ROOT) else str(video),
                         "sha256": digest(video), "receipt_sha256": digest(receipt)}
    sources["main"] = sources["hero"]
    sources["baggage"] = sources["live_baggage"]
    sources["baggage_detail"] = sources["close_baggage"]
    manifest = {"runtime": "Packaged Win64 Shipping", "binary_sha256": binary_hash,
                "scenario_sha256": digest(SCENARIO), "source_captures": sources, "spend_usd": 0}
    (output / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if args.capture_only:
        return
    from rebuild_goal53_v881_film import FLAGS
    edit, score, review, narrated = (output / name for name in
                                     ("edit.mp4", "score.mp4", "review.mp4", "narrated.mp4"))
    if any(path.exists() for path in (edit, score, review, narrated)):
        parser.error("Assembly outputs already exist")
    paths = {name: ROOT / value["path"] for name, value in sources.items()}
    command = [sys.executable, SCRIPTS / "assemble_goal53_showcase.py",
               "--timeline", "v589", "--cinematic-workload", "--service-motion-captions",
               "--baggage-side-edit", "--static-yard-caption", "--presentation-titles",
               "--service-detail-start", "0", "--input", paths["main"], "--output", edit]
    for name, flag in FLAGS.items():
        command.extend((flag, paths[name]))
    run(*command)
    run(sys.executable, SCRIPTS / "add_goal53_original_score.py",
        "--input", edit, "--output", score, "--duration", "75")
    run(sys.executable, SCRIPTS / "add_goal53_recovery_trace.py", "--input", score,
        "--events", ROOT / "evidence/goal53/runtime/v774-cinematic-events.jsonl", "--output", review)
    run(sys.executable, SCRIPTS / "narrate_goal53_review.py", "--input", review,
        "--output", narrated, "--schedule", ROOT / "evidence/goal53/runtime/v882-narration-schedule.json")


if __name__ == "__main__":
    main()
