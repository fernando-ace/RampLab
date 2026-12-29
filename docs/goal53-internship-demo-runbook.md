# Goal 53 internship demonstration runbook

## Current a52 live presenter

The launcher prefers a52. The compact dock offers Hero, Baggage, Taxi,
Overview, Auto, Play/Pause, 10x and 1x. The [foreground interaction rehearsal](../evidence/goal53/presenter-a52/rehearsal.json)
and [dock contact sheet](../evidence/goal53/presenter-a52/dock-contact.jpg)
show the camera hold, director resume and play/pause clicks on the packaged
viewer. The recorder requires the calibrated Windows client size.

The 75-second v1103 film uses a49 footage. The a52 viewer adds the dock and
apron drainage. Verify the preflight's separate film and presenter build
matches before a live demonstration. Full-speed listening and the airport-wide
visual gate remain open.

## Current a49 presentation candidate

The launcher prefers a49. The [full packaged suite](../evidence/goal53/runtime/v1093-dolly-full-index.json) records fixed and warmed performance. The [75-second film](../evidence/goal53/ramplab-internship-v1103-review.mp4) uses a49 footage and eased cinematic camera moves. Its [technical audit](../evidence/goal53/runtime/v1103-film-audit.json) and [live rehearsal](../evidence/goal53/runtime/v1097-live-rehearsal.json) record the measured results. Full-speed subjective listening and live camera interaction remain unverified.

## Previous a48 presentation candidate

The previous candidate used a48. The [full packaged suite](../evidence/goal53/runtime/v1085-spaced-full-index.json) records fixed and warmed performance. The [75-second film](../evidence/goal53/ramplab-internship-v1091-review.mp4) uses a48 footage. Its [technical audit](../evidence/goal53/runtime/v1091-film-audit.json) and [live rehearsal](../evidence/goal53/runtime/v1089-live-rehearsal.json) record the measured results. Full-speed subjective listening and live camera interaction remain unverified.

## Previous a46 presentation candidate

The launcher prefers the a46 Shipping build. The [fixed-view suite](../evidence/goal53/runtime/v1076-gable-full-index.json) records packaged performance samples. The [75-second film](../evidence/goal53/ramplab-internship-v1081-review.mp4) uses a46 packaged footage and an event-derived recovery recap. The [technical audit](../evidence/goal53/runtime/v1081-film-audit.json) records video and audio measurements. The [live rehearsal](../evidence/goal53/runtime/v1082-live-rehearsal.json) completed the scenario. Full-speed subjective listening and live camera interaction remain unverified.

## Previous a45 presentation candidate

The a45 Shipping build was the previous candidate. The [fixed-view suite](../evidence/goal53/runtime/v1067-mro-full-index.json) records the packaged performance samples. The [75-second film](../evidence/goal53/ramplab-internship-v1072-review.mp4) uses packaged footage and an event-derived recovery recap. Its [technical audit](../evidence/goal53/runtime/v1072-film-audit.json) records video and audio measurements. Full-speed subjective listening and live camera interaction remain unverified.

## Previous a41 live presentation

The launcher prefers a41. The [Shipping suite](../evidence/goal53/runtime/v1052-hud-shipping-index.json) covers the fixed views and warmed Overview. The [live recovery frame](../evidence/goal53/after/v1049-live-recovery-hud.png) and [review receipt](../evidence/goal53/runtime/v1053-live-hud-review.json) show the larger event panel.

The [v1046 rehearsal](../evidence/goal53/runtime/v1046-live-rehearsal.json)
completed two turnarounds with one reassignment, zero collisions and zero
unresolved requests. Use the default 10x speed for the live presentation.
Manual camera controls and subjective audio remain unverified.

The [v1048 film](../evidence/goal53/ramplab-internship-v1048-review.mp4) adds a larger [recorded recovery recap](../evidence/goal53/runtime/v1048-recovery-recap.json). Its [technical audit](../evidence/goal53/runtime/v1048-film-technical-audit.json) records the output hash and audio measurements. The underlying cut is the [v1045 film](../evidence/goal53/ramplab-internship-v1045-review.mp4) and uses the a40 Shipping build. The [contact sheet](../evidence/goal53/v1045-presentation-contact.jpg),
[edit receipt](../evidence/goal53/ramplab-internship-v1045-review.json) and
[technical audit](../evidence/goal53/runtime/v1045-film-audit.json) document the cut.

Rebuild from the recorded local captures with

