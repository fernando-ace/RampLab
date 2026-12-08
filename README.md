# RampLab Airside Sim

RampLab is a C++23 airport ground-operations simulator with an Unreal Engine presentation layer. Its discrete-event engine owns operational state, deterministic routing, resource contention, turnaround workflows, and disruption recovery. The viewer reads simulator snapshots and events; it does not make operational decisions or author vehicle movement.

> **Internship demonstration in progress; visual and runtime acceptance still fail.** The v56 packaged-runtime recording completes the two-flight scenario, including the baggage-cart outage and simulator-assigned backup recovery. The taxi/departure camera now places the snapshot-tracked aircraft, runway/taxiway, apron and terminal/hangars in a shared frame, improving airport context over v55. Empty green fields and simple GSE still keep the scene below the visual bar, and the captioned video remains an engineering draft. v56 accelerated telemetry sampled 78.1–89.7 FPS with zero sampled frames over 500 ms; the unchanged fixed-view suite still has six first-view samples below 45 FPS (minimum 29.5), and the D3D12 default cold-start issue remains open. D3D11 remains the documented demo launch override. See the [v56 assessment and hashes](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/assessment.json), [packaged video and frames](#latest-packaged-runtime-review), [Goal 53 report](docs/goal53-asset-first-production-visuals.md), and [live demo runbook](docs/goal53-internship-demo-runbook.md). The Demo Airport is fictional. KAUO remains `DATA_BLOCKED`.

### Architecture at a glance

```mermaid
flowchart LR
  YAML[Validated scenario] --> Core[Deterministic C++23 simulation]
  Core --> Snap[Snapshots and event records]
  Snap --> CLI[CLI and experiment runners]
  Snap --> UE[Unreal presentation adapter]
  UE --> Runtime[Packaged synthetic airport viewer]
```

The simulator remains usable headlessly. Unreal renders its state, while scenario loading, simulation authority, and rendering remain separate boundaries.

### Internship demonstration — current packaged build

The reproducible synthetic showcase runs two deterministic flights through arrival, taxi-in, turnarounds, a baggage-cart outage and backup reassignment, a baggage-load duration change, and departure. The Unreal camera director selects presentation views from simulator time; authoritative movement and service decisions remain in the C++23 engine. The scenario is derived from the canonical fictional Demo Airport and leaves its airport design unchanged. To regenerate the fixture and inspect its deterministic CLI trace:

```powershell
python tools\goal53\generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

#### Latest packaged-runtime review

The [captioned v56 90-second packaged-runtime draft](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/internship-showcase-v56-captioned-draft.mp4) uses actual Win64 Unreal Development footage at 1920×1200 and 36× playback; captions add text only. The direct [taxi context frame](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/v56-taxi-context-73s.png) shows the aircraft with runway/taxiway markings and terminal/hangars, while the [76-second terminal/apron view](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/v56-terminal-context-76s.png) provides a wider campus composition. Both improve context, but the aircraft is smaller and broad green fields remain prominent. The [89-second ending frame](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/v56-final-cinematic-89s.png) shows the airport after both aircraft have departed, so the video still needs a stronger visual ending. GSE detail and overall airport realism remain below the original bar. v56 logged two arrivals and departures, one baggage-cart outage and simulator-assigned backup reassignment, zero safety failures or collisions, and 78.1–89.7 approximate FPS with no app-sampled frames over 500 ms. This accelerated run does not replace the failed fixed-view/cold-start gates. See the [v56 assessment with build, runtime and evidence hashes](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/assessment.json), [v55 final-shot review](evidence/goal53/internship-demo-readiness-20261208/v55-final-composition/assessment.json), and the earlier [v53 baggage](evidence/goal53/internship-demo-readiness-20261208/v53-v54-review/v53-baggage-follow-43s.png) and [service](evidence/goal53/internship-demo-readiness-20261208/v53-v54-review/v53-service-follow-46s.png) frames. The v54 sky-fill test was reverted after failing to establish improvement.

![Actual packaged-runtime v56 taxi camera with airport context](evidence/goal53/internship-demo-readiness-20261208/v56-context-taxi/v56-taxi-context-73s.png)

The direct packaged frames expose the open presentation gates: [baggage train approach](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v39-service-approach.png), [aircraft and belt-loader service](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v39-active-service.png), and the [v40 taxi-follow shot](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v40-taxi-follow.png). The approach camera tracks the assigned baggage vehicle and later frames it with the aircraft. The v40 camera keeps the taxiing aircraft in frame, but the airport remains too sparse and pavement context too weak for the original visual acceptance gate. See the [v40 assessment and hashes](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v40-assessment.json), [capture metadata](evidence/goal53/internship-demo-readiness-20261207/internship-showcase-v40-taxifollow.json), and [packaged runtime log](evidence/goal53/internship-demo-readiness-20261207/internship-showcase-v40-taxifollow.runtime.log).

![Actual packaged-runtime taxi-follow frame](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v40-taxi-follow.png)

The unchanged fixed-view performance suite remains separate: 12/12 views at 64.4–78.1 FPS, warmed Overview at 72.9–75.7 FPS, and zero sampled frames over 500 ms with explicit D3D11. D3D12 remains the project default and its cold-start reliability issue remains unresolved. The airport is fictional; KAUO remains `DATA_BLOCKED`.

A separate 12-second v41 capture from the packaged Game tested two revised establishing shots: [airport overview](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v41-overview-preview.png) and [landside frontage](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v41-landside-preview.png). They frame more of the synthetic airport; this is a camera preview, not a full-scenario run or a passing visual review. See the [v41 assessment](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v41-assessment.json).

The v42 packaged landside preview also varies static terminal-car occupancy, vehicle colors and headings to reduce the checkerboard pattern. Its broader airport visual review still fails; see the [v42 packaged frame](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v42-parking-preview.png) and [assessment](evidence/goal53/internship-demo-readiness-20261207/goal53-internship-showcase-v42-assessment.json).


## Capabilities

- Explicit simulation time and stable discrete-event ordering.
- Strongly typed entity IDs and guarded aircraft/vehicle state machines.
- Airport graph, deterministic A* routing, closures, and rerouting.
- Concurrent service workflows with FIFO resource contention.
- Integrated multi-aircraft turnaround lifecycles with task dependencies, shared service fleets, gate occupancy, arrivals, and departures.
- A fictional RampLab Demo Airport scenario for repeatable, headless arrival-to-departure operations, separate from the evidence-constrained KAUO environment.
- Shared taxiway reservations and coordinated arrival/departure runway queues, with deterministic rerouting and disruption handling.
- Versioned, retained-by-value simulation snapshots.
- Structured event records delivered to zero or more read-only sinks.
- Stepwise `finished()` / `advance()` execution for external consumers.
- Validated YAML scenarios through an isolated loader library.
- Human-readable snapshot diagnostics and optional JSON Lines event recording.
- Turnaround, delay, waiting-time, and fleet-utilization metrics.
- Parallel deterministic parameter sweeps with reproducible CSV/JSON experiment results.
- Separate fixed-step ground-vehicle autonomy simulation with deterministic GNSS, IMU, odometry, LiDAR, A* route following, collision checking, and sensor-noise experiments.
- Optional Unreal 5.8 airport viewer for the fictional Demo Airport and entity inspection. KAUO alignment is evidence-constrained and remains `DATA_BLOCKED`; do not treat synthetic geometry as authoritative airport data.
- Optional Unreal autonomy mode with the closed-loop tug, A* route, obstacles, GNSS estimate, and LiDAR overlays.
- Optional native Windows ROS 2 bridge and separately running external controller for the tug autonomy simulation.
- Optional local operator dashboard for loading, comparing, and replaying exported runs and reviewing available operational metrics.

## Architecture

The core `airside_sim` and `airside_autonomy` libraries contain no YAML, UI, network, Unreal, ROS2, or platform rendering code. YAML parsing stays in the scenario-loader targets. Both the CLI and viewer adapters consume ordinary C++ domain values.

```text
                         RampLab
                           |
             +-------------+--------------+
             |                            |
     Operational Simulation       Autonomy Simulation
     discrete events / services    fixed-step tug / sensors
             |                            |
             +-------------+--------------+
                           |
                   Experiment Runners
                           |
                    Aggregated results
             (Unreal mirrors both simulation domains)
```

See [architecture.md](docs/architecture.md) and [unreal-integration.md](docs/unreal-integration.md).
The optional aircraft task-DAG and scheduler layer is described in [turnaround operations](docs/turnaround-operations.md).

## Repository layout

```text
apps/airside_cli/          CLI adapter and diagnostic serializers
apps/airside_experiment/   Parallel experiment CLI
experiments/               Versioned experiment definitions
include/airside/
  agents/                 Aircraft and service vehicles
  autonomy/               Fixed-step vehicle, observations, controllers, experiments
  core/                   Time, IDs, event queue, structured events
  experiment/             Typed sweeps, worker pool, results, statistics
  integration/            Snapshot schema
  metrics/                Independently testable metrics
  operations/             Resource pools and simulation coordinator
  routing/                Deterministic A*
  scenario/               Format boundary for external scenarios
  world/                  Graph, coordinates, and gates
scenarios/                Human-authored YAML scenarios
src/                      Library implementations
tests/                    GoogleTest suites
docs/                     Architecture and integration contracts
tools/ops_dashboard/      Local run comparison and event replay dashboard
unreal/RampLabViewer/     Optional Unreal Engine 5.8 visualization
```

## Windows prerequisites

- Windows 11
- Visual Studio with **Desktop development with C++** and an MSVC toolset
- CMake 3.24 or newer
- Git and network access for the first dependency configuration

CMake reproducibly fetches yaml-cpp 0.8.0 and GoogleTest 1.17.0. Open a **Developer PowerShell for Visual Studio** in the repository root:

```powershell
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Warnings are enabled with `/W4 /permissive- /Zc:__cplusplus` on MSVC and `-Wall -Wextra -Wpedantic -Wconversion -Wshadow` on GCC/Clang.

## Headless mode

The CMake build, CLI, and tests remain independent of Unreal Engine. This is the primary simulation and experiment workflow.

## Run scenarios

```powershell
.\build\Release\airside_cli.exe --scenario scenarios\baseline.yaml --seed 42
.\build\Release\airside_cli.exe --scenario scenarios\high_capacity.yaml --seed 42
.\build\Release\airside_cli.exe --scenario scenarios\turnaround_lifecycle.yaml --seed 42
.\build\Release\airside_cli.exe --scenario scenarios\turnaround_lifecycle_disrupted.yaml --seed 42
.\build\Release\airside_cli.exe --scenario scenarios\ramplab_demo_airport.yaml --seed 50
```

The synthetic Demo Airport is the canonical operational demo environment; its authored assumptions and validation evidence are documented in [Goal 50](docs/goal50-synthetic-demo-airport.md). It is fictional and does not change KAUO's evidence/readiness status.

If `--seed` is omitted, the file's `default_seed` is used. A CLI seed always takes precedence. The default scenario path is `scenarios/baseline.yaml` relative to the current directory.

Other options:

```powershell
# Final report without the event trace
.\build\Release\airside_cli.exe --scenario scenarios\baseline.yaml --quiet

# Inspect a concise snapshot after every processed scheduled event
.\build\Release\airside_cli.exe --scenario scenarios\baseline.yaml --quiet --dump-snapshots

# Record structured events outside the simulation core
.\build\Release\airside_cli.exe --scenario scenarios\baseline.yaml --quiet --record-events events.jsonl
```

## Visualization mode

The optional viewer requires Unreal Engine 5.8 and a compatible Windows MSVC toolchain. Build the core library used by Unreal, build the editor target, then launch the project:

```powershell
powershell -ExecutionPolicy Bypass -File .\unreal\RampLabViewer\Scripts\BuildRampLabCore.ps1
powershell -ExecutionPolicy Bypass -File .\unreal\RampLabViewer\Scripts\InstallCesium.ps1
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat' RampLabViewerEditor Win64 Development "-Project=$PWD\unreal\RampLabViewer\RampLabViewer.uproject" -WaitMutex -NoHotReload
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' "$PWD\unreal\RampLabViewer\RampLabViewer.uproject"
```

CesiumForUnreal is restored by the project script for local development. Streaming Cesium ion terrain or imagery requires a user-provided token and is optional; this project does not require a token for the synthetic Demo Airport. The synthetic scenario uses local meters and must not be presented as validated KAUO geometry. See [Unreal integration](docs/unreal-integration.md), [Unreal development](docs/unreal-development.md), and [visual assets/data sources](docs/assets.md).

The viewer starts with `scenarios/baseline.yaml` and its configured seed. Its compact Slate operator panel provides Play/Pause, Reset, 1x/5x/10x/20x playback, baseline/high-capacity selection, entity inspection, four camera presets, engine-derived comparison metrics, and structured events. See [Unreal development](docs/unreal-development.md) for the exact validated workflow, camera controls, demo mode, and diagnostic launch flags.

### Internship demonstration workflow

Use the [live-demo runbook](docs/goal53-internship-demo-runbook.md) to launch the single deterministic, two-flight showcase and verify the simulator event log. The [current v22 captioned video](evidence/goal53/internship-demo-readiness-20261208/ramplab-internship-showcase-v22-camera-story-captioned-draft.mp4) is a 90-second edit of actual packaged Win64 runtime footage; its [assessment](evidence/goal53/internship-demo-readiness-20261208/camera-v22-d3d11-assessment.json) records evidence hashes and limitations. This remains an engineering draft: the airport-wide visual acceptance gate fails. The camera director is presentation-only and C++ snapshots remain authoritative. See the [Goal 53 acceptance report](docs/goal53-asset-first-production-visuals.md) for unchanged visual, performance, safety, and KAUO boundaries.

## Parallel experiments

`airside_experiment` expands external YAML definitions into stable parameter cases and explicit seeds, then executes independent copies of the same `Simulation` engine through a bounded worker pool. The YAML loader is separate from the reusable execution library, and no experiment target depends on Unreal.

```powershell
.\build\Release\airside_experiment.exe --experiment experiments\small_validation.yaml --dry-run
.\build\Release\airside_experiment.exe --experiment experiments\capacity_sweep.yaml --workers 4
```

Each completed experiment writes `runs.csv`, `summary.csv`, and `experiment.json`. The batch path discards per-event history and snapshots while retaining final run metrics. See [experiments.md](docs/experiments.md) for the schema, supported typed overrides, seed rules, statistics, output contracts, worker policy, and development benchmark.

## Operator dashboard

The local dashboard loads simulator and experiment exports, compares two runs, inspects aircraft records, and replays supplied JSONL events. It uses the Goal 19 analysis module and runs without a database, cloud service, or front-end build step. Start it from the repository root with Python 3.10 or newer:

```powershell
python tools/ops_dashboard/server.py
```

Then open [http://127.0.0.1:8765](http://127.0.0.1:8765). The dashboard binds to loopback by default. See [the dashboard guide](tools/ops_dashboard/README.md) for supported files, analysis limits, and the synthetic demo.

## Ground-vehicle autonomy

```powershell
.\build\Release\airside_autonomy.exe --scenario scenarios\autonomy_tug.yaml --seed 42
.\build\Release\airside_autonomy.exe --scenario scenarios\autonomy_tug.yaml --seed 42 --record-trajectory results\tug.csv
.\build\Release\airside_autonomy.exe --scenario scenarios\autonomy_safety_stop.yaml --seed 42
.\build\Release\airside_autonomy_experiment.exe --experiment experiments\autonomy_noise_validation.yaml --workers 4
.\build\Release\airside_fleet.exe --scenario scenarios\autonomy_fleet.yaml --seed 42 --csv results\fleet.csv --json results\fleet.json
.\build\Release\airside_fleet.exe --scenario scenarios\autonomy_fleet_dynamic_closure.yaml --seed 42
```

The optional autonomy library and headless tools build without Unreal or ROS 2. The autonomy architecture, equations, and sensor assumptions are documented in [autonomy.md](docs/autonomy.md). The native ROS 2 workspace, activation sequence, topics, external mission, and timeout behavior are documented in [ros2.md](docs/ros2.md).

## Snapshot API

`Simulation::snapshot()` returns a self-contained `SimulationSnapshot`; no mutable engine references escape. Schema version 1 includes:

- simulation time;
- aircraft identity, state, gate, logical node, schedule, actual times, and service-task status;
- vehicle identity, state, current/destination nodes, assignment, and active journey;
- each active journey's route and timed segments for multi-edge interpolation;
- gate positions, occupancy, and availability;
- road-node positions and road-edge availability.

```cpp
Simulation simulation{scenario, seed};
while (!simulation.finished()) {
    simulation.advance();
    SimulationSnapshot retained_copy = simulation.snapshot();
    renderer.consume(retained_copy);
}
```

`kSnapshotSchemaVersion` changes only when the public snapshot shape or interpretation becomes incompatible. Additive fields should be documented; breaking consumers requires a version increment.

## Spatial convention

`Vec2` uses airport-local meters. `x_m` increases east and `y_m` increases north, forming a right-handed 2D ground plane. Adapters choose their own origin, scale, handedness, and vertical axis. An Unreal adapter will normally convert meters to centimeters and map the 2D axes without exposing Unreal types to the engine.

## Structured events

`ISimulationEventSink::on_event(const SimulationEventRecord&)` receives immutable facts in deterministic sequence order. Records contain typed aircraft, vehicle, gate, edge, service, state-transition, and route fields as applicable. Registering no sink is normal; multiple sinks are supported. CLI text and JSONL are adapter formatting, not engine behavior.

## Scenario format

Only the loader layer depends on YAML. A concise excerpt:

```yaml
name: baseline
default_seed: 42
airport:
  nodes:
    - { id: depot, x_m: 0, y_m: 0 }
    - { id: gate_a1, x_m: 220, y_m: 80 }
  edges:
    - id: depot_gate
      from: depot
      to: gate_a1
      distance_m: 262
      traversal_time_seconds: 180
gates:
  - { id: A1, node: gate_a1 }
fleet:
  vehicles:
    - { id: fuel_1, name: FuelTruck-1, type: fueling, depot_node: depot, speed_mps: 10 }
aircraft:
  - id: AX101
    gate: A1
    scheduled_arrival_seconds: 0
    scheduled_departure_seconds: 1500
    required_services: [fueling, baggage]
```

Validation rejects missing or duplicate IDs, broken node/gate/edge references, invalid or unreachable routes, nonpositive distances/durations/speeds, invalid timestamps, unknown services, empty required collections, and malformed YAML with contextual errors.

## Baseline and comparison scenario

The external baseline preserves Milestone 1 behavior:

```text
Average turnaround: 30.0 min
Delayed aircraft: 1 / 3
Fuel utilization: 88.0%
Baggage utilization: 100.0%
```

`high_capacity.yaml` uses two vehicles per fleet. With seed 42 it produces a 26.0-minute average turnaround and no delayed aircraft, demonstrating that files—not filenames or compiled branches—drive behavior.

## Determinism

For a fixed validated scenario and seed, event history, final snapshot, and metrics are identical. Snapshot calls are const and do not advance the engine. Event sinks receive const records and do not participate in scheduling. Tiny-scenario execution-time multipliers printed by the CLI are illustrative only and are not formal benchmarks.

## Current limitations

- Vehicle motion remains event-to-event; snapshots provide interpolation timing rather than continuous dynamics.
- A road closure affects routes calculated after the closure, not vehicles already in transit.
- Gate occupancy is tracked, but gate allocation is fixed by the scenario.
- Edge traversal time is authoritative; vehicle speed is validated metadata for future movement models.
- There is no scenario schema migration system or binary ABI guarantee yet.
- Event JSONL is a CLI diagnostic format, not a core serialization contract or replay engine.
- The viewer uses lightweight procedural aircraft/vehicle forms and a focused synthetic operational layer rather than production airport assets or surveyed stand geometry.
- Cesium terrain and aerial imagery require network access and an authorized local ion token; the ignored cache is runtime-only.
- The flat operational overlay is visually tuned to the KAUO demo area but does not conform each mesh vertex to terrain elevation.
- Playback and mirroring run on the game thread; a copied-snapshot worker handoff is a later scaling concern.

## Integrated lifecycle details

The `turnaround_lifecycle` scenarios exercise arrivals, gate assignment and occupancy, concurrent turnaround tasks, shared vehicle dispatch, taxiway reservations, runway coordination, and departures in one deterministic simulation. The disrupted variant includes operational disruptions and recovery behavior. Run both from the headless CLI with the commands in [Run scenarios](#run-scenarios); see [turnaround operations](docs/turnaround-operations.md) for the task, fleet, and export contracts.
For the local simulator-to-analysis-to-dashboard workflow, see [real operational experiment](docs/goal21-real-operations.md).

For the integrated release-candidate workflow, curated scenario library, seed-42 golden demo, and real-output evidence bundle, see [the Goal 23 release guide](docs/goal23-release.md). The single entry point is `python tools/release/ramplab.py demo`.
