# Goal 53 internship demonstration runbook

**Readiness:** technically demonstrable, not yet employer-presentation ready. This workflow shows a complete deterministic single-flight turnaround with an injected service disruption and recovery in the fictional Demo Airport. It does not pass the unchanged airport/GSE visual gate or cold-launch reliability gate. Use it as an engineering preview and describe those limits directly.

## What this demonstrates

The C++23 simulator owns scenario time, route plans, vehicle state, service assignment, disruption events, replanning, and turnaround completion. The Unreal viewer renders snapshots and events and selects camera presets from simulator time; it does not decide operations or move actors independently. The single-run scenario contains aircraft taxi-in, Gate A1 turnaround, baggage-cart outage and backup reassignment, a baggage duration change, service completion, and taxi-out. Seed 42 produced event digest `18401281035378262820`, one completed turnaround, six of six service requests completed, one reassignment, zero fleet collisions, and minimum separation of 62.6 m. The service wait was 1,458 simulated seconds and departure delay was 14.5 minutes; do not present these as good operating KPIs.

The airport is synthetic scenery. It is not a validated operational digital twin. KAUO remains `DATA_BLOCKED`; no authoritative geometry or operational capability is implied. No spending or account actions are part of this workflow.

## Live workflow

Use a machine with Windows, Unreal Engine 5.8, Visual Studio C++ tools, the project-local CesiumForUnreal plugin, and a complete Win64 Development package. Keep the package directory intact. From the repository root, validate the generated fixture and build a current package:

```powershell
python tools\goal53\generate_internship_showcase_scenario.py --check
$project = (Resolve-Path '.\unreal\RampLabViewer\RampLabViewer.uproject').Path
$archive = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261207\live-showcase-package'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output
$viewer = (Resolve-Path '.\artifacts\goal53-demo-readiness-20261207\live-showcase-package\Windows\RampLabViewer.exe').Path
$scenario = (Resolve-Path '.\scenarios\internship_showcase.yaml').Path
$runLog = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261207\live-showcase.log'
& $viewer -fullscreen -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport -RampLabDemo "-RampLabScenarioFile=$scenario" -RampLabPlaybackSpeed=10 -RampLabHideControlPanel "-abslog=$runLog"
```

At 10×, this ~2,769-second scenario takes about 4.6 minutes of simulation playback. Camera stages are Overview at start, Gate A1 from simulation second 250, service follow from 1,750, cinematic from 2,200, and aircraft follow from 2,480. For the full sequence, allow the application to run through departure. A 32× run takes about 87 seconds and matches the captured video pacing, but is harder to discuss live. Use 4×–10× when explaining the simulator. Narrate only events present in the runtime log; if the outage/reassignment is absent, restart the same deterministic fixture and do not claim recovery.

Useful matching evidence is under `evidence/goal53/internship-demo-readiness-20261207/`: CLI validation log and JSONL events, simulator metrics, the packaged runtime log, and recorded video. The fresh runbook command writes its own log to ignored `artifacts/` output.

## 90-second packaged-runtime video

The [v9 captioned draft](../evidence/goal53/internship-demo-readiness-20261207/ramplab-internship-showcase-v9-captioned-draft.mp4) is 1920×1200/30 fps and comes from one actual packaged Win64 Development runtime captured with Windows Graphics Capture at 32× simulation playback. It is not an offline render. The [JSON sidecar](../evidence/goal53/internship-demo-readiness-20261207/ramplab-internship-showcase-v9-captioned-draft.json) records source/output hashes and caption timing. The [overview](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v9-overview.png), [service frame](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v9-service.png), and [departure frame](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v9-departure.png) are direct video frames from the new packaged run.

To reproduce the captions on a new packaged capture, install the pinned tools into an ignored local folder and choose a new output path:

```powershell
$tooling = '.\artifacts\goal53-demo-readiness-20261206\video-tooling'
python -m pip install --target $tooling -r .\tools\goal53\record_goal53_video_requirements.txt
$env:PYTHONPATH = (Resolve-Path $tooling).Path
python .\tools\goal53\caption_goal53_showcase.py --input .\evidence\goal53\internship-demo-readiness-20261207\new-packaged-run.mp4 --output .\evidence\goal53\internship-demo-readiness-20261207\new-captioned-draft.mp4
```

Review the resulting runtime log, every important shot, and sidecar before reusing footage. V9 gates autonomous LiDAR rays behind explicit debug mode, so the normal service presentation is free of the bright sensor-ray overlay while diagnostics remain available with `-RampLabShowSensorRays`. V9 still remains under-dressed: the overview is sparse and top-down, building silhouettes are simple, and aircraft/GSE do not yet have enough visual detail. Demo telemetry sampled 60.7–88.7 approximate FPS with zero app-sampled frames over 500 ms and maximum reported delta 0.400 s; this does not replace the fixed-view suite. Prior fresh-launch results include seven views at 21.7–34.5 FPS and an eighth-view D3D12 startup stall. These gates remain open; do not call this CEO-ready.
