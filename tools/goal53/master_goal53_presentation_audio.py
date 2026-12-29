"""Create a presentation audio master without re-encoding runtime footage."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
import imageio_ffmpeg


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--gain-db", type=float, default=5.0)
    args = parser.parse_args()
    if not args.input.is_file() or args.output.exists() or args.output.with_suffix(".json").exists():
        parser.error("Input must exist and output files must be new")
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
        "-i", str(args.input), "-map", "0:v:0", "-map", "0:a:0",
        "-c:v", "copy", "-af", f"volume={args.gain_db}dB,alimiter=limit=0.84:level=0:latency=1",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(args.output)
    ], check=True)
    report = {"source": str(args.input), "source_sha256": sha256(args.input),
              "output_sha256": sha256(args.output), "gain_db": args.gain_db,
              "limiter_linear_ceiling": 0.84, "video": "stream copied"}
    args.output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
