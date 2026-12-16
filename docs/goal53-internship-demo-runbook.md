# Goal 53 internship demonstration runbook

## Current live launcher

The launcher defaults to the local v396 Win64 Development code-overlay package and the `internship_showcase` fixture. It uses the automatic snapshot-aware camera director, keeps the control panel available, and requests that Unreal UDP messaging transport be disabled for the offline demo. The package is a local build artifact. Supply `-Executable` after building elsewhere.

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
```

At the default 10× speed, allow roughly six minutes for the full showcase. Use `-FixedCamera 'Demo Baggage Follow'` to hold the service camera. The launcher waits for a rendered screenshot and prints the runtime log path. Introduce the synthetic airport, explain the cart outage and backup assignment from the simulator event list, then follow service and taxi-out. The viewer is presentation only.

**Readiness remains a review draft.** The [v398 suite](../evidence/goal53/runtime/v398-recovery-full-index.json) passed fixed and warmed performance gates on the test host. The [v404 film](../artifacts/goal53-demo-readiness-20261217/v404-recovery-scored-review.mp4) contains 75 seconds of packaged footage. The airport-wide visual gate remains open. The [v405 launch](../evidence/goal53/runtime/v405-live-launch-assessment.json) verified startup and event progression. Interactive presenter controls still require a rehearsal. KAUO remains `DATA_BLOCKED` and spend is $0.

Keep the review film available as a fallback. If Windows Security prompts for firewall access, leave the prompt unanswered and use the film. The 36× launch check is recorded in [v291](../evidence/goal53/runtime/v291-live-launch-assessment.json). On another machine, build the package using the instructions below and pass its executable with `-Executable`.

## Rebuild the current scene

The local v396 package is a code-only overlay using previously validated cooked content. The optional v354 baggage-detail package overlays v337 with the new camera code. The v362 package adds rural relief. On a fresh checkout, restore Cesium and build a complete package with the current source. The launcher can use that package through `-Executable`.

```powershell
.\tools\goal53\restore_cesium_for_unreal.ps1
$project = (Resolve-Path '.\unreal\RampLabViewer\RampLabViewer.uproject').Path
$archive = Join-Path $PWD 'artifacts\goal53-current-package'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output -unattended
.\tools\goal53\launch_goal53_live_demo.ps1 -Executable .\artifacts\goal53-current-package\Windows\RampLabViewer.exe -Windowed
```

For code-only changes with identical content, configuration and plugins, `overlay_goal53_development_package.py` can reuse a validated cooked package and the newly built monolithic binary. The output uses NTFS hard links. Keep the source and overlay immutable. Changes to content or cook settings require a fresh cook. The [v337 overlay record](../evidence/goal53/runtime/v337-package-overlay.json) identifies the tested binary.

## Rebuild the review film

The source recordings and their metadata are in `artifacts/goal53-demo-readiness-20261217`. The edit uses actual viewport frames, captions and a locally synthesized score. Outputs must be new files. The following commands reproduce the edit using the pinned local FFmpeg helper.

```powershell
python -m pip install -r tools/goal53/record_goal53_video_requirements.txt --target artifacts/goal53-demo-readiness-20261206/video-tooling
$media = 'artifacts/goal53-demo-readiness-20261217'
python tools/goal53/assemble_goal53_showcase.py --timeline v400 --input "$media/v400-recovery-showcase.mp4" --baggage-input "$media/v400-recovery-showcase.mp4" --taxi-input "$media/v402-recovery-taxi.mp4" --baggage-detail-input "$media/v401-recovery-baggage.mp4" --output "$media/rebuilt-paced-review.mp4"
python tools/goal53/add_goal53_original_score.py --input "$media/rebuilt-paced-review.mp4" --output "$media/rebuilt-paced-scored-review.mp4" --duration 75
```

The source captures use accelerated simulation playback. Camera cuts and captions are editorial. The recorded event log establishes the outage and reassignment. The score has objective loudness measurements and still needs subjective listening review.

The optional baggage close-follow camera is available in v354 and v362 or a fresh build of the current source. It activates when the director selects the baggage follow view. The [v360 launch](../evidence/goal53/runtime/v360-baggage-detail-live-assessment.json) verified a first frame with the fixed camera. Manual controls still require rehearsal.

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1 -Executable .\artifacts\goal53-rural-relief-v362\Windows\RampLabViewer.exe -Windowed -BaggageDetail
```

