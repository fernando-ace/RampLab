"""Generate a denser, simulator-owned synthetic internship showcase."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "scenarios/internship_showcase.yaml"
CANONICAL = ROOT / "scenarios/ramplab_demo_airport.yaml"
OUTPUT = ROOT / "scenarios/internship_cinematic_showcase.yaml"
MANIFEST = ROOT / "scenarios/internship_cinematic_showcase.provenance.json"


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    base = yaml.safe_load(BASE.read_text(encoding="utf-8"))
    canonical = yaml.safe_load(CANONICAL.read_text(encoding="utf-8"))
    aircraft = {item["id"]: item for item in canonical["aircraft"]}
    base["name"] = "internship_cinematic_showcase"
    for identity, exit_node, arrival in (("DEMO202", "exit_-250", 1000), ("DEMO303", "exit_250", 2200)):
        flight = copy.deepcopy(aircraft[identity])
        flight.update(operation_type="arrival_turnaround", arrival_exit=exit_node,
                      scheduled_arrival_seconds=arrival, scheduled_departure_seconds=arrival + 2300,
                      target_off_block_seconds=arrival + 2700)
        base["aircraft"].append(flight)
    if base["airport"]["design"] != canonical["airport"]["design"]:
        raise RuntimeError("Synthetic airport design changed")
    rendered = yaml.safe_dump(base, sort_keys=False, default_flow_style=False, width=100, allow_unicode=True)
    manifest = {
        "scenario": OUTPUT.relative_to(ROOT).as_posix(),
        "scenario_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        "sources": {p.relative_to(ROOT).as_posix(): digest(p) for p in (BASE, CANONICAL)},
        "generation": "python tools/goal53/generate_internship_cinematic_scenario.py",
        "changes": "Add two canonical synthetic arrivals at 1000 and 2200 seconds; preserve fleet, airport design and safety rules.",
        "seed": 42, "kauo_status": "DATA_BLOCKED", "spend_usd": 0,
    }
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != rendered or MANIFEST.read_text(encoding="utf-8") != manifest_text:
            raise SystemExit("Generated cinematic scenario or provenance differs")
        print("Cinematic showcase is reproducible")
    else:
        OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
        MANIFEST.write_text(manifest_text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
