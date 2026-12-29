"""Check local files needed for the internship presentation without launching Unreal."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_file(path, expected_hash=None):
    if not path.is_file():
        raise ValueError(f"Missing file: {path}")
    if path.stat().st_size == 0:
        raise ValueError(f"Empty file: {path}")
    digest = sha256(path)
    if expected_hash and digest != expected_hash:
        raise ValueError(f"Hash mismatch: {path}")
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path)
    args = parser.parse_args()
    command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               str(ROOT / "tools/goal53/launch_goal53_live_demo.ps1"), "-ResolveOnly"]
    if args.executable:
        command += ["-Executable", str(args.executable.resolve())]
    try:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True)
        binary = Path(result.stdout.strip())
        scenario = ROOT / "scenarios/internship_live_demo.yaml"
        film = ROOT / "evidence/goal53/ramplab-internship-v1103-review.mp4"
        receipt = json.loads(film.with_suffix(".json").read_text(encoding="utf-8-sig"))
        audit = json.loads((ROOT / "evidence/goal53/runtime/v1103-film-audit.json").read_text(encoding="utf-8-sig"))
        if not 60 <= audit["duration_seconds"] <= 90 or audit["sha256"] != receipt["output_sha256"]:
            raise ValueError("Film receipt duration outside 60–90 seconds")
        recovery = json.loads((ROOT / "evidence/goal53/runtime/v1096-recovery-source.json").read_text(encoding="utf-8-sig"))
        presenter = json.loads((ROOT / "evidence/goal53/presenter-a52/rehearsal.json").read_text(encoding="utf-8"))
        binary_hash = check_file(binary)
        report = {
            "executable": str(binary), "executable_sha256": binary_hash,
            "matches_recorded_presentation_build": binary_hash == recovery["runtime_executable_sha256"],
            "matches_recorded_presenter_rehearsal": binary_hash == presenter["executable_sha256"] and sha256(scenario) == presenter["scenario_sha256"],
            "scenario": str(scenario), "scenario_sha256": check_file(scenario),
            "film": str(film), "film_sha256": check_file(film, receipt["output_sha256"]),
            "film_receipt_seconds": audit["duration_seconds"],
            "scope": "File preflight only. Launch, controls, playback and visual review require rehearsal."
        }
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Preflight failed: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
