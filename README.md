# RampLab Airside Sim

RampLab is an airport ground-operations simulator built around a deterministic C++23 engine, with an Unreal Engine viewer for presenting its state. The simulator owns aircraft and vehicle state, routing, resource contention, service turnarounds, and disruption recovery. Unreal consumes snapshots and events; it does not choose operations or invent movement.

> **Goal 53 is still in progress.** The v108 packaged taxi capture now places the simulator-queued aircraft over a viewer-only collisionless pavement extension; the full airport still reads as sparse at wide scale. The airport-wide visual gate and fixed-view performance gate remain open. The default-RHI 13-view suite measured 37.5–61.9 FPS, with five views below the 45 FPS floor; warmed Overview included two sub-45 samples. The same binary under the D3D11 compatibility switch measured 31.6–68.0 FPS, with three views below 45; warmed Overview passed at 70.4–72.0 FPS. Neither run clears every fixed-view threshold. See the [current pass/fail report](docs/goal53-asset-first-production-visuals.md) for exact gates, runtime hashes, evidence and remaining work.

## Packaged runtime, current state

The following historical images are direct captures from the v97 Win64 packaged runtime. They show earlier close compositions alongside an honest overview of the airport-scale shortcomings.

The latest v108 packaged taxi-follow frame fixes the simulator queue's local pavement alignment. The synthetic airport still needs wider visual work before this is employer-ready.

![Packaged v108 taxi-follow view showing AX101 on the visual-only queue pavement](evidence/goal53/internship-demo-readiness-20261209/v108-packaged-queue-pavement.png)

![Packaged CEO Hero aircraft view](evidence/goal53/after/goal53-v97-ceo-hero-sim2200.png)

![Packaged CEO Establishing view with simulator-backed aircraft, terminal, hangars, and airside service activity](evidence/goal53/after/goal53-v97-showcase-ceo-establishing-sim800-ceo-establishing-profile.png)

This additional establishing capture uses the deterministic internship fixture at simulation second 815, when multiple aircraft and service vehicles are present. It is a stronger employer-demo composition than the empty-start baseline, while the apron density and overall airport visual gate still fail. See its [runtime capture index](evidence/goal53/runtime/goal53-v97-showcase-ceo-establishing-sim800-capture-index.json).

![Packaged GSE yard with baggage trains, pushback tug, service equipment and fencing](evidence/goal53/after/goal53-v97-ceo-hero-fixed-20261209-gse-focused.png)

![Packaged airport overview; airport-wide composition remains sparse](evidence/goal53/after/goal53-v97-ceo-hero-fixed-20261209-airport-overview.png)

The [default-RHI fixed-view suite](evidence/goal53/runtime/goal53-v97-ceo-hero-fixed-20261209-index.json) and [D3D11 repeat](evidence/goal53/runtime/goal53-v97-ceo-hero-d3d11-index.json) link the reference views, captured simulator state, per-view performance, logs, and hashes. The latest [v108 packaged taxi/queue capture](evidence/goal53/internship-demo-readiness-20261209/v108-packaged-queue-pavement.png) shows the simulator-queued aircraft over a presentation-only pavement extension; the overall scene remains sparse and the full visual/performance gates still fail. Its [runtime log](evidence/goal53/internship-demo-readiness-20261209/v108-packaged-queue-pavement.runtime.log) records the authoritative aircraft position and diagnostic performance. The [90-second v100 packaged video draft](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v100-final-taxi-cut-draft.mp4) ends during snapshot-driven taxi-out after two departures; its [runtime contact sheet](evidence/goal53/internship-demo-readiness-20261209/v100-packaged-video-contact-sheet.png) shows the remaining airport-wide and GSE composition problems. It is a diagnostic draft, not employer-ready footage. The [Goal 53 report](docs/goal53-asset-first-production-visuals.md) documents v99's alternative ending, which captures all three departures but holds an empty establishing shot after traffic clears.

## Architecture

```mermaid
flowchart LR
  Scenario[Validated synthetic scenario] --> Engine[Deterministic C++23 engine]
  Engine --> State[Snapshots and event records]
  State --> CLI[CLI, replay and regression tools]
  State --> Adapter[Unreal viewer adapter]
  Adapter --> Package[Packaged airport presentation]
  Safety[Simulator safety checks] --> Engine
```

The C++ simulator can run without Unreal. The viewer's role is presentation: it maps authoritative snapshots to aircraft, GSE, cameras and airport scenery. Synthetic visual dressing is non-operational and cannot grant routes, clearances, assignments or recovery decisions.

## Synthetic internship showcase

The showcase fixture is a fictional Demo Airport scenario. It exercises aircraft taxi-in, ground-service dispatch, baggage handling, turnarounds, a baggage-cart outage, backup reassignment, and departure. The reproducible CLI regression is separate from the Unreal capture: it demonstrates three completed departures under seed 42, while the current 90-second packaged footage ends before its third departure. Do not treat that video as proof of the full scenario outcome.

```powershell
python tools\goal53\generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

For Unreal Engine 5.8 packaging and the current live-review workflow, see the [internship demo runbook](docs/goal53-internship-demo-runbook.md). It documents the CesiumForUnreal 2.29.1 public source restore, build steps, D3D11 compatibility route, and known cold-start/performance limitations.

## Technical work

- Deterministic C++23 airport operations, routing, resource contention, turnaround scheduling, and recovery.
- Snapshot-driven Unreal presentation with airport surfaces, buildings, original GSE, aircraft variants, lighting, and camera presets.
- Reproducible synthetic Demo Airport fixture, CLI event recording, regression evidence, and packaged-runtime capture scripts.
- Public, permissively licensed supporting assets and project-owned geometry with provenance and license notes in [`tools/goal53/assets/README.md`](tools/goal53/assets/README.md).
- KAUO remains `DATA_BLOCKED`; the synthetic Demo Airport does not assert authoritative KAUO geometry or operational capability.

## Evidence and scope

- [Goal 53 report and original pass/fail matrix](docs/goal53-asset-first-production-visuals.md)
- [Internship demonstration runbook](docs/goal53-internship-demo-runbook.md)
- [Packaged-runtime fixed-view evidence](evidence/goal53/runtime/goal53-v97-ceo-hero-fixed-20261209-index.json)
- [Before/after evidence](evidence/goal53/)

RampLab is a development demonstration, not a certified operational airport digital twin, live airline dispatch system, or validated KAUO simulation. No purchases or paid services are used for this work.
