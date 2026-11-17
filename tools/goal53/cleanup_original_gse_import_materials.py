import unreal

directory = "/Game/Goal53/GSE"
assets = unreal.EditorAssetLibrary.list_assets(directory, recursive=False, include_folder=False)
removed = []
kept = []
for path in sorted(assets):
    name = path.rsplit("/", 1)[-1].split(".", 1)[0]
    if not name.startswith(("Baggage___", "GSE___", "Trailer___")):
        continue
    if not name.endswith(("_001", "_002", "_003", "_004")):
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
