# RampLab Goal 52B — Visual Quality Recovery

**Status: IN_PROGRESS.** Diagnosis and replacement plan recorded before implementation. The current reference is Goal 52 source `fd526254a89e7929d8892211a730d7bd5055bd35`, packaged at evidence tip `d3f7c9cffb399d37e19fe20ed6569dfe28324bef`.

## Branch and authority boundaries

- Branch: `goal52b-visual-quality-recovery`
- Base: `d3f7c9cffb399d37e19fe20ed6569dfe28324bef` (Goal 52 evidence/docs tip)
- Required Goal 51 ancestor: `625e1a3918b065cf132c567d37f7303543a388ab`
- The branch is a direct child of the Goal 52 evidence tip; that tip includes source `fd526254a89e7929d8892211a730d7bd5055bd35`.
- The C++23 simulator remains authoritative for aircraft/GSE identity, pose, movement, airport design, and timed services. Unreal scenery must remain presentation-only. Do not edit simulator code, `scenarios/ramplab_demo_airport.yaml`, operational dimensions, route/clearance/service positions, or simulation timing.
- KAUO stays `DATA_BLOCKED`; no KAUO geometry may be used to fill synthetic-scene gaps.
- Original Goal 52 worktrees and their dirty/untracked iteration assets are protected and are not the source or destination for edits in this recovery worktree.

## Initial visual diagnosis

I inspected the eight committed Goal 52 runtime screenshots at 1280×800. They are actual game captures, not editor previews. The image files, camera/mode, simulation second, raw runtime logs, and their hashes are recorded in `evidence/goal52/manifest.json` and the machine-readable pack `evidence/goal52/goal52-current-fd52625-final-reference-pack.json`.

| View | Baseline capture | Specific failure seen |
|---|---|---|
| Whole-airport overview | `evidence/goal52/goal52-current-fd52625-final-overview.png`, 2129 s, Airport Overview, Presentation | Near-vertical framing compresses the scene into a long gray runway/apron strip. The five stand pads are mostly empty; terminal/tower and support structures are tiny; grass and horizon fill most pixels. Apron panels create a broad regular grid. It reads as a prototype layout, not an airport environment. |
| Active aircraft/service | `evidence/goal52/goal52-current-fd52625-final-active-service.png`, 57 s, Cinematic, Presentation | Aircraft is smooth white with sparse dark glazing, a cyan fin, weak engine/gear detail, and hard-edged surfaces; the fuel vehicle is a tiny low-detail shape. Stand is a large empty rectangle with almost no ground equipment or operational surface detail. The service event itself is real and logged. |
| Equipment yard | `evidence/goal52/goal52-current-fd52625-final-equipment-yard.png`, 465 s, Equipment Yard, Presentation | “Baggage train” resolves as isolated colored box carts; no clearly readable tractor/cab/wheels appear. Dark blank hangar wall and empty yard dominate. |
| Aircraft movement | `evidence/goal52/goal52-current-fd52625-final-taxiing.png`, 565 s, Follow Aircraft, Presentation | The generic white aircraft is visibly repeated along a narrow paved route in the captured traffic state. Aircraft forms are indistinguishable, wings dominate the corridor, and pavement has a coarse noisy texture without strong edge transitions. Inspect simulator poses before deciding whether this is expected queued traffic or a mirroring/camera issue; do not move aircraft to improve composition. |
| Runway and infrastructure | `evidence/goal52/goal52-current-fd52625-final-runway-taxiway.png`, 565 s, Runway, Presentation | Top-down view makes small centerline/threshold/stand details hard to read; support buildings are tiny blocks; turf is mostly a single olive field with sparse toy-like trees. No visible lighting/environment depth establishes scale. |
| Low cinematic | `evidence/goal52/goal52-current-fd52625-final-cinematic.png`, 564 s, Cinematic, Presentation | Empty stand fills the foreground. Hangar/terminal is a dark low silhouette, trees form a low repeated band, and the sky/terrain are flat. The framing does not hide the weak asset detail. |
| Debug | `evidence/goal52/goal52-current-fd52625-final-debug.png`, 565 s, Cinematic, Debug | Engineering overlays are appropriately present in this mode, but labels overlap the same weak scene and are difficult to read against the background. This mode is diagnostic rather than presentational. |
| Clean presentation | `evidence/goal52/goal52-current-fd52625-final-presentation.png`, 564 s, Cinematic, Presentation | Debug overlays are hidden correctly, but it matches the empty cinematic view: bare stand, plain apron, underspecified structures, and flat background. |

### Root causes ranked by visual impact

