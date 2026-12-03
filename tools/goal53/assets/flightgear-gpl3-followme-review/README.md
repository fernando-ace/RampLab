# FlightGear GroundServices Follow-Me Vehicle Review

- Public source: https://github.com/thomass171/GroundServices
- Pinned revision: `3c217f2d163e2921a999dbc5a6f8e2d2984690f7`
- Source path: `Models/GroundServices/Followme/followme.ac` and its referenced image files.
- License: GNU GPL version 3; the repository's complete `LICENSE` is retained here.
- Acquisition: public raw GitHub files, no account or terms flow.
- Native review: FlightGear's Blender-AC3D addon `NikolaiVChr/Blender-AC3D`, branch commit `cf7fc194c547bc96486dc1c5147371e642143037`, in Blender 5.2.3. The addon was downloaded into ignored `Intermediate` only; no Blender user installation was modified.
- Review image: `evidence/goal53/asset-research-review/flightgear-gpl3-followme-native-review.png`.

The native source contains two separate `Cone` meshes about 7.2 m across, which appear as oversized shapes beside the van. For the review image only, those meshes were hidden and the black/yellow `followmeoutside.png` checker texture was replaced by neutral gray. This yields a recognizable white utility minivan, but the source has no authored airside livery and its presentation remains below the Goal 53 close-view bar. The simulator has no follow-me service class, so this vehicle cannot be integrated as operational GSE or added as fake service-vehicle dressing. The included `CREDITS` is retained for attribution context; no author specific to this model is identified there. Animation XML and an auxiliary warning-light model were not needed for static visual review and are not part of this review copy.

File hashes, byte counts, and the review disposition are recorded in `evidence/goal53/flightgear-gpl3-followme-review.json`.
