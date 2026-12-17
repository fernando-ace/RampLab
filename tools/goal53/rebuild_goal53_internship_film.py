"""Rebuild the internship review film from hash-verified packaged captures."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "evidence/goal53/runtime/v700-context-film-edit.json"
EVENTS = ROOT / "evidence/goal53/runtime/v681-showcase-film-events.jsonl"
FLAGS = {
    "baggage": "--baggage-input", "taxi": "--taxi-input",
    "baggage_detail": "--baggage-detail-input", "equipment": "--equipment-input",
    "hero": "--hero-input", "live_baggage": "--live-baggage-input",
    "establishing": "--establishing-input", "stand": "--stand-input",
    "close_baggage": "--close-baggage-input", "service_detail": "--service-detail-input",
    "context": "--context-input",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path)
    parser.add_argument("--check", action="store_true", help="verify source captures without rendering")
    args = parser.parse_args()
    sources = json.loads(RECORD.read_text(encoding="utf-8"))["source_captures"]
    paths = {}
    for name, source in sources.items():
        path = ROOT / source["path"]
        if not path.is_file() or digest(path) != source["sha256"]:
            parser.error(f"Missing or changed capture {name}: {path}")
        paths[name] = path
    if args.check:
        print(f"Verified {len(paths)} packaged source captures")
        return
    if args.output_directory is None:
        parser.error("--output-directory is required for rendering")
    output = args.output_directory.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be empty")
    output.mkdir(parents=True, exist_ok=True)
    edit, score, final = (output / name for name in ("edit.mp4", "scored.mp4", "review.mp4"))
    command = [sys.executable, str(ROOT / "tools/goal53/assemble_goal53_showcase.py"),
               "--timeline", "v589", "--input", str(paths["main"]), "--output", str(edit)]
    for name, flag in FLAGS.items():
        command.extend((flag, str(paths[name])))
    subprocess.run(command, cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(ROOT / "tools/goal53/add_goal53_original_score.py"),
                    "--input", str(edit), "--output", str(score), "--duration", "75"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(ROOT / "tools/goal53/add_goal53_recovery_trace.py"),
                    "--input", str(score), "--events", str(EVENTS), "--output", str(final)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