~~~powershell
python tools/goal53/build_goal53_internship_presentation.py --body-source evidence/goal53/runtime/v1043-film-body-captures.json --establishing-source evidence/goal53/runtime/v1043-establishing-source.json --recovery-source evidence/goal53/runtime/v1044-recovery-source.json --output artifacts/NEW-presentation.mp4
~~~

## Current candidate rehearsal

The launcher prefers the a26 Shipping package. The
[v1032 rehearsal](../evidence/goal53/runtime/v1032-live-rehearsal.json)
completed two turnarounds, one reassignment and zero collisions or unresolved
requests at 36x in a window. Manual camera interaction and subjective audio
remain unverified. Use 10x for the presentation.

The [v1031 film](../evidence/goal53/ramplab-internship-v1031-review.mp4)
uses the a26 build across separately recorded cinematic and live recovery runs.
The [edit receipt](../evidence/goal53/ramplab-internship-v1031-review.json),
[contact sheet](../evidence/goal53/v1031-presentation-contact.jpg) and
[audit](../evidence/goal53/runtime/v1031-film-audit.json) document the cut.
The contact sheet shows clearer pavement differentiation and a readable
recovery monitor. Broad apron areas remain sparse.

Rebuild from local source captures with

~~~powershell
python tools/goal53/build_goal53_internship_presentation.py --body-source evidence/goal53/runtime/v1030-film-body-captures.json --establishing-source evidence/goal53/runtime/v1030-establishing-source.json --recovery-source evidence/goal53/runtime/v1030-recovery-source.json --output artifacts/NEW-presentation.mp4
~~~

## Previous v1002 build rehearsal

The launcher now prefers the v1002 Shipping build used by the v1006 recovery
capture. Preflight reports whether the selected executable matches that capture.
The [v1016 rehearsal](../evidence/goal53/runtime/v1016-live-rehearsal.json)
launched the windowed viewer and completed both turnarounds at 36x playback
with one reassignment, zero collisions and zero unresolved requests. The
[first frame](../evidence/goal53/after/v1016-live-first-frame.png) and
[completion trace](../evidence/goal53/runtime/v1016-live-presenter-trace.json)
are recorded. Physical camera controls and subjective audio remain unverified.
Use the default 10x playback for the live presentation.

## Presentation preflight

From the repository root, run the following before presenting.

```powershell
python tools/goal53/preflight_goal53_presentation.py
.\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
```

The preflight resolves the same package as the launcher, hashes the selected
binary and scenario, and verifies the fallback film against its edit receipt.
Use `--executable PATH` to check a specific package and pass the same path to
the launcher with `-Executable`. A successful preflight verifies files only.
Rehearse camera controls and recovery on the presentation machine and play
the film with sound before sign-off.

## Optional concentrated arrival bank

The separate `internship_airside_activity.yaml` workload schedules five arrivals
300 seconds apart using the unchanged synthetic airport and fleet. At 2550
seconds all five gates are occupied. Two seed-42 runs completed five
turnarounds with one reassignment, zero collisions and identical event logs.
The [packaged comparison](../evidence/goal53/runtime/v1015-activity-assessment.json)
shows only a modest overview improvement. Keep the rehearsed live scenario for
the main presentation and use this workload for an optional traffic discussion.

Check the scenario with
```powershell
python tools/goal53/generate_internship_airside_activity.py --check
build/Release/airside_cli.exe --scenario scenarios/internship_airside_activity.yaml --seed 42 --quiet
```

The presenter launcher accepts `-Scenario .\scenarios\internship_airside_activity.yaml`
for an optional live run. Its camera and recovery timing differ from the rehearsed
default, so use the default for the scripted presentation.

## v1018 current-build presentation

The [75-second film](../evidence/goal53/ramplab-internship-v1018-review.mp4)
uses the same v1002 Shipping executable for all chapters. Cinematic and live
recovery runs use different scenarios. The [body capture plan](../evidence/goal53/runtime/v1017-film-body-captures.json)
and [edit receipt](../evidence/goal53/ramplab-internship-v1018-review.json)
record source hashes. The [technical audit](../evidence/goal53/runtime/v1018-film-audit.json)
reports no black intervals of 0.3 seconds or longer. The contact sheet still
shows sparse wide apron areas. Subjective listening remains unverified.

Rebuild from the recorded local captures using

```powershell
python tools/goal53/build_goal53_internship_presentation.py --body-source evidence/goal53/runtime/v1017-film-body-captures.json --establishing-source evidence/goal53/runtime/v1005-establishing-source.json --recovery-source evidence/goal53/runtime/v1005-recovery-source.json --output artifacts/NEW-presentation.mp4
```

