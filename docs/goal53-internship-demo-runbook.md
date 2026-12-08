# Goal 53 internship demonstration runbook

**Readiness:** technically demonstrable, not yet employer-presentation ready. The latest v48 packaged run shows two deterministic aircraft turnarounds, baggage-cart failure and backup reassignment, snapshot-driven baggage-train movement, and both departures. Its closer demo-only opener gives the terminal more visual weight but crops runway context. Active service framing misses most GSE. The 12-view packaged reference screen reports no >500 ms frames, but six views have a below-45 first FPS sample; 30-second warmed Overview and Equipment Yard previews on the two-flight showcase exceed 99 FPS. Keep these measurements separate: the warm previews do not erase the fixed-view results, and the unchanged global performance gate is not fully cleared. D3D12 remains the project default with a known cold-start issue. Use this as an engineering demonstration and state those limits plainly.

## What this demonstrates

The C++23 simulator owns scenario time, route plans, vehicle state, service assignment, disruption events, replanning, and turnaround completion. The Unreal viewer renders snapshots and events and selects camera presets from simulator time; it does not decide operations or move actors independently. Seed 42 produces staggered AX101 and AR401 arrival, gate service, baggage-cart outage and backup reassignment, a baggage duration change, taxi-out, and completed departures in one run. The repeat CLI trace records a stable event stream, two of two completed turnarounds, six of six tasks per flight, one reassignment, zero unresolved service requests, zero fleet/aircraft/aircraft-ground collisions, and 24.13 m minimum vehicle separation. The AX101 service wait and 15.1-minute delay and AR401 service wait and 17.8-minute delay are not good operating KPIs; frame the fixture as an engine/recovery demonstration rather than optimized airline operations. See the v10 CLI assessment and the packaged runtime log under `evidence/goal53/internship-demo-readiness-20261207/`.

The airport is synthetic scenery. It is not a validated operational digital twin. KAUO remains `DATA_BLOCKED`; no authoritative geometry or operational capability is implied. No spending or account actions are part of this workflow.

## Live workflow

Use a machine with Windows, Unreal Engine 5.8, Visual Studio C++ tools, the project-local CesiumForUnreal plugin, and a complete Win64 Development package. Keep the package directory intact. From the repository root, validate the generated fixture and build a current package:

```powershell
python tools\goal53\generate_internship_showcase_scenario.py --check
$project = (Resolve-Path '.\unreal\RampLabViewer\RampLabViewer.uproject').Path
$archive = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261208\live-showcase-package'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output
$viewer = (Resolve-Path '.\artifacts\goal53-demo-readiness-20261208\live-showcase-package\Windows\RampLabViewer.exe').Path
$scenario = (Resolve-Path '.\scenarios\internship_showcase.yaml').Path
$runLog = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261208\live-showcase.log'
& $viewer -d3d11 -fullscreen -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport -RampLabDemo "-RampLabScenarioFile=$scenario" -RampLabPlaybackSpeed=10 -RampLabHideControlPanel "-abslog=$runLog"
```

At 10×, the 3,168-second scenario takes about 5.3 minutes of simulation playback. Camera stages are Portfolio Overview at start, Landside from simulation second 160, Gate A1 from simulation second 400, simulator-selected service follow from 1,213, cinematic from 2,200, and the widened snapshot-driven `Demo Taxi Follow` shot from 2,480. The v39 service follow starts when baggage work is assigned, follows the simulator-assigned vehicle on its distant approach, and reframes the aircraft/vehicle pair near the stand. The v40 taxi camera selects an active aircraft from snapshots through short runway/traffic state changes. For the full sequence, allow the application to run through both departures. A 36× run takes about 88 seconds and matches the current packaged capture pacing; use 4×–10× when explaining the simulator live. Narrate only events present in the runtime log; if either flight or the outage/reassignment is absent, restart the same deterministic fixture and do not claim it occurred.

The latest full-length [v48 captioned 90-second packaged-runtime engineering draft](../evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/showcase-v48-captioned-engineering-draft.mp4), [assessment](../evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/assessment.json), [runtime log](../evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/packaged-runtime.log), and direct [overview](../evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/overview-camera.png), [active-service](../evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/active-service-46s.png), and [taxi](../evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/taxi-follow-76s.png) frames are retained under `evidence/goal53/internship-demo-readiness-20261208/v48-overview-composition/`. The tighter overview gives the terminal more weight but loses runway context; baggage-follow shows the train traversing a weakly dressed grass-edge corridor; active service clips the aircraft and loses most GSE. Visual acceptance still fails. The unchanged fixed-view suite and deterministic CLI evidence remain linked from the Goal 53 report. The runbook launch command writes its log to ignored `artifacts/` output.

For a single-command, full-length packaged-runtime capture, use the recorder with the explicit compatibility RHI override (the fixed-view evidence proves this launch path at the unchanged resolution and acceptance thresholds):

