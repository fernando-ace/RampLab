"""Rebuild the shot-aligned v882 film from the verified packaged captures."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SCHEDULE = ROOT / "evidence/goal53/runtime/v882-narration-schedule.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    scripts = ROOT / "tools/goal53"
    base = [sys.executable, str(scripts / "rebuild_goal53_v881_film.py")]
    subprocess.run([*base, "--check"], cwd=ROOT, check=True)
    entries = json.loads(SCHEDULE.read_text(encoding="utf-8"))
    if any(e["start"] < 0 or e["end"] <= e["start"] or e["end"] > 75 for e in entries):
        parser.error("Invalid narration window")
    if any(a["end"] > b["start"] for a, b in zip(entries, entries[1:])):
        parser.error("Overlapping narration windows")
    if args.check:
        print(f"Verified {len(entries)} narration windows")
        return
    if args.output_directory is None:
        parser.error("--output-directory is required")
    output = args.output_directory.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be empty")
    output.mkdir(parents=True, exist_ok=True)
    subprocess.run([*base, "--review-only", "--output-directory", str(output / "edit")],
                   cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(scripts / "narrate_goal53_review.py"),
                    "--input", str(output / "edit/review.mp4"),
                    "--output", str(output / "narrated.mp4"), "--schedule", str(SCHEDULE)],
                   cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
