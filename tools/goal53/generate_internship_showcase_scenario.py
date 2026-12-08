from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scenarios" / "ramplab_demo_airport.yaml"
OUTPUT = ROOT / "scenarios" / "internship_showcase.yaml"
PROVENANCE = ROOT / "scenarios" / "internship_showcase.provenance.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Derive a single-run internship scenario from the canonical synthetic airport.")
    parser.add_argument("--check", action="store_true", help="fail if checked-in outputs differ from deterministic generation")
    args = parser.parse_args()

    source_data = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    data = copy.deepcopy(source_data)
    data["name"] = "internship_showcase"
    data["default_seed"] = 42

    aircraft = {item["id"]: item for item in data["aircraft"]}
    primary = aircraft["AX101"]
    primary["operation_type"] = "arrival_turnaround"
    primary["arrival_exit"] = "exit_-250"
    primary["gate"] = "A1"
    primary["scheduled_arrival_seconds"] = 0
    primary["scheduled_departure_seconds"] = 1900
    primary["target_off_block_seconds"] = 2500

    # Stagger three canonical synthetic aircraft across the same airport so
    # the employer demo has additional apron and runway activity without
    # overloading shared service routes. The simulator, airport design, and
    # safety rules are unchanged; this changes only the deterministic workload.
    secondary = aircraft["AR401"]
    secondary["scheduled_arrival_seconds"] = 220
    secondary["scheduled_departure_seconds"] = 2100
    secondary["target_off_block_seconds"] = 1900
    third = aircraft["AR502"]
    third["operation_type"] = "arrival_turnaround"
    third["arrival_exit"] = "exit_250"
    third["scheduled_arrival_seconds"] = 600
    third["scheduled_departure_seconds"] = 2600
    third["target_off_block_seconds"] = 2300
    data["aircraft"] = [primary, secondary, third]

    fleet = data["fleet"]["vehicles"]
    fleet.append({
        "id": "baggage_backup",
        "name": "BaggageCart-Backup",
        "type": "baggage",
        "depot_node": "maintenance",
        "speed_mps": 8.0,
    })
    data["vehicle_outages"] = [
        {"time_seconds": 1220, "vehicle": "baggage_1"},
    ]
    data["turnaround_disruptions"] = [
        {"time_seconds": 1400, "aircraft": "AX101", "task": "baggage_load", "duration_seconds": 480},
    ]
    if data["airport"]["design"] != source_data["airport"]["design"]:
        raise RuntimeError("canonical synthetic airport design changed unexpectedly")
    rendered = yaml.safe_dump(data, sort_keys=False, default_flow_style=False, width=100, allow_unicode=True)
    manifest = {
        "scenario": "scenarios/internship_showcase.yaml",
        "source": "scenarios/ramplab_demo_airport.yaml",
        "source_sha256": sha256(SOURCE),
        "generation": "python tools/goal53/generate_internship_showcase_scenario.py",
        "scenario_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        "modifications": [
            "preserve canonical airport design and movement graph",
            "use three canonical aircraft with staggered arrivals across simulator-authored stands",
            "add simulator-driven runway, taxi, service, and departure activity around the AX101 disruption and recovery narrative",
            "add a same-class backup baggage resource at the existing maintenance yard node",
            "schedule one baggage vehicle outage and one simulator task-duration change",
        ],
        "no_simulator_or_airport_design_source_changes": True,
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
    }
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("generated internship_showcase.yaml differs from checked-in scenario")
        if not PROVENANCE.is_file() or PROVENANCE.read_text(encoding="utf-8") != manifest_text:
            raise SystemExit("internship showcase provenance differs from deterministic generation")
        print("internship showcase scenario is reproducible")
        return
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    PROVENANCE.write_text(manifest_text, encoding="utf-8", newline="\n")
    print(json.dumps({"scenario": OUTPUT.as_posix(), "provenance": PROVENANCE.as_posix(), **manifest}, indent=2))


if __name__ == "__main__":
    main()
