# RampLab Airside Sim

RampLab is an airport ground-operations simulation built around a deterministic C++23 engine and an Unreal Engine presentation viewer. The simulator owns aircraft and vehicle state, routes, service assignments, resource contention, and disruption recovery. Unreal presents simulator snapshots and events; it does not make operational decisions or author vehicle movement.

> **Goal 53 is active and RampLab is not yet ready for an employer presentation.** The strongest current demo proves the simulator story, but the packaged airport still looks sparse and unfinished at wide scale. All original visual, runtime, safety, and performance acceptance thresholds remain in force.

## Packaged-runtime evidence

These images and the video come from the actual Unreal packaged runtime. The 90-second video clearly communicates taxiing, baggage service, a cart outage, simulator-driven backup reassignment, recovery, and departures. It is an engineering review cut, not the final employer-ready film: the airport-wide visual gate remains failed.

| Airport and taxi | Baggage disruption and recovery |
| --- | --- |
| ![Packaged Shipping runtime: synthetic airport and aircraft taxi view](evidence/goal53/internship-demo-readiness-20261215/v188-shipping-live-demo/first-frame.png) | ![Contact sheet from the 90-second packaged-runtime simulator story](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-contact.jpg) |

[Watch the 90-second packaged-runtime review cut](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-full-scenario.mp4) · [v173 hash and capture assessment](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-full-scenario.json) · [v188 Shipping startup assessment](evidence/goal53/internship-demo-readiness-20261215/v188-shipping-live-demo/assessment.json)

The latest side-angle camera iteration has a separate [90-second captioned packaged-runtime review draft](evidence/goal53/internship-demo-readiness-20261216/v191-captioned-review-draft.mp4) and [review assessment](evidence/goal53/internship-demo-readiness-20261216/v190-v191-assessment.json). It makes the baggage train easier to see but remains below the visual bar, averages 28.66 captured FPS against the 30 FPS video target, and does not visibly frame the outage/reassignment. It is not the final employer video.

The latest complete fixed-view performance suite is v200. Its 12 actual packaged views measured 55.0–80.6 FPS across 62 samples, with zero sampled frames over 500 ms. A separate 35-second warmed Overview sampled 64.3–67.6 FPS with zero long-frame samples. The [v200 index](evidence/goal53/runtime/v200-full-suite-after-fuel-camera-index.json), [contact sheet](evidence/goal53/internship-demo-readiness-20261216/v200-full-suite-contact.jpg), and [assessment](evidence/goal53/internship-demo-readiness-20261216/v200-performance-and-visual-assessment.json) bind the captures to source `791caee8` and the unchanged scenario. The fuel-service view now frames the complete aircraft and assigned truck during simulator fueling ([packaged screenshot](evidence/goal53/after/v200-full-suite-after-fuel-camera-gse-fuel-truck-active.png)). The Overview still shows sparse airport context and extensive empty apron, so Goal 53 remains incomplete.

## What the demo exercises

The synthetic `RampLab Demo Airport` scenario exercises aircraft arrival and taxi, ground-service dispatch, baggage handling, turnarounds, a baggage-cart outage, backup resource reassignment, and departures. A repeat-run CLI record preserves the deterministic event digest and recovery result. The Release simulator regression was rerun on 2026-12-16: 232/232 passed, including deterministic and safety coverage ([result](evidence/goal53/runtime/v192-simulator-regression.json)). The current scenario has measurable delays; present it as an engine and disruption-recovery demonstration, not as an optimized airline-operation result.

| Active synthetic airport overview | Fuel service pairing |
| --- | --- |
| ![Packaged active overview with three simulator aircraft; the apron remains sparse](evidence/goal53/after/v201-active-overview-1490-v201-active-overview-1490.png) | ![Packaged v200 view of the complete aircraft and simulator-assigned fuel truck](evidence/goal53/after/v200-full-suite-after-fuel-camera-gse-fuel-truck-active.png) |

