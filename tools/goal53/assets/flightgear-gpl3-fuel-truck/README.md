# FlightGear GroundServices Volvo Fuel Truck

- Source repository: https://github.com/thomass171/GroundServices
- Source revision: `3c217f2d163e2921a999dbc5a6f8e2d2984690f7`
- Source path: `Models/GroundServices/FuelTruck/`
- License: GNU GPL version 3, as included with the source repository. The complete license and upstream `CREDITS` file are retained here.
- Upstream attribution: `CREDITS` names “Gabriel (and maybe other) for the Volvo fuel truck.”
- Converted representation: one 3,955-triangle static mesh, with both authored texture atlases preserved as separate material assignments. The source AC3D coordinates are converted for Unreal's Z-up FBX import; simulator transforms remain authoritative.
- The source XML is retained for model and service-hose animation provenance. Unreal uses a static visual mesh and does not derive or author fuel-service state from the model.
- Blender 5.2.3 creates the import FBX in ignored `Intermediate/goal53-static-fbx/flightgear-gpl3-volvo-fuel-truck.fbx`; the project-side Unreal import script creates `/Game/Goal53/GSE/SM_GPL3VolvoFuelTruck`.
