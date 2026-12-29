"""Generate a concentrated arrival bank on the unchanged synthetic airport."""
import argparse
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "scenarios/internship_cinematic_showcase.yaml"
OUTPUT = ROOT / "scenarios/internship_airside_activity.yaml"
MANIFEST = OUTPUT.with_suffix(".provenance.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = yaml.safe_load(BASE.read_text(encoding="utf-8"))
    data["name"] = "internship_airside_activity"
    # A concentrated arrival bank makes overlapping operations visible.
    # Fleet, geometry, routing and safety rules remain unchanged.
    for index, aircraft in enumerate(data["aircraft"]):
        arrival = index * 300
        aircraft["scheduled_arrival_seconds"] = arrival
        aircraft["scheduled_departure_seconds"] = arrival + 2300
        aircraft["target_off_block_seconds"] = arrival + 2700
    rendered = yaml.safe_dump(data, sort_keys=False, width=100, allow_unicode=True)
    manifest = {
        "scenario": OUTPUT.relative_to(ROOT).as_posix(),
        "base": BASE.relative_to(ROOT).as_posix(),
        "base_sha256": hashlib.sha256(BASE.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "scenario_sha256": hashlib.sha256(rendered.encode()).hexdigest(),
        "changes": "Schedule five existing arrivals 300 seconds apart.",
        "airport_design_changed": False,
        "generation": "python tools/goal53/generate_internship_airside_activity.py",
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
    }
    outputs = {OUTPUT: rendered, MANIFEST: json.dumps(manifest, indent=2) + "\n"}
    for path, content in outputs.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Generated file differs: {path}")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    print("Airside activity scenario verified" if args.check else "Airside activity scenario generated")


if __name__ == "__main__":
    main()