## Presenter sequence

1. Open the [75-second packaged-runtime review film](../artifacts/goal53-demo-readiness-20261217/v369-rural-scored-review.mp4). Explain that it uses edited packaged-runtime shots at 45x and 5x simulation playback.
2. Launch the live viewer with `launch_goal53_live_demo.ps1 -Windowed`. The default 10x playback takes roughly six minutes. For a shorter rehearsal use `-PlaybackSpeed 36`.
3. Explain how C++23 produces snapshots and events. Point to the baggage-cart outage and backup reassignment, then the three departures. The [v340 launch assessment](../evidence/goal53/runtime/v340-live-launch-assessment.json) records a 110-second accelerated run with those events.
4. Close the viewer when finished. Manual camera-button interaction and presenter-led rehearsal still need verification. If a security prompt appears, leave it for the presenter to resolve through the normal Windows process.

The review film and live scene use synthetic airport data. Static scenery has no operational authority. The original visual gate remains open.

## What this demonstrates

The C++23 simulator owns scenario time, route plans, vehicle state, service assignment, disruption events, replanning, and turnaround completion. The Unreal viewer renders snapshots and events and selects camera presets from simulator time; it does not decide operations or move actors independently. Seed 42 produces staggered AX101, AR401 and AR502 arrivals, gate service, baggage-cart outage and backup reassignment, a baggage-duration change, taxi-out and three completed departures. The [repeat-run CLI record](../evidence/goal53/runtime/goal53-v89-clean-repeat-20261208-simulator-regression.json) confirms the same event digest on two runs, one reassignment, zero unresolved service requests or collisions, and 23.6 m minimum vehicle separation. All three flights incur delays (average departure delay about 17.7 minutes) and average turnaround is about 43 minutes; present this as an engine and recovery demonstration, not optimized airline operations. The [latest Goal 53 report](goal53-asset-first-production-visuals.md) states the failed visual gate and measured performance results.

The airport is synthetic scenery. It is not a validated operational digital twin. KAUO remains `DATA_BLOCKED`; no authoritative geometry or operational capability is implied. No spending or account actions are part of this workflow.

## Optional Windows D3D12 PSO cache collection

The v124/v125 package logs show missing bundled graphics PSOs at launch. The project now carries the Windows-scoped stable-key setting and the documented shared shader packaging settings. After building and cooking that configuration, collect recorded PSOs from the packaged runtime and expand them against the cooked `.shk` files:

```powershell
$package = '.\artifacts\goal53-demo-readiness-20261209\v122-aircraft-surface-alignment\Windows\RampLabViewer.exe'
$collection = 'artifacts\goal53-demo-readiness-20261209\v126-pso-collection'
& .\tools\goal53\capture_goal53_packaged_pso_cache.ps1 -Executable $package -Scenario .\scenarios\internship_showcase.yaml -OutputDirectory $collection -Label v126 -Camera 'Airport Overview' -RecordSeconds 120
& .\tools\goal53\build_goal53_bundled_pso_cache.ps1 -CollectedDirectory $collection -Prefix v126
```

The stable cache is written to `unreal/RampLabViewer/Build/Windows/PipelineCaches/` for the next cook. Confirm the packaging log writes a nonzero graphics PSO count and the fresh packaged runtime reports opening the matching `.stable.upipelinecache` with the same entry count before measuring any startup or fixed-view performance change. Re-run all unchanged Goal 53 reference views and the warmed Overview at their original resolution and thresholds. D3D11 cannot use this cache. The capture and expansion scripts are new; end-to-end collection, package inclusion, and performance impact remain unverified until a matching packaged build is reviewed. Do not stage or overwrite existing user-edited configuration or shared runtime evidence during the experiment.

