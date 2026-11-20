"""Rebuild the apron PBR master and its independently scaled albedo UVs."""
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parents[2]
for script in (
    ROOT / "tools/goal53/create_apron_pbr_material.py",
    ROOT / "tools/goal53/update_apron_albedo_macro_uv.py",
):
    print(f"GOAL53_APRON_PIPELINE_RUNNING {script}")
    runpy.run_path(str(script))
print("GOAL53_APRON_PIPELINE_COMPLETE")
