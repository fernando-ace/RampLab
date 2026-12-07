# Goal 53 internship demonstration runbook

**Readiness:** technically demonstrable, not yet employer-presentation ready. The current reproducible fixture runs two deterministic aircraft turnarounds in the fictional Demo Airport, including a baggage-cart outage, backup reassignment, and an updated service duration. Its actual packaged-runtime footage still fails the unchanged airport/GSE visual gate, and cold-launch reliability remains unresolved. Present it as an engineering demonstration and state those limits plainly.

## What this demonstrates

The C++23 simulator owns scenario time, route plans, vehicle state, service assignment, disruption events, replanning, and turnaround completion. The Unreal viewer renders snapshots and events and selects camera presets from simulator time; it does not decide operations or move actors independently. Seed 42 produces staggered AX101 and AR401 arrival, gate service, baggage-cart outage and backup reassignment, a baggage duration change, taxi-out, and completed departures in one run. The repeat CLI trace records a stable event stream, two of two completed turnarounds, six of six tasks per flight, one reassignment, zero unresolved service requests, zero fleet/aircraft/aircraft-ground collisions, and 24.13 m minimum vehicle separation. The AX101 service wait and 15.1-minute delay and AR401 service wait and 17.8-minute delay are not good operating KPIs; frame the fixture as an engine/recovery demonstration rather than optimized airline operations. See the v10 CLI assessment and the packaged runtime log under `evidence/goal53/internship-demo-readiness-20261207/`.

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

At 10×, the 3,168-second scenario takes about 5.3 minutes of simulation playback. Camera stages are Portfolio Overview at start, Gate A1 from simulation second 250, simulator-selected service follow from 1,750, cinematic from 2,200, and aircraft follow from 2,480. For the full sequence, allow the application to run through both departures. A 36× run takes about 88 seconds and matches the current packaged capture pacing; use 4×–10× when explaining the simulator live. Narrate only events present in the runtime log; if either flight or the outage/reassignment is absent, restart the same deterministic fixture and do not claim it occurred.

Useful matching evidence is under `evidence/goal53/internship-demo-readiness-20261207/`: CLI validation log and JSONL events, simulator metrics, the packaged runtime log, and recorded video. The fresh runbook command writes its own log to ignored `artifacts/` output.

## Packaged-runtime video and visual review

The [v11 full capture](../evidence/goal53/internship-demo-readiness-20261207/internship-showcase-v11-full.mp4) is 90 seconds of 1920×1200/30 fps Windows Graphics Capture footage from the actual packaged Win64 Development runtime at 36×, with a four-second startup-settle delay and the two-flight fixture. Its [capture metadata](../evidence/goal53/internship-demo-readiness-20261207/internship-showcase-v11-full.json), [whitespace-normalized runtime log](../evidence/goal53/internship-demo-readiness-20261207/internship-showcase-v11-full.runtime.normalized.log), and [deterministic CLI assessment](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v10-cli-assessment.json) describe the same scenario and package. The [overview](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v11-overview.png), [baggage train service frame](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v11-service.png), and [taxi frame](../evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v11-taxi.png) are direct decoded frames from this capture. The [86-second captioned draft](../evidence/goal53/internship-demo-readiness-20261207/ramplab-internship-showcase-v11-captioned-draft.mp4) and sidecar use the same source footage and aligned event captions.

To reproduce the captions on a new packaged capture, install the pinned tools into an ignored local folder and choose a new output path:

```powershell
$tooling = '.\artifacts\goal53-demo-readiness-20261206\video-tooling'
python -m pip install --target $tooling -r .\tools\goal53\record_goal53_video_requirements.txt
$env:PYTHONPATH = (Resolve-Path $tooling).Path
python .\tools\goal53\caption_goal53_showcase.py --input .\evidence\goal53\internship-demo-readiness-20261207\new-packaged-run.mp4 --output .\evidence\goal53\internship-demo-readiness-20261207\new-captioned-draft.mp4 --duration 86
```

The v11 settle removes the black/loading opening: the package has a fully rendered overview at the first recorded frame. The wide shot still has large empty grass/apron areas, the taxi view shows unfinished turf around the aircraft, and the service sequence only briefly makes the baggage train readable. The captioned edit ends just after both departure events are recorded. v11 runtime telemetry sampled 76.7–92.8 approximate FPS, zero app-sampled frames over 500 ms, and maximum reported delta 0.183 s. This 36× demo sample does not replace the fixed-view suite. Prior warmed reference-view gates passed, while the separate cold-launch suite measured seven views at 21.7–34.5 FPS and stalled during the eighth D3D12 startup. The visual and cold-start reliability gates remain open; the current video is an engineering draft, not CEO-ready footage.
