"""Record a packaged RampLab Win64 session, isolated to its Unreal window.

Install `tools/goal53/record_goal53_video_requirements.txt` with pip into
`artifacts/goal53-demo-readiness-20261206/video-tooling`, then run this at the
repository root. The utility never overwrites an existing output.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
VIDEO_TOOLS = ROOT / "artifacts" / "goal53-demo-readiness-20261206" / "video-tooling"
sys.path.insert(0, str(VIDEO_TOOLS))

import imageio_ffmpeg  # noqa: E402


def descendant_pids(parent_pid: int) -> set[int]:
    class ProcessEntry32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
            ("th32ProcessID", ctypes.c_ulong), ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
            ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_wchar * 260),
        ]

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    kernel32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ProcessEntry32W)]
    kernel32.Process32FirstW.restype = ctypes.c_bool
    kernel32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ProcessEntry32W)]
    kernel32.Process32NextW.restype = ctypes.c_bool
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = ctypes.c_bool
    snapshot = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError()
    entries: list[tuple[int, int]] = []
    entry = ProcessEntry32W()
    entry.dwSize = ctypes.sizeof(entry)
    try:
        if kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            while True:
                entries.append((entry.th32ProcessID, entry.th32ParentProcessID))
                if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                    break
    finally:
        kernel32.CloseHandle(snapshot)
    result = {parent_pid}
    while True:
        children = {pid for pid, ppid in entries if ppid in result}
        if children.issubset(result):
            return result
        result.update(children)


def visible_window_for_pids(pids: set[int]) -> tuple[int, str] | None:
    user32 = ctypes.windll.user32
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetWindowThreadProcessId.restype = ctypes.c_ulong
    user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
    user32.IsWindowVisible.restype = ctypes.c_bool
    user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    found: list[tuple[int, str]] = []
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def visit(hwnd: int, _context: int) -> bool:
        owner = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value in pids and user32.IsWindowVisible(hwnd):
            title_length = user32.GetWindowTextLengthW(hwnd)
            title_buffer = ctypes.create_unicode_buffer(title_length + 1)
            user32.GetWindowTextW(hwnd, title_buffer, len(title_buffer))
            if title_buffer.value:
                found.append((hwnd, title_buffer.value))
                return False
        return True

    callback = callback_type(visit)
    user32.EnumWindows(callback, 0)
    return found[0] if found else None


def terminate_process_tree(process: subprocess.Popen[bytes]) -> None:
    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def portable_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--camera", help="Optional one-shot camera override; omit to use the runtime demo sequence")
    parser.add_argument("--baggage-detail", action="store_true", help="Use the runtime's close baggage-train camera")
    parser.add_argument("--cinematic-light", action="store_true", help="Use the warm synthetic presentation lighting")
    parser.add_argument("--presenter-hud", action="store_true", help="Include the simulator event panel in the window capture")
    parser.add_argument("--start-second", type=int, default=0, help="Replay the authoritative scenario to this capture start time")
    parser.add_argument("--rhi", choices=("default", "d3d11"), default="default",
                        help="Optional Direct3D 11 compatibility trial; default preserves the packaged project RHI")
    parser.add_argument("--camera-diagnostics", action="store_true",
                        help="Log the live simulator vehicle and camera-follow target each second")
    parser.add_argument("--playback-speed", type=float, default=4.0)
    parser.add_argument("--duration", type=float, default=75.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--startup-settle-seconds", type=float, default=4.0,
                        help="wait after the packaged window appears before recording its first frames")
    parser.add_argument("--preview", action="store_true", help="Allow a short capture for framing checks")
    args = parser.parse_args()
    if args.baggage_detail and args.camera != "Demo Baggage Follow":
        parser.error("--baggage-detail requires --camera 'Demo Baggage Follow'")

    game = args.executable.resolve()
    scenario = args.scenario.resolve()
    output = args.output.resolve()
    if not game.is_file():
        parser.error(f"Packaged executable not found: {game}")
    binary_directory = game.parent / "RampLabViewer" / "Binaries" / "Win64"
    shipping_game = binary_directory / "RampLabViewer-Win64-Shipping.exe"
    runtime_game = shipping_game if shipping_game.is_file() else binary_directory / "RampLabViewer.exe"
    configuration = "Shipping" if runtime_game == shipping_game else "Development"
    if not runtime_game.is_file():
        parser.error(f"Packaged game binary not found alongside launcher: {runtime_game}")
    if not scenario.is_file():
        parser.error(f"Scenario file not found: {scenario}")
    if output.exists():
        parser.error(f"Refusing to overwrite existing video: {output}")
    runtime_log = output.with_suffix(".runtime.log")
    if runtime_log.exists():
        parser.error(f"Refusing to overwrite existing runtime log: {runtime_log}")
    encoder_log = output.with_suffix(".ffmpeg.log")
    if encoder_log.exists():
        parser.error(f"Refusing to overwrite existing FFmpeg log: {encoder_log}")
    if output.with_suffix(".json").exists():
        parser.error(f"Refusing to overwrite existing metadata: {output.with_suffix('.json')}")
    camera_capture = output.with_suffix(".camera.png")
    if camera_capture.exists():
        parser.error(f"Refusing to overwrite existing camera screenshot: {camera_capture}")
    if args.preview and not 3 <= args.duration <= 30:
        parser.error("preview duration must be between 3 and 30 seconds")
    if not args.preview and not 60 <= args.duration <= 90:
        parser.error("--duration must be within the 60–90 second goal")
    if not 1 <= args.fps <= 60 or not 0.1 <= args.playback_speed <= 60:
        parser.error("FPS or playback speed is outside supported bounds")
    if not 0 <= args.startup_settle_seconds <= 30:
        parser.error("--startup-settle-seconds must be between 0 and 30")
    if not 0 <= args.start_second <= 3600:
        parser.error("--start-second must be between 0 and 3600")
    output.parent.mkdir(parents=True, exist_ok=True)

    command = [
        str(game), "-fullscreen", "-ForceRes", "-ResX=1920", "-ResY=1200", "-NoSplash",
        "-DisablePlugins=UdpMessaging,TcpMessaging", "-UDPMESSAGING_TRANSPORT_ENABLE=0",
        "-RampLabDemoAirport", "-RampLabDemo", f'-RampLabScenarioFile="{scenario}"',
        f"-RampLabPlaybackSpeed={args.playback_speed:g}",
        f'-RampLabScreenshot="{camera_capture}"',
        "-RampLabScreenshotDelaySeconds=1", "-RampLabScreenshotSettleSeconds=1.5",
        "-RampLabHideControlPanel",
        f'-abslog="{runtime_log}"',
    ]
    if args.rhi == "d3d11":
        command.append("-d3d11")
    if args.cinematic_light:
        command.append("-RampLabCinematicLight")
    if args.presenter_hud:
        command.append("-RampLabPresenterHUD")
    if args.baggage_detail:
        command.append("-RampLabBaggageDetailCamera")
    if args.start_second:
        command.append(f"-RampLabCaptureStartSecond={args.start_second}")
    if args.camera:
        if any(char in args.camera for char in '"\r\n'):
            parser.error("camera preset cannot contain a quote or newline")
        # Avoid nested quotes in the native Windows command line: Unreal's
        # FParse sees them doubled. Underscores round-trip preset spaces.
        camera_token = args.camera.strip().replace(" ", "_")
        command.extend([f"-RampLabCameraPreset={camera_token}", "-RampLabFixedCamera"])
    if args.camera_diagnostics:
        command.append("-RampLabCameraDiagnostics")
    process = subprocess.Popen(command, cwd=game.parent)
    started = time.monotonic()
    window = None
    game_pids: set[int] = set()
    while time.monotonic() - started < 180:
        if process.poll() is not None:
            raise RuntimeError(f"Packaged runtime exited before opening (code {process.returncode})")
        game_pids = descendant_pids(process.pid)
        window = visible_window_for_pids(game_pids)
        if window:
            break
        time.sleep(0.1)
    if not window:
        terminate_process_tree(process)
        raise TimeoutError("Packaged runtime did not create a visible window in 180 seconds")
    hwnd, window_title = window
    if any(char in window_title for char in '\"\r\n'):
        terminate_process_tree(process)
        raise RuntimeError("Packaged runtime window title cannot be safely passed to FFmpeg")

    # A native window can exist for minutes before a cold Unreal runtime finishes
    # async package loading and renders a frame. The runtime's one-shot camera
    # capture is emitted only after its world, scenario snapshot, and camera are
    # ready; wait for it before starting the timed video capture.
    ready_deadline = time.monotonic() + 180
    while time.monotonic() < ready_deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Packaged runtime exited before its first rendered frame (code {process.returncode})")
        try:
            if camera_capture.is_file() and camera_capture.stat().st_size > 1024:
                break
        except OSError:
            pass
        time.sleep(0.1)
    else:
        terminate_process_tree(process)
        raise TimeoutError("Packaged runtime did not produce its readiness screenshot within 180 seconds")

    # Keep a short settling interval after the verified first render so the
    # recorded opening is composed rather than a transient camera interpolation.
    settle_deadline = time.monotonic() + args.startup_settle_seconds
    while time.monotonic() < settle_deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Packaged runtime exited during startup settling (code {process.returncode})")
        time.sleep(min(0.1, settle_deadline - time.monotonic()))

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    width, height = 1920, 1200
    graphics_capture_filter = (
        f"gfxcapture=window_title=RampLabViewer:width={width}:height={height}:"
        f"max_framerate={args.fps}:capture_cursor=0"
    )
    encode = [
        ffmpeg, "-y", "-hide_banner", "-f", "lavfi", "-i", graphics_capture_filter,
        "-t", f"{args.duration:g}",
        "-vf", "hwdownload,format=bgra,format=yuv420p", "-an",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
        "-r", str(args.fps), "-fps_mode", "cfr",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    capture_start = time.monotonic()
    encoder = None
    try:
        with encoder_log.open("wb") as log_stream:
            encoder = subprocess.Popen(encode, cwd=ROOT, stdout=subprocess.DEVNULL,
                                       stderr=log_stream,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = capture_start + args.duration + 60
            while encoder.poll() is None and time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"Packaged runtime exited during capture (code {process.returncode})")
                time.sleep(1)
            if encoder.poll() is None:
                encoder.terminate()
                encoder.wait(timeout=10)
                raise TimeoutError("FFmpeg did not finish the requested recording window")
            encoder_returncode = encoder.returncode
        elapsed = time.monotonic() - capture_start
        if encoder_returncode:
            error = encoder_log.read_text(errors="replace")[-4000:]
            raise RuntimeError(f"FFmpeg failed ({encoder_returncode}): {error}")
    finally:
        if encoder is not None and encoder.poll() is None:
            encoder.terminate()
            try:
                encoder.wait(timeout=5)
            except subprocess.TimeoutExpired:
                encoder.kill()
                encoder.wait()
        terminate_process_tree(process)
    metadata = {
        "runtime": f"Packaged Win64 Unreal {configuration} build",
        "capture_method": "FFmpeg Windows Graphics Capture, filtered to RampLabViewer window title",
        "executable": portable_path(game),
        "runtime_executable": portable_path(runtime_game),
        "runtime_executable_sha256": file_sha256(runtime_game),
        "scenario": portable_path(scenario),
        "camera": args.camera,
        "baggage_detail_camera": args.baggage_detail,
        "presenter_hud": args.presenter_hud,
        "cinematic_light": args.cinematic_light,
        "simulation_preroll_seconds": args.start_second,
        "rhi_override": args.rhi,
        "frame_timing": "constant output rate; FFmpeg may repeat or drop captured frames",
        "camera_sequence": (
            {
                "turnaround_disrupted": "overview > Gate A1 > simulator vehicle follow > cinematic aircraft",
                "ramplab_demo_airport": "overview > Gate A4 arrival > simulator aircraft follow",
            }.get(scenario.stem.casefold(), "simulator-time-driven presentation stages")
            if args.camera is None else "one-shot camera override"
        ),
        "window_title": window_title,
        "playback_speed": args.playback_speed,
        "resolution": f"{width}x{height}",
        "target_fps": args.fps,
        "startup_settle_seconds": args.startup_settle_seconds,
        "expected_frames": round(args.duration * args.fps),
        "preview_only": args.preview,
        "capture_wall_seconds": round(elapsed, 2),
        "video": portable_path(output),
    }
    output.with_suffix(".json").write_text(json.dumps(metadata, indent=2) + os.linesep)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
