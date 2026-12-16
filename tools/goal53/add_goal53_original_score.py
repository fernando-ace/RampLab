#!/usr/bin/env python3
"""Add a reproducible, original ambient score to an actual-runtime demo cut.

The video track is stream-copied from a previously reviewed packaged-runtime
recording. The locally synthesized audio bed uses no external samples, assets,
or paid services and does not create or alter any video frame.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
VIDEO_TOOLS = ROOT / "artifacts" / "goal53-demo-readiness-20261206" / "video-tooling"
sys.path.insert(0, str(VIDEO_TOOLS))

import imageio_ffmpeg  # noqa: E402

SAMPLE_RATE = 48_000
CHORDS = (
    (48, 55, 62, 64, 67),  # C add 9
    (45, 52, 55, 59, 60),  # Am 7
    (38, 45, 48, 52, 53),  # Dm 9
    (43, 50, 57, 60, 62),  # G sus 2
    (41, 48, 52, 55, 57),  # F maj 9
    (40, 43, 48, 50, 55),  # C / E
    (38, 45, 48, 53, 57),  # Dm 7 / 11
    (43, 50, 55, 57, 62),  # G sus 2
    (45, 52, 55, 60, 64),  # Am 7 / 11
    (48, 55, 62, 64, 74),  # C add 9, open ending
)
PAN = (-0.62, -0.31, 0.0, 0.31, 0.62)


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def decoded_video_frame_hashes(ffmpeg: str, path: Path) -> list[str]:
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(path),
         "-map", "0:v:0", "-f", "framemd5", "-"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    return [line.rsplit(",", 1)[-1].strip() for line in result.stdout.splitlines()
            if line and not line.startswith("#")]


def midi_frequency(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def smooth_envelope(seconds: float, duration: float) -> float:
    attack = min(1.0, seconds / 1.7)
    release = min(1.0, max(0.0, duration - seconds) / 1.9)
    return min(attack, release)


def score_sample(seconds: float, duration: float) -> tuple[float, float]:
    chord_position = seconds / 8.0
    chord_index = min(int(chord_position), len(CHORDS) - 1)
    within_chord = seconds - chord_index * 8.0
    active_chords: list[tuple[tuple[int, ...], float]] = []
    if chord_index == 0:
        active_chords.append((CHORDS[chord_index], smooth_envelope(within_chord, 8.0)))
    elif within_chord < 2.0:
        fade = 0.5 - 0.5 * math.cos(math.pi * within_chord / 2.0)
        active_chords.extend(((CHORDS[chord_index - 1], 1.0 - fade), (CHORDS[chord_index], fade)))
    else:
        active_chords.append((CHORDS[chord_index], 1.0))
    pulse = 0.90 + 0.10 * math.sin(math.tau * seconds / 13.0)
    story_energy = 0.86 if 8.0 <= seconds < 16.0 else (1.08 if 56.0 <= seconds < 72.0 else 1.0)
    chord_gain = 0.043 * pulse * story_energy

    left = 0.0
    right = 0.0
    for chord, weight in active_chords:
        for note, pan in zip(chord, PAN, strict=True):
            frequency = midi_frequency(note)
            phase = math.tau * frequency * seconds
            # Slightly detuned, quiet upper partials soften the pure sine-pad tone.
            tone = math.sin(phase) * 0.72 + math.sin(phase * 2.003 + 0.2) * 0.20
            amplitude = chord_gain * weight / len(PAN)
            left += tone * amplitude * math.sqrt((1.0 - pan) * 0.5)
            right += tone * amplitude * math.sqrt((1.0 + pan) * 0.5)

    # A quiet two-second pulse gives the story forward motion without a drum loop.
    beat_phase = seconds % 2.0
    beat = math.exp(-beat_phase * 3.5) * math.sin(math.tau * 54.0 * seconds)
    left += beat * 0.011
    right += beat * 0.011

    # Soft bell notes mark the recovery and departure chapters.
    for start, note in ((11.0, 74), (19.0, 79), (35.0, 76), (51.0, 81), (67.0, 79)):
        age = seconds - start
        if 0.0 <= age < 2.8:
            bell = math.sin(math.tau * midi_frequency(note) * seconds) * math.exp(-age * 1.65) * 0.018
            left += bell * 0.72
            right += bell * 0.86

    return left, right


def synthesize_wav(path: Path, duration: float) -> None:
    total_frames = round(SAMPLE_RATE * duration)
    block_frames = SAMPLE_RATE
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        for block_start in range(0, total_frames, block_frames):
            frames = min(block_frames, total_frames - block_start)
            pcm = bytearray(frames * 4)
            for offset in range(frames):
                seconds = (block_start + offset) / SAMPLE_RATE
                left, right = score_sample(seconds, duration)
                fade_in = min(1.0, seconds / 1.4)
                fade_out = min(1.0, max(0.0, duration - seconds) / 2.0)
                fade = min(fade_in, fade_out)
                left = max(-0.95, min(0.95, left * fade))
                right = max(-0.95, min(0.95, right * fade))
                struct.pack_into("<hh", pcm, offset * 4,
                    int(left * 32767.0), int(right * 32767.0))
            output.writeframesraw(pcm)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="reviewed actual packaged-runtime MP4")
    parser.add_argument("--output", type=Path, required=True, help="new scored review cut; never overwritten")
    parser.add_argument("--duration", type=float, default=81, help="cut duration in seconds, from 60 to 90")
    args = parser.parse_args()
    source, output = args.input.resolve(), args.output.resolve()
    metadata_path = output.with_suffix(".json")
    if not source.is_file():
        parser.error(f"input video not found: {source}")
    if output.exists() or metadata_path.exists():
        parser.error("refusing to overwrite output video or metadata")
    if not 60 <= args.duration <= 90:
        parser.error("--duration must be between 60 and 90 seconds")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="goal53-score-") as temporary:
        wav_path = Path(temporary) / "ramp-lab-original-score.wav"
        synthesize_wav(wav_path, args.duration)
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        command = [
            ffmpeg, "-hide_banner", "-loglevel", "error",
            "-i", str(source), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0", "-t", str(args.duration),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SAMPLE_RATE),
            "-af", "loudnorm=I=-22:TP=-1.5:LRA=8",
            "-movflags", "+faststart", str(output),
        ]
        subprocess.run(command, cwd=ROOT, check=True)
        source_video_frames = decoded_video_frame_hashes(ffmpeg, source)
        output_video_frames = decoded_video_frame_hashes(ffmpeg, output)
        if not source_video_frames or source_video_frames != output_video_frames:
            raise RuntimeError("audio mux changed or dropped one or more decoded source video frames")

    metadata = {
        "status": "scored review draft; original packaged-runtime visual gate remains independent",
        "source_video": source.relative_to(ROOT).as_posix() if source.is_relative_to(ROOT) else str(source),
        "source_sha256": digest(source),
        "output_video": output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output),
        "output_sha256": digest(output),
        "duration_seconds": args.duration,
        "decoded_video_frames": len(output_video_frames),
        "decoded_video_frame_hashes_identical_to_source": True,
        "audio": {
            "format": "AAC stereo 48 kHz 192 kbps",
            "normalization": "EBU R128 loudness normalization to -22 LUFS integrated, -1.5 dBTP ceiling",
            "provenance": "original locally synthesized ambient score; Python standard library only; no external samples or services",
            "composition": "soft five-voice extended-chord pads, restrained pulse and sparse bell accents; 1.4-second fade-in and 2-second fade-out",
            "story_alignment": "quieter chord during the baggage disruption, resolving harmonies through recovery and departures",
        },
        "video_processing": "video stream copied from source without frame creation, interpolation, cropping, or scene modification",
        "visual_acceptance": "not implied; review the source packaged-runtime footage and all original Goal 53 gates",
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