1. **Aircraft asset quality and scale readability:** the custom mesh has a generic regional-jet silhouette, but the white low-detail body, thin/simple wing faces, sparse windows, plain fin, small dark engine pods, and difficult-to-see landing gear make it look placeholder-like in the service and movement views. It needs a coherent short-haul twin-engine silhouette with smoothly lofted fuselage/nose/tail, readable wing thickness and control surfaces, nacelles/fan faces, cockpit and cabin glazing, gear/doors, multiple restrained material zones, and unique fictional livery. Keep the simulator transform and dimensions authoritative.
2. **GSE recognition:** the fuel truck and baggage vehicles have basic geometry, but close and yard views expose block shapes with little silhouette/material separation. The two staged trains are particularly poor: the tractor is obscured or absent at the current staging camera, while brightly colored cuboids read as crates. Need distinct tug tractor, wheels, cab glazing, chassis, drawbar, and low-sided luggage dollies; a fuel tanker needs a legible cab/tank/chassis, hose reel and service fittings. Preserve dynamic service vehicle poses.
3. **Apron and taxiway finish:** the apron uses 3,000 fixed 8×6 m panels. The visible grid is too regular and too strong over a huge uninterrupted pad; it competes with stand lines. The pavement color has low material hierarchy and limited aggregate/joint/wear cues. Taxiway texture is conspicuously speckled and lacks credible shoulder/edge transitions. Need authored asphalt/concrete materials with controlled macro/micro roughness, subtle aggregate, limited irregular joints and repaired patches, edge bands, rubber/wear marks, and clearly distinct pavement classes. Avoid a repeated checkerboard and preserve simulator-derived boundaries.
4. **Airport density and infrastructure scale:** terminal/tower, hangar, GSE depot, fuel facilities, and other support forms are small or plain and lack façade/roof/windows/doors/lighting/readable access. The large lawn/apron fields are visually unoccupied; there is no coherent landside parking/access or layered airfield edge. Add contextual details in simulator-defined footprints and only outside operational clearances/routes.
5. **Terrain/environment:** turf reads as flat olive material; terrain transitions are difficult to see; the tree asset is a small repeated/stylized crown that resembles a placeholder band at horizon. Add broad field color/noise and terrain modulation, multi-scale vegetation clusters and believable tree silhouettes, roadside margins, perimeter context, and horizon layering without changing the synthetic airport dimensions.
6. **Markings and scale cues:** markings exist and some are dimension-linked, but stand boxes are oversized as the dominant foreground graphic, signage is too small/dark, and centerlines/hold-short/threshold details are weak at the existing camera distance. Tune material contrast/width and add pavement/curb/equipment scale cues only where supported by synthetic data.
7. **Lighting and camera composition:** strong hard shadows, bright flat concrete, dark façade, muted green terrain, and an overcast-looking near-white horizon produce weak material separation. The Airport Overview is almost vertical; active-service and cinematic views leave too much unoccupied foreground. Use a consistent daylight/exposure hierarchy, softer but directional shadows, restrained atmospheric perspective, and cameras that show airport shape and recognizable assets together.

## Current asset inventory and provenance

All identified current custom meshes are project-owned procedural Blender outputs, with retained generator scripts and FBX source. No third-party models are presently imported in the Goal 52 content inventory.

| Asset | Source and use | Initial assessment |
|---|---|---|
| `SM_GenericRegionalJet` | `tools/goal52/create_regional_jet.py` → `tools/goal52/assets/SM_GenericRegionalJet.fbx` → `/Game/RampLab/Aircraft/SM_GenericRegionalJet` | Original, no third-party content; generic/smooth low-detail exterior, needs substantial replacement/refinement. |
| `SM_FuelServiceTruck` | `tools/goal52/create_ground_service_vehicles.py` → matching FBX → `/Game/RampLab/Vehicles/SM_FuelServiceTruck` | Original six-slot mesh; basic tanker/truck forms, too small/primitive in current captures. |
| `SM_BaggageTractor` | Same generator → matching FBX → `/Game/RampLab/Vehicles/SM_BaggageTractor` | Original six-slot mesh; moving actor exists, while static depot trains in current screenshots appear as box carts. Verify and unify both depictions. |
| `SM_BroadleafTree` and candidate LOD | `tools/goal52/create_broadleaf_tree.py`, `create_broadleaf_tree_lod_candidate.py` and FBX sources | Original procedural tree; current distant crown reads toy-like and repeated. |
| `SM_DemoAirportTerrain` | `tools/goal52/create_airport_terrain.py` and FBX | Original broad flat terrain mesh; visible material and landscape composition remain weak. |
| Asphalt/concrete/grass textures and materials | Project content `/Game/RampLab/Textures` and `/Game/RampLab/Materials`; Goal 52 generated/import scripts | Project-owned texture/material pipeline; surface results are too flat/grid-like or noisy. Audit actual imported dimensions and tiling before replacing. |
| Terminal/tower, hangar, fence, lights, depot props | Runtime-created scene dressing in `RampLabAirportEnvironment.cpp` and related viewer integration | Mostly primitive or repeated components; small/dark in overview and empty close-ups. |

