# RampLab Airside Sim

RampLab is a C++23 airport ground-operations simulator with an Unreal Engine presentation layer. Its discrete-event engine owns operational state, deterministic routing, resource contention, turnaround workflows, and disruption recovery. The viewer reads simulator snapshots and events; it does not make operational decisions or author vehicle movement.

> **Autonoma.ai internship demonstration in progress; not presentation-ready.** The latest actual Win64 package (v93) measured 55.4–83.9 FPS across the unchanged 12-view 1920×1200 suite; warmed Overview was 66.8–67.3 FPS, with zero sampled frames over 500 ms. This package used a preserved, unstaged local `DefaultEngine.ini` that differs from the committed file, so performance repeatability on committed settings remains unverified. The visual gate remains failed: the packaged overview shows a sparse airport dominated by empty apron and terrain. The [90-second packaged video](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v93-snapshot-pose-d3d12.mp4) shows the C++ outage and backup reassignment and two departures before cutoff (third flight still active). A viewer-side baggage pose correction reduced trailer-history rebases from 68 to 53 in like-for-like 36× captures, but implausible articulation remains. See the [v93 complete performance suite](evidence/goal53/runtime/goal53-v93-snapshot-pose-fixed-20261209-index.json), [airport overview](evidence/goal53/after/goal53-v93-snapshot-pose-fixed-20261209-airport-overview.png), [service view](evidence/goal53/after/goal53-v93-snapshot-pose-fixed-20261209-active-aircraft-service.png), [equipment yard](evidence/goal53/after/goal53-v93-snapshot-pose-fixed-20261209-gse-focused.png), and [Goal 53 pass/fail report](docs/goal53-asset-first-production-visuals.md). KAUO remains `DATA_BLOCKED`; original thresholds are unchanged; spend is $0.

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

### Internship demonstration — current scenario

The reproducible synthetic showcase runs three deterministic flights through arrival, taxi-in, turnarounds, a baggage-cart outage and backup reassignment, a baggage-load duration change, and departure. Repeated seed-42 CLI runs reproduce event digest `5277923834030743804`; the [regression record](evidence/goal53/runtime/goal53-v89-clean-repeat-20261208-simulator-regression.json) records three completed departures, one recovery reassignment, and zero unresolved requests or collisions. All three aircraft are delayed in this fixture, so present it as an engine and recovery demonstration rather than optimized airline operations. The Unreal camera director selects views from simulator time; authoritative movement and service decisions remain in the C++23 engine. The scenario is derived from the fictional Demo Airport, not KAUO. This remains a technical scenario candidate, not visual or performance acceptance.

