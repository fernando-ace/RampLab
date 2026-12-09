# RampLab Airside Sim

RampLab is an airport ground-operations simulator built around a deterministic C++23 engine, with an Unreal Engine viewer for presenting its state. The simulator owns aircraft and vehicle state, routing, resource contention, service turnarounds, and disruption recovery. Unreal consumes snapshots and events; it does not choose operations or invent movement.

> **Goal 53 is still in progress.** The objective is a presentation-ready synthetic airport demonstration for a possible direct review with Autonoma.ai leadership. The latest complete demo video remains the v119 80-second capture from the actual packaged Win64 runtime; it records taxiing, the simulator's baggage-cart backup reassignment, all three departures, and zero safety or collision findings. A reproducible Windows D3D12 bundled PSO cache now opens in the packaged game with 61 entries, and the unchanged 12-camera suite passes at 56.2–73.4 FPS; the warmed Overview measured 64.1–65.8 FPS. All samples reported zero frames over 500 ms. Those performance results use the original `internship_showcase.yaml` fixture at 1920×1200; a clean tracked-config package repeat remains open because the inherited worktree `DefaultEngine.ini` was preserved. The directly reviewed package imagery still shows a sparse, flat airport and simplified context/GSE, so the strict visual gate remains FAIL and the video is an engineering draft, not employer-ready proof. Original Goal 52/53 visual, runtime, performance, deterministic-simulation, and safety criteria remain binding. See the [v130 bundled-cache assessment](evidence/goal53/internship-demo-readiness-20261209/v130-pso-bundled-cache/assessment.json), [fixed-view index](evidence/goal53/runtime/v130-pso-bundled-fixed-suite-index.json), and [current pass/fail report](docs/goal53-asset-first-production-visuals.md).

## Packaged runtime, current state

The following contact sheet is extracted from the latest complete 80-second packaged-runtime capture (v119). v120 contains the latest terrain-material iteration and full performance suite, but its 30-second baggage capture is a diagnostic preview. It shows the simulator-led taxi, airport, baggage-service and departure chapters; it also makes the remaining visual gaps visible.

**Latest demo draft:** [80-second captioned packaged-runtime video](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v119-captioned-draft.mp4) · [raw packaged capture](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v119-wide-service.mp4) · [runtime log](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v119-wide-service.runtime.log) · [capture metadata and hashes](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v119-wide-service.json).

![Contact sheet from the actual v119 packaged-runtime demo: airport overview, snapshot-driven taxiing, baggage service and departures](evidence/goal53/internship-demo-readiness-20261209/v119-full-contact-sheet.jpg)

Historical close compositions from the v97 Win64 packaged runtime remain useful for comparison:

![Packaged CEO Hero aircraft view](evidence/goal53/after/goal53-v97-ceo-hero-sim2200.png)

![Packaged CEO Establishing view with simulator-backed aircraft, terminal, hangars, and airside service activity](evidence/goal53/after/goal53-v97-showcase-ceo-establishing-sim800-ceo-establishing-profile.png)

This additional establishing capture uses the deterministic internship fixture at simulation second 815, when multiple aircraft and service vehicles are present. It is a stronger employer-demo composition than the empty-start baseline, while the apron density and overall airport visual gate still fail. See its [runtime capture index](evidence/goal53/runtime/goal53-v97-showcase-ceo-establishing-sim800-capture-index.json).

![Packaged GSE yard with baggage trains, pushback tug, service equipment and fencing](evidence/goal53/after/goal53-v97-ceo-hero-fixed-20261209-gse-focused.png)

![Packaged airport overview; airport-wide composition remains sparse](evidence/goal53/after/goal53-v97-ceo-hero-fixed-20261209-airport-overview.png)

The [v120 performance index](evidence/goal53/runtime/goal53-v120-default-fixed-20261209-index.json) binds all 12 fixed reference views, the warmed Overview, runtime logs, screenshots and package/config/scenario hashes. The [v119 index](evidence/goal53/runtime/goal53-v119-packaged-performance-index.json) retains the D3D11 compatibility comparison. The [v108 packaged queue capture](evidence/goal53/internship-demo-readiness-20261209/v108-packaged-queue-pavement.png) documents a separate visual-only pavement alignment fix. Read the [Goal 53 report](docs/goal53-asset-first-production-visuals.md) for the original pass/fail criteria, prior experiments and current visual limitations.

Supplementary later-state establishing frame from the v121 package, using the unchanged Airport Overview camera at simulation second 817:

![Packaged active airport overview showing simulator-backed aircraft states and airport context; the airport-wide visual gate remains open](evidence/goal53/after/v121-active-airport-overview-800-v121-active-airport-overview-800.png)

The latest v122 fixed-view [Ramp Level capture](evidence/goal53/after/v122-aircraft-surface-alignment-low-angle-aircraft.png) and [airport Overview](evidence/goal53/after/v122-aircraft-surface-alignment-airport-overview.png) come from the packaged runtime. The view index records hashes, simulator-state markers, and the failed performance gates.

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

The showcase fixture is a fictional Demo Airport scenario. It exercises aircraft taxi-in, ground-service dispatch, baggage handling, turnarounds, a baggage-cart outage, backup reassignment, and departure. The v119 packaged-runtime footage and log record three completed departures under seed 42. Performance captures and the video use accelerated playback; live narration should use the documented slower workflow.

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
