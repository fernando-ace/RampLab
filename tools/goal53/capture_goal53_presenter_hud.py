"""Capture the event-driven presenter HUD from a packaged Development game."""

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--scenario', type=Path, default=ROOT / 'scenarios/internship_live_demo.yaml')
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    binary, scenario = args.binary.resolve(), args.scenario.resolve()
    if not binary.is_file() or not scenario.is_file() or not args.label.replace('-', '').isalnum():
        parser.error('Provide an existing binary, scenario and alphanumeric label')
    images = ROOT / 'evidence/goal53/after'
    logs = ROOT / 'evidence/goal53/runtime'
    results = []
    for phase, delay in [('disruption', 8), ('ready', 68)]:
        image = images / f'{args.label}-{phase}.png'
        log = logs / f'{args.label}-{phase}.log'
        if image.exists() or log.exists():
            raise FileExistsError(f'Refusing to overwrite {image} or {log}')
        command = [str(binary), '-windowed', '-ForceRes', '-ResX=1920', '-ResY=1200', '-NoSplash',
                   '-RampLabDemoAirport', '-RampLabDemo', f'-RampLabScenarioFile={scenario}',
                   '-RampLabPlaybackSpeed=10', '-RampLabPresenterHUD', '-RampLabHideControlPanel',
                   '-RampLabCameraPreset=CEO_Hero', '-RampLabFixedCamera', f'-RampLabScreenshot={image}',
                   f'-RampLabScreenshotDelaySeconds={delay}', '-RampLabScreenshotSettleSeconds=1.5',
                   f'-abslog={log}', '-nosound']
        process = subprocess.Popen(command, cwd=binary.parent)
        try:
            deadline = time.monotonic() + delay + 150
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f'Game exited early with {process.returncode}')
                if image.is_file() and log.is_file() and 'Requested Goal 52 reference screenshot:' in log.read_text(errors='replace'):
                    break
                time.sleep(0.5)
            else:
                raise TimeoutError(f'No screenshot for {phase}')
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)
        results.append({'phase': phase, 'image': str(image.relative_to(ROOT)), 'image_sha256': sha256(image),
                        'log': str(log.relative_to(ROOT)), 'log_sha256': sha256(log)})
    index = logs / f'{args.label}-index.json'
    if index.exists():
        raise FileExistsError(index)
    index.write_text(json.dumps({'binary_sha256': sha256(binary), 'scenario_sha256': sha256(scenario),
                                 'scenario': str(scenario.relative_to(ROOT)), 'captures': results}, indent=2) + '\n',
                     encoding='utf-8')
    print(index)


if __name__ == '__main__':
    main()
