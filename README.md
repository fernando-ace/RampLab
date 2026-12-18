# RampLab Airside Sim

RampLab is a deterministic C++23 airport ground-operations simulator with an Unreal Engine viewer. The synthetic scenario demonstrates taxiing, baggage service, turnaround coordination and recovery after a baggage-cart outage.

> **Goal 53 remains active.** The simulator passes regression. The v876 Shipping fixed-view and warmed performance suite passed on the test host. Earlier runs had fixed-view misses. Airport-wide visual sign-off remains open. Presenter scrolling and camera hold were rehearsed on Shipping. KAUO remains `DATA_BLOCKED`.

## Demonstration

[75-second narrated packaged-runtime review](evidence/goal53/ramplab-internship-v877-narrated.mp4) · [Film provenance](evidence/goal53/ramplab-internship-v877-narrated.json) · [Presenter runbook](docs/goal53-internship-demo-runbook.md) · [Shipping recovery HUD](evidence/goal53/after/v578-shipping-hud-ready.png)

[Latest Shipping live opening](evidence/goal53/after/v876-live-first-frame.png) · [Presenter rehearsal](evidence/goal53/runtime/v839-presenter-assessment.json)

[Current Shipping views](evidence/goal53/v876-shipping-review-contact.jpg) · [Shipping performance evidence](evidence/goal53/runtime/v876-shipping-reference-index.json)

![Packaged synthetic terminal and parked display aircraft](evidence/goal53/after/v861-terminal-probe-ceo-establishing.png)

| Aircraft service | Ground equipment |
| --- | --- |
| ![Packaged aircraft arrival](evidence/goal53/after/v876-shipping-reference-active-aircraft-service.png) | ![Packaged GSE and equipment court](evidence/goal53/after/v876-shipping-reference-gse-focused.png) |

[Maintenance court](evidence/goal53/after/v801-final-maintenance-v801-final-maintenance.png) · [Airport overview](evidence/goal53/after/v876-shipping-reference-airport-overview.png) · [Cinematic taxi](evidence/goal53/after/v876-shipping-reference-cinematic-hero.png) · [Film contact sheet](evidence/goal53/v877-film-review-contact.jpg) · [Full runtime suite](evidence/goal53/runtime/v876-shipping-reference-index.json)

The v877 75-second review draft combines actual Shipping viewport footage from separate runs of the same five-aircraft cinematic fixture at normal simulation speed. The service context shot frames the assigned baggage train alongside the aircraft and terminal. The equipment yard is static scenery. Larger chapter titles and explanatory captions accompany a recovery inset showing recorded C++23 event timestamps. Captions explain the recorded events, and the live event panel displays timestamped simulator history. A separate [90-second Shipping live run](evidence/goal53/ramplab-live-v566.mp4) demonstrates the shorter presenter scenario. Its [contact sheet](evidence/goal53/v566-live-contact.jpg) shows the automatic camera sequence. The original civic terminal, static parked airframes, curved taxiway joins and landside woodlots add context. The synthetic baggage approach is visually mapped to the cargo side of the assigned aircraft. The opening uses the new apron panorama. These display aircraft have no operational authority. The apron treatment removes a conspicuous rectangular repair patch. Wide views remain sparse and some pavement detail repeats. The narrated film favors the side view of the baggage train during recovery and uses a clearer service-detail interval. Its voice is synthesized locally and listening quality remains unverified. The film remains a review draft. Windows displayed a firewall permission prompt during interactive rehearsal. No permission was granted.

## Architecture

```mermaid
flowchart LR
  Scenario[Validated synthetic scenario] --> Engine[Deterministic C++23 simulator]
  Safety[Routing and safety validation] --> Engine
  Engine --> State[Authoritative snapshots and events]
  State --> CLI[CLI and regression tools]
  State --> Adapter[Unreal presentation adapter]
  Adapter --> Viewer[Packaged airport viewer]
  Dressing[Visual-only synthetic scenery] --> Viewer
  KAUO[Evidence-constrained KAUO] -. DATA_BLOCKED .-> Boundary[No inferred operational geometry]
```

The simulator owns routes, assignments, vehicle states, service timing and recovery. Unreal renders snapshots and selects presentation cameras. Static scenery has no operational authority. The Demo Airport is fictional and is not a validated digital twin.

## Recovery sequence

```mermaid
sequenceDiagram
  participant S as C++23 simulator
  participant V as Unreal viewer
  S->>S: Primary baggage cart unavailable
  S->>S: Reassign task to backup cart
  S-->>V: Snapshot and event updates
  V->>V: Render assigned vehicle and aircraft
  S->>S: Complete remaining turnaround tasks
```

## Technical accomplishments

- Deterministic C++23 routing, resource contention, turnaround and disruption recovery.
- Snapshot-driven aircraft and GSE presentation with articulated baggage trains and original wheel hardware.
- Reproducible scenarios, packaged viewport capture and hash-bound evidence.
- Original GSE and airport dressing alongside documented permissively licensed supporting assets.
- [233/233 C++ regression tests](evidence/goal53/runtime/v876-ctest.log) and [13-view performance evidence](evidence/goal53/runtime/v876-shipping-reference-index.json). The v876 fixed samples measured 66.686 to 91.529 FPS and warmed Overview 69.940 to 71.360 FPS on the test host, with zero sampled frames above 500 ms. The [five-aircraft fixture](evidence/goal53/runtime/v765-cinematic-simulation-regression.json) completed five turnarounds with one reassignment and zero collisions or unresolved requests in repeated seed-42 and seed-50 runs.

## Run locally

From the repository root, build and validate the simulator.

```powershell
python tools/goal53/generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

For the packaged viewer, restore the pinned public Cesium dependency and follow the [build and launch instructions](docs/goal53-internship-demo-runbook.md). Launch the short recovery demonstration with

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1 -Windowed
```

The launcher selects the standard local Shipping package when available, then the local v876, v873, v861, v860, v857 and earlier packages. It uses the shorter live scenario by default. For the five-aircraft workload, use the command below.

```powershell
.\tools\goal53\launch_goal53_live_demo.ps1 -Scenario .\scenarios\internship_cinematic_showcase.yaml -PlaybackSpeed 20 -Windowed
```

The [v770 Shipping trace](evidence/goal53/runtime/v770-cinematic-shipping-live-trace.json) confirms five completions and one reassignment. Local packages are generated by the documented build workflow.

## Documentation

- [Goal 53 acceptance criteria and evidence matrix](docs/goal53-asset-first-production-visuals.md)
- [Live demonstration and packaging runbook](docs/goal53-internship-demo-runbook.md)
- [Showcase scenario](scenarios/internship_showcase.yaml) and [live scenario](scenarios/internship_live_demo.yaml)
- [Asset provenance and licensing](tools/goal53/assets/README.md)

RampLab is a development demonstration. Operational deployment, certified airport geometry and live airline dispatch are outside its verified scope.
