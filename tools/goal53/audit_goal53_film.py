"""Measure the packaged-runtime review film without changing its contents."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # Reuse the local tooling used by the film builder.
    sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
    import imageio_ffmpeg

    result = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-nostats", "-i", str(args.video),
         "-vf", "blackdetect=d=0.3:pix_th=0.10", "-af",
         "loudnorm=I=-22:TP=-1.5:LRA=11:print_format=json", "-f", "null", "NUL"],
        capture_output=True, text=True, check=True)
    log = result.stderr
    duration = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", log)
    video = re.search(r"Video: (\w+).*?, (\d{3,5})x(\d{3,5})(?:[ ,]).*? (\d+(?:\.\d+)?) fps", log)
    audio = re.search(r"Audio: (\w+).*? (\d+) Hz, (\w+)", log)
    loudness = json.loads(re.search(r'\{\s*"input_i".*?\}', log, re.S).group())
    if not all((duration, video, audio)):
        raise ValueError("Missing required video or audio metadata")
    hours, minutes, seconds = duration.groups()
    codec, width, height, fps = video.groups()
    audio_codec, sample_rate, channels = audio.groups()
    report = {
        "sha256": hashlib.sha256(args.video.read_bytes()).hexdigest(),
        "duration_seconds": int(hours) * 3600 + int(minutes) * 60 + float(seconds),
        "video": {"codec": codec, "width": int(width), "height": int(height), "fps": float(fps)},
        "audio": {"codec": audio_codec, "sample_rate_hz": int(sample_rate), "channels": channels,
                  "integrated_lufs": float(loudness["input_i"]),
                  "true_peak_dbtp": float(loudness["input_tp"]),
                  "loudness_range_lu": float(loudness["input_lra"])},
        "black_intervals_at_least_0_3s": re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log),
        "subjective_listening": "unverified",
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
