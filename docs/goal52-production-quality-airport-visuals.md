# RampLab Goal 52 — Synthetic Airport Visual Environment

**Status: IN PROGRESS.** This work adds useful presentation and inspection features, but the current rendered airport does not meet the Goal 52 visual acceptance bar. In particular, pavement is still mostly flat, the aircraft and service vehicles remain primitive, and the environment is sparse. The evidence and limitations below are intended to make that gap reviewable.

## Source and architecture

- Branch: `goal52-production-quality-airport-visuals`
- Required base: `625e1a3918b065cf132c567d37f7303543a388ab`
- Goal 52 source commits: `ae0c1f18b7077cdcdcb4c5b24f9025ccd49d7c99`, `36f1a07b1d2b7faaeeb62e1f2360da69f72aae54`, `65f39cd3bd3941b2483ca55e691710e25ea0540c`, `aab3449db809030537b64658c80447984fd0ce2f`, `5f035b1894d4f8181e00a522689073c645c5eb02`
- Worktree: `C:\Users\Ferna\.codex\worktrees\goal52-production-quality-airport-visuals\RampLab`
- The C++23 simulator remains authoritative for airport design, scenario timing, aircraft and vehicle identity, routes, services, and state. Unreal consumes simulator snapshots and derives presentation meshes from that data.
- The simulator sources and `scenarios/ramplab_demo_airport.yaml` are unchanged from the base. No KAUO geometry or operational permissions were added.

## Visual and interaction changes

- Differentiated simulator-design runway, taxiway, apron, service-road and turf colors. Added runway edges, centerline and thresholds, runway designation, taxi centerlines, hold-short bars, stand labels and stand lead-in markings. Added 1,503 static, non-colliding apron panel instances in four subtle material variants; the newest Gate A1 capture and runtime log are indexed as `apron_surface_detail` in the manifest.
- Added procedural terminal and service-building detail, a non-colliding instanced perimeter fence, windsock, ramp light poles and static depot baggage carts. These are scene dressing only and do not enter the simulator entity roster.
- Added a rounded procedural fuselage, instanced cabin windows, darker engine pods, cockpit glazing, accent fin/stripe, visible landing gear and service-vehicle cab, glass and wheel parts. Vehicle transforms remain snapshot-driven. The latest aircraft-window captures are retained as exploratory evidence; they confirm the window transform but still show the primitive silhouette and sparse apron, so they do not replace the canonical reference captures.
- Added Operations, Gate A1 and Cinematic camera presets; tightened the synthetic airport overview. Existing Runway and Follow Aircraft presets are also captured.
- Presentation mode hides entity labels and route topology by default. `-RampLabDebug` enables labels and route diagnostics at startup; F3 toggles the same mode in the viewer. The command-line debug and presentation captures are verified. A live focused runtime probe verified F3 toggling from presentation to debug and back; `runtime-f3-live-transition3.log` records both events. The earlier polling-based probe did not register a short key press, so the viewer now binds the key to an Unreal input event.
- All airport surfaces and decoration use Unreal engine basic meshes and procedural material instances. No marketplace or external art assets were imported, so no third-party visual asset license was introduced.

## Geometry and simulator regression

`evidence/goal52/geometry-validation.json` records the coordinate mapping and checks against the unchanged scenario SHA-256 `DD7B945686295F32E963E1E33D3DBAC2F22B26E3E0636CB30BC6F48E0163F31C`.

- Runway RWY09/27 thresholds are (-700, 0) and (700, 0) metres: 1,400 m × 30 m, projected to 140,000 cm × 3,000 cm.
- Five stand centers, service-road and operational-surface bounds, and `(x, y, z) metres -> (100x, -100y, 100z) cm` are recorded in the validation file.
- Static decoration has collision disabled. The six-metre runway shoulder is a documented visual offset; it does not change the simulator runway.
- Release CTest: 232/232 passed, including replay determinism, geometry conversion and Demo Airport loader coverage. Full output is in `evidence/goal52/simulator-ctest.log`.
- Fresh seed-50 replay: 5/5 turnarounds completed; 2 arrivals and 5 departures; 30/30 mobile service requests completed; zero failed objectives, unresolved service requests, collisions, deadlocks or safety failures. Machine results and events are in `simulator-metrics.json` and `simulator-events.jsonl`.

## Unreal build and runtime evidence

Both UE 5.8.3 Win64 Development targets were built successfully from the final source state:

- `RampLabViewerEditor Win64 Development` — succeeded.
- `RampLabViewer Win64 Development` — succeeded.

The actual interactive game world was exercised with `UnrealEditor.exe -game`; launches requested a 1600×900 window and the captured PNGs are 1280×800 on this desktop. Captures, commands, simulation time and runtime logs are indexed in `evidence/goal52/manifest.json`. The captures include overview, active fueling beside G1, pushback/taxi transition, runway/taxiway, low-angle cinematic, presentation mode and debug mode. The Goal 51 baseline is `evidence/goal51/hero-turnaround.png` (SHA-256 `31675CD35D980BB55684244FEA913B4E0B1E9AB8B66345BEBC3D5841E0BB96A9`).

During clean single-process sessions, the service, cinematic and presentation captures reported 52.9, 52.4 and 55.9 FPS. The latest apron-panel capture reported 57.0 FPS and a maximum frame delta of 0.242 seconds. A separate warm runtime reported 51.1–56.8 FPS. Those sessions reported zero frames over 500 ms and maximum frame deltas of 0.205–0.355 seconds. Other early or cold runtime samples dipped below 45 FPS (down to 29.7); therefore the 45 FPS target is not yet reliable across launches. `runtime-performance-final.log` and each capture log retain the raw readings.

Directly launching the un-packaged Development game executable did not enter a game session because its Global shader library is not staged outside a packaged build. That attempt is retained in `runtime-final-overview.log`; runtime verification used the Editor's `-game` path instead.

## Current visual limitations and remaining acceptance work

The goal remains open. Current screenshots still show mostly flat gray pavement despite the new close-view apron joints; texture and roughness remain weak, distant markings faint, buildings and airport infrastructure sparse, and aircraft/GSE visibly primitive. The rounded fuselage and window instances improve the aircraft silhouette, but do not close that gap. Fresh Gate A1 telemetry measured 46.3 FPS shortly before the capture and 45.4 FPS afterward, with a 0.400-second maximum frame delta and no frames over 500 ms; a cinematic aircraft run measured 50.5 FPS before and 44.9 FPS after. Performance therefore remains near the threshold and varies by launch. The live F3 transition is verified after replacing polling with an input event binding. The new aircraft iteration images are non-canonical; use the full capture set to assess the remaining visual gap.

This is a fictional synthetic Demo Airport. **KAUO remains `DATA_BLOCKED`; no KAUO reconstruction or accuracy claim is made.**

No push, merge, pull request or deployment was performed. The primary checkout was not modified.
