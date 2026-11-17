"""Extract and build LODs for one CC0 Poly Haven chainlink fence bay."""

from pathlib import Path
import hashlib
import json
import struct
import bpy


ROOT = Path(__file__).resolve().parents[2]
ASSET_DIR = ROOT / "tools/goal53/assets/environment/modular_chainlink_fence"
SOURCE = ASSET_DIR / "modular_chainlink_fence.gltf"
FBX_DIR = ASSET_DIR / "lods"
FBX_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT = FBX_DIR / "SM_CC0PolyHavenFencePanel.fbx"
PANEL_NODE = "modular_chainlink_fence_double"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
panel = bpy.data.objects.get(PANEL_NODE)
if panel is None or panel.type != "MESH":
    raise RuntimeError(f"Expected mesh node {PANEL_NODE!r} in {SOURCE}")

bpy.ops.object.select_all(action="DESELECT")
panel.select_set(True)
bpy.context.view_layer.objects.active = panel
panel.name = "LOD0_SM_CC0PolyHavenFencePanel"
panel.data.name = "SM_CC0PolyHavenFencePanel_Geometry_LOD0"

lods = [panel]


def mesh_geometry_sha256(mesh):
    digest = hashlib.sha256()
    digest.update(struct.pack("<II", len(mesh.vertices), len(mesh.polygons)))
    for vertex in mesh.vertices:
        digest.update(struct.pack("<3f", *vertex.co))
    for face in mesh.polygons:
        digest.update(struct.pack("<II", len(face.vertices), face.material_index))
        for vertex_index in face.vertices:
            digest.update(struct.pack("<I", vertex_index))
    return digest.hexdigest().upper()


lod_counts = [{"lod": 0, "triangles": sum(len(face.vertices) - 2 for face in panel.data.polygons),
              "geometry_sha256": mesh_geometry_sha256(panel.data)}]
for lod_index, ratio in ((1, 0.45), (2, 0.18)):
    lod = panel.copy()
    lod.data = panel.data.copy()
    lod.name = f"LOD{lod_index}_SM_CC0PolyHavenFencePanel"
    panel.users_collection[0].objects.link(lod)
    bpy.ops.object.select_all(action="DESELECT")
    lod.select_set(True)
    bpy.context.view_layer.objects.active = lod
    modifier = lod.modifiers.new(f"LOD{lod_index} wire reduction", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    lod_counts.append({"lod": lod_index, "ratio": ratio,
                       "triangles": sum(len(face.vertices) - 2 for face in lod.data.polygons),
                       "geometry_sha256": mesh_geometry_sha256(lod.data)})
    lods.append(lod)

bpy.ops.object.select_all(action="DESELECT")
for lod in lods:
    lod.select_set(True)
bpy.context.view_layer.objects.active = panel
bpy.ops.export_scene.fbx(
    filepath=str(OUTPUT), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
    use_tspace=True, add_leaf_bones=False, path_mode="COPY", embed_textures=False)

# Blender embeds wall-clock time and per-export identifiers in FBX DocumentInfo.
# Normalize the time fields and record each LOD's geometry hash because Blender
# still assigns fresh identifiers when it writes an otherwise identical FBX.
fbx_bytes = bytearray(OUTPUT.read_bytes())
timestamp_start = fbx_bytes.find(b"CreationTimeStamp")
if not fbx_bytes.startswith(b"Kaydara FBX Binary") or timestamp_start < 0:
    raise RuntimeError("Expected Blender binary FBX CreationTimeStamp metadata")
for field, value in ((b"YearI", 2026), (b"MonthI", 1), (b"DayI", 1),
                     (b"HourI", 0), (b"MinuteI", 0), (b"SecondI", 0),
                     (b"MillisecondI", 0)):
    field_start = fbx_bytes.find(field, timestamp_start, timestamp_start + 512)
    if field_start < 0:
        raise RuntimeError(f"Missing FBX timestamp field {field!r}")
    struct.pack_into("<i", fbx_bytes, field_start + len(field), value)
OUTPUT.write_bytes(fbx_bytes)

source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper()
manifest = {
    "asset": "SM_CC0PolyHavenFencePanel",
    "source": "https://polyhaven.com/a/modular_chainlink_fence",
    "license": "CC0 1.0",
    "source_file": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
    "source_sha256": source_hash,
    "source_node": PANEL_NODE,
    "derived_fbx": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
    "derived_fbx_sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest().upper(),
    "export_timestamp_normalization": "FBX DocumentInfo CreationTimeStamp fixed to 2026-01-01T00:00:00.000; Blender emits fresh FBX identifiers, so reproducibility is recorded using per-LOD geometry_sha256 values",
    "units": "metres; +X along panel, +Z up",
    "dimensions_m": [round(float(value), 6) for value in panel.dimensions],
    "lods": lod_counts,
    "unreal_asset": "/Game/Goal53/Environment/SM_CC0PolyHavenFencePanel",
    "use": "Viewer-only, non-colliding GSE depot perimeter dressing. Access gaps align with the existing synthetic service road.",
}
(ASSET_DIR / "fence-panel-provenance.json").write_text(
    json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("GOAL53_CC0_FENCE_PANEL_EXPORTED", json.dumps(manifest))
