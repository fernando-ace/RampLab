"""Capture the ten Goal 53 presentation views from the packaged Unreal game."""
from __future__ import annotations
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_IMAGES = ROOT / "evidence" / "goal53" / "after"
OUTPUT_LOGS = ROOT / "evidence" / "goal53" / "runtime"
GAME_REQUEST = Path(os.environ.get("RAMPLAB_CAPTURE_EXECUTABLE", ""))
# Unreal's staged root executable is a launcher that starts the real game child.
# Launch the packaged binary directly so capture cleanup terminates the process
# that owns the viewport and stops it from appending to evidence logs afterward.
GAME_BINARY = GAME_REQUEST.parent / GAME_REQUEST.stem / "Binaries" / "Win64" / GAME_REQUEST.name
GAME = GAME_BINARY if GAME_BINARY.is_file() else GAME_REQUEST
SCENARIO_OVERRIDE = os.environ.get("RAMPLAB_CAPTURE_SCENARIO_FILE", "").strip()
if SCENARIO_OVERRIDE and not Path(SCENARIO_OVERRIDE).is_file():
    raise FileNotFoundError(f"RAMPLAB_CAPTURE_SCENARIO_FILE does not exist: {SCENARIO_OVERRIDE}")
LABEL = os.environ.get("RAMPLAB_CAPTURE_LABEL", f"goal53-{subprocess.check_output(['git','rev-parse','--short=7','HEAD'],cwd=ROOT,text=True).strip()}")
CAPTURE_CVARS = os.environ.get("RAMPLAB_CAPTURE_CVARS", "").strip()
CAPTURE_RHI = os.environ.get("RAMPLAB_CAPTURE_RHI", "default").strip().lower()
if CAPTURE_RHI not in {"default", "d3d11"}:
    raise ValueError("RAMPLAB_CAPTURE_RHI must be 'default' or 'd3d11'")
FOLLOW_VEHICLE_ID = os.environ.get("RAMPLAB_CAPTURE_FOLLOW_VEHICLE_ID", "").strip()
if FOLLOW_VEHICLE_ID and not FOLLOW_VEHICLE_ID.isdecimal():
    raise ValueError("RAMPLAB_CAPTURE_FOLLOW_VEHICLE_ID must be an unsigned decimal ID")
FOLLOW_VEHICLE_DISTANCE_CM = os.environ.get("RAMPLAB_CAPTURE_FOLLOW_VEHICLE_DISTANCE_CM", "").strip()
if FOLLOW_VEHICLE_DISTANCE_CM:
    try:
        follow_distance = float(FOLLOW_VEHICLE_DISTANCE_CM)
    except ValueError as error:
        raise ValueError("RAMPLAB_CAPTURE_FOLLOW_VEHICLE_DISTANCE_CM must be numeric") from error
    if not 1500.0 <= follow_distance <= 260000.0:
        raise ValueError("RAMPLAB_CAPTURE_FOLLOW_VEHICLE_DISTANCE_CM must be between 1500 and 260000")
POST_CAPTURE_WAIT_SECONDS = max(0.0, float(os.environ.get("RAMPLAB_POST_CAPTURE_WAIT_SECONDS", "5")))
CAPTURE_NO_SOUND = os.environ.get("RAMPLAB_CAPTURE_NO_SOUND", "").strip().lower() in {"1", "true", "yes"}
CAPTURE_CINEMATIC_LIGHT = os.environ.get("RAMPLAB_CAPTURE_CINEMATIC_LIGHT", "").strip().lower() in {"1", "true", "yes"}
CAPTURE_FIXED_CAMERA = os.environ.get("RAMPLAB_CAPTURE_FIXED_CAMERA", "").strip().lower() in {"1", "true", "yes"}
CAPTURE_CAMERA_DIAGNOSTICS = os.environ.get(
    "RAMPLAB_CAPTURE_CAMERA_DIAGNOSTICS", "").strip().lower() in {"1", "true", "yes"}
WRITE_SHARED_CAPTURE_MANIFEST = os.environ.get(
    "RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST", "1").strip().lower() not in {"0", "false", "no"}
