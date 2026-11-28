# Original RampLab GSE set

These eleven static meshes are generated from source by `tools/goal53/generate_original_gse.py` with Blender 5.2.3. The models use a coordinated airport-equipment palette and contain no third-party geometry, photos, textures, logos, or trademarked details. The meshes and materials are original project-authored work; the reference links below informed broad proportions and equipment arrangement only.

## Contents

- `SM_RampLabBaggageTractor.fbx`: simulator-driven open-cab tractor; +X is the towing direction. It has an overhead protective canopy, framed open front and sides, lower hip guards, suspension seat, steering column and wheel, instrument panel, braced mirrors, lights, formed body panels, and detailed treaded wheels. The exposed operator station replaces dark glazing that obscured the seat in packaged views.
- The same source rebuild can reproduce the live tractor and static finish variants with `GOAL53_REBUILD_ONLY=tractor-fleet`; it skips the Blender preview. The meshes are included in the packaged runtime captures indexed by `evidence/goal53/runtime/goal53-articulated-baggage-trail-full-capture-index-20261119.json`; they remain below the Goal 53 production-GSE visual gate.
- `SM_RampLabBaggageTractor_Variant1..3.fbx`: static yard-only companion tractors in blue, warm white, and safety red project-owned fleet finishes, with distinct fleet stencils. The simulator-driven tractor remains the original amber mesh.
- `SM_RampLabBaggageTrailer.fbx`: enclosed, luggage-loaded trailer; +X is the drawbar direction. Three copies are placed by the existing viewer adapter.
- `SM_RampLabBaggageTrailer_Variant1/2/3.fbx`: dimension-matched trailer variants with individually arranged luggage loads. Variant 3 retracts its roof cover farther forward to expose the open load bed. Parked synthetic depot dressing distributes these variants, and the three simulator-mirrored baggage-cart actors also select them by cart index while retaining their independently snapshot-driven transforms and headings.
- The four trailer meshes use a curved canvas weather cover with cross-bows, eave rails, sewn seams, a retracted roll, brackets, and tie-down straps. Variant 3 keeps the same chassis and full-height side curtains but has its roll-forward cover gathered at the forward third, exposing more of its distinct luggage load. This provides a covered, partly covered, and more openly loaded sequence in moving three-cart trains; all trailer transforms and headings remain snapshot-driven. Rebuild only these meshes with `GOAL53_REBUILD_ONLY=trailers`, rebuild their LODs with `GOAL53_LOD_ASSETS` set to the four trailer names, then reimport using `import_public_airfield_assets.py -Goal53Assets=SM_RampLabBaggageTrailer_Variant3` to preserve its existing project PBR slots.
- `SM_RampLabBeltLoader.fbx`: static scenery equipment with a formed white-enamel electric battery enclosure and lower chassis, three-wheel running gear, stand-on tiller controls, crossed scissor arms, long-load braces, hydraulic cylinders and hoses, and an amber-guarded six-metre conveyor with return rollers, cleats and work lights. Its conveyor reaches a modeled 2.68 m service sill. Side panels carry an original generic `RAMP OPS` fleet stencil. The non-branded geometry uses TLD's public RBL description as a proportion/configuration reference (three-wheel layout, six-metre boom, electric power and 2.7 m doorsill envelope); no image, mesh, logo or trade dress was copied. The loader remains static airport dressing and does not imply a simulated service event.
- `SM_RampLabPushbackTractor.fbx`: static heavier tractor variant.
- `SM_RampLabFuelServiceTruck.fbx`: original 8.4 m aircraft refueller with formed 1.64 m diameter tank, six road wheels, spun end caps, tank bands, access ladder, upper service deck and rails, pump/filter cabinets, meter, hose reels, plumbing, hazard panels, cab glazing, mirrors, and lights. This project-owned static mesh replaces the legacy GPL3 tanker as the active simulator-driven fuel vehicle and also appears parked by the synthetic fuel farm. The active vehicle still receives its transform only from simulator snapshots.
- `lods/`: reproducible FBX LOD groups derived from the generated source meshes. The FBXs use Unreal's `LOD0_<Name>` convention and contain LOD0/1/2 at decimation ratios 1.0/0.32/0.10; `lod-manifest.json` records polygon counts and hashes.
- `provenance.json`: Blender version, upstream reference purpose, byte lengths and SHA-256 values. The baggage tractor has generic `RAMP OPS` stencils, formed service vents and side markers; these are original, unbranded geometry. Three static-only yard variants reduce repeated identical paint and fleet markings. Baggage trailers use folded, crowned vinyl curtain shells with authored sag/folds, hem rails, retaining ribs, reflective tape, and tension straps/buckles.
- `original-gse-preview.png`: Blender-only composition preview; not packaged-runtime acceptance evidence.

