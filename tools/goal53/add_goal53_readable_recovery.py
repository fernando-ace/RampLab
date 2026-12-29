"""Add a legible, event-backed recovery recap to a packaged-runtime review film."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
import imageio_ffmpeg


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.with_suffix(".json").exists():
        parser.error("Output and receipt must be new")
    trace = json.loads(args.trace.read_text(encoding="utf-8"))
    events = trace["events"]
    outage = next(e for e in events if e["type"] == "TurnaroundVehicleUnavailable"
                  and e["aircraft"] == "AX101")
    reassignment = next(e for e in events if e["type"] == "TurnaroundTaskReassigned"
                        and e["aircraft"] == outage["aircraft"] and e["task_id"] == outage["task_id"]
                        and e["sequence"] > outage["sequence"])
    completed = next(e for e in events if e["type"] == "TurnaroundTaskCompleted"
                     and e["aircraft"] == outage["aircraft"] and e["task_id"] == outage["task_id"]
                     and e["sequence"] > reassignment["sequence"])
    fonts = Path(os.environ["WINDIR"]) / "Fonts"
    font = lambda size, bold=False: ImageFont.truetype(str(fonts / ("segoeuib.ttf" if bold else "segoeui.ttf")), size)
    rows = [
        (outage, "EQUIPMENT OUTAGE", outage["vehicle"] + " unavailable", "#f0b75f"),
        (reassignment, "BACKUP ASSIGNED", reassignment["vehicle"], "#76d5e5"),
        (completed, "LATER OUTCOME", "Baggage task completed", "#a7d8a2"),
    ]
    with tempfile.TemporaryDirectory() as temp:
        cards = []
        for count in range(1, 4):
            im = Image.new("RGBA", (1536, 960))
            d = ImageDraw.Draw(im)
            # Fully covers the runtime HUD in the source recovery shots.
            d.rectangle((20, 695, 615, 944), fill="#14232d")
            d.rectangle((20, 695, 24, 944), fill="#eab34d")
            d.text((40, 705), "RAMPLAB  /  RECORDED SIMULATION EVENTS", font=font(17, True), fill="#91dce8")
            d.line((40, 733, 594, 733), fill="#40515b", width=1)
            for index, (event, heading, detail, color) in enumerate(rows):
                y = 741 + index * 65
                active = index < count
                d.text((40, y), f"0{index + 1}  {heading}", font=font(16, True),
                       fill=color if active else "#75828a")
                if active:
                    d.text((40, y + 20), f"{event['time_seconds']} s  /  {detail}",
                           font=font(22), fill="#f3f5f5")
                else:
                    d.text((40, y + 20), "Awaiting event recap", font=font(20), fill="#75828a")
            d.text((40, 923), f"{outage['aircraft']}  /  task {outage['task_id']}  /  edited footage",
                   font=font(14), fill="#a9bac4")
            path = Path(temp) / f"card-{count}.png"
            im.save(path)
            cards.append(path)
        command = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
                   "-i", str(args.input)]
        for card in cards:
            command.extend(("-i", str(card)))
        filters = []
        previous = "0:v"
        for i, (start, end) in enumerate(((23, 29), (29, 32), (32, 35)), 1):
            target = f"v{i}"
            filters.append(f"[{previous}][{i}:v]overlay=0:0:enable='gte(t,{start})*lt(t,{end})'[{target}]")
            previous = target
        command.extend(("-filter_complex", ";".join(filters), "-map", "[v3]", "-map", "0:a?",
                        "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "19",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(args.output)))
        subprocess.run(command, check=True)
    receipt = {"source_sha256": sha(args.input), "trace_sha256": sha(args.trace),
               "output_sha256": sha(args.output), "event_sequences": [e["sequence"] for e, *_ in rows],
               "overlay_seconds": [23, 29, 32, 35],
               "note": "Recorded event recap. Later outcome is a subsequent simulator event, not simultaneous footage.",
               "spend_usd": 0}
    args.output.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
