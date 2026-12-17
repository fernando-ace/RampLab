"""Verify the Shipping presenter receipt against the live demo gates."""
import argparse
import json
from pathlib import Path


def validate(receipt):
    errors = []
    for key in ("duration_seconds", "completed_turnarounds", "total_turnarounds",
                "failed_turnarounds", "task_reassignments", "collisions", "unresolved_requests"):
        if key not in receipt or not isinstance(receipt[key], (int, float)):
            errors.append(f"Missing or invalid {key}")
    if errors:
        return errors
    if receipt["duration_seconds"] <= 0 or receipt["total_turnarounds"] <= 0:
        errors.append("Simulation did not complete a turnaround")
    if receipt["completed_turnarounds"] != receipt["total_turnarounds"]:
        errors.append("Incomplete turnarounds")
    for key in ("failed_turnarounds", "collisions", "unresolved_requests"):
        if receipt[key] != 0:
            errors.append(f"Nonzero {key}")
    if receipt["task_reassignments"] < 1:
        errors.append("No task reassignment")
    events = receipt.get("events", [])
    outages = [e for e in events if e.get("type") == "TurnaroundVehicleUnavailable"]
    reassignments = [e for e in events if e.get("type") == "TurnaroundTaskReassigned"]
    if not any(a.get("aircraft") == b.get("aircraft") and a.get("task_id") == b.get("task_id")
               and a.get("sequence", -1) < b.get("sequence", -1)
               for a in outages for b in reassignments):
        errors.append("No matching outage and subsequent reassignment")
    if not any(e.get("type") == "AircraftDeparted" for e in events):
        errors.append("No aircraft departure")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_text(encoding="utf-8-sig"))
    errors = validate(receipt)
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print(f"PASS: {receipt['completed_turnarounds']} turnarounds, "
          f"{receipt['task_reassignments']} reassignment(s), zero collisions and unresolved requests")


if __name__ == "__main__":
    main()
