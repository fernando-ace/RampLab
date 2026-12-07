# Goal 53 internship demonstration runbook

**State:** 90-second packaged-runtime engineering draft v5; not ready for an employer-facing presentation yet. The latest 20× recovery recording completes the simulator-logged disrupted turnaround and departure. Direct review still fails the airport visual gate and the video joins two separate scenarios.

## What the demo demonstrates

Use the fictional `ramplab_demo_airport` scenario to show C++-authoritative surface routing and arrival. Use `turnaround_disrupted` to show parallel turnaround tasks, a baggage-cart outage, backup assignment, a simulator-authored task-duration update, completed services, and departure. These are separate reproducible runs; the montage cuts between them. The recovery source is a single packaged simulator run through departure. The viewer's `-RampLabDemo` flag changes presentation camera selection only. It does not create movement, operational decisions, or service outcomes.

KAUO is not the demo airport. Its operational geometry/readiness status remains `DATA_BLOCKED`. No user token is required for the synthetic airport. Streaming Cesium ion content is optional and not part of the workflow.

## Prerequisites

- Windows, Unreal Engine 5.8, Visual Studio C++ toolchain, and the project-local CesiumForUnreal plugin.
- Build the core and package the Win64 Development Game following [Unreal development](unreal-development.md). Keep the full Unreal package directory together; the executable depends on adjacent cooked content and plugin files.
- Build/capture at 1920×1200. Do not change the Goal 53 performance test resolution or its reference camera set.

Package the current presentation build (about 2–3 minutes on the validated workstation):

```powershell
$project = (Resolve-Path '.\unreal\RampLabViewer\RampLabViewer.uproject').Path
$archive = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261207\demo-service-follow-package-v3'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output
```

Set paths in PowerShell from the repository root:

```powershell
$viewer = (Resolve-Path '.\artifacts\goal53-demo-readiness-20261207\demo-service-follow-package-v3\Windows\RampLabViewer.exe').Path
$scenario = (Resolve-Path '.\scenarios\ramplab_demo_airport.yaml').Path
$runLog = Join-Path $PWD 'artifacts\goal53-live-demo-taxi.log'
```

## Live demonstration sequence

1. Start the canonical fictional airport run:

   ```powershell
   & $viewer -fullscreen -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport -RampLabDemo "-RampLabScenarioFile=$scenario" -RampLabPlaybackSpeed=10 -RampLabHideControlPanel "-abslog=$runLog"
   ```

2. The runtime camera director begins at Portfolio Overview, switches to Gate A4 around simulation second 350, then follows the aircraft around second 800. At 10× playback those cues occur at roughly 35 and 80 wall-clock seconds. The canonical log records AR401's routed taxi and arrival at Gate A4 at about simulation second 827. Leave the runtime open if discussing later turnaround events.
3. For the disruption/recovery run, repeat with the packaged executable, `scenarios\turnaround_disrupted.yaml`, 20× speed, and a different `-abslog` path. Current director cues are Portfolio Overview, Gate A1 (~56 sim seconds), Demo Service Follow (~125), and Cinematic (~1200). The known outage is at ~130 sim seconds; backup reassignment follows. Runtime logs also record a baggage-task duration update at ~200 sim seconds. At 20×, the 1500-scenario-second run finishes in about 75 wall-clock seconds. Expect rapid motion; use 4× instead for a slower interactive technical walkthrough and allow more time.
4. Confirm claims against the corresponding runtime log and the engine event/snapshot output. If an expected scenario event is absent, do not narrate the recovery as successful. Use the UI's pause control or close the window to end the session.

The director eases fixed-preset changes over 2.4 seconds in packaged demo mode. This is smooth interpolation, not an authored orbit/dolly path; do not call it a cinematic camera move. The Demo Service Follow composition keeps more of the aircraft in frame than the tighter v2 experiment, but the GSE remains small and the scene is not strong enough for an unsupervised CEO presentation. Manual camera selection remains available. At departure, AX101 changes to Departed in simulator state and disappears from the stand, but footage does not visibly follow it taxiing out; narrate the state transition accurately.

## Video evidence

[`goal53-internship-runtime-montage-draft-v5.mp4`](../evidence/goal53/internship-demo-readiness-20261206/goal53-internship-runtime-montage-draft-v5.mp4) is a 90-second, 1920×1200/25 fps edit assembled from two actual packaged Windows Graphics Capture recordings. The first 10 seconds use the canonical taxi session at 10× playback; the remaining 80 seconds use the disrupted turnaround session at 20×. The recovery source completes all logged service tasks and reaches simulator departure at scenario time 1500 seconds. It is not a continuous taxi-to-departure scenario because it joins two runs. Direct frame review still fails the airport visual-quality gate. The edit uses captions and trims only; it is not an offline render. Captions sit in the top band to keep foreground carts visible. Inspect the JSON sidecar for source hashes and segment boundaries.

Recreate the current 90-second edit with new output paths (the assembler refuses to overwrite existing recordings):

    python tools/goal53/assemble_goal53_internship_video.py --taxi-video evidence/goal53/internship-demo-readiness-20261206/packaged-canonical-taxi-camera-sequence-draft-v1.mp4 --recovery-video evidence/goal53/internship-demo-readiness-20261206/packaged-recovery-demo-service-follow-v3.mp4 --output evidence/goal53/internship-demo-readiness-20261206/goal53-internship-runtime-montage-reproduction.mp4 --taxi-start 80 --taxi-duration 10 --recovery-duration 80


Recreate a packaged recording with `tools/goal53/record_goal53_packaged_demo.py` after installing the pinned capture requirement into the ignored local tooling directory:

```powershell
python -m pip install --target .\artifacts\goal53-demo-readiness-20261206\video-tooling -r .\tools\goal53\record_goal53_video_requirements.txt
python .\tools\goal53\record_goal53_packaged_demo.py --executable $viewer --scenario $scenario --output .\evidence\goal53\internship-demo-readiness-20261206\new-taxi-run.mp4 --playback-speed 10 --duration 90
```

Choose a new output path every time; the recorder refuses to overwrite evidence. The video assembler likewise refuses to overwrite outputs. Review every exported frame and runtime log before reusing footage. The saved current montage is explicitly a draft and its captured composition fails the visual gate.

## Current known limitations

- The package and warmed views have met the measured warmed FPS threshold in prior full-suite runs, but cold-start reliability and some fixed-view samples remain adverse; use the latest Goal 53 report rather than generalizing from this demo capture.
- The airport is sparse and stylized; the service vehicles are too small/low-detail in many cuts. Preset changes now ease over 2.4 seconds, but there is no authored dolly/orbit path.
- The montage joins separate taxi and turnaround runs; the recovery source is full-cycle only from the disrupted stand turnaround through departure. The visible aircraft taxi-out is missing, and the montage is not ready for an employer-facing presentation without candid framing as a technical preview.
- The video FPS is an encoder output rate. Use runtime logs/telemetry for application performance, not the encoded frame rate.
