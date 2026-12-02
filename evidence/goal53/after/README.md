# 2026-11-29 LOD experiment comparison

`../runtime/goal53-auto-lod-yard-detail-full-capture-index-20261129.json` is the forced-LOD2 control package: fixed-view FPS 48.2–59.9 and warmed Overview 52.4–55.3. The actual automatic-LOD experiment is `../runtime/goal53-auto-lod-yard-detail-final-full-capture-index-20261129.json`: fixed-view FPS 22.5–62.6 and warmed Overview 31.8–39.0, failing both unchanged 45 FPS gates. Neither Yard image shows a material detail improvement. The source change was reverted. See `../runtime/goal53-auto-lod-yard-detail-final-assessment-20261129.json`.

# 2026-11-29 forced LOD1 experiment

`../runtime/goal53-yard-lod1-full-capture-index-20261129.json` records a 12-view live-state packaged run with the static depot train forced to LOD1. Fixed FPS is 41.4–51.2 and warmed Overview 42.2–48.4, so both original performance gates fail. The supplementary Equipment Detail sample was 40.3 FPS and did not visibly improve the asset. The source was reverted to the LOD2 control. See `../runtime/goal53-yard-lod1-assessment-20261129.json`.

# Current 2026-11-29 packaged verification

`../runtime/goal53-current-full-suite-20261129-index.json` indexes the latest unchanged 12-view package run and warmed Overview. All views contain live simulator state at 1920×1200. Fixed FPS is 48.2–58.9, warmed Overview FPS is 53.7–57.7, and all sampled frames-over-500ms values are zero. Performance gates pass for this package/run. This does not pass Goal 53 overall: direct packaged review finds the airport composition sparse and close GSE/aircraft visibly stylized; the three-view portfolio gate remains failed. The visual assessment is retained at `../runtime/goal53-current-full-suite-20261129-assessment.json`.

# Goal 53 packaged-runtime captures

Latest CC0 GSE iteration is `goal53-tevy-gse-full-capture-index-20261128.json` with supplemental `goal53-tevy-gse-detail-index-20261128.json`. The actual packaged Win64 runtime shows the Tevy baggage tractor and three matching carts in the Equipment Yard and Equipment Detail views; runtime logs confirm trailer articulation from simulator path history. This passes the asset integration subgate, not Goal 53 overall: the overview/apron are still sparse, other GSE and aircraft visual quality remain below the production bar, and the fixed-view FPS gate fails at 41.4–51.0. See `../runtime/goal53-tevy-gse-visual-assessment-20261128.json`.

This directory contains actual packaged Win64 runtime captures for Goal 53. The latest Cesium-enabled package and unchanged 12-view suite plus warmed Overview are indexed at `../runtime/goal53-gse-depot-fill-noaudio-20261119-index.json`; its reference images use the `goal53-gse-depot-fill-noaudio-20261119-` prefix. Audio was disabled at launch only to avoid a host WASAPI device-swap hang. Earlier captures, including packaged baggage-trailer articulation and fuel-truck service detail, are retained unchanged.

These captures document incremental improvements and current failures. The airport-wide composition, GSE quality, and three-view portfolio gates remain unmet; Goal 53 is active and incomplete. No human asset action is currently required. Goal 52B baseline imagery is retained separately under `before/`.

Latest 2026-11-20 packaged apron albedo-scale trial: `goal53-apron-albedo-macro-full-capture-index-20261120.json` and the `apron-albedo-macro-20261120-` captures. The coarse slab repeat is reduced, but fine apron texture, airport-wide density, and production GSE remain below acceptance; Goal 53 remains active and incomplete.

Latest 2026-11-20 open-cab tractor envelope iteration: packaged run indexed at `../runtime/goal53-open-cab-envelope-full-capture-index-20261120.json`; the `open-cab-envelope-20261120-` images are from the actual packaged Win64 runtime. Source/LOD/import evidence is in `../runtime/goal53-open-cab-envelope-*`. The published dimensional envelope and static import now verify, but fixed-view GSE/airport-wide visual gates remain failed.

# 2026-12-02 supplemental Baggage Train Detail view

`../runtime/goal53-baggage-train-detail-capture-20261202.json` indexes a live-state 1920×1200 capture from the packaged Win64 runtime. The added side-on preset makes the staged baggage train and belt loader easier to inspect; a single sample recorded 47.3 FPS with zero >500 ms frames. This is supplementary only. The assets remain stylized and the original visual gates remain unmet. See `../runtime/goal53-baggage-train-detail-assessment-20261202.json`.
