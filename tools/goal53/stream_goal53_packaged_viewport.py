"""Stream packaged Unreal viewport frames to FFmpeg using bounded temporary storage.

Only the game viewport is captured. The simulator continues to own all motion.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

import record_goal53_packaged_demo as recorder

ROOT = recorder.ROOT
CHUNK_FRAMES = 30


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--duration", type=int, default=75)
    parser.add_argument("--fps", type=int, choices=(24, 30), default=30)
    parser.add_argument("--playback-speed", type=float, default=45)
    parser.add_argument("--camera")
    parser.add_argument("--start-second", type=int, default=0)
    parser.add_argument("--capture-delay", type=int, default=4)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    game, scenario, output = (p.resolve() for p in (args.executable, args.scenario, args.output))
    runtime = game.parent / "RampLabViewer/Binaries/Win64/RampLabViewer.exe"
    if not game.is_file() or not runtime.is_file() or not scenario.is_file():
        parser.error("Packaged game and scenario must exist")
    if not (3 <= args.duration <= 30 if args.preview else 60 <= args.duration <= 90):
        parser.error("Duration is outside the supported range")
    if not 1 <= args.capture_delay <= 30:
        parser.error("Invalid capture delay")
    if not 0 <= args.start_second <= 3600:
        parser.error("Invalid simulation start second")
    if not 0.1 <= args.playback_speed <= 60:
        parser.error("Invalid playback speed")
    log_path = output.with_suffix(".runtime.log")
    encoder_log = output.with_suffix(".ffmpeg.log")
    metadata_path = output.with_suffix(".json")
    if any(p.exists() for p in (output, log_path, encoder_log, metadata_path)):
        parser.error("Output files must be new")
    output.parent.mkdir(parents=True, exist_ok=True)
    fps = args.fps
    total_frames = args.duration * fps
    if total_frames % CHUNK_FRAMES:
        parser.error("Duration and FPS must produce whole capture chunks")
    if shutil.disk_usage(output.parent).free < 400 * 1024**2:
        parser.error("At least 400 MiB free is required for capture")
    game_process = encoder = None
    duplicate_frames = 0
    previous_hash = None
    with tempfile.TemporaryDirectory(prefix="ramplab-viewport-", dir=output.parent) as temporary:
        directory = Path(temporary).resolve()
        command = [
            str(game), "-fullscreen", "-ForceRes", "-ResX=1920", "-ResY=1200", "-NoSplash",
            "-UDPMESSAGING_TRANSPORT_ENABLE=0", "-RampLabDemoAirport", "-RampLabDemo",
            f'-RampLabScenarioFile="{scenario}"', f"-RampLabPlaybackSpeed={args.playback_speed:g}",
            f'-RampLabVideoCaptureDir="{directory}"', f"-RampLabVideoCaptureFps={fps}",
            f"-RampLabVideoCaptureFrames={total_frames}", f"-RampLabVideoCaptureDelaySeconds={args.capture_delay}",
            "-RampLabHideControlPanel", f'-abslog="{log_path}"',
        ]
        if args.start_second:
            command += [f"-RampLabCaptureStartSecond={args.start_second}"]
        if args.camera:
            if any(c in args.camera for c in '"\r\n'):
                parser.error("Invalid camera name")
            command += ["-RampLabCameraPreset=" + args.camera.strip().replace(" ", "_"),
                        "-RampLabFixedCamera"]
        try:
            game_process = subprocess.Popen(command, cwd=game.parent)
            deadline = time.monotonic() + args.duration + 180
            dimensions = None
            while time.monotonic() < deadline:
                if game_process.poll() is not None:
                    raise RuntimeError("Packaged game exited before capture started")
                if log_path.exists():
                    match = re.search(r"async viewport frame grabber attached to live game window at (\d+)x(\d+)",
                                      log_path.read_text(encoding="utf-8", errors="replace"))
                    if match:
                        dimensions = tuple(map(int, match.groups()))
                        break
                time.sleep(0.1)
            if not dimensions:
                raise TimeoutError("Viewport did not initialize")
            width, height = dimensions
            frame_bytes = width * height * 4
            with encoder_log.open("wb") as log:
                encoder = subprocess.Popen([
                    recorder.imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "warning",
                    "-f", "rawvideo", "-pixel_format", "bgra", "-video_size", f"{width}x{height}",
                    "-framerate", str(fps), "-i", "pipe:0", "-an", "-c:v", "libx264",
                    "-threads", "8", "-preset", "ultrafast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
                ], stdin=subprocess.PIPE, stderr=log, stdout=subprocess.DEVNULL)
                assert encoder.stdin is not None
                for index in range(total_frames // CHUNK_FRAMES):
                    chunk = directory / f"chunk_{index:04d}.bgra"
                    expected = frame_bytes * CHUNK_FRAMES
                    while time.monotonic() < deadline:
                        if shutil.disk_usage(directory).free < 128 * 1024**2:
                            raise RuntimeError("Capture stopped to preserve free disk space")
                        if encoder.poll() is not None:
                            raise RuntimeError("Encoder exited early; inspect its log")
                        if game_process.poll() is not None:
                            raise RuntimeError("Game exited during capture")
                        try:
                            if chunk.stat().st_size == expected:
                                break
                        except FileNotFoundError:
                            pass
                        time.sleep(0.05)
                    else:
                        raise TimeoutError(f"Timed out waiting for {chunk.name}")
                    # Unreal may have written the last byte while its file handle
                    # is still open without read sharing on Windows.
                    while True:
                        try:
                            stream = chunk.open("rb")
                            break
                        except PermissionError:
                            if time.monotonic() >= deadline or game_process.poll() is not None:
                                raise
                            time.sleep(0.05)
                    try:
                        with stream:
                            for _ in range(CHUNK_FRAMES):
                                frame = stream.read(frame_bytes)
                                if len(frame) != frame_bytes:
                                    raise RuntimeError("Incomplete viewport frame")
                                digest = hashlib.sha256(frame).digest()
                                duplicate_frames += int(digest == previous_hash)
                                previous_hash = digest
                                encoder.stdin.write(frame)
                    except BrokenPipeError as exc:
                        raise RuntimeError("Encoder stopped accepting frames") from exc
                    # Only remove the temporary chunk created by this run after it
                    # has been consumed. No project assets or previous captures are touched.
                    if chunk.resolve().parent != directory or not re.fullmatch(r"chunk_\d{4}\.bgra", chunk.name):
                        raise RuntimeError("Unexpected temporary chunk path")
                    while True:
                        try:
                            chunk.unlink()
                            break
                        except PermissionError:
                            if time.monotonic() >= deadline:
                                raise
                            time.sleep(0.05)
                    if sum(p.stat().st_size for p in directory.glob("chunk_*.bgra")) > 1_200_000_000:
                        raise RuntimeError("Capture backlog exceeded the temporary storage limit")
                encoder.stdin.close()
                if encoder.wait(timeout=180) != 0:
                    raise RuntimeError("Encoder failed; inspect its log")
            manifest_path = directory / "capture-complete.json"
            for _ in range(100):
                if manifest_path.exists():
                    break
                time.sleep(0.1)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
            if manifest.get("status") != "complete" or manifest.get("frame_count") != total_frames:
                raise RuntimeError("Viewport capture manifest did not confirm completion")
            record = {
                "runtime": "Packaged Win64 Unreal Development",
                "capture_method": "FFrameGrabber viewport readback streamed to FFmpeg",
                "executable": recorder.portable_path(game),
                "runtime_executable_sha256": recorder.file_sha256(runtime),
                "scenario": recorder.portable_path(scenario),
                "scenario_sha256": recorder.file_sha256(scenario),
                "camera": args.camera, "playback_speed": args.playback_speed, "target_fps": fps,
                "simulation_start_second": args.start_second, "capture_delay_seconds": args.capture_delay,
                "viewport_manifest": manifest, "adjacent_identical_raw_frames": duplicate_frames,
                "preview_only": args.preview, "video": recorder.portable_path(output),
                "video_sha256": recorder.file_sha256(output), "spend_usd": 0,
            }
            metadata_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(record, indent=2))
        finally:
            if encoder is not None and encoder.poll() is None:
                encoder.kill()
                encoder.wait()
            if game_process is not None and game_process.poll() is None:
                recorder.terminate_process_tree(game_process)


if __name__ == "__main__":
    main()
