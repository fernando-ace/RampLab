# RampLab Goal 52 — Synthetic Airport Visual Environment

**Status: IN PROGRESS.** This work adds useful presentation and inspection features, but the current rendered airport does not meet the Goal 52 visual acceptance bar. In particular, pavement is still mostly flat, the aircraft and service vehicles remain primitive, and the environment is sparse. The evidence and limitations below are intended to make that gap reviewable.

## Source and architecture

- Branch: `goal52-production-quality-airport-visuals`
- Required base: `625e1a3918b065cf132c567d37f7303543a388ab`
- Goal 52 source commits: `ae0c1f18b7077cdcdcb4c5b24f9025ccd49d7c99`, `36f1a07b1d2b7faaeeb62e1f2360da69f72aae54`, `65f39cd3bd3941b2483ca55e691710e25ea0540c`, `aab3449db809030537b64658c80447984fd0ce2f`, `5f035b1894d4f8181e00a522689073c645c5eb02`, `97e2a4f2a33d11759c33bf4de0d806c25e69d8d3`, `16568e63321788fa3eeaf5ff6528a7ae336165a5`
- Worktree: `C:\Users\Ferna\.codex\worktrees\goal52-production-quality-airport-visuals\RampLab`
- The C++23 simulator remains authoritative for airport design, scenario timing, aircraft and vehicle identity, routes, services, and state. Unreal consumes simulator snapshots and derives presentation meshes from that data.
- The simulator sources and `scenarios/ramplab_demo_airport.yaml` are unchanged from the base. No KAUO geometry or operational permissions were added.

## Visual and interaction changes

- Differentiated simulator-design runway, taxiway, apron, service-road and turf colors. Added runway edges, centerline and thresholds, runway designation, taxi centerlines, hold-short bars, stand labels and stand lead-in markings. Added 1,503 static, non-colliding apron panel instances in four subtle material variants; the newest Gate A1 capture and runtime log are indexed as `apron_surface_detail` in the manifest.
- Added procedural terminal and service-building detail, a non-colliding instanced perimeter fence, windsock, ramp light poles and static depot baggage carts. These are scene dressing only and do not enter the simulator entity roster.
- Added a rounded procedural fuselage, instanced cabin windows, darker engine pods, cockpit glazing, accent fin/stripe, visible landing gear and service-vehicle cab, glass and wheel parts. Vehicle transforms remain snapshot-driven. A later iteration changes the wing to a rounded ellipsoid, adds amber fuel-tanker bands and brighter tanker material, correlates presentation placement with active simulator service-task metadata, and refines apron panel scale and color selection. The apron experiment uses 8 × 6 m slabs in 3,000 static instances. A high-contrast palette trial created a visible checkerboard and was corrected; the follow-up shows finer low-contrast joints. The resulting capture still reads as a small block under the aircraft, so the service-placement change is not visually accepted. An 80-instance non-colliding tree line is placed beyond simulator-authored surfaces; the overview capture shows it as sparse points at that camera scale. These remain exploratory refinements.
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

Both UE 5.8.3 Win64 Development targets were built successfully from the source state at `16568e6`:

- `RampLabViewerEditor Win64 Development` — succeeded.
- `RampLabViewer Win64 Development` — succeeded.

The actual interactive game world was exercised with `UnrealEditor.exe -game`; launches requested a 1600×900 window and the captured PNGs are 1280×800 on this desktop. Captures, commands, simulation time and runtime logs are indexed in `evidence/goal52/manifest.json`. The captures include overview, active fueling beside G1, pushback/taxi transition, runway/taxiway, low-angle cinematic, presentation mode and debug mode. The Goal 51 baseline is `evidence/goal51/hero-turnaround.png` (SHA-256 `31675CD35D980BB55684244FEA913B4E0B1E9AB8B66345BEBC3D5841E0BB96A9`).

During clean single-process sessions, the service, cinematic and presentation captures reported 52.9, 52.4 and 55.9 FPS. The latest apron-panel capture reported 57.0 FPS and a maximum frame delta of 0.242 seconds. A fresh Gate A1 reference capture measured 59.2 FPS near the screenshot, 57.4 FPS afterward, no frames over 500 ms, and a 0.400-second maximum frame delta. The latest overview run ranged from 51.4–53.5 FPS. The Goal 52 target of at least 45 FPS during reference capture was met in this fresh capture; lower cold-start and post-capture samples (including 29.7 and an earlier 44.9 FPS sample) remain recorded as runtime variability. `runtime-performance-final.log` and each capture log retain the raw readings.

Directly launching the un-packaged Development game executable did not enter a game session because its Global shader library is not staged outside a packaged build. That attempt is retained in `runtime-final-overview.log`; runtime verification used the Editor's `-game` path instead.

## Current visual limitations and remaining acceptance work

The goal remains open. Current screenshots still show mostly flat gray pavement despite the new close-view apron joints; texture and roughness remain weak, distant markings faint, buildings and airport infrastructure sparse, and aircraft/GSE visibly primitive. The rounded fuselage and window instances improve the aircraft silhouette, but do not close that gap. The latest fresh Gate A1 run logged simulator time 68 while AX101 fueling was active and reached 59.2 FPS near its reference screenshot, with a 0.400-second maximum frame delta and no frames over 500 ms. The live F3 transition is verified after replacing polling with an input event binding. New ellipsoidal-wing, tree-line, and active-service images remain non-canonical; they show incremental changes while the aircraft/GSE are still primitive and the environment sparse.

This is a fictional synthetic Demo Airport. **KAUO remains `DATA_BLOCKED`; no KAUO reconstruction or accuracy claim is made.**

No push, merge, pull request or deployment was performed. The primary checkout was not modified.

### Latest iteration evidence (2026-11-02)

The latest source milestone is 16568e6. Fresh editor/game builds succeeded for UE 5.8.3. `aircraft-active-service-task-correlated.png` records AX101 fueling at simulator time 68; the runtime log records the fueling task start before and completion after the screenshot. The active truck does not read as naturally placed at this camera distance. `overview-tree-dressing-iteration.png` confirms 80 decorative tree instances were created, but they remain tiny at the overview scale. `apron-panel-contrast-iteration.png` preserves the failed high-contrast trial; `apron-panel-randomized-iteration.png` records the corrected 8 × 6 m, low-contrast variant. These captures and two earlier wing/tanker iterations are indexed as non-canonical hashes in `evidence/goal52/manifest.json`. The evidence does not meet the visual transformation acceptance bar, so status remains IN PROGRESS. The reference capture itself exceeded 45 FPS and had no >500 ms frames; historical low startup readings are retained but are not treated as a reference-capture failure. The follow-up apron panel capture reached 58.6 FPS near the screenshot, with no >500 ms frames.

