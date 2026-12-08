#!/usr/bin/env python3
"""Add evidence-aligned labels to a packaged-runtime Goal 53 recording."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOLING = ROOT / "artifacts" / "goal53-demo-readiness-20261206" / "video-tooling"
sys.path.insert(0, str(TOOLING))

CAPTIONS = [
    (0, 4, "RAMPLAB | DETERMINISTIC AIRPORT OPERATIONS"),
    (4, 12, "TWO ARRIVALS | SHARED RUNWAY OPERATIONS"),
    (12, 16, "AIRCRAFT AT THE APRON | TURNAROUND WORKFLOW BEGINS"),
    (16, 28, "TAXI-IN | AIRCRAFT POSITION FROM SIMULATOR STATE"),
    (28, 34, "TURNAROUND SERVICES | LIVE C++23 SIMULATION"),
    (34, 37, "BAGGAGE CART OUTAGE | BACKUP VEHICLE ASSIGNED"),
    (37, 46, "BAGGAGE RECOVERY | SNAPSHOT-DRIVEN TRACTOR AND CARTS"),
    (46, 60, "AIRCRAFT SERVICE | BELT LOADER AND BAGGAGE HANDLING"),
    (60, 68, "CINEMATIC PRESENTATION | SIMULATOR STATE REMAINS AUTHORITATIVE"),
    (68, 78, "AX101 TAXI-OUT | ROUTE FROM THE SIMULATOR"),
    (78, 87, "AR401 | SECOND TURNAROUND CONTINUES"),
    (87, 90, "2/2 TURNAROUNDS COMPLETE | NO SAFETY COLLISIONS"),
]


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def escape_filter(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="actual packaged-runtime capture")
    parser.add_argument("--output", type=Path, required=True, help="new output MP4; existing files are never overwritten")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duration", type=int, default=90, help="output duration in seconds, from 60 to 90")
    args = parser.parse_args()
    source, output = args.input.resolve(), args.output.resolve()
    sidecar = output.with_suffix(".json")
    if not source.is_file():
        parser.error(f"input video not found: {source}")
    if output.exists() or sidecar.exists():
        parser.error("refusing to overwrite output video or sidecar")
    if not 1 <= args.fps <= 60:
        parser.error("FPS must be between 1 and 60")
    if not 60 <= args.duration <= 90:
        parser.error("--duration must be between 60 and 90 seconds")
    try:
        import imageio_ffmpeg
    except ImportError as error:
        parser.error(f"install tools/goal53/record_goal53_video_requirements.txt into {TOOLING}: {error}")
    windir = Path(os.environ.get("WINDIR", "C:/Windows"))
    font = windir / "Fonts" / "segoeuib.ttf"
    if not font.is_file():
        parser.error(f"Segoe UI Bold font not found: {font}")
    font_arg = escape_filter(font.as_posix())
    filters = []
    for start, end, caption in CAPTIONS:
        filters.append(
            "drawtext="
            f"fontfile='{font_arg}':text='{caption}':"
            "x=64:y=48:fontsize=38:fontcolor=white:"
            "shadowcolor=black:shadowx=2:shadowy=2:"
            "box=1:boxcolor=black@0.66:boxborderw=16:"
            f"enable='between(t,{start},{end})'"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "warning", "-i", str(source),
        "-t", str(args.duration),
        "-vf", ",".join(filters), "-r", str(args.fps), "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(output),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    metadata = {
        "status": "captioned presentation draft; source is actual packaged-runtime footage",
        "source": source.relative_to(ROOT).as_posix() if source.is_relative_to(ROOT) else str(source),
        "source_sha256": digest(source),
        "output": output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output),
        "output_sha256": digest(output),
        "fps": args.fps,
        "duration_seconds": args.duration,
        "captions": [{"start_seconds": start, "end_seconds": end, "text": text} for start, end, text in CAPTIONS],
        "render_claims": "text overlays only; no frames or scene elements were generated",
        "visual_acceptance": "not implied; inspect the underlying packaged frames and Goal 53 gates",
    }
    sidecar.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
