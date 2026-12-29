# RampLab

**Deterministic airside operations simulation** · C++23 · Unreal Engine 5

RampLab simulates aircraft surface movement, ground-service assignments and
turnaround recovery at a fictional airport. A packaged Unreal viewer renders
the authoritative C++23 state and exposes the simulator's recovery events.

[Watch the 75-second demonstration draft](evidence/goal53/ramplab-internship-v1048-review.mp4) · [Live presenter runbook](docs/goal53-internship-demo-runbook.md) · [Acceptance matrix](docs/goal53-asset-first-production-visuals.md)

![Packaged aircraft and assigned baggage train](evidence/goal53/after/v1042-queue-full-active-aircraft-service.png)

## Demonstration

The film combines separately recorded, normal-speed packaged runs. It opens
with the synthetic terminal and equipment, follows taxi and turnaround work,
then shows the baggage outage, backup assignment and service completion.
The recovery monitor displays simulator events. The film is a review draft
and uses one Shipping executable across all chapters. It includes locally generated
narration and an original score.

| Airport context | Aircraft and taxi |
| --- | --- |
| ![Packaged airport overview](evidence/goal53/after/v1042-queue-full-airport-overview.png) | ![Packaged cinematic aircraft](evidence/goal53/after/v1042-queue-full-cinematic-hero.png) |

## Architecture

```mermaid
flowchart LR
  Scenario[Validated synthetic scenario] --> Loader[Scenario loader]
  Loader --> Simulator[C++23 discrete-event engine]
  Simulator --> Routing[Surface routing and reservations]
  Simulator --> Tasks[Turnaround and resource allocation]
  Simulator --> Events[Ordered events]
  Simulator --> Snapshots[Read-only snapshots]
  Events --> CLI[CLI and regression evidence]
  Events --> Adapter[Unreal presentation adapter]
  Snapshots --> Adapter
  Adapter --> Viewer[Packaged viewer and recovery monitor]
  Scenery[Visual-only scenery] --> Viewer
```

The engine owns simulation time, route selection, resource assignments,
recovery and readiness. Unreal interpolates snapshots for display and selects
camera views. Static scenery has no operational authority. The
[architecture notes](docs/architecture.md) explain the library boundaries and
[asset provenance](tools/goal53/assets/README.md) records source licenses.

```mermaid
sequenceDiagram
  participant S as C++23 simulator
  participant V as Unreal viewer
  S->>S: Record baggage vehicle outage
  S->>S: Reassign task to backup
  S-->>V: Publish snapshot and events
  V->>V: Display recovery monitor
  S->>S: Complete service tasks
  S-->>V: Publish departure readiness
```

## Run the simulator

From the repository root with CMake and a C++23 toolchain

```powershell
python tools/goal53/generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42
```

## Run the presentation

The [runbook](docs/goal53-internship-demo-runbook.md) covers Unreal Engine 5.8
packaging, package selection and the live workflow. With a local Shipping package

```powershell
python tools/goal53/preflight_goal53_presentation.py
.\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
```

The default live scenario demonstrates the recovery sequence. Close the viewer
window to end the session. Use the film as a fallback. The optional
[concentrated arrival bank](scenarios/internship_airside_activity.yaml)
provides five simultaneous occupied gates in a separate workload.

## Verification

- [233 C++ tests](evidence/goal53/runtime/v1047-ctest.log) passed in the recorded regression.
- The [current Shipping suite](evidence/goal53/runtime/v1042-queue-full-index.json)
  covers 12 original views and warmed Overview at 49.763–65.785 FPS.
  No sampled frame exceeded 500 ms on the test host.
- The [current live rehearsal](evidence/goal53/runtime/v1046-live-rehearsal.json)
  completed two turnarounds with one reassignment, zero collisions and zero
  unresolved requests.
- The [film edit receipt](evidence/goal53/ramplab-internship-v1045-review.json)
  identifies the packaged sources and edited sequences. The [readable recovery recap](evidence/goal53/runtime/v1048-recovery-recap.json) links the later outcome to the simulator trace.

## Scope and limitations

RampLab is a synthetic simulation prototype. It has no certified operational
status. KAUO remains `DATA_BLOCKED` pending authoritative evidence. The wide
apron remains sparse, and the three-view portfolio visual gate and final
presentation sign-off remain open. Physical camera interaction and subjective
audio review remain unverified.
