"""Add a recorded simulator-event inset to the packaged showcase review film."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
import imageio_ffmpeg


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def display_path(path):
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.with_suffix(".json").exists():
        parser.error("Output and metadata must be new")
    events = [json.loads(line) for line in args.events.read_text(encoding="utf-8").splitlines()]
    outage = next(e for e in events if e["type"] == "TurnaroundVehicleUnavailable"
                  and e.get("aircraft") == "AX101")
    reassignment = next(e for e in events if e["type"] == "TurnaroundTaskReassigned"
                        and e.get("turnaround_id") == outage["turnaround_id"]
                        and e.get("task_id") == outage["task_id"]
                        and e["sequence"] > outage["sequence"])
    completion = next(e for e in events if e["type"] == "TurnaroundTaskCompleted"
                      and e.get("turnaround_id") == outage["turnaround_id"]
                      and e.get("task_id") == outage["task_id"]
                      and e["sequence"] > reassignment["sequence"])
    font = (Path(os.environ["WINDIR"]) / "Fonts/segoeui.ttf").as_posix().replace(":", r"\:")
    filters = ["drawbox=x=iw-650:y=44:w=606:h=230:color=0x111d27@0.90:t=fill:enable='between(t,23,35)'",
               "drawbox=x=iw-650:y=44:w=5:h=230:color=0xeab34d:t=fill:enable='between(t,23,35)'"]

    def label(text, x, y, size, color, start, end):
        filters.append(f"drawtext=fontfile='{font}':text='{text}':x={x}:y={y}:fontsize={size}:"
                       f"fontcolor={color}:enable='between(t,{start},{end})'")

    label("C++23  /  SIMULATION EVENT LOG", "w-620", 61, 22, "0xeab34d", 23, 35)
    label(f"{outage['aircraft']}  /  Task {outage['task_id']}", "w-620", 94, 30, "white", 23, 35)
    label(f"{outage['time_seconds']}s  {outage['vehicle']} unavailable",
          "w-620", 141, 24, "white", 23, 35)
    label(f"{reassignment['time_seconds']}s  {reassignment['vehicle']} assigned",
          "w-620", 176, 24, "0xb9dcad", 25, 35)
    label(f"{completion['time_seconds']}s  {completion['service'].replace('BaggageUnload', 'Baggage unload')} completed",
          "w-620", 211, 24, "0xb9dcad", 31, 35)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
                    "-i", str(args.input), "-vf", ",".join(filters), "-map", "0:v:0",
                    "-map", "0:a?", "-c:v", "libx264", "-threads", "4", "-preset", "fast",
                    "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
                    str(args.output)], check=True)
    record = {"status": "review draft", "source": display_path(args.input), "source_sha256": digest(args.input),
              "events": display_path(args.events), "events_sha256": digest(args.events),
              "output": display_path(args.output), "output_sha256": digest(args.output),
              "event_sequences": [e["sequence"] for e in (outage, reassignment, completion)],
              "overlay_seconds": [23, 35], "note": "Event recap over edited packaged footage. Simulation timestamps are explicit.",
              "spend_usd": 0}
    args.output.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
