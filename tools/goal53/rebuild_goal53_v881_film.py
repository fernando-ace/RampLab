"""Rebuild the v881 review film from verified packaged captures and local audio."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
import imageio_ffmpeg

FLAGS = {
    "baggage": "--baggage-input", "taxi": "--taxi-input",
    "baggage_detail": "--baggage-detail-input", "equipment": "--equipment-input",
    "hero": "--hero-input", "live_baggage": "--live-baggage-input",
    "establishing": "--establishing-input", "stand": "--stand-input",
    "close_baggage": "--close-baggage-input", "service_detail": "--service-detail-input",
    "context": "--context-input", "departure": "--departure-input",
    "late_service": "--late-service-input", "late_hero": "--late-hero-input",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--review-only", action="store_true")
    args = parser.parse_args()
    record = json.loads((ROOT / "evidence/goal53/runtime/v881-film-edit.json").read_text())
    paths = {}
    for name, item in record["source_captures"].items():
        path = ROOT / item["path"]
        if not path.is_file() or digest(path) != item["sha256"]:
            parser.error(f"Missing or changed capture: {path}")
        paths[name] = path
    audio = ROOT / "evidence/goal53/ramplab-internship-v833-narrated.mp4"
    audio_hash = json.loads((ROOT / "evidence/goal53/ramplab-internship-v881-narrated.json").read_text())["audio_source_sha256"]
    if digest(audio) != audio_hash:
        parser.error("Narration source changed")
    if args.check:
        print(f"Verified {len(paths)} capture references and narration")
        return
    if args.output_directory is None:
        parser.error("--output-directory is required")
    output = args.output_directory.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be empty")
    output.mkdir(parents=True, exist_ok=True)
    edit, score, review, final = (output / n for n in ("edit.mp4", "score.mp4", "review.mp4", "narrated.mp4"))
    def run(command):
        subprocess.run([str(x) for x in command], cwd=ROOT, check=True)
    command = [sys.executable, ROOT / "tools/goal53/assemble_goal53_showcase.py",
               "--timeline", "v589", "--cinematic-workload", "--service-motion-captions",
               "--baggage-side-edit", "--static-yard-caption", "--presentation-titles", "--service-detail-start", "0", "--input", paths["main"], "--output", edit]
    for name, flag in FLAGS.items():
        command.extend((flag, paths[name]))
    run(command)
    run([sys.executable, ROOT / "tools/goal53/add_goal53_original_score.py",
         "--input", edit, "--output", score, "--duration", "75"])
    run([sys.executable, ROOT / "tools/goal53/add_goal53_recovery_trace.py",
         "--input", score, "--events", ROOT / "evidence/goal53/runtime/v774-cinematic-events.jsonl",
         "--output", review])
    if args.review_only:
        return
    run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
         "-i", review, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
         "-c", "copy", "-shortest", "-movflags", "+faststart", final])


if __name__ == "__main__":
    main()
