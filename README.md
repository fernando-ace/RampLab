# RampLab Airside Sim

RampLab is an airport ground-operations simulator built around a deterministic C++23 engine, with an Unreal Engine viewer for presenting its state. The simulator owns aircraft and vehicle state, routing, resource contention, service turnarounds, and disruption recovery. Unreal consumes snapshots and events; it does not choose operations or invent movement.

> **Goal 53 is still in progress and not ready for an employer presentation.** The latest complete packaged fixed-view suite remains v152: its 12 canonical views sampled 70.9–87.9 FPS, and the 45.52-second warmed Overview sampled 60.2–64.2 FPS, with zero sampled frames over 500 ms. The best complete event-story capture is the v173 90-second packaged-runtime take: 29.92 observed capture FPS, 75.79 average runtime tick FPS, zero sampled frames over 500 ms, and the full backup-reassignment/departure sequence. The v187 Development launch opens on an arriving-aircraft follow view at 12× and labels the airport as synthetic. The [v188 Shipping live-launch check](evidence/goal53/internship-demo-readiness-20261215/v188-shipping-live-demo/assessment.json) showed the synthetic operations panel without a Windows Security dialog and with no process listener on port 1985. The airport still has flat terrain, sparse dressing, and large empty areas; the visual gate remains failed. See the [v173 full-story contact sheet](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-contact.jpg), [v178 aircraft-and-baggage view](evidence/goal53/internship-demo-readiness-20261211/v178-preview-last-frame.png), [v187 assessment](evidence/goal53/internship-demo-readiness-20261215/v187-live-launch-assessment.json), and [full pass/fail report](docs/goal53-asset-first-production-visuals.md). The Goal 52/53 acceptance thresholds remain unchanged.

**v170 presentation review cut:** [75-second captioned packaged-runtime video](evidence/goal53/internship-demo-readiness-20261211/v170-captioned-showcase.mp4), [captioned-file contact sheet](evidence/goal53/internship-demo-readiness-20261211/v170-captioned-contact.jpg), and [capture/caption provenance](evidence/goal53/internship-demo-readiness-20261211/v170-captioned-showcase.json). Captions narrate log-verified simulator events and preserve the runtime frames. This is a clearer engineering review cut, not employer-ready: airport-wide sparse scenery and flat terrain still fail the visual gate.

**v171 live-launch proof:** the [one-command packaged demo launcher](tools/goal53/launch_goal53_live_demo.ps1) was exercised with the internship fixture; its [first-frame runtime capture](evidence/goal53/internship-demo-readiness-20261211/v171-live-workflow-startup.png) and [hash-bound assessment](evidence/goal53/internship-demo-readiness-20261211/v171-live-workflow-assessment.json) confirm actual package startup. Visual acceptance remains failed.

**v173 full-story capture:** [captioned 90-second packaged-runtime video](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-full-scenario.mp4) and [contact sheet](evidence/goal53/internship-demo-readiness-20261211/v173-captioned-contact.jpg). It shows the deterministic disruption/reassignment, baggage recovery, and three-aircraft departure sequence at 29.92 observed capture FPS. The airport-wide visuals still fail the Goal 53 presentation gate.

**v178 packaged camera review:** [runtime frame](evidence/goal53/internship-demo-readiness-20261211/v178-preview-last-frame.png) and [assessment](evidence/goal53/internship-demo-readiness-20261211/v178-camera-preview-assessment.json) keep the aircraft and assigned baggage train in one frame after testing angle and lens variants. The short preview does not meet the airport-wide visual bar or replace the canonical packaged suite. See the [current Goal 53 review and pass/fail matrix](docs/goal53-asset-first-production-visuals.md).

## Packaged runtime, current state

The latest complete packaged-runtime fixed-view suite is v152. The v169 supplementary video tests a lower aircraft/baggage composition while covering the simulator's recovery and departure sequence. It improves close-shot legibility but shows why the airport-wide visual result still fails.

![12-frame review sheet extracted from the actual v169 packaged runtime video; the service pairing is more legible, while wide views remain sparse](evidence/goal53/internship-demo-readiness-20261211/v169-packaged-showcase-contact.jpg)

![Contact sheet from the actual v152 packaged-runtime 12-view suite; aircraft and equipment are visible but the airport remains sparse](evidence/goal53/internship-demo-readiness-20261211/v152-near-field-tree-fixed-contact-sheet.jpg)

The latest accepted smooth-capture candidate remains an engineering review, not employer-ready footage. The 90-second v173 story is the current narration candidate; the airport visual gate, canonical performance rerun, and live rehearsal still need to pass before presentation.

**v147 motion-story evidence:** the actual package source video and runtime log are retained locally under `artifacts/goal53-demo-readiness-20261209/v147-caption-ready-demo/`. The 68-second [captioned review video](evidence/goal53/internship-demo-readiness-20261211/ramplab-internship-showcase-v147-source-cadence-review.mp4) preserves the source's variable timestamps (889 frames, no frame duplication). Its [assessment](evidence/goal53/internship-demo-readiness-20261211/v147-captioned-assessment.json) and [direct-runtime contact sheet](evidence/goal53/internship-demo-readiness-20261211/v147-packaged-contact-sheet.jpg) document the capture, but it fails smooth-motion and visual acceptance.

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
