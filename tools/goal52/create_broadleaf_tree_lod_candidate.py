"""Export a lower-polygon broadleaf candidate using the project-owned tree design."""

import sys
from pathlib import Path

import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import create_broadleaf_tree as source
from mathutils import Vector


class BroadleafTreeLodBuilder(source.TreeMeshBuilder):
    """Reduce unseen distant-crown and branch tessellation while keeping its silhouette."""

    def ellipsoid(self, center, scale, material, seed, rings=10, segments=14):
        if seed >= 2000 and (seed - 2000) % 3 == 1:
            return
        if 1000 <= seed < 2000 and (seed - 1000) % 4 == 2:
            return
        return super().ellipsoid(center, scale, material, seed,
                                 rings=min(rings, 5), segments=min(segments, 7))

    def tapered_branch(self, start, end, base_radius, tip_radius, material=0, segments=8, rings=7):
        return super().tapered_branch(start, end, base_radius, tip_radius, material,
                                      segments=min(segments, 6), rings=min(rings, 4))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 2:
        raise SystemExit("Usage: blender --background --python create_broadleaf_tree_lod_candidate.py -- <output.fbx> <preview.png>")
    output, preview = (Path(value).resolve() for value in args)
    output.parent.mkdir(parents=True, exist_ok=True)
    preview.parent.mkdir(parents=True, exist_ok=True)
    source.TreeMeshBuilder = BroadleafTreeLodBuilder
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    tree_parts = source.build_tree()
    bpy.ops.object.select_all(action="DESELECT")
    for part in tree_parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = tree_parts[0]
    bpy.ops.export_scene.fbx(filepath=str(output), use_selection=True, global_scale=1.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Y", axis_up="Z",
        bake_space_transform=False, use_mesh_modifiers=True, add_leaf_bones=False,
        path_mode="AUTO", embed_textures=False, use_custom_props=False)
    source.render_preview(tree_parts, preview)
    print("GOAL52_TREE_LOD_CANDIDATE", output,
          "vertices", sum(len(part.data.vertices) for part in tree_parts),
          "faces", sum(len(part.data.polygons) for part in tree_parts), "materials", 2)


if __name__ == "__main__":
    main()
