# FlightGear Boeing 777 catering truck asset

Source repository: https://github.com/franck-vmd/Boeing-777-Flightgear
Source revision: `cfa61378d1210a33e0520d4459d0baf1cf1511f5`
Source path: `777-VMD/Models/Ground/Services/Catering/`
Repository license: GPL-2.0 (upstream `LICENSE` retained in this directory).

The AC3D model, XML animation/material map, and all referenced texture atlases are retained here. Trailing whitespace was removed from the XML map only. The AC3D extraction is exported to GLB, reimported through Blender's glTF importer to apply the source axis metadata, centered at the ground-level footprint, then exported as a textured static FBX. The Unreal import is a static, non-colliding visual asset. Its viewer-side orientation correction remains under packaged visual review; it does not create or change simulator service state, vehicle transforms, routing, or event authority.

The source model has a commercial Gate Gourmet livery. The visual is displayed as authored, without implying a RampLab affiliation.
