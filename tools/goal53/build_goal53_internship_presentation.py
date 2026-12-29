"""Build an internship presentation from verified packaged Goal 53 footage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "artifacts/goal53-demo-readiness-20261206/video-tooling"))
sys.path.insert(0, str(ROOT / "tools/goal53"))
import imageio_ffmpeg
from add_goal53_original_score import synthesize_wav

# Separate deterministic Shipping runs, edited at normal simulation speed.
# name, source start, duration, chapter, explanation
SHOTS = (
    ("establishing", 0, 5, "RampLab", "Deterministic airside simulation"),
    ("equipment", 0, 4, "Ground equipment", "Static equipment staging"),
    ("taxi", 0, 7, "Aircraft taxi", "Route state from the C++23 simulator"),
    ("context", 5, 4, "Airport operations", "Aircraft and shared ground resources"),
    ("stand", 0, 3, "Turnaround", "Service tasks at the stand"),
    ("close_baggage", 0, 6, "Baggage disruption", "A cart becomes unavailable"),
    ("live_baggage", 4, 5, "Recovery", "The simulator assigns a backup"),
    ("service_detail", 0, 7, "Baggage service", "Assigned equipment approaches the aircraft"),
    ("late_service", 0, 8, "Service completion", "Turnaround state advances"),
    ("late_hero", 0, 7, "Aircraft ready", "Simulator state controls the next operation"),
    ("departure", 0, 10, "Taxi-out", "Aircraft follow the simulated surface network"),
    ("hero", 2, 9, "RampLab", "C++23 simulation / Unreal presentation"),
)
NARRATION = (
    (0.5, "This is RampLab, a deterministic airside simulation rendered in Unreal."),
    (6, "The C plus plus engine owns aircraft routes and ground service assignments."),
    (16, "Each turnaround coordinates shared equipment at the aircraft stand."),
    (23, "A baggage cart becomes unavailable. The simulator records the outage and assigns a backup."),
    (34, "The replacement approaches the aircraft. Service completion advances the turnaround."),
    (49, "The aircraft can proceed when its simulated requirements are satisfied."),
    (58, "Taxi movement follows the authoritative surface route."),
    (67, "The airport is synthetic. The viewer presents the engine's state in real time."),
)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(command):
    subprocess.run(list(map(str, command)), check=True, cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=ROOT / "evidence/goal53/runtime/v954-film-provenance.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--recovery-events", type=Path, help="Recorded event trace for the recovery scenario")
    parser.add_argument("--recovery-source", type=Path, help="Verified packaged recovery capture receipt")
    parser.add_argument("--establishing-source", type=Path, help="Verified packaged panorama capture receipt")
    parser.add_argument("--body-source", type=Path, help="Packaged chapter capture plan")
    parser.add_argument("--baggage-source", type=Path, help="Verified moving baggage-train detail capture")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or output.with_suffix(".json").exists():
        parser.error("Output and receipt must be new")
    source_record = json.loads(args.sources.read_text(encoding="utf-8"))["shots"]
    body = {}
    if args.body_source:
        records = json.loads(args.body_source.read_text(encoding="utf-8"))
        for record in records:
            name = record["shot"]
            if name in body:
                parser.error("Duplicate chapter: " + name)
            body[name] = record
        expected = {shot[0] for shot in SHOTS} - {"establishing", "close_baggage", "live_baggage"}
        if set(body) != expected:
            parser.error("Chapter capture plan does not match the film")
    paths = {}
    for name, start, duration, *_ in SHOTS:
        if (name == "establishing" and args.establishing_source or
                name in {"close_baggage", "live_baggage"} and args.recovery_source):
            continue
        if name in body:
            record = body[name]
            metadata = record["metadata"]
            if (metadata.get("playback_speed") != 1 or
                    metadata["viewport_manifest"]["frame_count"] < (start + duration) * metadata["target_fps"]):
                parser.error("Insufficient or accelerated chapter: " + name)
            entry = {"video": metadata["video"], "video_sha256": record["video_sha256"]}
        else:
            entry = source_record[name]
        path = ROOT / entry["video"]
        if not path.is_file() or digest(path) != entry["video_sha256"]:
            parser.error("Missing or changed packaged source: " + name)
        paths[name] = path
    shots = list(SHOTS)
    recovery_receipt = None
    if args.establishing_source:
        establishing = json.loads(args.establishing_source.read_text(encoding="utf-8"))
        panorama = ROOT / establishing["video"]
        if (establishing.get("camera") != "CEO Apron Panorama"
                or establishing.get("playback_speed") != 1
                or not panorama.is_file() or digest(panorama) != establishing["video_sha256"]
                or establishing["viewport_manifest"]["frame_count"] < 5 * establishing["target_fps"]):
            parser.error("Invalid packaged panorama capture")
        paths["establishing"] = panorama
    if args.recovery_source:
        recovery_receipt = json.loads(args.recovery_source.read_text(encoding="utf-8"))
        recovery_path = ROOT / recovery_receipt["video"]
        if (not recovery_receipt.get("presenter_hud") or not recovery_path.is_file()
                or digest(recovery_path) != recovery_receipt["video_sha256"]
                or recovery_receipt["viewport_manifest"]["frame_count"] < 13 * recovery_receipt["target_fps"]):
            parser.error("Invalid packaged recovery capture")
        paths["close_baggage"] = paths["live_baggage"] = recovery_path
        shots[5] = ("close_baggage", 2, 6, "Baggage disruption", "A cart becomes unavailable")
        shots[6] = ("live_baggage", 8, 5, "Recovery", "The simulator assigns a backup")
    if body:
        build_hashes = {record["metadata"]["runtime_executable_sha256"] for record in body.values()}
        for receipt in (establishing if args.establishing_source else None, recovery_receipt):
            if receipt:
                build_hashes.add(receipt["runtime_executable_sha256"])
        if len(build_hashes) != 1:
            parser.error("Film captures must use the same packaged executable")
    if args.baggage_source:
        if not body:
            parser.error("Baggage detail requires a verified body source")
        baggage = json.loads(args.baggage_source.read_text(encoding="utf-8"))
        baggage_path = ROOT / baggage["video"]
        if (baggage.get("camera") != "Demo Baggage Follow"
                or not baggage.get("baggage_detail_camera")
                or baggage.get("playback_speed") != 1
                or baggage.get("runtime_executable_sha256") not in build_hashes
                or baggage.get("scenario_sha256") != body["context"]["metadata"]["scenario_sha256"]
                or not baggage_path.is_file()
                or digest(baggage_path) != baggage["video_sha256"]
                or baggage["viewport_manifest"]["frame_count"] < 5 * baggage["target_fps"]):
            parser.error("Invalid packaged baggage detail capture")
        paths["context"] = baggage_path
        shots[3] = ("context", 1, 4, "Baggage train", "Assigned tractor and carts follow the simulator")
    if sum(shot[2] for shot in SHOTS) != 75:
        raise ValueError("Unexpected film duration")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    font = (Path(os.environ["WINDIR"]) / "Fonts/segoeui.ttf").as_posix().replace(":", r"\:")
    bold = (Path(os.environ["WINDIR"]) / "Fonts/segoeuib.ttf").as_posix().replace(":", r"\:")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="goal53-presentation-") as temporary:
        tmp = Path(temporary)
        clips = []
        for i, (name, start, duration, title, detail) in enumerate(shots):
            clip = tmp / f"clip{i:02}.mp4"
            overlay = ",".join((
                "drawbox=x=32:y=30:w=670:h=112:color=0x111d27@0.88:t=fill",
                "drawbox=x=32:y=30:w=4:h=112:color=0xeab34d:t=fill",
                f"drawtext=fontfile='{bold}':text='{title}':x=52:y=40:fontsize=32:fontcolor=white",
                f"drawtext=fontfile='{font}':text='{detail}':x=52:y=91:fontsize=22:fontcolor=0xd2dce2",
                "setsar=1",
            ))
            run([ffmpeg, "-v", "error", "-ss", start, "-i", paths[name], "-t", duration,
                 "-vf", overlay, "-an", "-r", "30", "-c:v", "libx264", "-threads", "6",
                 "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", clip])
            clips.append(clip)
        listing = tmp / "concat.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        video = tmp / "video.mp4"
        run([ffmpeg, "-v", "error", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", video])
        recovery = tmp / "recovery.mp4"
        if recovery_receipt:
            # The replacement footage already shows its own live event monitor.
            # The cinematic scenario's timestamps belong to a different run.
            recovery = video
        else:
            run([sys.executable, ROOT / "tools/goal53/add_goal53_recovery_trace.py", "--input", video,
                 "--events", ROOT / "evidence/goal53/runtime/v774-cinematic-events.jsonl", "--output", recovery])
        score = tmp / "score.wav"
        synthesize_wav(score, 75)
        # Windows local speech synthesis. Each line gets its own timestamp.
        speech = tmp / "speech.json"
        speech.write_text(json.dumps([{"text": line, "file": str(tmp / f"voice{i}.wav")}
                                      for i, (_, line) in enumerate(NARRATION)]), encoding="utf-8")
        ps = tmp / "speak.ps1"
        ps.write_text("""param([string]$Manifest)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$s = [System.Speech.Synthesis.SpeechSynthesizer]::new()
