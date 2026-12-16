# RampLab Airside Sim

RampLab is an airport ground-operations simulation built around a deterministic C++23 engine and an Unreal Engine presentation viewer. The simulator owns aircraft and vehicle state, routes, service assignments, resource contention, and disruption recovery. Unreal presents simulator snapshots and events; it does not make operational decisions or author vehicle movement.

> **Goal 53 is active and RampLab is not yet ready for an employer presentation.** The strongest current demo proves the simulator story, but the packaged airport still looks sparse and unfinished at wide scale. All original visual, runtime, safety, and performance acceptance thresholds remain in force.

## Packaged-runtime evidence

These images and the video come from the actual Unreal packaged runtime. The 81-second review cut communicates taxiing, baggage service, a cart outage, simulator-driven backup reassignment, recovery, and departures. It remains an engineering draft, not the final employer-ready film: the airport-wide visual gate remains failed.

| Airport and taxi | Baggage disruption and recovery |
| --- | --- |
| ![Packaged Shipping runtime: synthetic airport and aircraft taxi view](evidence/goal53/internship-demo-readiness-20261215/v188-shipping-live-demo/first-frame.png) | ![Contact sheet from the 90-second packaged-runtime simulator story](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-contact.jpg) |

[Watch the latest 81-second scored review cut](artifacts/goal53-demo-readiness-20261215/v212-original-score-review-draft.mp4) · [v212 source/score assessment](artifacts/goal53-demo-readiness-20261215/v212-original-score-review-draft.json) · [v210 visual contact sheet](evidence/goal53/internship-demo-readiness-20261215/v210-paced-review-contact.jpg) · [v188 Shipping startup assessment](evidence/goal53/internship-demo-readiness-20261215/v188-shipping-live-demo/assessment.json)

The [v210 81-second source cut](artifacts/goal53-demo-readiness-20261215/v210-pacings-improved-review-draft.mp4) removes a weak nine-second opening, retimes the captions, and preserves actual packaged-runtime footage of the logged baggage-cart outage, backup reassignment, and three departures. The new [v212 scored review cut](artifacts/goal53-demo-readiness-20261215/v212-original-score-review-draft.mp4) adds an original offline-synthesized ambient score; a decoded-frame hash check confirms all 2,426 video frames match v210 exactly. Audio decoding and level measurement pass, but the score still needs editorial listening. The [v210 visual assessment](evidence/goal53/internship-demo-readiness-20261215/v210-paced-review-assessment.json) remains controlling: airport-wide scenery is sparse, so neither cut is an employer-ready film.

The latest unchanged 12-view fixed suite is v209. Its 1920×1200 packaged captures measured 59.7–86.9 FPS over 62 telemetry samples, with zero recorded samples over 500 ms; a separate 35.59-second warmed Overview measured 71.1–72.9 FPS, also with zero recorded samples over 500 ms. The [v209 index](evidence/goal53/runtime/v209-stand-markings-full-suite-index.json), [contact sheet](evidence/goal53/internship-demo-readiness-20261215/v209-full-suite-contact.jpg), and [assessment](evidence/goal53/internship-demo-readiness-20261215/v209-full-suite-assessment.json) bind the captures to source `6f99b118` and the unchanged scenario. The package inherited the worktree-modified `DefaultEngine.ini`, whose contents were not committed. The Overview still shows a large empty apron and flat turf; recognizable close-range GSE does not meet the production-quality airport-wide bar. The visual gate therefore remains failed.

### Current gate review (v209)

| Gate | Result |
|---|---|
| 12-view packaged runtime, 1920×1200 | PASS |
| Fixed-view FPS >=45 | PASS on this host: 59.7–86.9 FPS across 62 samples |
| Warmed Overview FPS >=45 | PASS: 71.1–72.9 FPS over 35.59 seconds |
| Recorded frame samples >500 ms | PASS: zero across fixed and warmed captures |
| Airport realism and three portfolio-quality views | FAIL: apron is sparse, terrain flat, airport dressing low density |
| 90-second packaged story with simulator disruption/recovery | Review draft exists; not employer-ready |
| Full live walkthrough rehearsal | INCOMPLETE |

The [full v209 evidence index](evidence/goal53/runtime/v209-stand-markings-full-suite-index.json), [contact sheet](evidence/goal53/internship-demo-readiness-20261215/v209-full-suite-contact.jpg), and [assessment](evidence/goal53/internship-demo-readiness-20261215/v209-full-suite-assessment.json) preserve the current pass/fail boundary. These performance results used the recorded package, which inherited the local worktree `DefaultEngine.ini` modification; no clean tracked-config claim is made. Goal 53 remains active because visual quality, final video, and presenter rehearsal gates are not met.

## What the demo exercises

The synthetic `RampLab Demo Airport` scenario exercises aircraft arrival and taxi, ground-service dispatch, baggage handling, turnarounds, a baggage-cart outage, backup resource reassignment, and departures. A repeat-run CLI record preserves the deterministic event digest and recovery result. The Release simulator regression was rerun on 2026-12-16: 232/232 passed, including deterministic and safety coverage ([result](evidence/goal53/runtime/v192-simulator-regression.json)). The current scenario has measurable delays; present it as an engine and disruption-recovery demonstration, not as an optimized airline-operation result.

| Active synthetic airport overview | Fuel service pairing |
| --- | --- |
| ![Latest packaged airport overview; the apron remains sparse](evidence/goal53/after/v209-stand-markings-full-suite-airport-overview.png) | ![Packaged v209 view of aircraft service and simulator-assigned ground equipment](evidence/goal53/after/v209-stand-markings-full-suite-gse-fuel-truck-active.png) |

[v209 12-view capture index](evidence/goal53/runtime/v209-stand-markings-full-suite-index.json) · [v209 contact sheet](evidence/goal53/internship-demo-readiness-20261215/v209-full-suite-contact.jpg) · [v191 video review contact sheet](evidence/goal53/internship-demo-readiness-20261216/v191-review-contact.jpg)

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
- **Live walkthrough: startup verified; full presenter rehearsal incomplete.** v211 Shipping launched and advanced the packaged scenario, but Windows Security displayed a firewall prompt even with `-NoNetworking`; it was left untouched. See the [v211 assessment](evidence/goal53/internship-demo-readiness-20261216/v211-shipping-firewall-recheck/assessment.json). Interactive camera switching remains unverified.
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
