# RampLab Airside Sim

RampLab is a deterministic C++23 airport ground-operations simulator with an Unreal Engine presentation viewer. It demonstrates aircraft taxiing, ground-service dispatch, baggage handling, turnarounds, and recovery from a baggage-cart outage in a synthetic airport.

> **Goal 53 remains active.** The simulator story and packaged performance are verified on the test host. The airport-wide visual gate and interactive presenter rehearsal remain open. KAUO remains `DATA_BLOCKED`.

## Demonstration

[Watch the 75-second packaged-runtime review film](artifacts/goal53-demo-readiness-20261217/v358-detail-scored-review.mp4) · [Film provenance](artifacts/goal53-demo-readiness-20261217/v358-detail-scored-review.json) · [Demo runbook](docs/goal53-internship-demo-runbook.md)

| Aircraft and service | Ground equipment |
| --- | --- |
| ![Packaged active aircraft service](evidence/goal53/after/v359-baggage-detail-full-active-aircraft-service.png) | ![Packaged ground equipment](evidence/goal53/after/v359-baggage-detail-full-gse-focused.png) |

The 75-second review draft combines v337 packaged footage with a v354 close-follow shot of the simulator-assigned baggage train. Edited shots use 45x playback and 5x taxi and baggage segments. The simulator records a baggage-cart outage, backup assignment and departures. The airport-wide visual gate remains open. The close views have improved, while the wide views still show sparse terrain and large uninterrupted pavement.

[Review the film contact sheet](evidence/goal53/v357-detail-review-contact.jpg) · [View the airport overview](evidence/goal53/after/v359-baggage-detail-full-airport-overview.png)

The [v359 fixed suite](evidence/goal53/runtime/v359-baggage-detail-full-index.json) measured 63.4–84.5 FPS, with warmed Overview at 68.8–71.0 FPS and zero sampled frames over 500 ms. The [simulator regression](evidence/goal53/runtime/v330-simulator-regression.json) passed 232/232. The package inherited a local project configuration recorded by hash in the suite index.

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

- **Visual presentation: FAIL.** Wide views retain broad empty pavement, flat terrain and simplified aircraft.
- **Simulation story: PASS in packaged playback.** The simulator records a cart outage, backup reassignment and three completed departures.
- **Performance: PASS on the test host.** The v249 fixed suite and warmed Overview satisfy the unchanged 45 FPS and 500 ms sample gates.
- **Live workflow: PARTIAL.** The [v252 launch](evidence/goal53/runtime/v252-live-launch-assessment.json) produced a first frame and ran the full accelerated scenario. Manual camera controls and presenter rehearsal remain unverified.
- **KAUO: `DATA_BLOCKED`.** The synthetic airport is separate from evidence-constrained KAUO.
- **Spend: $0.** No purchases or paid services were used.


## Project documentation

- [Goal 53 objective, evidence, and full pass/fail matrix](docs/goal53-asset-first-production-visuals.md)
- [Internship demo runbook](docs/goal53-internship-demo-runbook.md)
- [Packaged-runtime and before/after evidence](evidence/goal53/)
- [Synthetic Demo Airport scenario](scenarios/internship_showcase.yaml)
- [Asset provenance and licensing](tools/goal53/assets/README.md)

RampLab is a development demonstration. It is not a certified operational airport system, live airline-dispatch service, or validated KAUO digital twin.