## Live workflow

Use a machine with Windows, Unreal Engine 5.8, Visual Studio C++ tools, and the local CesiumForUnreal plugin. Use a Win64 Development package for fixed-view capture and runtime diagnostics; use Shipping for the live presentation launch. The project-local CesiumForUnreal 2.29.1 plugin is Apache-2.0 licensed and has no ion account requirement for the synthetic airport; the plugin is ignored by Git, so run the idempotent [`restore_cesium_for_unreal.ps1`](../tools/goal53/restore_cesium_for_unreal.ps1) first if it is absent. It downloads the public UE 5.8 source-only release and verifies its pinned SHA-256. Keep each package directory intact. From the repository root, validate the generated fixture and build a Development package for captures:

```powershell
.\tools\goal53\restore_cesium_for_unreal.ps1
python tools\goal53\generate_internship_showcase_scenario.py --check
$project = (Resolve-Path '.\unreal\RampLabViewer\RampLabViewer.uproject').Path
$archive = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261208\live-showcase-package'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output
$viewer = (Resolve-Path '.\artifacts\goal53-demo-readiness-20261208\live-showcase-package\Windows\RampLabViewer.exe').Path
$scenario = (Resolve-Path '.\scenarios\internship_showcase.yaml').Path
$runLog = Join-Path $PWD 'artifacts\goal53-demo-readiness-20261208\live-showcase.log'
& $viewer -d3d11 -fullscreen -ForceRes -ResX=1920 -ResY=1200 -NoSplash -RampLabDemoAirport -RampLabDemo "-RampLabScenarioFile=$scenario" -RampLabPlaybackSpeed=10 -RampLabHideControlPanel "-abslog=$runLog"
```

For a live demo, build a separate Shipping package and launch that binary. The v188 check observed no Windows Security prompt, but later launches of the same packaged executable (v202 and v211) did show one. v211 used Unreal's `-NoNetworking` argument and still displayed the prompt. Do not accept it as part of this workflow. The packaged scene did render its readiness frame, but the prompt blocks safe interactive rehearsal until the presenter resolves the decision through their normal Windows process. No firewall rule or network permission was changed during these checks. The Development package remains the one to use for the original FPS and trace-based evidence gates.

```powershell
$shippingArchive = Join-Path $PWD 'artifacts\goal53-live-demo-package'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive "-archivedirectory=$shippingArchive" -utf8output -unattended
$shippingViewer = (Resolve-Path '.\artifacts\goal53-live-demo-package\Windows\RampLabViewer.exe').Path
.\tools\goal53\launch_goal53_live_demo.ps1 -Executable $shippingViewer
```

The tested v188 Shipping package assessment and first frame are indexed [here](../evidence/goal53/internship-demo-readiness-20261215/v188-shipping-live-demo/). A Shipping launch may not emit the per-frame runtime log used by Development captures; use the existing deterministic C++ CLI/event evidence and the Development runtime for detailed event and performance validation.

