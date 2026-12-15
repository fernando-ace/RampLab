"""Add log-timed, truthful presentation captions to a packaged-runtime capture."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import record_goal53_packaged_demo as recorder


ROOT = recorder.ROOT
CAPTIONS_BY_DURATION = {
    75: (
    (0.0, 6.0, "RAMP LAB  /  AIRSIDE OPERATIONS\\NDeterministic C++23 simulation  •  Unreal viewer  •  synthetic airport"),
    (10.0, 17.0, "EQUIPMENT DISRUPTION\\NSimulator reassigns AX101 baggage work to BaggageCart-Backup"),
    (28.0, 43.4, "BAGGAGE RECOVERY\\NBackup resource completes AX101's assigned load task"),
    (43.5, 54.5, "TURNAROUND  →  TAXI-OUT\\NSimulator-owned pushback and taxi route"),
    (54.7, 60.5, "AX101 DEPARTED\\NSimulator records the completed departure"),
    (70.0, 75.0, "SYNTHETIC DEMONSTRATION\\NKAUO remains DATA_BLOCKED  •  no production capability implied"),
    ),
    90: (
        (0.0, 6.0, "RAMP LAB  /  AIRSIDE OPERATIONS\\NDeterministic C++23 simulator  •  Unreal presentation  •  synthetic airport"),
        (6.0, 16.0, "ARRIVAL AND GATE SEQUENCING\\NAircraft states and taxi routes come from simulator snapshots"),
        (29.0, 37.0, "BAGGAGE EQUIPMENT DISRUPTION\\NAssigned cart unavailable  •  simulator reassigns AX101 to its backup"),
        (37.0, 48.0, "TURNAROUND SERVICE\\NAX101 unload clears; the assigned baggage task proceeds"),
        (49.0, 63.0, "BAGGAGE RECOVERY\\NBackup equipment completes AX101's assigned load task"),
        (66.0, 77.0, "AX101  /  PUSHBACK AND DEPARTURE\\NSimulator-owned surface access and taxi-out"),
        (77.0, 86.0, "AR401  /  SECOND DEPARTURE\\NAR502 continues into simulator taxi-out"),
        (86.0, 90.0, "SYNTHETIC DEMONSTRATION\\NKAUO remains DATA_BLOCKED  •  no production capability implied"),
    ),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ass_time(seconds: float) -> str:
    centiseconds = round(seconds * 100)
    hours, remainder = divmod(centiseconds, 360000)
    minutes, remainder = divmod(remainder, 6000)
    whole_seconds, fraction = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{whole_seconds:02d}.{fraction:02d}"


def make_subtitles(path: Path, captions: tuple[tuple[float, float, str], ...]) -> None:
    lines = [
        "[Script Info]",
        "Title: RampLab packaged-runtime demonstration captions",
        "ScriptType: v4.00+",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "PlayResX: 1920",
        "PlayResY: 1200",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Banner,Segoe UI,34,&H00FFFFFF,&H000000FF,&H0010141C,&HAA10141C,-1,0,0,0,100,100,0,0,3,12,0,7,70,70,56,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for start, end, text in captions:
        lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Banner,,0,0,0,,{text}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Full packaged-runtime MP4 capture")
    parser.add_argument("--source-metadata", type=Path, required=True,
                        help="JSON sidecar emitted by record_goal53_packaged_demo_engine_frames.py")
    parser.add_argument("--output", type=Path, required=True, help="New captioned MP4; existing files are not overwritten")
    args = parser.parse_args()

    source = args.source.resolve()
    metadata_path = args.source_metadata.resolve()
    output = args.output.resolve()
    subtitles = output.with_suffix(".ass")
    assessment_path = output.with_suffix(".json")
    for path in (source, metadata_path):
        if not path.is_file():
            parser.error(f"Required packaged capture file does not exist: {path}")
    for path in (output, subtitles, assessment_path):
        if path.exists():
            parser.error(f"Refusing to overwrite: {path}")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
    if metadata.get("preview_only") is not False:
        parser.error("A preview capture cannot be used as presentation footage")
    frame_count = metadata.get("frame_count")
    target_fps = metadata.get("target_fps")
    if target_fps != 30 or not isinstance(frame_count, int) or frame_count % target_fps:
        parser.error("Expected a complete integer-second, 30 FPS packaged capture")
    duration_seconds = frame_count // target_fps
    captions = CAPTIONS_BY_DURATION.get(duration_seconds)
    if captions is None:
        parser.error("Supported packaged story durations are 75 or 90 seconds")
    if metadata.get("video_sha256") != sha256(source):
        parser.error("Source video hash differs from its packaged capture metadata")
    manifest_path = ROOT / Path(metadata["capture_manifest"])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if manifest.get("status") != "complete" or manifest.get("frame_count") != frame_count:
        parser.error("Packaged runtime capture manifest is incomplete")
    if metadata.get("capture_manifest_sha256") != sha256(manifest_path):
        parser.error("Capture manifest hash differs from the video metadata")

    make_subtitles(subtitles, captions)
    ffmpeg = recorder.imageio_ffmpeg.get_ffmpeg_exe()
    filter_path = subtitles.as_posix().replace(":", r"\:").replace("'", r"\'")
    command = [
        ffmpeg, "-y", "-hide_banner", "-i", str(source),
        "-vf", f"subtitles='{filter_path}'", "-frames:v", str(frame_count),
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", str(output),
    ]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if completed.returncode:
        output.unlink(missing_ok=True)
        subtitles.unlink(missing_ok=True)
        raise RuntimeError(f"FFmpeg failed ({completed.returncode}): {completed.stderr[-4000:]}")
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("FFmpeg returned success without producing a non-empty video")

    assessment = {
        "source_runtime": "Packaged Unreal Win64 Development capture; original runtime frames retained",
        "source_video": recorder.portable_path(source),
        "source_video_sha256": sha256(source),
        "source_metadata_sha256": sha256(metadata_path),
        "source_capture_manifest_sha256": metadata["capture_manifest_sha256"],
        "source_runtime_executable_sha256": metadata.get("runtime_executable_sha256"),
        "source_scenario_sha256": metadata.get("scenario_sha256"),
        "source_observed_capture_fps": metadata.get("observed_capture_fps"),
        "source_runtime_tick_fps": metadata.get("runtime_tick_fps"),
        "source_capture_wall_seconds": metadata.get("capture_wall_seconds"),
        "output_video": recorder.portable_path(output),
        "output_video_sha256": sha256(output),
        "output_video_bytes": output.stat().st_size,
        "duration_seconds": duration_seconds,
        "frame_count": frame_count,
        "encoded_resolution": "1920x1200",
        "frame_rate": 30,
        "subtitle_file": recorder.portable_path(subtitles),
        "subtitle_sha256": sha256(subtitles),
        "captions": [{"start_seconds": start, "end_seconds": end, "text": text.replace("\\N", " / ")}
                     for start, end, text in captions],
        "caption_source": "Event times aligned to the hashed packaged-runtime log; subtitles add no simulator behavior",
        "simulator_frames_synthesized": False,
        "source_cadence_matches_encoded_cfr": (
            None if metadata.get("observed_capture_fps") is None
            else abs(float(metadata["observed_capture_fps"]) - target_fps) < 0.01
        ),
        "source_to_output_playback_speed_ratio": (
            None if not metadata.get("observed_capture_fps")
            else round(target_fps / float(metadata["observed_capture_fps"]), 5)
        ),
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
        "status": "captioned packaged-runtime review cut; airport visual acceptance remains open",
    }
    assessment_path.write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(assessment, indent=2))


if __name__ == "__main__":
    main()