VIEWS = [
    ("airport-overview", "Airport Overview", 8.0, False, 10.0),
    ("apron-operation", "Apron", 7.0, False, 10.0),
    # Capture the baggage-load phase after AX101's outage/reassignment and
    # baggage-unload service. The vehicle is still approaching at sim 1,400;
    # 170 wall seconds at 10x samples the same fixed view during the later load.
    ("active-aircraft-service", "Follow Vehicle", 170.0, False, 10.0),
    # Baseline pushback/taxi is active after 400 simulation seconds. Run this
    # evidence view at 20x for 24 seconds so its actual screenshot shows that
    # simulator-authored motion, rather than an early parked-at-stand state.
    ("taxi-operation", "Follow Aircraft", 24.0, False, 20.0),
    ("runway-environment", "Runway", 9.0, False, 10.0),
    ("low-angle-aircraft", "Ramp Level", 6.5, False, 10.0),
    ("gse-focused", "Equipment Yard", 6.5, False, 10.0),
    # These dedicated fuel-service views start in the middle of AR502's
    # simulator-authored fueling window. Vehicle 1 is FuelTruck-1 in the
    # snapshot; the override affects camera focus only, never movement/tasks.
    ("gse-fuel-truck-active", "Follow Vehicle", 149.0, False, 10.0, 1, 9500.0),
    ("gse-fuel-truck-follow-side", "Follow Vehicle", 149.0, False, 10.0, 1, 9500.0),
    ("cinematic-hero", "Cinematic", 6.5, False, 10.0),
    ("debug-mode-proof", "Cinematic", 8.0, True, 10.0),
    ("presentation-mode-proof", "Cinematic", 8.0, False, 10.0),
]
def sha(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''): digest.update(block)
    return digest.hexdigest().upper()
def png_dimensions(path: Path) -> tuple[int,int]:
    with path.open('rb') as stream:
        header=stream.read(24)
    if len(header) != 24 or header[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f"Invalid PNG header: {path}")
    return int.from_bytes(header[16:20], 'big'), int.from_bytes(header[20:24], 'big')
