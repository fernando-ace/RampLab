# RampLab

**Deterministic airside operations simulation** · C++23 · Unreal Engine 5

RampLab models aircraft surface movement, ground-service assignments and turnaround recovery at a fictional airport. The Unreal viewer presents the simulator's state through cinematic cameras and a live event panel.

[Watch the 75-second demonstration draft](evidence/goal53/ramplab-internship-v1006-review.mp4) · [Live presenter runbook](docs/goal53-internship-demo-runbook.md) · [Goal 53 evidence and acceptance matrix](docs/goal53-asset-first-production-visuals.md)

![Packaged aircraft service and assigned baggage train](evidence/goal53/after/v955-connected-frontage-reference-active-aircraft-service.png)

## Architecture

```mermaid
flowchart LR
  Scenario[Validated synthetic scenario] --> Simulator[C++23 simulation]
  Safety[Routing and safety validation] --> Simulator
  Simulator --> State[Snapshots and events]
  State --> CLI[CLI and regression tests]
  State --> Adapter[Unreal presentation adapter]
  Adapter --> Viewer[Packaged viewer]
  Dressing[Visual-only airport scenery] --> Viewer
  KAUO[KAUO evidence] -. DATA_BLOCKED .-> Boundary[No inferred operational geometry]
```

The simulator owns routes, assignments, disruption handling and readiness. Unreal renders confirmed snapshots, interpolates between them for presentation and selects camera compositions. Static scenery has no operational authority.

## What the demo shows

- Aircraft taxiing and coordinated ground-service movement, including articulated baggage trains.
- A baggage-cart outage, reassignment to a backup and subsequent turnaround readiness.
- Deterministic replay and inspectable event sequences.
- A synthetic airport with original dressing and attributed supporting assets.

```mermaid
sequenceDiagram
  participant S as C++23 simulator
  participant V as Unreal viewer
  S->>S: Primary baggage cart becomes unavailable
  S->>S: Assign backup to the task
  S-->>V: Publish snapshot and events
  V->>V: Present assigned vehicle and aircraft
  S->>S: Complete remaining turnaround tasks
```

| Airport context | Aircraft and equipment |
| --- | --- |
| ![Packaged airport overview](evidence/goal53/after/v955-connected-frontage-reference-airport-overview.png) | ![Packaged low-angle aircraft](evidence/goal53/after/v955-connected-frontage-reference-low-angle-aircraft.png) |

## Run locally

From the repository root, build and test the simulator.

```powershell
python tools/goal53/generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42
```

For the packaged viewer, follow the [build and presenter instructions](docs/goal53-internship-demo-runbook.md). The launcher selects an available local package. The default scenario is the shorter recovery demonstration.

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
```

For the five-aircraft workload, pass `-Scenario .\scenarios\internship_cinematic_showcase.yaml -PlaybackSpeed 20`. The [recorded five-aircraft trace](evidence/goal53/runtime/v770-cinematic-shipping-live-trace.json) records five completions and one reassignment.

## Verification and limits

- [233/233 C++ tests](evidence/goal53/runtime/v957-ctest.log) passed.
- [Shipping reference suite](evidence/goal53/runtime/v955-connected-frontage-reference-index.json) measured 63.674–91.259 FPS across the 12 fixed views and 67.496–70.329 FPS in warmed Overview. No sampled frames exceeded 500 ms on the test host.
- The [live replay](evidence/goal53/runtime/v961-live-presenter-trace.json) completed two turnarounds with one reassignment, zero collisions and zero unresolved requests.
- [Asset provenance and licenses](tools/goal53/assets/README.md) document the source models and modifications.

**Goal 53 remains active.** The wide apron is still sparse and some surfaces and aircraft details remain simplified. Three portfolio-quality views and final presentation sign-off remain unverified. The film combines separately recorded packaged runs and is a review draft. KAUO remains `DATA_BLOCKED`. The fictional demonstration has no certified operational status.
