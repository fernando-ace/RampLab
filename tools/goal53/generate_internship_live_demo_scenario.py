from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scenarios" / "ramplab_demo_airport.yaml"
OUTPUT = ROOT / "scenarios" / "internship_live_demo.yaml"
PROVENANCE = ROOT / "scenarios" / "internship_live_demo.provenance.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a deterministic, two-aircraft internship presentation workload."
    )
    parser.add_argument("--check", action="store_true", help="verify generated outputs are current")
    args = parser.parse_args()

    source_data = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    data = copy.deepcopy(source_data)
    data["name"] = "internship_live_demo"
    data["default_seed"] = 42

    primary = next(item for item in data["aircraft"] if item["id"] == "AX101")
    primary["operation_type"] = "turnaround"
    primary["scheduled_arrival_seconds"] = 0
    primary["scheduled_departure_seconds"] = 480
    primary["target_off_block_seconds"] = 360
    secondary = next(item for item in data["aircraft"] if item["id"] == "AR401")
    secondary["scheduled_arrival_seconds"] = 220
    secondary["scheduled_departure_seconds"] = 1600
    secondary["target_off_block_seconds"] = 1300
    data["aircraft"] = [primary, secondary]

    data["fleet"]["vehicles"].append({
        "id": "baggage_backup",
        "name": "BaggageCart-Backup",
        "type": "baggage",
        "depot_node": "maintenance",
        "speed_mps": 8.0,
    })
    data["vehicle_outages"] = [{"time_seconds": 90, "vehicle": "baggage_1"}]
    data["turnaround_disruptions"] = []

    if data["airport"]["design"] != source_data["airport"]["design"]:
        raise RuntimeError("canonical synthetic airport design changed unexpectedly")
    rendered = yaml.safe_dump(data, sort_keys=False, default_flow_style=False, width=100, allow_unicode=True)
    scenario_bytes = rendered.encode("utf-8")
    manifest = {
        "scenario": "scenarios/internship_live_demo.yaml",
        "source": "scenarios/ramplab_demo_airport.yaml",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "generation": "python tools/goal53/generate_internship_live_demo_scenario.py",
        "scenario_sha256": sha256_bytes(scenario_bytes),
        "modifications": [
            "preserve the canonical synthetic airport design and movement graph",
            "use canonical AX101 and AR401 aircraft for one disruption/recovery and a second runway taxi-in",
            "add a same-class backup baggage resource at the existing maintenance yard",
            "disable the primary baggage cart during its active dispatch to demonstrate simulator-owned reassignment",
        ],
        "operational_authority": "deterministic C++23 simulator",
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
    }
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("generated internship_live_demo.yaml differs from checked-in scenario")
        if not PROVENANCE.is_file() or PROVENANCE.read_text(encoding="utf-8") != manifest_text:
            raise SystemExit("internship live demo provenance differs from deterministic generation")
        print("internship live demo scenario is reproducible")
        return

    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    PROVENANCE.write_text(manifest_text, encoding="utf-8", newline="\n")
    print(json.dumps({"scenario": OUTPUT.as_posix(), "provenance": PROVENANCE.as_posix(), **manifest}, indent=2))


if __name__ == "__main__":
    main()
