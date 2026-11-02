# RampLab Goal 52 — Synthetic Airport Visual Environment

**Status: IN PROGRESS.** Textured airport surfaces now add asphalt, concrete, and turf variation, and simulator-driven aircraft now use a project-owned regional jet mesh. The rendered airport still does not meet the Goal 52 visual acceptance bar: service vehicles remain primitive, the new jet needs richer detail and better framing, and airport infrastructure remains sparse.

## Source and architecture

- Branch: `goal52-production-quality-airport-visuals`
- Required base: `625e1a3918b065cf132c567d37f7303543a388ab`
- Goal 52 source commits: `ae0c1f18b7077cdcdcb4c5b24f9025ccd49d7c99`, `36f1a07b1d2b7faaeeb62e1f2360da69f72aae54`, `65f39cd3bd3941b2483ca55e691710e25ea0540c`, `aab3449db809030537b64658c80447984fd0ce2f`, `5f035b1894d4f8181e00a522689073c645c5eb02`, `97e2a4f2a33d11759c33bf4de0d806c25e69d8d3`, `16568e63321788fa3eeaf5ff6528a7ae336165a5`, `87663eb18a545759fd95ebae2220ba383bebc880`, `77f04a25eebea237394771db67c914da566206e3`
- Worktree: `C:\Users\Ferna\.codex\worktrees\goal52-production-quality-airport-visuals\RampLab`
- The C++23 simulator remains authoritative for airport design, scenario timing, aircraft and vehicle identity, routes, services, and state. Unreal consumes simulator snapshots and derives presentation meshes from that data.
- The simulator sources and `scenarios/ramplab_demo_airport.yaml` are unchanged from the base. No KAUO geometry or operational permissions were added.

## Visual and interaction changes

- Differentiated simulator-design runway, taxiway, apron, service-road and turf surfaces. The latest iteration applies world-projected asphalt, concrete, and turf base-color textures with restrained tint and scalar roughness. Runway and taxi surfaces use dark and mid-tone asphalt; the apron uses concrete and 3,000 static, non-colliding panel instances in four low-contrast variants; turf uses a low-strength texture blend to avoid the earlier mottled pattern. Runway edges, centerline and thresholds, taxi centerlines, hold-short bars, stand labels and stand lead-in markings remain geometry-aligned. The pavement iterations and latest overview capture are recorded in the manifest.
- Added procedural terminal and service-building detail, a non-colliding instanced perimeter fence, windsock, ramp light poles and static depot baggage carts. These are scene dressing only and do not enter the simulator entity roster.
- Added a rounded procedural fuselage, instanced cabin windows, darker engine pods, cockpit glazing, accent fin/stripe, visible landing gear and service-vehicle cab, glass and wheel parts. Vehicle transforms remain snapshot-driven. A later iteration changes the wing to a rounded ellipsoid, adds amber fuel-tanker bands and brighter tanker material, correlates presentation placement with active simulator service-task metadata, and refines apron panel scale and color selection. The apron experiment uses 8 × 6 m slabs in 3,000 static instances. A high-contrast palette trial created a visible checkerboard and was corrected; the follow-up shows finer low-contrast joints. The resulting capture still reads as a small block under the aircraft, so the service-placement change is not visually accepted. An 80-instance non-colliding tree line is placed beyond simulator-authored surfaces; the overview capture shows it as sparse points at that camera scale. These remain exploratory refinements.
- Replaced the primitive aircraft fuselage with a project-owned static mesh authored by `tools/goal52/create_regional_jet.py` and imported from `tools/goal52/assets/SM_GenericRegionalJet.fbx`. The approximately 31.8 × 32.9 × 7.35 m generic twin-engine regional jet has six named material sections for body, glass, livery, engine, tires and landing gear. Unreal assigns the presentation materials at runtime, disables mesh collision, and continues to apply simulator-derived position and heading; a sphere fallback remains if the mesh asset is unavailable. The source FBX and import script provide regeneration provenance. The milestone capture shows a recognizable aircraft silhouette during active AX101 fueling, but at wide framing and with less detail than the final acceptance bar requires.
- Added Operations, Gate A1 and Cinematic camera presets; tightened the synthetic airport overview. Existing Runway and Follow Aircraft presets are also captured.
- Presentation mode hides entity labels and route topology by default. `-RampLabDebug` enables labels and route diagnostics at startup; F3 toggles the same mode in the viewer. The command-line debug and presentation captures are verified. A live focused runtime probe verified F3 toggling from presentation to debug and back; `runtime-f3-live-transition3.log` records both events. The earlier polling-based probe did not register a short key press, so the viewer now binds the key to an Unreal input event.
- Airport geometry and static decoration use Unreal engine basic meshes and instancing. The project now includes three source base-color maps generated specifically for this synthetic scene with OpenAI image generation, plus a reusable Unreal material and authoring script. No marketplace or third-party art assets were imported; the source maps and material graph are retained in the repository for provenance and regeneration.

## Geometry and simulator regression

