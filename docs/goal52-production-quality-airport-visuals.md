# RampLab Goal 52 — Synthetic Airport Visual Environment

**Status: IN PROGRESS.** The synthetic airport has textured pavement, aligned markings, a simulator-driven regional jet, modeled fuel and baggage vehicles, and a terminal control tower. Runtime inspection found and corrected a wing-face generation defect and repeated component-name collisions that had suppressed pavement markings. The airport still needs more visual richness and stronger presentation compositions to meet the Goal 52 acceptance bar.

## Source and architecture

- Branch: `goal52-production-quality-airport-visuals`
- Required base: `625e1a3918b065cf132c567d37f7303543a388ab`
- Goal 52 source commits: `ae0c1f18b7077cdcdcb4c5b24f9025ccd49d7c99`, `36f1a07b1d2b7faaeeb62e1f2360da69f72aae54`, `65f39cd3bd3941b2483ca55e691710e25ea0540c`, `aab3449db809030537b64658c80447984fd0ce2f`, `5f035b1894d4f8181e00a522689073c645c5eb02`, `97e2a4f2a33d11759c33bf4de0d806c25e69d8d3`, `16568e63321788fa3eeaf5ff6528a7ae336165a5`, `87663eb18a545759fd95ebae2220ba383bebc880`, `77f04a25eebea237394771db67c914da566206e3`, `a26d6d47290f6741a29c26345a35d0c8e8646927`, `71e086c6dc7c8a4984add144b226489cab374c72`, `7a29b5974e47c4457534163674fa47eac2dee12c`, `4ead2a8172ac99185e86b30adad9e0503f01105c`, `ca119b0e55416986716bad707e6d3c7c816e97c3`, `d5e18f7d087643766e1713e9f1a98dd2b36e3f29`, `d799b0ba0114b29c5a14f4b7cec55f423251fc0b`, `b1b8cda32f4654a4b41b20b6d19dea17dcd9d8f0`, `492aad91423a1485a2444fa1511522b8dc9f0166`
- Worktree: `C:\Users\Ferna\.codex\worktrees\goal52-production-quality-airport-visuals\RampLab`
- The C++23 simulator remains authoritative for airport design, scenario timing, aircraft and vehicle identity, routes, services, and state. Unreal consumes simulator snapshots and derives presentation meshes from that data.
- The simulator sources and `scenarios/ramplab_demo_airport.yaml` are unchanged from the base. No KAUO geometry or operational permissions were added.

## Visual and interaction changes

- Differentiated simulator-design runway, taxiway, apron, service-road and turf surfaces. The latest iteration applies world-projected asphalt, concrete, and turf base-color textures with restrained tint and scalar roughness. Runway and taxi surfaces use dark and mid-tone asphalt; the apron uses concrete and 3,000 static, non-colliding panel instances in four low-contrast variants; turf uses a low-strength texture blend to avoid the earlier mottled pattern. Runway edges, centerline and thresholds, taxi centerlines, hold-short bars, stand labels and stand lead-in markings remain geometry-aligned. The pavement iterations and latest overview capture are recorded in the manifest.
- Added procedural terminal and service-building detail, a simulator-footprint-derived terminal tower, a non-colliding instanced perimeter fence, windsock, ramp light poles and static depot baggage carts. These are scene dressing only and do not enter the simulator entity roster. Repeated pavement segments now receive unique component names; the runtime overview shows runway dashes, taxi/service road segments, stand boxes and terminal massing that were previously lost to same-name component replacement. A follow-up iteration reduced tint spread among the 3,000 apron panels; the grid remains visible and is still under review.
- Added instanced runway-edge and taxiway-edge light housings at fixed intervals along the simulator runway endpoints and aircraft-allowed road centerlines. Runtime logs record 92 runway and 134 taxiway instances in the synthetic scene. These are visual-only and collision-free; the current daylight views do not yet make every housing individually legible.
- Added a rounded procedural fuselage, a face-correct swept wing, instanced cabin windows, darker engine pods, cockpit glazing, accent fin/stripe, visible landing gear and service-vehicle cab, glass and wheel parts. Vehicle transforms remain snapshot-driven. Fuel and baggage vehicles now use project-owned, six-slot FBX meshes; import logs record their named slots and bounds. Active-service placement remains derived from simulator task metadata; the fuel tanker now uses a visually offset, outboard presentation position and a darker metal tank with safety-orange sections. The apron uses 8 × 6 m slabs in 3,000 static instances. An 80-instance non-colliding tree line remains sparse at overview scale. These are incremental synthetic-scene refinements, not a final art pass.
- Replaced the primitive aircraft fuselage with a project-owned static mesh authored by `tools/goal52/create_regional_jet.py` and imported from `tools/goal52/assets/SM_GenericRegionalJet.fbx`. The approximately 31.8 × 32.9 × 7.35 m generic twin-engine regional jet has six named material sections for body, glass, livery, engine, tires and landing gear. Unreal assigns the presentation materials at runtime, disables mesh collision, and continues to apply simulator-derived position and heading; a sphere fallback remains if the mesh asset is unavailable. The source FBX and import script provide regeneration provenance. The milestone capture shows a recognizable aircraft silhouette during active AX101 fueling, but at wide framing and with less detail than the final acceptance bar requires.
- Enlarged the cabin-window ellipsoids and widened/lowered the livery stripe in the aircraft source mesh. Reimported to the same six-slot static mesh without changing its bounds or simulator transforms. The active-fueling Cinematic iteration shows these details in the actual Unreal runtime; at airport-scale framing they remain small. Mesh source, imported asset, logs and capture are indexed in the manifest; this remains iteration evidence.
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

