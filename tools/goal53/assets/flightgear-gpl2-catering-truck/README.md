# FlightGear Boeing 777 catering truck asset

Source repository: https://github.com/franck-vmd/Boeing-777-Flightgear
Source revision: `cfa61378d1210a33e0520d4459d0baf1cf1511f5`
Source path: `777-VMD/Models/Ground/Services/Catering/`
Repository license: GPL-2.0 (upstream `LICENSE` retained in this directory).

The AC3D model, XML animation/material map, and all referenced texture atlases are retained here. Trailing whitespace was removed from the XML map only. The AC3D extraction is exported to GLB, reimported through Blender's glTF importer to apply the source axis metadata, centered at the ground-level footprint, then exported as a textured static FBX using Unreal's `-Z` forward / `Y` up convention. The packaged static mesh retains its expected 3.369 × 9.982 × 4.815 m bounds and is placed without a viewer-side flip. It remains non-colliding visual scenery and does not create or change simulator service state, vehicle transforms, routing, or event authority.

The source model has a commercial Gate Gourmet livery. The visual is displayed as authored, without implying a RampLab affiliation.