The source videos and Shipping package are local artifacts. Recreate missing
captures with the capture script and the recorded scenarios before rebuilding.

## v1006 boarding and recovery review

The [75-second film](../evidence/goal53/ramplab-internship-v1006-review.mp4)
opens with the corrected terminal boarding junctions from the current Shipping
build. The recovery chapter uses that build's live simulator monitor.
The [edit receipt](../evidence/goal53/ramplab-internship-v1006-review.json),
[panorama receipt](../evidence/goal53/runtime/v1005-establishing-source.json),
[recovery receipt](../evidence/goal53/runtime/v1005-recovery-source.json),
[contact sheet](../evidence/goal53/v1006-presentation-contact.jpg) and
[technical audit](../evidence/goal53/runtime/v1006-film-technical-audit.json)
identify the evidence. Other shots use earlier separately recorded builds.
The contact sheet shows clearer terminal connections and recovery context.
Broad apron areas remain sparse. Subjective audio and full-speed presentation
sign-off remain unverified.

Rebuild with the recorded local source captures using
```powershell
python tools/goal53/build_goal53_internship_presentation.py --establishing-source evidence/goal53/runtime/v1005-establishing-source.json --recovery-source evidence/goal53/runtime/v1005-recovery-source.json --output artifacts/NEW-presentation.mp4
```

## v994 daylight recovery presentation

The [75-second review film](../evidence/goal53/ramplab-internship-v994-review.mp4)
replaces the dark recovery close-up with a continuous, sunlit aircraft-context
view. Its live monitor reads the simulator events from the packaged
[instrumented capture](../evidence/goal53/runtime/v993-recovery-context-source.json).
The [edit receipt](../evidence/goal53/ramplab-internship-v994-review.json),
[contact sheet](../evidence/goal53/v994-presentation-contact.jpg) and
[technical audit](../evidence/goal53/runtime/v994-film-technical-audit.json)
record the source and format. The wider view improves aircraft context and
monitor legibility, but makes the cart smaller. Separate deterministic runs
supply the other shots. Subjective audio and full-speed presentation sign-off
remain unverified.

Rebuild with the recorded local sources using
```powershell
python tools/goal53/build_goal53_internship_presentation.py --recovery-source evidence/goal53/runtime/v993-recovery-context-source.json --output artifacts/NEW-presentation.mp4
```

## v991 presentation review

The [75-second review film](../evidence/goal53/ramplab-internship-v991-review.mp4)
uses the live recovery monitor and moving baggage train for the disruption
chapter. The [edit receipt](../evidence/goal53/ramplab-internship-v991-review.json)
and [source receipt](../evidence/goal53/runtime/v989-recovery-source.json)
identify the separate packaged runs. The
[contact sheet](../evidence/goal53/v991-presentation-contact.jpg) shows the
framing. The [technical audit](../evidence/goal53/runtime/v991-film-technical-audit.json)
records no black intervals of 0.3 seconds or longer. Subjective listening
remains unverified. The baggage court is heavily shaded in the close shot.

Rebuild using the local v954 source recordings and the archived recovery clip.

```powershell
python tools/goal53/build_goal53_internship_presentation.py --recovery-source evidence/goal53/runtime/v989-recovery-source.json --output artifacts/NEW-presentation.mp4
```

## Latest presentation review

The [v967 film](../evidence/goal53/ramplab-internship-v967-review.mp4)
runs 75 seconds. Its [edit receipt](../evidence/goal53/ramplab-internship-v967-review.json)
identifies the packaged source footage and local narration. The
[contact sheet](../evidence/goal53/v967-presentation-review-contact.jpg)
shows the revised chapter titles and timestamped recovery recap.
The [technical audit](../evidence/goal53/runtime/v967-film-technical-audit.json)
measures -17.93 LUFS and -2.63 dBTP with no black intervals of 0.3 seconds
or longer. Listening sign-off remains unverified. The film combines
separate deterministic Shipping runs, and the equipment yard is static.

Rebuild with the local v953 source shots referenced by the v954 provenance
manifest. These source recordings must be present locally and match their
recorded hashes. The build uses Windows speech synthesis and local FFmpeg.

```powershell
python tools/goal53/build_goal53_internship_presentation.py --output artifacts/NEW-presentation.mp4
```

## Earlier v954 film