$s.SelectVoice('Microsoft Zira Desktop')
$s.Rate = 0
foreach ($line in (Get-Content -Raw -LiteralPath $Manifest | ConvertFrom-Json)) {
    $s.SetOutputToWaveFile($line.file)
    $s.Speak($line.text)
    $s.SetOutputToNull()
}
$s.Dispose()
""", encoding="utf-8")
        run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps, speech])
        command = [ffmpeg, "-v", "error", "-i", recovery, "-i", score]
        filters = ["[1:a]volume=0.18[bed]"]
        for i, (time, _) in enumerate(NARRATION):
            command += ["-i", tmp / f"voice{i}.wav"]
            filters.append(f"[{i+2}:a]aresample=48000,adelay={round(time*1000)}:all=1[voice{i}]")
        filters.append("[bed]" + "".join(f"[voice{i}]" for i in range(len(NARRATION)))
                       + f"amix=inputs={len(NARRATION)+1}:duration=first:normalize=0,"
                       "loudnorm=I=-18:TP=-1.5:LRA=8[mix]")
        command += ["-filter_complex", ";".join(filters), "-map", "0:v:0", "-map", "[mix]",
                    "-t", "75", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
                    "-movflags", "+faststart", output]
        run(command)
    receipt = {
        "status": "presentation review draft",
        "duration_seconds": 75,
        "source_manifest_sha256": digest(args.sources),
        "sources": {name: {"path": str(path.relative_to(ROOT)), "sha256": digest(path)}
                    for name, path in paths.items()},
        "shots": shots,
        "body_source_receipt_sha256": digest(args.body_source) if args.body_source else None,
        "establishing_source_receipt_sha256": digest(args.establishing_source) if args.establishing_source else None,
        "recovery_source_receipt_sha256": digest(args.recovery_source) if args.recovery_source else None,
        "recovery_source_scenario_sha256": recovery_receipt["scenario_sha256"] if recovery_receipt else None,
        "narration": NARRATION,
        "audio": "Local Microsoft Zira speech and original locally synthesized score",
        "events_sha256": digest(ROOT / ("evidence/goal53/runtime/v979-live-presenter-trace.json"
            if recovery_receipt else "evidence/goal53/runtime/v774-cinematic-events.jsonl")),
        "output_sha256": digest(output),
        "spend_usd": 0,
    }
    output.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
