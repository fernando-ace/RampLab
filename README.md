# RampLab Airside Sim

RampLab is a deterministic C++23 airport ground-operations simulator with an Unreal Engine viewer. The synthetic scenario demonstrates taxiing, baggage service, turnaround coordination and recovery after a baggage-cart outage.

> **Goal 53 remains active.** The simulator and measured performance gates pass on the test host. Airport-wide visual sign-off and interactive rehearsal remain open. KAUO remains `DATA_BLOCKED`.

## Demonstration

[75-second packaged-runtime review film](artifacts/goal53-demo-readiness-v528/v532-scored-review.mp4) · [Film provenance](artifacts/goal53-demo-readiness-v528/v532-scored-review.json) · [Presenter runbook](docs/goal53-internship-demo-runbook.md)

| Aircraft service | Ground equipment |
| --- | --- |
| ![Packaged active aircraft service](evidence/goal53/after/v527-wheel-faces-full-active-aircraft-service.png) | ![Packaged equipment yard](evidence/goal53/after/v527-wheel-faces-full-gse-focused.png) |

[Airport overview](evidence/goal53/after/v527-wheel-faces-full-airport-overview.png) · [Film contact sheet](evidence/goal53/v532-wheel-review-contact.jpg) · [Full runtime suite](evidence/goal53/runtime/v527-wheel-faces-full-index.json)

The film uses actual packaged viewport footage at accelerated simulation speeds. Captions explain the recorded events. A separate [90-second Shipping live run](artifacts/goal53-demo-readiness-v539/v539-live-shipping.mp4) demonstrates the shorter presenter scenario. Its [contact sheet](evidence/goal53/v539-live-shipping-contact.jpg) shows the automatic camera sequence. Wide views remain sparse and pavement detail repeats. Windows displayed a firewall permission prompt during interactive rehearsal. No permission was granted.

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
- [232/232 C++ regression tests](evidence/goal53/runtime/v459-simulator-regression.json) and [13-view performance evidence](evidence/goal53/runtime/v527-wheel-faces-full-index.json). Fixed samples measured 51.1–64.7 FPS and warmed Overview 54.8–56.8 FPS on the test host, with zero sampled frames above 500 ms.

## Run locally

From the repository root, build and validate the simulator.

```powershell
python tools/goal53/generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

For the packaged viewer, restore the pinned public Cesium dependency and follow the [build and launch instructions](docs/goal53-internship-demo-runbook.md). The launcher defaults to the local v538 Shipping package and the shorter live scenario.

## Documentation

- [Goal 53 acceptance criteria and evidence matrix](docs/goal53-asset-first-production-visuals.md)
- [Live demonstration and packaging runbook](docs/goal53-internship-demo-runbook.md)
- [Showcase scenario](scenarios/internship_showcase.yaml) and [live scenario](scenarios/internship_live_demo.yaml)
- [Asset provenance and licensing](tools/goal53/assets/README.md)

RampLab is a development demonstration. Operational deployment, certified airport geometry and live airline dispatch are outside its verified scope.
