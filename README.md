# RampLab Airside Sim

RampLab is a deterministic C++23 airport ground-operations simulator with an Unreal Engine viewer. The synthetic scenario demonstrates taxiing, baggage service, turnaround coordination and recovery after a baggage-cart outage.

> **Goal 53 remains active.** The simulation and performance gates pass on the test host. Airport-wide visual sign-off and interactive presenter rehearsal remain open. KAUO remains `DATA_BLOCKED`.

## Demonstration

[75-second packaged-runtime review film](artifacts/goal53-demo-readiness-20261217/v484-interstand-scored-review.mp4) · [Film provenance](artifacts/goal53-demo-readiness-20261217/v484-interstand-scored-review.json) · [Presenter runbook](docs/goal53-internship-demo-runbook.md)

| Aircraft service | Ground equipment |
| --- | --- |
| ![Packaged active aircraft service](evidence/goal53/after/v477-interstand-full-active-aircraft-service.png) | ![Packaged equipment yard](evidence/goal53/after/v477-interstand-full-gse-focused.png) |

[Airport overview](evidence/goal53/after/v477-interstand-full-airport-overview.png) · [Film contact sheet](evidence/goal53/v484-interstand-review-contact.jpg) · [Complete runtime suite](evidence/goal53/runtime/v477-interstand-full-index.json)

The 75-second review film uses actual packaged viewport footage at accelerated playback speeds. Captions explain the recorded simulator events. The wide views still show sparse terrain and repeated pavement, and the live control rehearsal encountered a Windows Security prompt. No firewall permission was granted.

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

## Technical accomplishments

- Deterministic C++23 routing, resource contention, turnaround and disruption recovery.
- Snapshot-driven aircraft and GSE presentation with articulated baggage trains.
- Reproducible scenarios, packaged viewport capture and hash-bound evidence.
- Original GSE and airport dressing alongside documented permissively licensed supporting assets.
- [232/232 C++ regression tests](evidence/goal53/runtime/v459-simulator-regression.json) and [13-view performance evidence](evidence/goal53/runtime/v477-interstand-full-index.json). Fixed samples measured 62.4–82.2 FPS and warmed Overview 67.7–70.0 FPS on the test host, with zero sampled frames above 500 ms.

## Run locally

From the repository root, build and validate the simulator.

```powershell
python tools/goal53/generate_internship_showcase_scenario.py --check
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
.\build\Release\airside_cli.exe --scenario scenarios\internship_showcase.yaml --seed 42 --record-events .\artifacts\internship-showcase-events.jsonl
```

For the packaged viewer, restore the pinned public Cesium dependency and follow the [build and launch instructions](docs/goal53-internship-demo-runbook.md). The launcher defaults to the local Shipping package when available.

## Documentation

- [Goal 53 acceptance criteria and evidence matrix](docs/goal53-asset-first-production-visuals.md)
- [Live demonstration and packaging runbook](docs/goal53-internship-demo-runbook.md)
- [Synthetic scenario](scenarios/internship_showcase.yaml)
- [Asset provenance and licensing](tools/goal53/assets/README.md)

RampLab is a development demonstration. Operational deployment, certified airport geometry and live airline dispatch are outside its verified scope.