def capture(view: tuple, source_commit: str) -> dict[str,object]:
    view_id,camera,delay,debug,playback_speed,*camera_override=view
    follow_vehicle_id = camera_override[0] if camera_override else None
    follow_vehicle_distance_cm = camera_override[1] if len(camera_override) > 1 else None
    image=OUTPUT_IMAGES/f"{LABEL}-{view_id}.png"
    log=OUTPUT_LOGS/f"{LABEL}-{view_id}.log"
    reuse_existing=image.is_file() and log.is_file()
    if (image.exists() or log.exists()) and not reuse_existing:
        raise FileExistsError(f"Incomplete existing capture evidence for {view_id}; refusing to overwrite")
    if not reuse_existing:
        OUTPUT_IMAGES.mkdir(parents=True,exist_ok=True); OUTPUT_LOGS.mkdir(parents=True,exist_ok=True)
        cvar_arg=f' -ExecCmds="{CAPTURE_CVARS}"' if CAPTURE_CVARS else ""
        scenario_arg=f' -RampLabScenarioFile="{Path(SCENARIO_OVERRIDE).resolve()}" ' if SCENARIO_OVERRIDE else ""
        effective_follow_id = follow_vehicle_id or FOLLOW_VEHICLE_ID
        effective_follow_distance = follow_vehicle_distance_cm or FOLLOW_VEHICLE_DISTANCE_CM
        follow_arg=f' -RampLabFollowVehicleId={effective_follow_id}' if effective_follow_id else ""
        follow_distance_arg=(f' -RampLabFollowVehicleDistanceCm={effective_follow_distance}'
                             if effective_follow_distance else "")
        cmd=(f'"{GAME}" -windowed -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport '
             f'{scenario_arg}'
             f'-RampLabPlaybackSpeed={playback_speed:g} -abslog="{log}" -RampLabScreenshot="{image}" '
             f'-RampLabCameraPreset="{camera}" -RampLabScreenshotDelaySeconds={delay} '
             f'-RampLabScreenshotSettleSeconds=1.5 -RampLabHideControlPanel'
             f'{" -nosound" if CAPTURE_NO_SOUND else ""}'
             f'{" -RampLabDebug" if debug else ""}'
             f'{" -RampLabCinematicLight" if CAPTURE_CINEMATIC_LIGHT else ""}'
             f'{" -RampLabFixedCamera" if CAPTURE_FIXED_CAMERA else ""}'
             f'{follow_arg}'
             f'{follow_distance_arg}'
             f'{" -RampLabCameraDiagnostics" if CAPTURE_CAMERA_DIAGNOSTICS else ""}'
             f'{" -d3d11" if CAPTURE_RHI == "d3d11" else ""}'
             f'{cvar_arg}')
        proc=subprocess.Popen(cmd,executable=str(GAME),cwd=GAME.parent)
        try:
            deadline=time.monotonic()+max(600,delay+150)
            while time.monotonic()<deadline:
                if proc.poll() is not None: raise RuntimeError(f"Packaged game exited {proc.returncode} before {view_id}")
                log_tail=log.read_text(errors='replace')[-65536:] if log.exists() else ""
                if image.is_file() and "Requested Goal 52 reference screenshot:" in log_tail: break
                time.sleep(0.25)
            else: raise TimeoutError(f"Timed out waiting for packaged screenshot {view_id}")
            time.sleep(POST_CAPTURE_WAIT_SECONDS)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=10)
    log_text=log.read_text(errors='replace')
    if reuse_existing and (str(image) not in log_text or str(log) not in log_text):
        raise RuntimeError(f"Existing evidence paths do not match {view_id}")
    applied=[line for line in log_text.splitlines() if "Camera preset applied: name='" in line]
    if not applied or f"name='{camera}'" not in applied[-1]: raise RuntimeError(f"Wrong camera applied for {view_id}")
    if not image.is_file() or image.stat().st_size<10000: raise RuntimeError(f"Invalid screenshot for {view_id}")
    width,height=png_dimensions(image)
    perf=[]; stalls=[]
    for line in log_text.splitlines():
        if 'approximate_fps=' in line:
            try: perf.append(float(line.split('approximate_fps=',1)[1].split()[0]))
            except ValueError: pass
        if 'frames_over_500ms=' in line:
            try: stalls.append(int(line.split('frames_over_500ms=',1)[1].split()[0]))
            except ValueError: pass
    return {"id":view_id,"camera":camera,"mode":"debug" if debug else "presentation",
        "playback_speed":playback_speed,
        "camera_follow_vehicle_id":follow_vehicle_id,
        "camera_follow_vehicle_distance_cm":follow_vehicle_distance_cm,
        "graphics_rhi_override":CAPTURE_RHI,
        "source_commit":source_commit,
        "image":str(image.relative_to(ROOT)).replace('\\','/'),"image_sha256":sha(image),
        "resolution":f"{width}x{height}",
        "runtime_log":str(log.relative_to(ROOT)).replace('\\','/'),"runtime_log_sha256":sha(log),
        "audio_disabled_for_capture":CAPTURE_NO_SOUND,
        "camera_diagnostics_enabled":CAPTURE_CAMERA_DIAGNOSTICS,
        "simulation_state_captured":"Goal 52 screenshot state:" in log_text,
        "fps_samples_observed":perf,"frames_over_500ms_samples":stalls}
def main()->None:
    if not GAME.is_file(): raise FileNotFoundError("Set RAMPLAB_CAPTURE_EXECUTABLE to the packaged RampLabViewer.exe")
    source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    requested=set(sys.argv[1:]); selected=[v for v in VIEWS if not requested or v[0] in requested]
    results=[]
    for view in selected:
        result=capture(view,source_commit); results.append(result); print(json.dumps(result),flush=True)
    if WRITE_SHARED_CAPTURE_MANIFEST:
        existing=[]
        manifest=OUTPUT_LOGS/'goal53-packaged-runtime.json'
        if manifest.exists(): existing=json.loads(manifest.read_text()).get('views',[])
        by_id={item['id']:item for item in existing}
        by_id.update({item['id']:item for item in results})
        ordered_ids=[v[0] for v in VIEWS]
        ordered_ids.extend(key for key in by_id if key not in ordered_ids)
        document={"source_commit":source_commit,
            "runtime":"packaged Win64 Development game",
            "requested_resolution":"1920x1200",
            "scenario_override":str(Path(SCENARIO_OVERRIDE).resolve()) if SCENARIO_OVERRIDE else None,
            "packaged_executable":str(GAME.resolve().relative_to(ROOT)).replace('\\','/'),
            "views":[by_id[key] for key in ordered_ids if key in by_id]}
        manifest.write_text(json.dumps(document,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__': main()
