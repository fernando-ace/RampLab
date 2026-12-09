# RampLab Airside Sim

RampLab is an airport ground-operations simulator built around a deterministic C++23 engine, with an Unreal Engine viewer for presenting its state. The simulator owns aircraft and vehicle state, routing, resource contention, service turnarounds, and disruption recovery. Unreal consumes snapshots and events; it does not choose operations or invent movement.

> **Goal 53 is still in progress.** The latest v111 story is an 80-second capture from the actual packaged Win64 runtime. Its dedicated baggage camera makes the simulator-driven tractor and trailer movement easier to see, and the captured run records the backup-cart recovery, all three departures, and zero safety/collision findings. The airport still looks sparse and simplified in wide views, the service chapter needs better framing, and the fixed-view performance gate has not been rerun for this camera change. The unchanged v97 suite had five default-RHI and three D3D11 views below the 45 FPS floor. This is an engineering presentation draft, not employer-ready proof. See the [current pass/fail report](docs/goal53-asset-first-production-visuals.md) for thresholds and evidence.

## Packaged runtime, current state

The following 9-frame contact sheet is extracted from the latest v111 packaged-runtime capture. It shows the airport views and simulator-led operation, including the improved baggage-train shot; the remaining visual gaps are also visible.

**Latest demo draft:** [80-second captioned packaged-runtime video](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v111-presentation-draft.mp4) · [raw packaged capture](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v111-baggage-story.mp4) · [runtime log](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v111-baggage-story.runtime.log) · [capture metadata and hashes](evidence/goal53/internship-demo-readiness-20261209/ramplab-internship-showcase-v111-baggage-story.json).

![Contact sheet from the actual v111 packaged-runtime demo: airport overview, snapshot-driven taxiing, baggage train, turnaround, and departures](evidence/goal53/internship-demo-readiness-20261209/v111-presentation-contact-sheet.png)

Historical close compositions from the v97 Win64 packaged runtime remain useful for comparison:

![Packaged CEO Hero aircraft view](evidence/goal53/after/goal53-v97-ceo-hero-sim2200.png)

![Packaged CEO Establishing view with simulator-backed aircraft, terminal, hangars, and airside service activity](evidence/goal53/after/goal53-v97-showcase-ceo-establishing-sim800-ceo-establishing-profile.png)

This additional establishing capture uses the deterministic internship fixture at simulation second 815, when multiple aircraft and service vehicles are present. It is a stronger employer-demo composition than the empty-start baseline, while the apron density and overall airport visual gate still fail. See its [runtime capture index](evidence/goal53/runtime/goal53-v97-showcase-ceo-establishing-sim800-capture-index.json).

![Packaged GSE yard with baggage trains, pushback tug, service equipment and fencing](evidence/goal53/after/goal53-v97-ceo-hero-fixed-20261209-gse-focused.png)

![Packaged airport overview; airport-wide composition remains sparse](evidence/goal53/after/goal53-v97-ceo-hero-fixed-20261209-airport-overview.png)

The [default-RHI fixed-view suite](evidence/goal53/runtime/goal53-v97-ceo-hero-fixed-20261209-index.json) and [D3D11 repeat](evidence/goal53/runtime/goal53-v97-ceo-hero-d3d11-index.json) link the reference views, captured simulator state, per-view performance, logs, and hashes. The [v108 packaged queue capture](evidence/goal53/internship-demo-readiness-20261209/v108-packaged-queue-pavement.png) documents a separate visual-only pavement alignment fix. Read the [Goal 53 report](docs/goal53-asset-first-production-visuals.md) for earlier experiments, the original pass/fail matrix, and current limitations.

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
