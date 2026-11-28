"""Enable shared airport display materials on instanced static meshes."""
from __future__ import annotations

import json

import unreal


MATERIALS = (
    "/Game/Goal53/Materials/M_RampLabApronConcretePBR",
    "/Game/Goal53/GSE/PBR/M_GSE_SurfaceDetail",
    "/Game/Goal53/GSE/PBR/M_GSE_Glazing",
    "/Game/Goal53/GSE/Tevy/M_TevyBody",
    "/Game/Goal53/GSE/Tevy/M_TevyTyre",
)
results = []
for path in MATERIALS:
    material = unreal.EditorAssetLibrary.load_asset(path)
    if not material:
        raise RuntimeError("Missing shared GSE material: " + path)
    if material.get_editor_property("used_with_instanced_static_meshes"):
        changed = False
    else:
        material.set_editor_property("used_with_instanced_static_meshes", True)
        errors = unreal.MaterialEditingLibrary.recompile_material(material)
        if errors:
            raise RuntimeError(path + " failed to recompile: " + "; ".join(map(str, errors)))
        changed = True
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Could not save shared GSE material: " + path)
    results.append({"material": path, "instanced_static_mesh_usage": True, "changed": changed})

unreal.log("GOAL53_GSE_INSTANCED_MATERIALS_READY " + json.dumps(results))