[v200 12-view capture index](evidence/goal53/runtime/v200-full-suite-after-fuel-camera-index.json) · [v201 active overview capture](evidence/goal53/runtime/v201-active-overview-1490-index.json) · [v200 contact sheet](evidence/goal53/internship-demo-readiness-20261216/v200-full-suite-contact.jpg) · [v191 video review contact sheet](evidence/goal53/internship-demo-readiness-20261216/v191-review-contact.jpg)

## Architecture

```mermaid
flowchart LR
  Scenario[Validated synthetic scenario] --> Engine[Deterministic C++23 simulator]
  Safety[Routing and safety validation] --> Engine
  Engine --> Snapshots[Authoritative snapshots and events]
  Snapshots --> CLI[CLI, replay and regression tools]
  Snapshots --> Adapter[Unreal presentation adapter]
  Adapter --> Runtime[Packaged airport viewer]
  Scenery[Visual-only synthetic scenery] --> Runtime
  KAUO[Evidence-constrained KAUO model] -. separate; DATA_BLOCKED .-> Boundary[No inferred geometry or capability]
```

The simulator runs independently of Unreal. The viewer maps authoritative poses, routes, assignments, and service state to presentation actors. Static scenery has no collision or operational authority. The fictional Demo Airport is not a validated digital twin of KAUO.

## Run the simulator

From the repository root, generate-check the internship fixture, build the Release CLI, run the regression suite, and record an event stream:

```powershell
python tools\goal53\generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

## Launch the packaged demo

The repeatable live workflow and Unreal packaging steps are in the [internship demo runbook](docs/goal53-internship-demo-runbook.md). After restoring the public, pinned CesiumForUnreal dependency and producing a packaged build, launch it with:

```powershell
.\tools\goal53\restore_cesium_for_unreal.ps1
.\tools\goal53\launch_goal53_live_demo.ps1 -Executable .\artifacts\<your-package>\Windows\RampLabViewer.exe
```

The launcher waits until the packaged viewport produces a first frame and leaves the controls available for the presenter. Use the runbook for build targets, expected prerequisites, capture options, camera controls, and current limitations.

## Technical work

- Deterministic C++23 airport operations, routing, resource contention, service turnarounds, and disruption recovery.
- Snapshot-driven Unreal presentation with aircraft, original project-owned GSE, airport structures, PBR surfaces, and camera presets.
- Reproducible synthetic scenarios, CLI event recording, regression tooling, packaged-runtime capture scripts, and a hash-bound evidence trail.
- Publicly licensed supporting assets and source provenance documented in [`tools/goal53/assets/README.md`](tools/goal53/assets/README.md).

## Readiness and scope

- **Visual presentation: FAIL.** Packaged wide views still show flat green terrain, sparse airport dressing, and broad empty pavement. The current control-panel composition and airport density also need further work.
- **Operational story: demonstrated in packaged Development footage.** The disruption and recovery are backed by simulator events; the v188 Shipping check was only a short startup test and did not exercise the full story.
- **Performance: historical sampled PASS, rerun required.** v152 met the 45 FPS and 500 ms sample limits; later visual changes require the unchanged fixed-view and warmed-Overview suite.
- **Live walkthrough: startup verified; full presenter rehearsal incomplete.** v188 opened fullscreen with the synthetic identity visible and no observed Windows Security prompt. Interactive camera switching was not verified in that run.
- **KAUO: `DATA_BLOCKED`.** No authoritative geometry or production capability is claimed.
- **Spend: $0.** No purchases, paid services, or account-term acceptance are part of this work.

Goal 53 is complete only when the original visual and runtime gates pass and the actual packaged airport, polished 60–90 second demonstration, deterministic technical story, performance evidence, and live workflow are compelling and verified. Tests or documentation alone cannot establish readiness.

## Project documentation

- [Goal 53 objective, evidence, and full pass/fail matrix](docs/goal53-asset-first-production-visuals.md)
- [Internship demo runbook](docs/goal53-internship-demo-runbook.md)
- [Packaged-runtime and before/after evidence](evidence/goal53/)
- [Synthetic Demo Airport scenario](scenarios/internship_showcase.yaml)
- [Asset provenance and licensing](tools/goal53/assets/README.md)

RampLab is a development demonstration. It is not a certified operational airport system, live airline-dispatch service, or validated KAUO digital twin.
