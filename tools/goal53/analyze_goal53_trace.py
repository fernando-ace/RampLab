"""Export CPU/GPU timer evidence from a Goal 53 Unreal Insights trace."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--insights", required=True, type=Path,
                        help="UE 5.8 UnrealInsights.exe")
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    trace = args.trace.resolve()
    insights = args.insights.resolve()
    if not trace.is_file() or trace.suffix.lower() != ".utrace":
        parser.error(f"Expected an existing .utrace file: {trace}")
    if not insights.is_file():
        parser.error(f"UnrealInsights.exe not found: {insights}")
    if any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for ch in args.label):
        parser.error("--label may contain only letters, numbers, hyphens, and underscores")

    out = trace.parent
    threads = out / f"{args.label}-threads.csv"
    timers = out / f"{args.label}-timers.csv"
    cpu_stats = out / f"{args.label}-cpu-warm-stats.csv"
    gpu_stats = out / f"{args.label}-gpu-warm-stats.csv"
    rsp = out / f"{args.label}-exports.rsp"
    log = out / f"{args.label}-analysis.log"
    manifest = out / f"{args.label}-analysis.json"
    outputs = (threads, timers, cpu_stats, gpu_stats, rsp, log, manifest)
    for path in outputs:
        if path.exists():
            parser.error(f"Refusing to overwrite existing analysis output: {path}")

    # Unreal's response-file tokenizer treats backslashes as escapes inside
    # quoted tokens. Forward slashes are accepted by Windows and keep paths
    # intact through FParse::Token.
    win_path = lambda path: str(path).replace("\\", "/")
    commands = [
        f'TimingInsights.ExportThreads "{win_path(threads)}"',
        f'TimingInsights.ExportTimers "{win_path(timers)}"',
        f'TimingInsights.ExportTimerStatistics "{win_path(cpu_stats)}" -startTime=15 -endTime=34 -sortBy=TotalInclusiveTime -maxTimerCount=300',
        f'TimingInsights.ExportTimerStatistics "{win_path(gpu_stats)}" -threads="GPU*" -startTime=15 -endTime=34 -sortBy=TotalInclusiveTime -maxTimerCount=300',
    ]
    rsp.write_text("\n".join(commands) + "\n", encoding="utf-8")
    command = [
        str(insights), f"-OpenTraceFile={trace}", "-AutoQuit", "-NoUI",
        f"-ABSLOG={log}", f"-ExecOnAnalysisCompleteCmd=@={rsp}", "-log",
    ]
    result = subprocess.run(command, cwd=out, timeout=300)
    if result.returncode != 0:
        raise RuntimeError(f"Unreal Insights exited with status {result.returncode}; see {log}")
    missing = [str(path) for path in (threads, timers, cpu_stats, gpu_stats, log) if not path.is_file()]
    if missing:
        raise RuntimeError("Unreal Insights did not create expected exports: " + ", ".join(missing))

    result_doc = {
        "trace": str(trace),
        "trace_sha256": sha(trace),
        "insights_executable": str(insights),
        "warm_interval_seconds": [15, 34],
        "exports": {
            path.name: {"sha256": sha(path), "size_bytes": path.stat().st_size}
            for path in (threads, timers, cpu_stats, gpu_stats, log, rsp)
        },
    }
    manifest.write_text(json.dumps(result_doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result_doc, indent=2))


if __name__ == "__main__":
    main()