```powershell
python tools\goal53\generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

#### Latest packaged-runtime review — v93 snapshot-driven baggage pose

The [complete v93 12-view suite and warmed Overview](evidence/goal53/runtime/goal53-v93-snapshot-pose-fixed-20261209-index.json) records package/config/scenario hashes, simulator-state markers, per-view FPS and screenshots. Fixed-view performance is 55.4–83.9 FPS; all views clear the unchanged 45 FPS floor. Warmed Overview is 66.8–67.3 FPS and zero sampled frames exceed 500 ms. Direct review of the [packaged Overview](evidence/goal53/after/goal53-v93-snapshot-pose-fixed-20261209-airport-overview.png), [service view](evidence/goal53/after/goal53-v93-snapshot-pose-fixed-20261209-active-aircraft-service.png), and [equipment-yard view](evidence/goal53/after/goal53-v93-snapshot-pose-fixed-20261209-gse-focused.png) still finds a sparse airport and weak aircraft/service composition. The [90-second packaged video](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v93-snapshot-pose-d3d12.mp4) logs the outage, backup assignment and two departures before cutoff; 53 trailer-history rebases and up to 117.76° articulation still fail smooth-train review. Goal 53 remains incomplete.

#### Previous packaged-runtime review — v90 three-flight repeat

The [v90 12-view suite](evidence/goal53/runtime/goal53-v90-d3d12-fixed-20261209-index.json) measured 41.8–61.3 FPS, with three views below 45 FPS; its [warmed Overview](evidence/goal53/runtime/goal53-v90-d3d12-warmed-20261209-index.json) measured 60.4–71.4 FPS, and no sampled frame exceeded 500 ms. The [90-second actual packaged video](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v90-d3d12.mp4) logs two departures before capture cutoff, not all three. It recorded 73 baggage-trailer path rebases during 36× playback.

#### Earlier packaged-runtime review — v81

The [v81 assessment](evidence/goal53/internship-demo-readiness-20261208/v81-assessment.json), [90-second actual packaged-runtime video](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v81-paired-service.mp4), [runtime log and metadata](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v81-paired-service.runtime.log), [contact sheet](evidence/goal53/internship-demo-readiness-20261208/v81-contact-sheet.jpg), and [unchanged fixed-view performance index](evidence/goal53/runtime/goal53-v81-acceptance-full-capture-index.json) are the latest evidence. The [service-pair spot capture](evidence/goal53/internship-demo-readiness-20261208/v81-service-pair-spot-capture.png) is a packaged diagnostic outside the full sequence. The [opening](evidence/goal53/internship-demo-readiness-20261208/v81-4-s.png), [taxi](evidence/goal53/internship-demo-readiness-20261208/v81-11-s.png), [service sequence](evidence/goal53/internship-demo-readiness-20261208/v81-48-s.png), and [closing overview](evidence/goal53/internship-demo-readiness-20261208/v81-85-s.png) come from that video. A separate packaged spot capture can frame a baggage train beside the assigned aircraft, but the automatic video still shows inconsistent service composition. The fixed suite fails 45 FPS (25.7–50.8 FPS; warmed Overview 36.5–39.8) with no frames over 500 ms. Trailer heading recovery logs 48 path-history rebases, so plausibility remains unproven. Goal 53 is not complete.

The [v75 captioned 90-second packaged-runtime capture](evidence/goal53/internship-demo-readiness-20261208/v75-package-ready-baggage-camera/internship-showcase-v75-captioned-draft.mp4) improves the service composition: the actual [40-second frame](evidence/goal53/internship-demo-readiness-20261208/v75-package-ready-baggage-camera/packaged-40-s.png) shows the aircraft and snapshot-driven baggage train together. The [v75 contact sheet](evidence/goal53/internship-demo-readiness-20261208/v75-package-ready-baggage-camera/contact-sheet.jpg), [assessment and hashes](evidence/goal53/internship-demo-readiness-20261208/v75-package-ready-baggage-camera/assessment.json), [runtime log](evidence/goal53/internship-demo-readiness-20261208/v75-package-ready-baggage-camera/runtime.log), and [capture metadata](evidence/goal53/internship-demo-readiness-20261208/v75-package-ready-baggage-camera/capture-metadata.json) record the run. Other stages still show empty terrain, broad pavement, small/distant vehicles, and heavy shadows; brief trailer-heading deltas above 145° remain under investigation. The original fixed-view performance suite was not rerun.

The [v73 90-second packaged-runtime capture](evidence/goal53/internship-demo-readiness-20261208/v73-original-live-gse/internship-showcase-v73-captioned-draft.mp4) uses the project-owned tractor with three varied baggage trailers. The [direct packaged contact sheet](evidence/goal53/internship-demo-readiness-20261208/v73-original-live-gse/contact-sheet.jpg), [assessment and hashes](evidence/goal53/internship-demo-readiness-20261208/v73-original-live-gse/assessment.json), [runtime log](evidence/goal53/internship-demo-readiness-20261208/v73-original-live-gse/runtime.log), and [capture metadata](evidence/goal53/internship-demo-readiness-20261208/v73-original-live-gse/capture-metadata.json) document the run. Direct review still fails the original visual gate: empty ground and pavement dominate, the baggage chapter has a large hangar shadow and rarely frames aircraft/service together, and brief >145° trailer-heading deltas appear in logs around shared-vehicle reassignment. The fixed-view performance suite was not rerun for v73; accelerated telemetry is informational only. See the [updated Goal 53 pass/fail report](docs/goal53-asset-first-production-visuals.md) for the unchanged thresholds and remaining gates.

The [captioned v72 90-second packaged-runtime draft](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/internship-showcase-v72-captioned-draft.mp4) is actual Win64 Unreal Development footage at 1920×1200 and 36× simulation playback; captions add text only. Its [contact sheet](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/contact-sheet.jpg), [assessment and hashes](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/assessment.json), [runtime log](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/runtime.log), and [capture metadata](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/capture-metadata.json) retain the actual package evidence. v72 brings the simulator-driven tractor and three-cart baggage train closer during the movement chapter. The log records the `BaggageCart-1` outage and C++ reassignment to `BaggageCart-Backup`, both aircraft departures, zero runtime safety failures/collisions, 83.7–96.1 approximate accelerated FPS samples, and zero sampled frames over 500 ms. Those accelerated observations do not replace the original fixed-view performance gate.

Direct review still fails the original visual gate: the overview shows large empty gray apron and green terrain, airport structures and dressing are sparse, the aircraft remain generic and repeated, and the baggage equipment remains dark and partly obscured even in the tighter frame. The airport does not yet approach the requested Autoverse-style presentation. The [baggage movement frame](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/baggage-train-40s.png) is an incremental framing improvement, not acceptance. A separate v71 packaged lighting trial used a more overhead sun and stronger sky fill; direct packaged review found no material improvement, and those lighting values were reverted. See its [rejected v71 contact sheet](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/rejected-v71-overhead-fill-contact-sheet.jpg).

The unchanged fixed-view suite was not rerun for v72; the carried v48 record still reports six below-45 first samples (29.5 minimum), and D3D12 cold-start reliability remains unresolved. The [runbook](docs/goal53-internship-demo-runbook.md) documents the current live-demo workflow and limitations. KAUO remains `DATA_BLOCKED`; the demonstration uses only fictional Demo Airport scenery. Goal 53 remains incomplete.

![Actual packaged-runtime baggage train during the v72 movement chapter](evidence/goal53/internship-demo-readiness-20261208/v72-close-baggage-follow/baggage-train-40s.png)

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

Use the [live-demo runbook](docs/goal53-internship-demo-runbook.md) to launch the deterministic three-flight showcase and verify the simulator event log. The latest [v93 90-second packaged video](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v93-snapshot-pose-d3d12.mp4) and [runtime log](evidence/goal53/internship-demo-readiness-20261208/internship-showcase-v93-snapshot-pose-d3d12.runtime.log) record the outage, C++ backup reassignment and two departures before cutoff. It remains an engineering draft: the airport-wide visual gate and smooth trailer-movement review fail. The camera director is presentation-only and C++ snapshots remain authoritative. See the [Goal 53 acceptance report](docs/goal53-asset-first-production-visuals.md) for unchanged visual, performance, safety, and KAUO boundaries.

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
