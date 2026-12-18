"""Disk limits and cleanup for temporary viewport captures."""

from pathlib import Path
import re
import shutil

MAX_RAW_BYTES = 2 * 1024**3
MIN_FREE_BYTES = 1024**3


def check_storage(directory: Path) -> None:
    if shutil.disk_usage(directory).free < MIN_FREE_BYTES:
        raise RuntimeError("Capture stopped to preserve 1 GiB of free disk space")
    size = sum(path.stat().st_size for path in directory.glob("*.bgra") if path.is_file())
    if size > MAX_RAW_BYTES:
        raise RuntimeError("Raw capture exceeded 2 GiB; use the streaming recorder")


def remove_encoded_raw(directory: Path, video: Path) -> None:
    """Remove raw chunks after the caller has verified successful encoding."""
    if not video.is_file() or video.stat().st_size == 0 or not (directory / "capture-complete.json").is_file():
        raise ValueError("A video and capture manifest are required for cleanup")
    raw = [p for p in directory.iterdir()
           if re.fullmatch(r"chunk_\d{4}\.bgra|frames\.bgra", p.name)]
    for path in raw:
        if path.is_symlink() or path.resolve().parent != directory.resolve():
            raise ValueError("Unexpected raw capture path")
    for path in raw:
        path.unlink()
