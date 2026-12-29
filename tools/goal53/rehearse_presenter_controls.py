"""Exercise the visible Windows presenter dock and record screenshots for review.

Requires Pillow and a foreground desktop. Coordinates are calibrated for the
1600x1000 client area produced by the 1280x800 launch on the test machine.
The script stops if the window size or foreground ownership differs.
"""
from __future__ import annotations

import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
from pathlib import Path
import subprocess
import time


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", required=True, type=Path)
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--output-directory", required=True, type=Path)
    args = parser.parse_args()
    exe, scenario, output = (p.resolve() for p in (args.executable, args.scenario, args.output_directory))
    if not exe.is_file() or not scenario.is_file() or output.exists():
        parser.error("Provide an existing executable and scenario and a new output directory")
    from PIL import ImageGrab

    user = c.windll.user32
    user.SetProcessDPIAware()
    user.GetForegroundWindow.restype = w.HWND
    user.SetForegroundWindow.argtypes = [w.HWND]
    user.GetClientRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
    user.ClientToScreen.argtypes = [w.HWND, c.POINTER(w.POINT)]
    user.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
    user.IsWindowVisible.argtypes = [w.HWND]
    user.GetWindowTextLengthW.argtypes = [w.HWND]
    callback_type = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.EnumWindows.argtypes = [callback_type, w.LPARAM]
    output.mkdir(parents=True)
    process = subprocess.Popen([
        str(exe), "-windowed", "-ForceRes", "-ResX=1280", "-ResY=800", "-NoSplash",
        "-RampLabDemoAirport", "-RampLabDemo", "-RampLabCompactControls", "-RampLabPresenterHUD",
        f"-RampLabScenarioFile={scenario}", "-RampLabPlaybackSpeed=10", "-RampLabCinematicLight",
        "-NoTraceServer", "-DisablePlugins=UdpMessaging,TcpMessaging",
    ], cwd=exe.parent)
    try:
        hwnd = None
        deadline = time.monotonic() + 120
        while not hwnd and time.monotonic() < deadline and process.poll() is None:
            found = []

            @callback_type
            def visit(window, _):
                pid = w.DWORD()
                user.GetWindowThreadProcessId(window, c.byref(pid))
                if pid.value == process.pid and user.IsWindowVisible(window) and user.GetWindowTextLengthW(window):
                    found.append(window)
                return True

            user.EnumWindows(visit, 0)
            if found:
                hwnd = found[0]
            else:
                time.sleep(1)
        if not hwnd:
            raise RuntimeError("Viewer window did not appear")
        user.SetForegroundWindow(hwnd)
        time.sleep(8)
        records = []

        def capture(name: str, click: tuple[int, int] | None = None) -> None:
            if user.GetForegroundWindow() != hwnd:
                raise RuntimeError("Viewer is not the foreground window")
            rect, origin = w.RECT(), w.POINT(0, 0)
            if not user.GetClientRect(hwnd, c.byref(rect)) or not user.ClientToScreen(hwnd, c.byref(origin)):
                raise RuntimeError("Cannot locate viewer client")
            if (rect.right, rect.bottom) != (1600, 1000):
                raise RuntimeError(f"Uncalibrated client size {rect.right}x{rect.bottom}")
            if click:
                user.SetCursorPos(origin.x + click[0], origin.y + click[1])
                user.mouse_event(2, 0, 0, 0, 0)
                user.mouse_event(4, 0, 0, 0, 0)
                time.sleep(2)
            image = output / f"{name}.png"
            ImageGrab.grab(bbox=(origin.x, origin.y, origin.x + rect.right, origin.y + rect.bottom)).save(image)
            records.append({"step": name, "click_client_px": click, "image": image.name, "sha256": digest(image)})

        capture("initial")
        for name, point in [
            ("baggage", (170, 50)), ("pause", (65, 75)), ("taxi", (260, 50)),
            ("overview", (375, 50)), ("auto", (165, 75)), ("play", (65, 75)),
        ]:
            capture(name, point)
        report = {"executable_sha256": digest(exe), "scenario_sha256": digest(scenario),
                  "client_pixels": [1600, 1000], "steps": records,
                  "scope": "Physical clicks and screenshots. Review the displayed camera and playback state in each image."}
        (output / "rehearsal.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=20)


if __name__ == "__main__":
    main()
