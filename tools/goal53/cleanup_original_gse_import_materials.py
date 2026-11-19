import unreal

directory = "/Game/Goal53/GSE"
assets = unreal.EditorAssetLibrary.list_assets(directory, recursive=False, include_folder=False)
removed = []
kept = []
# These are the first-import source materials for the static-only tractor
# palette variants. Import Mesh Materials creates them without numeric suffixes.
one_off_variant_materials = {
    "GSE___airline_services_blue_enamel",
    "GSE___aviation_white_enamel",
    "GSE___safety_red_enamel",
}
for path in sorted(assets):
    name = path.rsplit("/", 1)[-1].split(".", 1)[0]
    if not name.startswith(("Baggage___", "GSE___", "Trailer___")):
        continue
    if not name.endswith(("_001", "_002", "_003", "_004")) and name not in one_off_variant_materials:
        continue
    refs = list(unreal.EditorAssetLibrary.find_package_referencers_for_asset(
        path, load_assets_to_confirm=True))
    if refs:
        kept.append({"asset": path, "references": refs})
        continue
    if not unreal.EditorAssetLibrary.delete_asset(path):
        raise RuntimeError("Failed to delete unreferenced imported material " + path)
    removed.append(path)

unreal.log("GOAL53_ORIGINAL_GSE_IMPORT_MATERIAL_CLEANUP " + str({
    "removed_count": len(removed), "removed": removed, "kept_referenced": kept,
}))
