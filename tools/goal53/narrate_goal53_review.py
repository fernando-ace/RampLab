"""Add optional local Windows narration to a packaged-runtime review cut."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal53-demo-readiness-20261206/video-tooling'))
import imageio_ffmpeg

# Times refer to the edited v812 film, not simulator time.
LINES = [
    (0.7, 5.5, 'RampLab simulates airport ground operations.'),
    (6.5, 13.5, 'A deterministic C plus plus engine controls aircraft and service vehicles.'),
    (14.5, 21.5, 'The Unreal viewer renders the engine snapshots in a synthetic airport.'),
    (23.0, 29.0, 'A baggage cart becomes unavailable. The simulator assigns a backup.'),
    (30.0, 37.0, 'The event log records the reassignment and completion of the service.'),
    (38.5, 46.0, 'Ground crews share resources across aircraft turnarounds.'),
    (47.5, 55.0, 'Aircraft continue along simulator controlled taxi routes.'),
    (57.0, 65.0, 'The viewer presents the same operational state from multiple cameras.'),
    (66.0, 74.5, 'RampLab. Deterministic airside simulation, presented in Unreal Engine.'),
]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--voice', default='Microsoft Zira Desktop')
    parser.add_argument('--service-motion', action='store_true', help='Use the service-focused narration for the normal-speed cut')
    parser.add_argument('--schedule', type=Path, help='JSON array of start, end and text entries for this edit')
    args = parser.parse_args()
    lines = list(LINES)
    if args.service_motion:
        lines[6] = (47.5, 55.0, 'The backup train serves another aircraft during the turnaround.')
    if args.schedule:
        if args.service_motion:
            parser.error('--schedule and --service-motion cannot be combined')
        entries = json.loads(args.schedule.read_text(encoding='utf-8'))
        lines = [(entry['start'], entry['end'], entry['text']) for entry in entries]
        if not lines or any(a < 0 or b <= a or not t.strip() for a, b, t in lines):
            parser.error('Narration entries must have valid time windows and text')
        if any(lines[i][1] > lines[i + 1][0] for i in range(len(lines) - 1)):
            parser.error('Narration windows must be ordered and non-overlapping')
    if not args.input.is_file() or args.output.exists() or args.output.with_suffix('.json').exists():
        parser.error('Input must exist and output files must be new')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ramplab-narration-') as directory:
        work = Path(directory)
        schedule = work / 'schedule.json'
        schedule.write_text(json.dumps([{'text': text} for _, _, text in lines]), encoding='utf-8')
        subprocess.run(['powershell', '-NoProfile', '-File',
                        str(ROOT / 'tools/goal53/synthesize_goal53_narration.ps1'),
                        '-Schedule', str(schedule), '-OutputDirectory', str(work), '-Voice', args.voice], check=True)
        inputs = ['-i', str(args.input)]
        filters = ['[0:a]volume=0.30[bed]']
        durations = []
        for index, (start, end, _) in enumerate(lines):
            clip = work / f'{index:02}.wav'
            with wave.open(str(clip)) as wav:
                duration = wav.getnframes() / wav.getframerate()
            if duration > end - start:
                raise RuntimeError(f'Narration {index} exceeds its time window: {duration:.2f}s')
            durations.append(round(duration, 3))
            inputs.extend(['-i', str(clip)])
            filters.append(f'[{index + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,'
                           f'adelay={round(start * 1000)}:all=1[voice{index}]')
        voices = ''.join(f'[voice{i}]' for i in range(len(lines)))
        filters.append(f'{voices}amix=inputs={len(lines)}:normalize=0[voice]')
        filters.append('[bed][voice]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[audio]')
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                        *inputs, '-filter_complex', ';'.join(filters), '-map', '0:v:0', '-map', '[audio]',
                        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart',
                        str(args.output)], check=True)
    record = {'status': 'narrated review draft', 'source': str(args.input),
              'source_sha256': digest(args.input), 'output_sha256': digest(args.output),
              'voice': args.voice, 'speech_rate': -1, 'original_audio_gain': 0.30,
              'lines': [{'start': a, 'end': b, 'text': t, 'duration': d}
                        for (a, b, t), d in zip(lines, durations)], 'spend_usd': 0}
    args.output.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