## Asset-source and licensing review

- [Poly Haven license](https://polyhaven.com/license) says the site’s assets (including HDRIs, textures, and 3D models) are CC0. This is a credible source for environment HDRI/surface assets, but it does not by itself provide the aircraft or airport-service vehicle forms needed here. Check individual asset suitability and keep provenance in the manifest if used.
- [FlightGear license](https://www.flightgear.org/about/license/) identifies the project as GPL. Its [official aircraft catalog](https://wiki.flightgear.org/Aircraft) is a potential source of accurate silhouettes, but an individual aircraft’s source/material/texture licenses and GPL redistribution obligations must be verified independently. Do not import a FlightGear asset until each file’s license/provenance and compatibility with RampLab distribution are established.
- [Sketchfab download guidance](https://sketchfab.com/developers/download-api/guidelines) notes that downloadable models have Creative Commons terms and require author/source credit. Model-by-model terms vary, so a generic search result is not sufficient rights evidence. Do not import without a named model page, license, author, attribution text, and redistribution implications.
- No external model has been selected or imported at diagnosis stage. Primary plan: author replacement aircraft/GSE and airport detailing in Blender as original project assets, avoiding third-party license uncertainty. Use generated/project-authored textures; if any external texture/HDRI is chosen later, record its exact source page, license, creator, retrieval date, attribution, and file hash before import.

## Replacement plan — ordered by visible impact

1. Replace/refine the regional jet mesh and its runtime material sections as a project-owned Blender asset. Render Blender turntable/contact-sheet previews at overview and close distances before import; preserve current simulator-defined scale, identity, position, heading, and interpolation. First fix silhouette and material zones, then add small details that survive camera distance.
2. Rebuild the fuel tanker and baggage tractor/dolly train as distinct original Blender vehicle assets. Make tractor and dolly separate, visible silhouettes; stage at/near currently authorized `GSE_DEPOT` bounds without adding any scenery to simulator routes. Align static and moving depictions and preserve collisionless presentation-only behavior.
3. Improve apron/taxi/runway materials. Remove/reduce the dominant visible panel grid while retaining batching/performance; replace obvious noisy repetition with original high-resolution tileable microtexture and controlled world-space macro variation. Add seams and paint only from existing synthetic `AirportDesign` data. Record supported vs intentionally absent markings.
4. Enrich and scale up simulator-footprint-based terminal/FBO, hangars, service/fuel compound, and landside elements. Add façades, roof edges, doors/windows, apron equipment, light poles, parking/access road only where synthetic airport polygons and route clearances support placement.
5. Replace sparse repeated tree crowns with varied original silhouettes/cluster composition; improve terrain macro palette, horizon and transitions while keeping Demo Airport boundaries unchanged.
6. Revise daylight/exposure and the eight required runtime camera compositions. Keep one equivalent Goal 52 baseline state for before/after; do not hide unfinished assets with camera placement.
7. Build Unreal Game and Editor targets, run relevant automated checks and fresh seed-50 simulator regression, validate geometry/transforms and unchanged simulator/scenario sources, then capture all eight views plus close-ups with logs/FPS. Review images against the acceptance checklist; if aircraft/GSE/infrastructure/surfaces still look prototype-like, disposition remains `VISUAL_GATE_BLOCKED`.

## Current evidence and acceptance

Baseline before screenshots are the eight `goal52-current-fd52625-final-*.png` files under `evidence/goal52/`. Their matching raw runtime logs and machine-readable records are retained unchanged. `evidence/goal52/manifest.json` identifies the source as `fd526254a89e7929d8892211a730d7bd5055bd35`; the Goal 52 eight-view pack reports 1280×800 and warmed FPS >=45 with no >500 ms frames. This is a performance baseline only; it fails visual acceptance.

The recovery pack and results will be recorded in `evidence/goal52b/manifest.json`. Required final views: whole-airport overview, active aircraft/service at stand, close apron/ground service, taxiing aircraft, runway/infrastructure, low cinematic hero, clean presentation, and debug. Capture actual Unreal runtime at matching or explicitly equivalent simulator state and resolution, and include side-by-side before/after evidence. Acceptance checks also cover transform correspondence, geometry boundaries, unobstructed active routes, visible markings, no debug clutter in presentation, minimum 45 warmed FPS, zero >500 ms stalls, builds, simulator regression, and `KAUO DATA_BLOCKED`.

## Implementation log

No visual implementation changes have been made yet. Diagnosis, asset inventory, licensing constraints, and the ranked replacement plan above are the first committed milestone.