The [v954 current demonstration draft](../evidence/goal53/ramplab-internship-v954-current.mp4)
runs 75.08 seconds. The [shot and edit provenance](../evidence/goal53/runtime/v954-film-provenance.json)
and [contact sheet](../evidence/goal53/v954-film-review-contact.jpg) identify
12 separately recorded Shipping shots at normal simulation speed. The
[technical audit](../evidence/goal53/runtime/v954-film-technical-audit.json)
records the audio and video measurements. Audible listening remains unverified.
Keep the film available as a fallback.

## v979 live rehearsal

The [first frame](../evidence/goal53/after/v979-live-first-frame.png) and
[simulator trace](../evidence/goal53/runtime/v979-live-presenter-trace.json)
record the v976 Shipping overlay launched through the windowed presenter.
The trace verifier passed with two completed turnarounds, one reassignment,
zero collisions and zero unresolved requests. The viewer was closed after
the rehearsal. Interactive camera control and subjective audio sign-off
remain unverified.

## Recovery monitor

The launcher prefers the local v984 Shipping overlay when present. The
[disruption](../evidence/goal53/after/v985-recovery-monitor-disruption.png)
and [readiness](../evidence/goal53/after/v985-recovery-monitor-ready.png)
captures show the revised event monitor in the packaged viewer. The monitor
reports the outage, backup assignment and readiness from simulator events.
The [capture receipt](../evidence/goal53/runtime/v985-recovery-monitor-index.json)
records the binary and scenario hashes. The v951 package remains a fallback
when the overlay is unavailable.

The live launcher enables the baggage-detail camera by default. The
[detail capture](../evidence/goal53/after/v987-baggage-detail-disruption.png)
shows the assigned train and recovery monitor. Use `-BaggageDetail:$false`
to return to the wider baggage framing. The detail view can be dark when
the train passes through the baggage court's shade.

## Latest live rehearsal

The [v961 first frame](../evidence/goal53/after/v961-live-first-frame.png)
and [presenter trace](../evidence/goal53/runtime/v961-live-presenter-trace.json)
record the v951 Shipping build at the default 10× speed. Two turnarounds
completed with one reassignment, zero collisions and zero unresolved requests.
The launcher prefers the v951 local package when available. Build it with
the packaging command below if it is absent. Manual presentation sign-off
remains open.

## Earlier v941 rehearsal

The [packaged opening](../evidence/goal53/after/v941-live-first-frame.png)
and [presenter trace](../evidence/goal53/runtime/v941-live-presenter-trace.json)
verify the resident-livery Shipping build at 10×.

## Earlier v925 rehearsal

The [packaged opening](../evidence/goal53/after/v925-live-first-frame.png)
and [presenter trace](../evidence/goal53/runtime/v925-live-presenter-trace.json)
record a windowed launch of the v915 Shipping build at 10×. Both turnarounds
completed, with one backup reassignment, zero collisions and zero unresolved
requests. The viewer was closed after the rehearsal. This verifies launch
and replay on the test host. Final presentation sign-off remains open.

## Earlier packaged rehearsal

The [v904 opening](../evidence/goal53/after/v904-live-first-frame.png) and
[live trace](../evidence/goal53/runtime/v904-live-presenter-trace.json)
show the windowed launcher starting successfully and completing two
turnarounds with one reassignment, zero collisions and zero unresolved
requests. The launcher selected the local v900 Shipping overlay. The
[original fixed suite](../evidence/goal53/runtime/v903-cockpit-shipping-reference-index.json)
passed the performance gates. Interactive camera rehearsal and any host
security prompts should be checked on the presentation machine. The visual
acceptance gate remains open.


## Build the current package

From the repository root with Unreal Engine 5.8 installed, choose new output
directories. The launcher accepts an explicit `-Executable` path if you use
another directory.

```powershell
.\tools\goal53\package_goal53_presenter.ps1 -ArchiveDirectory artifacts/goal53-frontage-v951 -CookDirectory artifacts/c951
```

## Present the demo

