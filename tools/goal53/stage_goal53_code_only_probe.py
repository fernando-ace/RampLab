"""Stage a code-only probe from an existing cooked Windows package.

The caller must establish that no cooked assets or configuration changed.
Cooked containers and unchanged binaries are linked read-only by convention.
The new executable and other files are copied. Never use this for a final cook.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--executable', required=True, type=Path)
    parser.add_argument('--destination', required=True, type=Path)
    args = parser.parse_args()
    base = args.base.resolve(strict=True)
    executable = args.executable.resolve(strict=True)
    destination = args.destination.resolve()
    relative_exe = Path('RampLabViewer/Binaries/Win64/RampLabViewer.exe')
    if not (base / relative_exe).is_file() or destination.exists():
        parser.error('Base executable must exist and destination must be new')
    if base == destination or base in destination.parents:
        parser.error('Destination must be outside the base package')
    destination.mkdir(parents=True)
    for source in base.rglob('*'):
        if not source.is_file() or source.suffix.lower() == '.pdb':
            continue
        relative = source.relative_to(base)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if relative == relative_exe:
            shutil.copy2(executable, target)
        elif source.suffix.lower() in {'.ucas', '.utoc', '.pak', '.dll', '.exe'}:
            os.link(source, target)
        else:
            shutil.copy2(source, target)
    print(f'Executable SHA-256 {sha256(destination / relative_exe)}')
    print(f'Code-only probe staged at {destination}')


if __name__ == '__main__':
    main()