The launcher starts the internship scenario at 10x by default, enables the snapshot-aware camera director and keeps the control panel available. It waits for an actual first-frame screenshot. Use `-PlaybackSpeed 36` for the short automated replay, or `-FixedCamera 'Demo Baggage Follow'` to hold that camera. The [v340 assessment](../evidence/goal53/runtime/v340-live-launch-assessment.json) records a successful first frame and 110 seconds of accelerated replay. Manual button interaction remains unverified. Close the viewer to stop the demo.

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1
# Optional newer package or windowed rehearsal:
.\tools\goal53\launch_goal53_live_demo.ps1 -Executable .\artifacts\your-package\Windows\RampLabViewer.exe -Windowed
```

The launcher checks the actual screenshot output rather than assuming that a created window is already rendering. The verified startup frame was 1536×960 on this display. At 12x, the complete 3,168-second fixture takes about 4 minutes 24 seconds of simulation playback after startup. It does not change simulation behavior or hide the UI. During the live walkthrough, use the panel's **Portfolio Overview**, **CEO Hero**, **GSE Yard**, **GSE Detail**, and **Loader** camera buttons. Introduce the synthetic airport, explain the baggage resource failure and backup reassignment from the live event list, then follow service and taxi-out. Use the current simulator state/event list as evidence, and disclose that KAUO remains `DATA_BLOCKED`.

At 10x, the 3,168-second scenario takes about 5.3 minutes of simulation playback. The current showcase sequence uses Landside from simulation second 160, Gate A1 from 400, snapshot-driven `Demo Taxi Follow` from 550, `CEO Establishing` from 800 after taxi-in, snapshot-driven `Demo Baggage Follow` from 1,300 while the assigned baggage train approaches, a wider `Demo Stand Follow` from 1,420 through baggage service, `CEO Hero` from 2,300, and snapshot-driven `Demo Taxi Follow` from 2,480. After second 3,000, it holds `Demo Stand Follow` during inactive taxi intervals and returns to `Demo Taxi Follow` when a departure is active; after second 3,600 it closes on `CEO Establishing`. These are presentation cuts only; entity movement and operational decisions remain simulator-owned. Use 4x–10x when explaining the simulator live, and narrate only events present in the runtime log. The [v119 80-second packaged capture](../evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v119-wide-service.mp4) completes all three departures at 45x, while its direct frames still fail the overall visual readiness gate.

The earlier [v77 packaged-runtime draft](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v77-taxi-follow.mp4), [assessment](../evidence/goal53/internship-demo-readiness-20261208/v77-assessment.json), selected [taxi](../evidence/goal53/internship-demo-readiness-20261208/v77-11-s.png), [service](../evidence/goal53/internship-demo-readiness-20261208/v77-58-s.png), and [closing overview](../evidence/goal53/internship-demo-readiness-20261208/v77-85-s.png) frames, runtime log and capture metadata are retained as historical iteration evidence. The current v210 cut remains a local, untracked review draft; v173 remains the latest committed video. Neither is employer-ready because the visual gate is unmet.

For a single-command, full-length packaged-runtime capture, use the recorder with the explicit compatibility RHI override (the fixed-view evidence proves this launch path at the unchanged resolution and acceptance thresholds):

```powershell
python tools\goal53\record_goal53_packaged_demo.py --executable .\artifacts\goal53-demo-readiness-v84-stationary-trailer\Windows\RampLabViewer.exe --scenario .\scenarios\internship_showcase.yaml --output .\artifacts\internship-showcase-live.mp4 --rhi d3d11 --playback-speed 36 --duration 90 --fps 30 --startup-settle-seconds 4 --camera-diagnostics
```

The D3D11 flag is per launch; it does not change `DefaultGraphicsRHI=DX12`. The documented package workflow requires a local Unreal 5.8 installation and project plugin. The 12-view fixed suite and warmed Overview proof are indexed at `evidence/goal53/runtime/goal53-v20-d3d11-full-capture-index.json`; all 12 fixed views measured 64.4â€“78.1 FPS, warmed Overview samples measured 72.9â€“75.7 FPS, and sampled frames over 500 ms were zero. Direct D3D11 packaged frames remain subject to the same visual gate as earlier captures and do not pass that gate.

For a camera-framing review, the recorder now honors `--camera` as an actual packaged-runtime camera override and holds that preset instead of allowing the automatic demo director to switch shots. It still tracks snapshot-driven entities for follow presets. Presets with spaces are safely passed as underscore tokens and resolved by the runtime. Example: `python tools/goal53/record_goal53_packaged_demo.py --executable <package> --scenario scenarios/internship_showcase.yaml --output artifacts/camera-review.mp4 --camera "Demo Service Follow" --playback-speed 60 --duration 30 --preview`. The v16 packaged preview and its direct frame are recorded under [camera override evidence](../evidence/goal53/internship-demo-readiness-20261208/camera-override-v16/assessment.json). This short preview is for camera review only; it is not Goal 53 acceptance evidence.

## Packaged-runtime video and visual review

The fixed suite's two fuel-truck views intentionally wait 149 seconds at 10× playback so the screenshot lands during AR502's simulator-authored Fueling task. They target snapshot vehicle ID 1 (`FuelTruck-1`) as a camera-only override and use a 9,500 cm paired distance. This avoids the former 5.7-second terrain-only captures. To reproduce only those two actual packaged views without rewriting the shared manifest:

```powershell
$env:RAMPLAB_CAPTURE_EXECUTABLE = (Resolve-Path '.\artifacts\your-package\Windows\RampLabViewer.exe').Path
$env:RAMPLAB_CAPTURE_LABEL = 'fuel-service-review'
$env:RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST = '0'
$env:RAMPLAB_CAPTURE_NO_SOUND = '1'
python tools\goal53\capture_goal53_packaged_runtime.py gse-fuel-truck-active gse-fuel-truck-follow-side
```

The latest unchanged 12-view suite and its package hashes are in the [v209 index](../evidence/goal53/runtime/v209-stand-markings-full-suite-index.json). The latest direct image review still fails the airport-wide visual bar; a correctly framed close-up does not substitute for a credible overview.

The [v12 full capture](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.mp4) is 90 seconds of 1920Ã—1200/30 fps Windows Graphics Capture footage from the actual packaged Win64 Development runtime at 36Ã—, with a four-second startup settle and the two-flight fixture. Its [capture metadata](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.json), [runtime log](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.runtime.log), and [assessment](../evidence/goal53/internship-demo-readiness-20261208/goal53-internship-showcase-v12-taxifollow-assessment.json) describe the package and run. Direct packaged-runtime frames show the [overview](../evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v12-taxifollow-full.camera.png), [baggage service](../evidence/goal53/internship-demo-readiness-20261208/v12-review-55s.png), and [widened aircraft taxi view](../evidence/goal53/internship-demo-readiness-20261208/v12-review-75s.png). The [90-second captioned draft](../evidence/goal53/internship-demo-readiness-20261208/ramplab-internship-showcase-v12-taxifollow-captioned-draft.mp4) includes the second departure and end-of-run completion event.

To reproduce the captions on a new packaged capture, install the pinned tools into an ignored local folder and choose a new output path:

```powershell
$tooling = '.\artifacts\goal53-demo-readiness-20261206\video-tooling'
python -m pip install --target $tooling -r .\tools\goal53\record_goal53_video_requirements.txt
$env:PYTHONPATH = (Resolve-Path $tooling).Path
python .\tools\goal53\caption_goal53_showcase.py --input .\evidence\goal53\internship-demo-readiness-20261208\new-packaged-run.mp4 --output .\evidence\goal53\internship-demo-readiness-20261208\new-captioned-draft.mp4 --duration 90
```

v12 uses a separate `Demo Taxi Follow` presentation preset, keeping the complete aircraft, taxiway centerline, runway, and apron in frame. This is a clear taxi-composition improvement over v11. Direct review still finds large unfinished turf areas, sparse airport dressing, stylized distant trees, flat pavement, and low-detail GSE framing. The captioned edit runs the complete 90-second packaged session, through both logged departures. Nine runtime telemetry samples ranged from 59.7â€“88.9 approximate FPS with zero app-sampled frames over 500 ms and a maximum reported frame delta of 0.400 s. This 36Ã— demo sample does not replace the fixed-view suite. Prior warmed reference-view gates passed, while the separate cold-launch suite measured seven views at 21.7â€“34.5 FPS and stalled during the eighth D3D12 startup. The visual and cold-start reliability gates remain open; this is an engineering draft, not CEO-ready footage.

### Latest package review â€” v20

The 90-second v20 full and captioned packaged-runtime captures now use the lower/closer `Demo Taxi Follow` preset. The aircraft framing is improved, and runtime logs show both departures and the baggage backup reassignment with no sampled frame over 500 ms. See the linked v20 capture, frames, and assessment in the [Goal 53 report](goal53-asset-first-production-visuals.md). Direct screenshot review still finds sparse outdoor scenery, unfinished turf, broad empty apron pavement, and low overall airport density. The demo is an engineering draft, not yet presentation-ready for an employer.