1. Open the [75-second narrated review film](../evidence/goal53/ramplab-internship-v954-current.mp4) as a fallback. Its captions describe the recorded showcase scenario.
2. Launch the local Shipping viewer from the repository root using the command below. The launcher waits for a rendered first frame.
3. Explain the synthetic airport and the C++23 snapshot boundary. The live scenario records a primary baggage-cart outage at 90 simulated seconds and a backup reassignment. At 10× speed this occurs about nine seconds after simulation start. The [event trace](../evidence/goal53/runtime/v568-live-events.jsonl) records the sequence.
4. The lower-left event panel retains the reported outage, backup assignment and departure readiness. Follow the service and taxi cameras. The live scenario completes two turnarounds in 1,770 simulated seconds. Close the viewer after the demonstration.

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
```

The launcher selects `artifacts/goal53-frontage-v951` first, then the resident swept-tail package and `artifacts/goal53-live-demo-package`, then the local v879, v876, v873, v870, v861, v860, v857 and earlier Shipping packages. The default scenario is `internship_live_demo.yaml` at 10×. Use `-PlaybackSpeed 36` for a shorter run. Use `-FixedCamera 'CEO Apron Panorama'` for the terminal and adjacent stands. Use `-FixedCamera 'Demo Baggage Follow'` only for a fixed service-camera inspection. The [v873 Shipping reference suite](../evidence/goal53/runtime/v873-shipping-reference-index.json) records fixed-view and warmed performance. The [v873 first frame](../evidence/goal53/after/v873-live-first-frame.png) opens on a simulator aircraft. The [v838 interactive assessment](../evidence/goal53/runtime/v839-presenter-assessment.json) records the scroll and camera-control rehearsal. An earlier interactive test displayed a firewall prompt; no permission was granted or firewall setting changed. The [v822 Shipping launch](../evidence/goal53/runtime/v822-notraceserver-launch-assessment.json) produced a first frame and completed the replay. The launcher passes `-NoTraceServer` to avoid launching the external Unreal trace server. This flag did not establish a fix for the prompt. The prompt's origin remains unconfirmed. Keep the film available as a fallback.

For the five-aircraft cinematic workload, launch with `-Scenario .\scenarios\internship_cinematic_showcase.yaml -PlaybackSpeed 20`. The [Shipping trace](../evidence/goal53/runtime/v770-cinematic-shipping-live-trace.json) verifies five completed turnarounds and one reassignment. At 20×, the 4,687-second fixture takes about 3 minutes 54 seconds after startup. Use the shorter default for a live explanation. The [film contact sheet](../evidence/goal53/v881-film-review-contact.jpg) shows the edited coverage. The film mixes separate packaged runs of the same five-aircraft fixture and remains a review draft. The context insert frames the assigned baggage train and aircraft from the terminal side.

## Presenter cues for the short recovery run

At the default 10× playback rate, these are approximate times after simulation
start. Watch the simulator event panel for the actual transitions. The
[v822 Shipping trace](../evidence/goal53/runtime/v822-notraceserver-live-trace.json)
records the authoritative timestamps.

| Approximate time | What to show |
| --- | --- |
| Start | Explain the synthetic airport and the C++23 snapshot boundary. |
| 9 s | The primary baggage cart becomes unavailable and the backup receives the task at simulation second 90. |
| 24 s | The backup completes task 3 at simulation second 243. |
| 65 s | AX101 becomes ready for departure at simulation second 652. |
| 94 s | AX101 departs at simulation second 936. |
| 121–177 s | AR401 becomes ready and departs at simulation seconds 1211 and 1770. |

Use the automatic director for the first rehearsal. The `-PlaybackSpeed 36`
option shortens the replay to roughly 49 seconds. Keep the narrated review
available as a fallback. Windows displayed a firewall prompt during inspection,
so verify the presentation machine before an in-person session. No firewall
permission is required by the documented workflow.

## Build the viewer

The build requires Unreal Engine 5.8 and the Visual Studio C++ toolchain. Restore the pinned public CesiumForUnreal source if absent. The synthetic scenario needs no ion account. Choose new output directories for each build.

```powershell
.\tools\goal53\restore_cesium_for_unreal.ps1
python tools\goal53\generate_internship_live_demo_scenario.py --check
.\tools\goal53\package_goal53_presenter.ps1 -ArchiveDirectory 'artifacts/goal53-presenter-shipping-local' -CookDirectory 'artifacts/c53-local'
.\tools\goal53\launch_goal53_live_demo.ps1 -Executable '.\artifacts\goal53-presenter-shipping-local\Windows\RampLabViewer.exe' -Windowed
```

For a new local package, run `./tools/goal53/package_goal53_presenter.ps1 -ArchiveDirectory ./artifacts/goal53-live-demo-package -CookDirectory ./artifacts/c53` from the repository root. Both output directories must be new. Use `-ResolveOnly` to print the selected executable without launching. The [launcher resolution test](../tools/goal53/test_goal53_launcher_resolution.py) exercises selection and missing-file handling.

The packaging script uses a short filesystem cook path and stages a Shipping package. The clean cook and stage were verified with v542. The historical local v807 package includes the cinematic director, warm-light presentation profile and maintenance court. The launcher default expects that local package; use the explicit path above for a fresh build. The cook directory must be new. Unreal may use its local derived-data cache. For performance evidence, build a Development package and run the original fixed-view and warmed-Overview suite. Video readback and encoding affect runtime performance.

## Rebuild the review film

The [v561 edit record](../evidence/goal53/runtime/v572-review.json) records source hashes and shot intervals. The source recordings remain local under artifacts. The score is synthesized locally and the video frames are stream-copied. Install the free local video tooling described in tools/goal53/record_goal53_video_requirements.txt. Choose new output paths for each run.

After building a Development package, capture the showcase and two detail views with tools/goal53/stream_goal53_packaged_viewport.py. The v558-v560 and v571 capture records in evidence/goal53/runtime record the exact speeds, start times and camera options. The following commands reproduce the edit from those local captures.

```powershell
$media = 'artifacts/goal53-demo-readiness-v558'
python tools/goal53/assemble_goal53_showcase.py --timeline v570 --input "$media/v558-showcase.mp4" --baggage-input "$media/v559-baggage.mp4" --taxi-input "$media/v560-taxi.mp4" --baggage-detail-input "$media/v559-baggage.mp4" --equipment-input "$media/v571-loader-detail.mp4" --output "$media/rebuilt-review.mp4"
python tools/goal53/add_goal53_original_score.py --input "$media/rebuilt-review.mp4" --output "$media/rebuilt-scored.mp4" --duration 75
```

## Evidence and limitations

The [v563 repeat suite](../evidence/goal53/runtime/v563-camera-orbit-repeat-index.json) passed the fixed and warmed performance thresholds on the test host. The [v567 C++ regression](../evidence/goal53/runtime/v567-ctest.log) passed 232/232. The [Shipping provenance](../evidence/goal53/runtime/v569-build-and-live-provenance.json) binds the package, frame, capture and event evidence. Visual sign-off and manual controls remain open.

The C++23 simulator owns scenario time, route plans, assignments, disruptions and recovery. Unreal renders snapshots and selects camera compositions. Static dressing has no operational authority. KAUO remains `DATA_BLOCKED`. The synthetic scene has no certified operational status.

## Historical build notes

Older package paths and assessments below are retained for evidence history.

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

## Current film evidence

The [v586 review film](../evidence/goal53/ramplab-internship-v633-review.mp4) combines separate packaged runs at accelerated simulation speeds. The [edit record](../evidence/goal53/runtime/v589-review.json) records the shot intervals and hashes. The event panel shows timestamped simulator history. The film remains a review draft pending visual and listening sign-off.

## Current film rebuild and camera options

The [v702 review film](../evidence/goal53/ramplab-internship-v729-review.mp4) combines the terminal-context shot, front-quarter baggage view and recorded event inset. Use the [edit record](../evidence/goal53/runtime/v700-context-film-edit.json) to identify each local source capture. The rebuild checks their hashes before rendering.

```powershell
python tools/goal53/rebuild_goal53_internship_film.py --check
python tools/goal53/rebuild_goal53_internship_film.py --output-directory artifacts/goal53-film-rebuild
.	ools\goal53\launch_goal53_live_demo.ps1 -Windowed -FixedCamera 'Demo Service Context'
```

Use a new, empty output directory. The context camera emphasizes the airport frontage. Use `Demo Service Follow` for the front-quarter equipment view. Omit `-FixedCamera` for the automatic live presentation sequence.

## Verify a live run

The launcher returns a process ID and a `PresenterTrace` path. The Shipping viewer writes this receipt when the scenario finishes. Keep the viewer open until it appears. Verify the path returned by the launcher using the command below.

```powershell
$demo = .\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
# After the simulation finishes
python tools/goal53/verify_goal53_presenter_trace.py $demo.PresenterTrace
```

The receipt checks completed turnarounds, the matching outage and reassignment, departure events, collisions and unresolved requests. [v707](../evidence/goal53/runtime/v707-live-presenter-trace.json) passed on the test host. Shipping may omit Unreal's runtime log. Manual camera and control rehearsal remains open.

## Warm-light film and live evidence

The [75-second review film](../evidence/goal53/ramplab-internship-v729-review.mp4) uses actual packaged Shipping footage from separate accelerated runs. Its event inset is an edit of recorded C++ events. The [source manifest](../evidence/goal53/runtime/v728-warm-film-sources.json) and [film record](../evidence/goal53/ramplab-internship-v729-review.json) bind the capture and output hashes. Wide views still show sparse terrain and apron space. The [v723 live receipt](../evidence/goal53/runtime/v723-warm-presenter-trace.json) verifies recovery and two turnarounds. Manual interaction remains unverified.

Rebuild from the locally captured source files with the free video tooling described in the capture requirements. Use a new output directory.

```powershell
python tools/goal53/rebuild_goal53_warm_film.py --sources evidence/goal53/runtime/v728-warm-film-sources.json --output-directory artifacts/NEW
```

Use `-Daylight` for the reference lighting profile. The default launcher uses warm lighting. If the local v722 package is absent, build a new package as above and pass its executable with `-Executable`.

## Cargo court and latest rehearsal

The [v743 Shipping cargo court](../evidence/goal53/after/v743-shipping-cargo-court.png) shows a visual-only freight apron and loading facade. Inspect it with `-FixedCamera 'Demo Cargo Court'`. The [v744 live receipt](../evidence/goal53/runtime/v744-shipping-cargo-live-trace.json) verifies two completed turnarounds and one reassignment without collisions or unresolved requests. [Build and capture provenance](../evidence/goal53/runtime/v744-cargo-provenance.json) records the local package and hashes. Manual control interaction remains unverified.

## Camera control during a live demonstration

Expand **RampLab / Presenter controls** at the upper left. Choose a camera to hold that view through subsequent automatic cuts. Select **Auto Director** to resume the snapshot-aware sequence. Resetting the scenario also clears the hold. The camera state does not alter simulator motion.

The [v748 packaged check](../evidence/goal53/runtime/v748-camera-hold-check.log) exercised hold and resume across a director cut. The [v751 Shipping receipt](../evidence/goal53/runtime/v751-camera-hold-live-trace.json) verifies the live scenario. The [provenance record](../evidence/goal53/runtime/v751-camera-hold-provenance.json) identifies the builds and limitations. Physical mouse interaction remains unverified. Use the review film as a fallback.

## Latest review film

The [v760 film](../evidence/goal53/ramplab-internship-v760-review.mp4) combines the updated Shipping main capture with earlier packaged detail shots. Its [source manifest](../evidence/goal53/runtime/v760-warm-film-sources.json) records hashes. The cut remains a review draft; use it as a fallback if the live run fails.

The presenter panel’s **Staging Court** camera shows parked, non-operational equipment. The [v792 Shipping launch](../evidence/goal53/runtime/v792-court-launch-assessment.json) verified the first frame and completed the short replay with one reassignment and zero collisions. Manual button interaction remains unverified.

## Reproduce the current frontage review cut

Capture the Shipping build into a new local directory. The capture requires
Python 3.11, FFmpeg and the packaged viewer. It launches the actual viewer
separately for each shot. Capture timing can vary between runs.

```powershell
python tools/goal53/capture_goal53_frontage_film.py --executable artifacts/goal53-frontage-shipping-v807/Windows/RampLabViewer.exe --scenario scenarios/internship_cinematic_showcase.yaml --output-directory artifacts/NEW-frontage-film
```

The recorded [v825 manifest](../evidence/goal53/runtime/v825-natural-speed-film-sources.json) enables the side-view recovery edit and uses the normal-speed Shipping captures for the baggage and hero shots. After rebuilding it, add the optional local narration with

```powershell
python tools/goal53/narrate_goal53_review.py --input artifacts/NEW-frontage-rebuild/review.mp4 --output artifacts/NEW-frontage-rebuild/narrated.mp4
```

The recorded [v812 manifest](../evidence/goal53/runtime/v812-frontage-film-sources.json)
binds the source clips and simulator event trace by SHA-256. Source clips and
the packaged executable are local build artifacts. To rebuild from the recorded
sources on the machine that holds them, run

```powershell
python tools/goal53/rebuild_goal53_warm_film.py --sources evidence/goal53/runtime/v819-side-view-film-sources.json --check
python tools/goal53/rebuild_goal53_warm_film.py --sources evidence/goal53/runtime/v819-side-view-film-sources.json --output-directory artifacts/NEW-frontage-rebuild
```

For a newly captured set, add an `events` object with the path and SHA-256 of
the matching simulator event trace to its generated `sources.json` before
rebuilding. The recorded trace is
[evidence/goal53/runtime/v774-cinematic-events.jsonl](../evidence/goal53/runtime/v774-cinematic-events.jsonl).
Review the footage and recovery captions before presenting.

The v825 manifest also references two normal-speed Shipping captures. To
record new versions after building the matching viewer, use

```powershell
$viewer = 'artifacts/goal53-frontage-shipping-v807/Windows/RampLabViewer.exe'
$scenario = 'scenarios/internship_cinematic_showcase.yaml'
python tools/goal53/stream_goal53_packaged_viewport.py --executable $viewer --scenario $scenario --output artifacts/goal53-natural-v824/baggage.mp4 --duration 12 --fps 30 --playback-speed 1 --start-second 1296 --cinematic-light --camera 'Demo Baggage Follow' --baggage-detail --preview
python tools/goal53/stream_goal53_packaged_viewport.py --executable $viewer --scenario $scenario --output artifacts/goal53-natural-v824/hero.mp4 --duration 12 --fps 30 --playback-speed 1 --start-second 1200 --cinematic-light --camera 'CEO Hero' --preview
```

These two v824 captures are also used by the v833 film. The final v833 cut uses normal-speed footage for every shot, including the additional v827 service and taxi captures. Preview resolution is 1536×960 before scaling to 1920×1200.

## Current film rebuild

The [v832 source manifest](../evidence/goal53/runtime/v832-captioned-service-motion-film-sources.json) binds the local Shipping captures and event trace. With those local files available, rebuild the current edit and optional narration using

```powershell
python tools/goal53/rebuild_goal53_warm_film.py --sources evidence/goal53/runtime/v832-captioned-service-motion-film-sources.json --check
python tools/goal53/rebuild_goal53_warm_film.py --sources evidence/goal53/runtime/v832-captioned-service-motion-film-sources.json --output-directory artifacts/NEW-service-motion-edit
python tools/goal53/narrate_goal53_review.py --input artifacts/NEW-service-motion-edit/review.mp4 --output artifacts/NEW-service-motion-edit/narrated.mp4 --service-motion
```

## Current review and recovery rehearsal

The [v847 live trace](../evidence/goal53/runtime/v847-live-presenter-trace.json)
records two completed turnarounds, one reassignment, zero collisions and zero
unresolved requests. The v847 launch produced a first frame. Use the default
scenario for a short explanation and show the timestamped outage and backup
assignment in the event panel. Presenter scrolling and camera hold were
previously rehearsed on v838. A firewall prompt occurred during that earlier
rehearsal and no permission was granted.

The [75-second v859 review](../evidence/goal53/ramplab-internship-v870-narrated.mp4)
uses separate normal-speed packaged runs. The [contact sheet](../evidence/goal53/v870-film-review-contact.jpg)
shows its framing. The narration is locally synthesized and reused from v833;
subjective listening remains unverified. The event inset is a recorded recap
with simulation timestamps. Wide views remain sparse and the film is a review
draft. Rebuild after capturing the source shots with
`python tools/goal53/rebuild_goal53_v847_film.py --output-directory <empty-directory>`.
The script verifies capture hashes before rendering.

## Current packaged rehearsal

The [v857 live trace](../evidence/goal53/runtime/v857-live-presenter-trace.json) records two completed turnarounds, one reassignment and zero collisions or unresolved requests at 36x. The [visual review](../evidence/goal53/v857-shipping-review-contact.jpg) still shows sparse wide views. The film is a review draft. Check the presentation machine for the earlier observed Windows firewall prompt before presenting. No firewall permissions were granted.

## Current narrated film — v905

The [75-second review draft](../evidence/goal53/ramplab-internship-v905-narrated.mp4)
uses twelve normal-speed Shipping recordings. The [capture plan](../evidence/goal53/runtime/v905-film-capture-plan.json)
and [film record](../evidence/goal53/ramplab-internship-v905-narrated.json)
identify the binary, scenario, source hashes and narration. The event panel
summarizes recorded simulator events with their simulation timestamps. The
equipment yard is static scenery. The cut combines separate runs and does not
represent one continuous replay. Audio listening sign-off remains open.

Rebuild with the local v900 Shipping package and free local video tooling.

```powershell
python tools/goal53/build_goal53_cockpit_film.py --launcher artifacts/goal53-cockpit-v900/Windows/RampLabViewer.exe --output-directory artifacts/NEW-cockpit-film
```
