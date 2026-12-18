"""Rebuild the warm-light internship film from verified packaged shots."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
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


def run(script, *args):
    subprocess.run([sys.executable, str(ROOT / "tools/goal53" / script), *map(str, args)],
                   cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    record = json.loads(args.sources.read_text(encoding="utf-8"))
    event_record = record.get("events")
    events = ROOT / event_record["path"] if event_record else EVENTS
    if event_record and (not events.is_file() or digest(events) != event_record["sha256"]):
        parser.error("Missing or changed simulator event trace")
    sources = record["source_captures"]
    paths = {}
    names = ["main", *FLAGS] + [name for name in ("departure", "late_service", "late_stand", "late_hero") if name in sources]
    for name in names:
        entry = sources[name]
        path = ROOT / entry["path"]
        if not path.is_file() or digest(path) != entry["sha256"]:
            parser.error("Missing or changed packaged shot: " + name)
        paths[name] = path
    if args.check:
        print("Verified", len(paths), "packaged shot references")
        return
    if args.output_directory is None:
        parser.error("--output-directory is required")
    output = args.output_directory.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be new or empty")
    output.mkdir(parents=True, exist_ok=True)
    edit, score, final = (output / name for name in ("edit.mp4", "score.mp4", "review.mp4"))
    flags = []
    for name, flag in FLAGS.items():
        flags.extend((flag, paths[name]))
    if event_record:
        flags.append("--cinematic-workload")
    if record.get("service_motion_captions"):
        flags.append("--service-motion-captions")
    if record.get("baggage_side_edit"):
        flags.append("--baggage-side-edit")
    if "departure" in paths:
        flags.extend(("--departure-input", paths["departure"]))
    for name, flag in (("late_service", "--late-service-input"), ("late_hero", "--late-hero-input")):
        if name in paths:
            flags.extend((flag, paths[name]))
    if "late_stand" in paths and "late_service" not in paths:
        flags.extend(("--late-service-input", paths["late_stand"]))
    run("assemble_goal53_showcase.py", "--timeline", "v589", "--input", paths["main"],
        "--output", edit, "--service-detail-start", record.get("service_detail_start", 8), "--context-start", record.get("context_start", 8), *flags)
    run("add_goal53_original_score.py", "--input", edit, "--output", score, "--duration", 75)
    run("add_goal53_recovery_trace.py", "--input", score, "--events", events, "--output", final)
    (output / "film-provenance.json").write_text(json.dumps({
        "status": "Packaged warm-light review film",
        "source_captures": sources, "events_sha256": digest(events),
        "review_sha256": digest(final), "spend_usd": 0,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
