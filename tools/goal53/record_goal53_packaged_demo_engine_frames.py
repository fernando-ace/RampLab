"""Record a packaged RampLab demo from asynchronous in-engine viewport frames.

The Unreal runtime requests each frame from its game viewport, avoiding desktop
capture throttling and keeping unrelated desktop content out of the recording.
The resulting raw BGRA stream is encoded after the packaged process exits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import record_goal53_packaged_demo as recorder
from capture_storage import MAX_RAW_BYTES, check_storage, remove_encoded_raw

ROOT = recorder.ROOT


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True, help="Packaged launcher in Windows/")
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--playback-speed", type=float, default=11.2)
    parser.add_argument("--duration", type=float, default=75.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--startup-settle-seconds", type=float, default=4.0)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()

    game = args.executable.resolve()
    scenario = args.scenario.resolve()
    output = args.output.resolve()
    if not game.is_file():
        parser.error(f"Packaged executable not found: {game}")
    runtime_game = game.parent / "RampLabViewer" / "Binaries" / "Win64" / "RampLabViewer.exe"
    if not runtime_game.is_file():
        parser.error(f"Packaged game binary not found alongside launcher: {runtime_game}")
    if not scenario.is_file():
        parser.error(f"Scenario file not found: {scenario}")
    if output.exists():
        parser.error(f"Refusing to overwrite existing video: {output}")
    frames_dir = output.with_suffix(".frames")
    runtime_log = output.with_suffix(".runtime.log")
    encoder_log = output.with_suffix(".ffmpeg.log")
    metadata_path = output.with_suffix(".json")
    for path in (frames_dir, runtime_log, encoder_log, metadata_path):
        if path.exists():
            parser.error(f"Refusing to overwrite existing capture output: {path}")
    if args.preview and not 3 <= args.duration <= 30:
        parser.error("preview duration must be between 3 and 30 seconds")
    if not args.preview and not 60 <= args.duration <= 90:
        parser.error("--duration must be within the 60–90 second goal")
    if not 1 <= args.fps <= 60 or not 0.1 <= args.playback_speed <= 60:
        parser.error("FPS or playback speed is outside supported bounds")
    if not 0 <= args.startup_settle_seconds <= 30:
        parser.error("--startup-settle-seconds must be between 0 and 30")

    expected_frames = round(args.duration * args.fps)
    if expected_frames * 1920 * 1200 * 4 > MAX_RAW_BYTES:
        parser.error("Capture exceeds the 2 GiB raw limit; use stream_goal53_packaged_viewport.py")
    command = [
        str(game), "-fullscreen", "-ForceRes", "-ResX=1920", "-ResY=1200", "-NoSplash",
        "-RampLabDemoAirport", "-RampLabDemo", f'-RampLabScenarioFile="{scenario}"',
        f"-RampLabPlaybackSpeed={args.playback_speed:g}",
        f'-RampLabVideoCaptureDir="{frames_dir}"',
        f"-RampLabVideoCaptureFps={args.fps}",
        f"-RampLabVideoCaptureFrames={expected_frames}",
        f"-RampLabVideoCaptureDelaySeconds={args.startup_settle_seconds:g}",
        "-RampLabHideControlPanel", f'-abslog="{runtime_log}"',
    ]
    frames_dir.mkdir(parents=True)
    check_storage(frames_dir)
    process = subprocess.Popen(command, cwd=game.parent)
    encoder: subprocess.Popen[bytes] | None = None
    window_title = ""
    capture_started = time.monotonic()
    try:
        started = time.monotonic()
        game_pids: set[int] = set()
        while time.monotonic() - started < 180:
            check_storage(frames_dir)
            if process.poll() is not None:
                raise RuntimeError(f"Packaged runtime exited before opening (code {process.returncode})")
            game_pids = recorder.descendant_pids(process.pid)
            window = recorder.visible_window_for_pids(game_pids)
            if window:
                _, window_title = window
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("Packaged runtime did not create a visible window in 180 seconds")

        raw_frames = frames_dir / "frames.bgra"
        chunk_files = sorted(frames_dir.glob("chunk_*.bgra"))
        ready_deadline = time.monotonic() + 180
        while time.monotonic() < ready_deadline:
            check_storage(frames_dir)
            if process.poll() is not None:
                raise RuntimeError(f"Packaged runtime exited before its first viewport frame (code {process.returncode})")
            if raw_frames.is_file() and raw_frames.stat().st_size >= 1024 * 1024:
                break
            chunk_files = sorted(frames_dir.glob("chunk_*.bgra"))
            if chunk_files and chunk_files[0].stat().st_size >= 1024 * 1024:
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("Packaged runtime did not produce its first viewport frame in 180 seconds")

        capture_started = time.monotonic()
        manifest_path = frames_dir / "capture-complete.json"
        deadline = capture_started + args.duration + 60
        while time.monotonic() < deadline:
            check_storage(frames_dir)
            if process.poll() is not None:
                raise RuntimeError(f"Packaged runtime exited before completing viewport capture (code {process.returncode})")
            if manifest_path.is_file():
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("Packaged runtime did not finish its requested viewport frame capture")

        capture_manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        if capture_manifest.get("status") != "complete" or capture_manifest.get("frame_count") != expected_frames:
            raise RuntimeError(f"Packaged runtime viewport capture is incomplete: {capture_manifest}")
        viewport_width = int(capture_manifest.get("viewport_width", 0))
        viewport_height = int(capture_manifest.get("viewport_height", 0))
        if viewport_width <= 0 or viewport_height <= 0:
            raise RuntimeError(f"Packaged runtime manifest has an invalid native viewport size: {capture_manifest}")
        expected_bytes = expected_frames * viewport_width * viewport_height * 4
        if not raw_frames.is_file():
            chunk_files = sorted(frames_dir.glob("chunk_*.bgra"))
            actual_bytes = sum(chunk.stat().st_size for chunk in chunk_files)
            if actual_bytes != expected_bytes:
                raise RuntimeError(f"Packaged runtime chunk stream is {actual_bytes} bytes; expected {expected_bytes}")
        else:
            actual_bytes = raw_frames.stat().st_size
        if actual_bytes != expected_bytes:
            raise RuntimeError(f"Packaged runtime raw frame stream is {actual_bytes} bytes; expected {expected_bytes}")
        width, height = 1920, 1200

        recorder.terminate_process_tree(process)
        ffmpeg = recorder.imageio_ffmpeg.get_ffmpeg_exe()
        raw_input = str(raw_frames) if raw_frames.is_file() else "concat:" + "|".join(
            str(path).replace("\\", "/") for path in chunk_files)
        encode = [
            ffmpeg, "-y", "-hide_banner", "-f", "rawvideo", "-pixel_format", "bgra",
            "-video_size", f"{viewport_width}x{viewport_height}", "-framerate", str(args.fps), "-i", raw_input,
            "-vf", "scale=1920:1200:flags=lanczos", "-frames:v", str(expected_frames), "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
        ]
        with encoder_log.open("wb") as log_stream:
            encoder = subprocess.Popen(encode, cwd=ROOT, stdout=subprocess.DEVNULL,
                                       stderr=log_stream,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic() + max(300, args.duration * 8)
            while encoder.poll() is None and time.monotonic() < deadline:
                time.sleep(1)
            if encoder.poll() is None:
                encoder.terminate()
                encoder.wait(timeout=10)
                raise TimeoutError("FFmpeg did not finish encoding the viewport frames")
            if encoder.returncode:
                tail = encoder_log.read_text(errors="replace")[-4000:]
                raise RuntimeError(f"FFmpeg failed ({encoder.returncode}): {tail}")

        metadata = {
            "runtime": "Packaged Win64 Unreal Engine Development build",
            "capture_method": "Asynchronous FFrameGrabber BGRA readback from the packaged Unreal viewport; no desktop capture or simulation-side changes",
            "executable": recorder.portable_path(game),
            "runtime_executable": recorder.portable_path(runtime_game),
            "runtime_executable_sha256": sha256(runtime_game),
            "scenario": recorder.portable_path(scenario),
            "scenario_sha256": sha256(scenario),
            "window_title": window_title,
            "playback_speed": args.playback_speed,
            "resolution": f"{width}x{height}",
            "native_viewport_resolution": f"{viewport_width}x{viewport_height}",
            "target_fps": args.fps,
            "frame_count": expected_frames,
            "capture_manifest": recorder.portable_path(manifest_path),
            "capture_manifest_sha256": sha256(manifest_path),
            "observed_capture_fps": capture_manifest.get("observed_capture_fps"),
            "runtime_tick_fps": capture_manifest.get("runtime_tick_fps"),
            "startup_settle_seconds": args.startup_settle_seconds,
            "capture_wall_seconds": capture_manifest.get("elapsed_wall_seconds"),
            "preview_only": args.preview,
            "video": recorder.portable_path(output),
            "video_sha256": sha256(output),
            "video_size_bytes": output.stat().st_size,
        }
        metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        remove_encoded_raw(frames_dir, output)
        print(json.dumps(metadata, indent=2))
    finally:
        if encoder is not None and encoder.poll() is None:
            encoder.terminate()
            try:
                encoder.wait(timeout=5)
            except subprocess.TimeoutExpired:
                encoder.kill()
                encoder.wait()
        if process.poll() is None:
            recorder.terminate_process_tree(process)


if __name__ == "__main__":
    main()