Both UE 5.8.3 Win64 Development targets were rebuilt successfully from the active-service camera source state at `492aad9`:

- `RampLabViewerEditor Win64 Development` — succeeded.
- `RampLabViewer Win64 Development` — succeeded.
- Logs: `build-RampLabViewerEditor-service-axis-camera-final.log` and `build-RampLabViewer-service-axis-camera-final-game.log`.

The actual interactive game world was exercised with `UnrealEditor.exe -game`; launches requested a 1600×900 window and the captured PNGs are 1280×800 on this desktop. Captures, commands, simulation time and runtime logs are indexed in `evidence/goal52/manifest.json`. The captures include overview, active fueling beside G1, pushback/taxi transition, runway/taxiway, low-angle cinematic, presentation mode and debug mode. The Goal 51 baseline is `evidence/goal51/hero-turnaround.png` (SHA-256 `31675CD35D980BB55684244FEA913B4E0B1E9AB8B66345BEBC3D5841E0BB96A9`).

During clean single-process sessions, the edge-light overview reported 61.3 FPS near its reference capture, no frames over 500 ms and a maximum frame delta of 0.228 seconds. The cinematic iteration reported 61.8 FPS near its screenshot, no frames over 500 ms and a maximum frame delta of 0.219 seconds. The active-fueling follow view reported 60.1 FPS near its screenshot, no frames over 500 ms and a maximum frame delta of 0.223 seconds. Its log reports 92 runway and 134 taxiway edge-light instances. The scene retains 3,000 apron panels, 158 fence instances and 80 tree instances, all static dressing collision-free. Earlier cold-start readings below 45 FPS remain recorded in the manifest.

Directly launching the un-packaged Development game executable did not enter a game session because its Global shader library is not staged outside a packaged build. That attempt is retained in `runtime-final-overview.log`; runtime verification used the Editor's `-game` path instead.

## Current visual limitations and remaining acceptance work

The goal remains open. The per-frame camera clamp now permits the authored Cinematic and Follow Vehicle ranges. The Follow Vehicle view uses a lower angle and, during an active service, derives its azimuth from the serviced aircraft heading. The capture shows AX101 and the fuel tanker during active fueling, though the tanker remains partly occluded by the fuselage and wing. The closer Cinematic capture gives the aircraft and stand more frame area while retaining the terminal and other gates. The overview still reads as a sparse, stylized low-poly scene with broad turf and concrete fields. The daylight light housings are too small to read clearly at airport overview scale. These views are iteration evidence, not replacement final references. F3 presentation/debug transitions and the simulator regression remain verified. A more convincing environment and polished set of overview, service, taxi, runway, cinematic, debug, and presentation captures remain outstanding.

This is a fictional synthetic Demo Airport. **KAUO remains `DATA_BLOCKED`; no KAUO reconstruction or accuracy claim is made.**

No push, merge, pull request or deployment was performed. The primary checkout was not modified.

### Latest iteration evidence (2026-11-03)

The latest source milestone is `492aad9`. `follow-vehicle-service-axis-iteration.png` shows AX101 during active fueling at simulation second 65. The Follow Vehicle camera tracks the assigned service vehicle at a low angle and uses the serviced aircraft heading for its azimuth. Runtime telemetry near capture is 59.6 FPS, with no frames over 500 ms; the full maximum frame delta is recorded in the log. Editor and game targets both built successfully. The tanker remains partly occluded by the aircraft, and the airport still requires a broader visual art pass. The medium-angle Apron, camera-clamp, apron-material and regional-jet detail evidence remain indexed in the manifest. These are iteration captures; the goal remains IN_PROGRESS.
