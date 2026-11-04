"""Capture a comparable warmed Airport Overview using the tree LOD candidate."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_current_reference_pack import capture


capture("overview", "Airport Overview", 210.0, False, "tree-lod-candidate")
