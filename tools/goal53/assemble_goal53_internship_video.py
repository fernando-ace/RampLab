"""Assemble a captioned 80-second cut from two real packaged-runtime recordings.

Both inputs are captured from the Win64 Unreal package by
record_goal53_packaged_demo.py. This script trims, captions, and joins the
runtime footage; it does not create or substitute rendered airport frames.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
VIDEO_TOOLS = ROOT / "artifacts" / "goal53-demo-readiness-20261206" / "video-tooling"
sys.path.insert(0, str(VIDEO_TOOLS))

import imageio_ffmpeg  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def portable_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--taxi-video", type=Path,
        default=ROOT / "evidence/goal53/internship-demo-readiness-20261206/packaged-canonical-taxi-camera-sequence-draft-v1.mp4",
    )
    parser.add_argument(
        "--recovery-video", type=Path,
        default=ROOT / "evidence/goal53/internship-demo-readiness-20261206/packaged-recovery-demo-camera-sequence-draft-v1.mp4",
    )
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "evidence/goal53/internship-demo-readiness-20261206/goal53-internship-runtime-montage-draft-v1.mp4",
    )
    args = parser.parse_args()
    taxi = args.taxi_video.resolve()
    recovery = args.recovery_video.resolve()
    output = args.output.resolve()
    for path in (taxi, recovery):
        if not path.is_file():
            parser.error(f"packaged-runtime source video not found: {path}")
    if output.exists():
        parser.error(f"refusing to overwrite existing output: {output}")
    if output in (taxi, recovery):
        parser.error("output must be separate from both source recordings")
    output.parent.mkdir(parents=True, exist_ok=True)

    font = "C\\:/Windows/Fonts/arial.ttf"
    banner = "drawbox=x=0:y=0:w=1920:h=132:color=0x071421dd:t=fill"
    lower = "drawbox=x=0:y=1030:w=1920:h=170:color=0x071421dd:t=fill"
    taxi_text = (
        f"drawtext=fontfile='{font}':text='RAMP LAB  |  SYNTHETIC AIRPORT':"
        "fontcolor=white:fontsize=42:x=74:y=26:enable='between(t,0,6)',"
        f"drawtext=fontfile='{font}':text='ARRIVAL TAXI  |  Deterministic C++23 surface routing':"
        "fontcolor=white:fontsize=34:x=74:y=38:enable='between(t,6,20)'"
    )
    recovery_text = (
        f"drawtext=fontfile='{font}':text='TURNAROUND  |  Parallel service tasks':"
        "fontcolor=white:fontsize=34:x=74:y=1080:enable='between(t,0,30)',"
        f"drawtext=fontfile='{font}':text='OUTAGE  |  BaggageCart-1 unavailable; backup assigned':"
        "fontcolor=white:fontsize=34:x=74:y=1080:enable='between(t,30,45)',"
        f"drawtext=fontfile='{font}':text='RECOVERY  |  Simulator updates baggage task duration':"
        "fontcolor=white:fontsize=34:x=74:y=1080:enable='between(t,45,60)'"
    )
    filters = (
        f"[0:v]trim=start=70:duration=20,setpts=PTS-STARTPTS,{banner},{taxi_text}[taxi];"
        f"[1:v]trim=start=0:duration=60,setpts=PTS-STARTPTS,{lower},{recovery_text}[recovery];"
        "[taxi][recovery]concat=n=2:v=1:a=0,fps=25,format=yuv420p[outv]"
    )
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(taxi), "-i", str(recovery),
        "-filter_complex", filters, "-map", "[outv]", "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-r", "25", "-movflags", "+faststart", str(output),
    ]
    subprocess.run(command, check=True)
    metadata = {
        "status": "draft; packaged-runtime visual acceptance remains failed",
        "assembly": "trim, caption and concatenate packaged-runtime footage only",
        "segments": [
            {"scenario": "ramplab_demo_airport", "source": portable_path(taxi), "source_sha256": sha256(taxi), "source_seconds": [70, 90], "playback_speed": 10},
            {"scenario": "turnaround_disrupted", "source": portable_path(recovery), "source_sha256": sha256(recovery), "source_seconds": [0, 60], "playback_speed": 4},
        ],
        "resolution": "1920x1200",
        "target_fps": 25,
        "video": portable_path(output),
        "output_sha256": sha256(output),
    }
    output.with_suffix(".json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
