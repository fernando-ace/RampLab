# Goal 53 internship demonstration runbook

**State:** engineering preview only. The current packaged montage does not pass the airport visual or internship presentation gate. It is useful for showing the simulation boundary and recovery event in a technical review, with that limitation stated up front.

## What the demo demonstrates

Use the fictional `ramplab_demo_airport` scenario to show C++-authoritative surface routing and arrival. Use `turnaround_disrupted` to show parallel turnaround tasks, a baggage-cart outage, backup assignment, and a simulator-authored task-duration update. These are separate reproducible runs; the montage cuts between them. The viewer's `-RampLabDemo` flag changes presentation camera selection only. It does not create movement, operational decisions, or service outcomes.

KAUO is not the demo airport. Its operational geometry/readiness status remains `DATA_BLOCKED`. No user token is required for the synthetic airport. Streaming Cesium ion content is optional and not part of the workflow.

## Prerequisites

- Windows, Unreal Engine 5.8, Visual Studio C++ toolchain, and the project-local CesiumForUnreal plugin.
- Build the core and package the Win64 Development Game following [Unreal development](unreal-development.md). Keep the full Unreal package directory together; the executable depends on adjacent cooked content and plugin files.
- Build/capture at 1920×1200. Do not change the Goal 53 performance test resolution or its reference camera set.

Package the current presentation build (about six minutes on the validated workstation):

```powershell
$project = (Resolve-Path '.\unreal\RampLabViewer\RampLabViewer.uproject').Path
$archive = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261206\camera-sequence-package-v4'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output
```

Set paths in PowerShell from the repository root:

```powershell
$viewer = (Resolve-Path '.\artifacts\goal53-demo-readiness-20261206\camera-sequence-package-v4\Windows\RampLabViewer.exe').Path
$scenario = (Resolve-Path '.\scenarios\ramplab_demo_airport.yaml').Path
$runLog = Join-Path $PWD 'artifacts\goal53-live-demo-taxi.log'
```

## Live demonstration sequence

1. Start the canonical fictional airport run:

   ```powershell
   & $viewer -fullscreen -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport -RampLabDemo "-RampLabScenarioFile=$scenario" -RampLabPlaybackSpeed=10 -RampLabHideControlPanel "-abslog=$runLog"
   ```

2. The runtime camera director begins at Portfolio Overview, switches to Gate A4 around simulation second 350, then follows the aircraft around second 800. At 10× playback those cues occur at roughly 35 and 80 wall-clock seconds. The canonical log records AR401's routed taxi and arrival at Gate A4 at about simulation second 827. Leave the runtime open if discussing later turnaround events.
3. For the disruption/recovery run, repeat with the packaged executable, `scenarios\turnaround_disrupted.yaml`, 4× speed, and a different `-abslog` path. This scenario's director cues are Overview, Gate A1 (~55 sim seconds), vehicle follow (~125), cinematic (~210), and aircraft follow (~420). The known outage is at ~130 sim seconds; backup reassignment follows. The runtime logs also record a baggage-task duration update at ~200 sim seconds.
4. Confirm claims against the corresponding runtime log and the engine event/snapshot output. If an expected scenario event is absent, do not narrate the recovery as successful. Use the UI's pause control or close the window to end the session.

The director now eases fixed-preset changes over 2.4 seconds in the packaged demo mode. This is a smooth interpolation, not an authored orbit/dolly path; do not call it a cinematic camera move. The actual v4 package preview and recovery capture verify the easing. Manual camera selection remains available in the viewer. The present camera composition and synthetic scenery are not strong enough for an unsupervised CEO presentation.

## Video evidence

[`goal53-internship-runtime-montage-draft-v2.mp4`](../evidence/goal53/internship-demo-readiness-20261206/goal53-internship-runtime-montage-draft-v2.mp4) is an 80-second, 1920×1200/25 fps edit assembled from two actual packaged Windows Graphics Capture recordings. The first 20 seconds use the canonical taxi session at 10× playback; the remaining 60 seconds use the disrupted turnaround session at 4×. It demonstrates scenario/event coverage, not a continuous end-to-end turnaround. The recovery footage ends before full service completion and departure. The edit uses captions and trims only; it is not an offline render. Inspect the JSON sidecar for source hashes and segment boundaries.

Recreate a packaged recording with `tools/goal53/record_goal53_packaged_demo.py` after installing the pinned capture requirement into the ignored local tooling directory:

```powershell
python -m pip install --target .\artifacts\goal53-demo-readiness-20261206\video-tooling -r .\tools\goal53\record_goal53_video_requirements.txt
python .\tools\goal53\record_goal53_packaged_demo.py --executable $viewer --scenario $scenario --output .\evidence\goal53\internship-demo-readiness-20261206\new-taxi-run.mp4 --playback-speed 10 --duration 90
```

Choose a new output path every time; the recorder refuses to overwrite evidence. The video assembler likewise refuses to overwrite outputs. Review every exported frame and runtime log before reusing footage. The saved current montage is explicitly a draft and its captured composition fails the visual gate.

## Current known limitations

- The package and warmed views have met the measured warmed FPS threshold in prior full-suite runs, but cold-start reliability and some fixed-view samples remain adverse; use the latest Goal 53 report rather than generalizing from this demo capture.
- The airport is sparse and stylized; the service vehicles are too small/low-detail in many cuts. Preset changes now ease over 2.4 seconds, but there is no authored dolly/orbit path.
- The montage does not show the whole arrival-to-departure lifecycle in one run and is not ready for an employer-facing presentation without a candid framing as a technical preview.
- The video FPS is an encoder output rate. Use runtime logs/telemetry for application performance, not the encoded frame rate.