```powershell
python tools\goal53\record_goal53_packaged_demo.py --executable .\artifacts\goal53-demo-readiness-camera-v20-package\Windows\RampLabViewer.exe --scenario .\scenarios\internship_showcase.yaml --output .\artifacts\internship-showcase-live.mp4 --rhi d3d11 --playback-speed 36 --duration 90 --fps 30 --startup-settle-seconds 4 --camera-diagnostics
```

The D3D11 flag is per launch; it does not change `DefaultGraphicsRHI=DX12`. The documented package workflow requires a local Unreal 5.8 installation and project plugin. The 12-view fixed suite and warmed Overview proof are indexed at `evidence/goal53/runtime/goal53-v20-d3d11-full-capture-index.json`; all 12 fixed views measured 64.4–78.1 FPS, warmed Overview samples measured 72.9–75.7 FPS, and sampled frames over 500 ms were zero. Direct D3D11 packaged frames remain subject to the same visual gate as earlier captures and do not pass that gate.

For a camera-framing review, the recorder now honors `--camera` as an actual packaged-runtime camera override and holds that preset instead of allowing the automatic demo director to switch shots. It still tracks snapshot-driven entities for follow presets. Presets with spaces are safely passed as underscore tokens and resolved by the runtime. Example: `python tools/goal53/record_goal53_packaged_demo.py --executable <package> --scenario scenarios/internship_showcase.yaml --output artifacts/camera-review.mp4 --camera "Demo Service Follow" --playback-speed 60 --duration 30 --preview`. The v16 packaged preview and its direct frame are recorded under [camera override evidence](../evidence/goal53/internship-demo-readiness-20261208/camera-override-v16/assessment.json). This short preview is for camera review only; it is not Goal 53 acceptance evidence.

## Packaged-runtime video and visual review

The [v12 full capture](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.mp4) is 90 seconds of 1920×1200/30 fps Windows Graphics Capture footage from the actual packaged Win64 Development runtime at 36×, with a four-second startup settle and the two-flight fixture. Its [capture metadata](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.json), [runtime log](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.runtime.log), and [assessment](../evidence/goal53/internship-demo-readiness-20261208/goal53-internship-showcase-v12-taxifollow-assessment.json) describe the package and run. Direct packaged-runtime frames show the [overview](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.camera.png), [baggage service](../evidence/goal53/internship-demo-readiness-20261208/v12-review-55s.png), and [widened aircraft taxi view](../evidence/goal53/internship-demo-readiness-20261208/v12-review-75s.png). The [90-second captioned draft](../evidence/goal53/internship-demo-readiness-20261208/ramplab-internship-showcase-v12-taxifollow-captioned-draft.mp4) includes the second departure and end-of-run completion event.

To reproduce the captions on a new packaged capture, install the pinned tools into an ignored local folder and choose a new output path:

```powershell
$tooling = '.\artifacts\goal53-demo-readiness-20261206\video-tooling'
python -m pip install --target $tooling -r .\tools\goal53\record_goal53_video_requirements.txt
$env:PYTHONPATH = (Resolve-Path $tooling).Path
python .\tools\goal53\caption_goal53_showcase.py --input .\evidence\goal53\internship-demo-readiness-20261208\new-packaged-run.mp4 --output .\evidence\goal53\internship-demo-readiness-20261208\new-captioned-draft.mp4 --duration 90
```

v12 uses a separate `Demo Taxi Follow` presentation preset, keeping the complete aircraft, taxiway centerline, runway, and apron in frame. This is a clear taxi-composition improvement over v11. Direct review still finds large unfinished turf areas, sparse airport dressing, stylized distant trees, flat pavement, and low-detail GSE framing. The captioned edit runs the complete 90-second packaged session, through both logged departures. Nine runtime telemetry samples ranged from 59.7–88.9 approximate FPS with zero app-sampled frames over 500 ms and a maximum reported frame delta of 0.400 s. This 36× demo sample does not replace the fixed-view suite. Prior warmed reference-view gates passed, while the separate cold-launch suite measured seven views at 21.7–34.5 FPS and stalled during the eighth D3D12 startup. The visual and cold-start reliability gates remain open; this is an engineering draft, not CEO-ready footage.

### Latest package review — v20

The 90-second v20 full and captioned packaged-runtime captures now use the lower/closer `Demo Taxi Follow` preset. The aircraft framing is improved, and runtime logs show both departures and the baggage backup reassignment with no sampled frame over 500 ms. See the linked v20 capture, frames, and assessment in the [Goal 53 report](goal53-asset-first-production-visuals.md). Direct screenshot review still finds sparse outdoor scenery, unfinished turf, broad empty apron pavement, and low overall airport density. The demo is an engineering draft, not yet presentation-ready for an employer.