## Provenance and rights

The geometry is procedural and created for RampLab. Authored n-gons are triangulated before UV projection so FBX tessellation preserves valid tangent derivatives. No marketplace or account-gated asset was used. There is no external asset license or attribution obligation. The exact project distribution license follows RampLab's project terms.

Non-redistributed references consulted for proportions and construction cues:

- [ACRP Report 25, Airport Passenger Terminal Planning and Design](https://crp.trb.org/acrpwebresource2/wp-content/themes/acrp-child/documents/005/original/acrp_rpt_025v1.pdf), published planning dimensions and line drawings.
- [SPS BW-06 baggage cart datasheet](https://sps.aero/wp-content/uploads/2025/10/BW-06_DataSheet_SPS_2025_GSE_11.pdf), cart proportions, tow-bar and reflector details.
- [SPS BW-05 baggage cargo cart datasheet](https://sps.aero/wp-content/uploads/2025/10/BW-05_DataSheet_SPS_2025_GSE_12.pdf), road-going cart envelope, 850 mm tow-bar, four-wheel layout, and side canvas curtain. Its published dimensions are a reference only; RampLab geometry is original and was not traced or copied.
- [TLD JET-16 baggage tractor](https://www.tld-group.com/products/baggage-tractors/jet-16/), official product photographs and broad tractor form/proportion cues. No photographs, mesh, branding, or trade dress were copied.
- [TUG Endurance baggage tractor sell sheet](https://textrongse.txtsv.com/sites/default/files/_images/content/GSE_TUG_Endurance_Sell_Sheet.pdf), open-cab with hip-guard configuration supports the exposed operator station. No photograph, mesh, branding, or trade dress were copied.
- [AES-GSE TLD NBL belt loader](https://www.aes-gse.com/our-services/gse-fleet/nbl-11/), belt-loader arrangement.
- [TLD RBL electric belt loader](https://www.tld-group.com/products/belt-loaders/rbl/), official configuration and scale cues: three-wheel layout, tiller controls, 6 m boom and up-to-2.7 m doorsill height. Used as a reference only; no visual assets or trade dress were copied.
- [AviationPros customizable fueling experience](https://www.aviationpros.com/ground-support-worldwide/gse/fueling-equipment-accessories/article/21162381/a-customizable-fueling-experience), refueller tank/chassis proportions, raised service deck, and hose/equipment arrangement. Reference only; no external geometry or imagery copied.

## Rebuild and import

Run Blender 5.2.3 with:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python tools/goal53/generate_original_gse.py
```

The generated FBXs are imported by `tools/goal53/import_public_airfield_assets.py` to `/Game/Goal53/GSE` as static meshes. Generate their LOD groups with:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python tools/goal53/prepare_original_gse_lods.py
```

The importer enables `Import Mesh LODs` when those LOD FBXs exist. For a preview-only rerender from existing exports, set `GOAL53_REUSE_ORIGINAL_GSE=1` before running the generator. Do not use the preview as runtime evidence.

The five painted-steel enamel MIs use dielectric finish values. After an initial full PBR import, `tools/goal53/update_original_gse_enamel_materials.py` reapplies only those five paint finishes without rebuilding glazing, seat, curtain, or other GSE instances; its readback is written to `pbr/enamel-finish-import.json`.

For targeted iterations, use `GOAL53_REBUILD_ONLY=tractor`, `tractor-variants`, `trailer`, `trailers`, `trailer-variant3`, `loader`, `fuel-truck`, or `pushback`. `trailer-variant3` rebuilds only the partly open cargo trailer; `tractor-variants` rebuilds three static-yard paint/stencil variants; the live baggage tractor remains on its original mesh and simulator transform. `fuel-truck` rebuilds only the original refueller source FBX, updates the complete provenance, and skips the software-rendered preview. Focused source exports update the complete asset provenance and skip the software-rendered preview. Regenerate all LOD FBXs with `prepare_original_gse_lods.py`, or set `GOAL53_LOD_ASSETS` to a comma-separated mesh list to rebuild selected LODs while preserving other manifest entries. The filtered `import_public_airfield_assets.py` command imports selected FBXs as static meshes and rebinds their project PBR material instances by stable source-slot identity. Run `import_original_gse_pbr.py` after static-mesh import to refresh the machine-readable material assignment record. Then run `cleanup_original_gse_import_materials.py`; it removes only imported material assets with no package referencers and retains any referenced material. The new tanker package and unchanged 12-view suite are indexed at `evidence/goal53/runtime/goal53-original-fuel-service-truck-final-20261119-index.json`. This remains an incremental iteration; the original production-GSE and airport-wide visual gates still fail.