`evidence/goal52/geometry-validation.json` records the coordinate mapping and checks against the unchanged scenario SHA-256 `DD7B945686295F32E963E1E33D3DBAC2F22B26E3E0636CB30BC6F48E0163F31C`.

- Runway RWY09/27 thresholds are (-700, 0) and (700, 0) metres: 1,400 m × 30 m, projected to 140,000 cm × 3,000 cm.
- Five stand centers, service-road and operational-surface bounds, and `(x, y, z) metres -> (100x, -100y, 100z) cm` are recorded in the validation file.
- Static decoration has collision disabled. The six-metre runway shoulder is a documented visual offset; it does not change the simulator runway.
- Release CTest: 232/232 passed, including replay determinism, geometry conversion and Demo Airport loader coverage. Full output is in `evidence/goal52/simulator-ctest.log`.
- Fresh seed-50 replay: 5/5 turnarounds completed; 2 arrivals and 5 departures; 30/30 mobile service requests completed; zero failed objectives, unresolved service requests, collisions, deadlocks or safety failures. Machine results and events are in `simulator-metrics.json` and `simulator-events.jsonl`.

## Unreal build and runtime evidence

Both UE 5.8.3 Win64 Development targets were built successfully from the regional-aircraft source state at `77f04a2`:

- `RampLabViewerEditor Win64 Development` — succeeded.
- `RampLabViewer Win64 Development` — succeeded.
- Logs: `build-RampLabViewerEditor-aircraft-model.log` and `build-RampLabViewer-aircraft-model.log`.

The actual interactive game world was exercised with `UnrealEditor.exe -game`; launches requested a 1600×900 window and the captured PNGs are 1280×800 on this desktop. Captures, commands, simulation time and runtime logs are indexed in `evidence/goal52/manifest.json`. The captures include overview, active fueling beside G1, pushback/taxi transition, runway/taxiway, low-angle cinematic, presentation mode and debug mode. The Goal 51 baseline is `evidence/goal51/hero-turnaround.png` (SHA-256 `31675CD35D980BB55684244FEA913B4E0B1E9AB8B66345BEBC3D5841E0BB96A9`).

During clean single-process sessions, the service, cinematic and presentation captures reported 52.9, 52.4 and 55.9 FPS. The latest apron-panel capture reported 57.0 FPS and a maximum frame delta of 0.242 seconds. A fresh Gate A1 reference capture measured 59.2 FPS near the screenshot, 57.4 FPS afterward, no frames over 500 ms, and a 0.400-second maximum frame delta. The textured overview capture measured 55.6 FPS immediately before the screenshot and 55.3 FPS afterward, with no frames over 500 ms and a 0.400-second maximum frame delta. Its first cold sample was 41.9 FPS; this remains recorded alongside the warm reference-window measurements. `runtime-performance-final.log` and the capture logs retain the raw readings.

Directly launching the un-packaged Development game executable did not enter a game session because its Global shader library is not staged outside a packaged build. That attempt is retained in `runtime-final-overview.log`; runtime verification used the Editor's `-game` path instead.

## Current visual limitations and remaining acceptance work

The goal remains open. The surface maps improve close and mid-distance pavement detail, but the latest overview still reads as largely plain turf and concrete from that camera scale. Markings remain faint at distance and buildings and airport infrastructure are sparse. The new regional jet is recognizable, but the service equipment remains blocky and the aircraft still lacks enough small detail for a production-quality acceptance. The regional-jet runtime capture logged simulation time 69 with AX101 at G1 and its Fueling task active; the 16 telemetry samples ranged from 52.4 to 61.1 FPS, with a 0.400-second maximum frame delta and no frames over 500 ms. The latest textured overview reached 55.6 FPS near its screenshot, with no frames over 500 ms. Live F3 presentation/debug transitions and the earlier simulator regression remain verified. Follow-camera framing trials are retained as non-canonical iteration evidence; the final milestone capture uses the established Cinematic preset. The wider visual transformation, GSE replacement and denser infrastructure remain outstanding.

This is a fictional synthetic Demo Airport. **KAUO remains `DATA_BLOCKED`; no KAUO reconstruction or accuracy claim is made.**

No push, merge, pull request or deployment was performed. The primary checkout was not modified.

### Latest iteration evidence (2026-11-02)

The latest source milestone is `77f04a2`. Both fresh UE 5.8.3 editor and game builds succeeded. `aircraft-regional-jet-iteration.png` is a runtime capture of the new mesh at G1 while AX101 fueling was active. Its log reports 52.4–61.1 FPS, zero >500 ms frames, and a 0.400-second maximum frame delta. The source FBX, Blender authoring script, Unreal import script, imported asset, authoring/import logs and both build logs are retained. `overview-grass-blended-final.png` remains the current broad airport reference for low-strength turf plus textured asphalt/concrete; its log reports 55.6 FPS before and 55.3 FPS after capture. The surface and aircraft images show incremental improvements, not the full airport transformation, so status remains IN PROGRESS.
