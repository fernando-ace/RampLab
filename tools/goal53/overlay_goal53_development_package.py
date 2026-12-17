"""Create a development package overlay when only the monolithic game code changes.

The source package and binary are immutable inputs. Files are hard-linked to
avoid duplicating cooked content. Never edit either package in place. A fresh
cook is required whenever content, config, plugins or cook settings change.
"""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True, help='Existing Windows package directory')
    parser.add_argument('--binary', type=Path, required=True, help='New Win64 monolithic game binary')
    parser.add_argument('--output', type=Path, required=True, help='New Windows package directory')
    parser.add_argument('--configuration', choices=('Development', 'Shipping'), default='Development',
                        help='Match the configuration of the immutable source package and binary')
    args = parser.parse_args()
    source, binary, output = (p.resolve() for p in (args.package, args.binary, args.output))
    binary_name = ('RampLabViewer.exe' if args.configuration == 'Development'
                   else 'RampLabViewer-Win64-Shipping.exe')
    relative = Path('RampLabViewer/Binaries/Win64') / binary_name
    if not (source / relative).is_file() or not binary.is_file() or output.exists() or source in output.parents:
        parser.error('Expected an existing package and binary and a new, separate output directory')
    files = sorted(p for p in source.rglob('*') if p.is_file())
    output.mkdir(parents=True)
    for file in files:
        rel = file.relative_to(source)
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        # The Unreal linker can overwrite the build binary in place. Copy it
        # so later builds cannot silently change an already captured package.
        if rel == relative:
            shutil.copy2(binary, target)
        else:
            os.link(file, target)
    record = {'method': 'copied game binary and NTFS hard links to immutable cooked content', 'source_package': str(source),
              'binary_sha256': digest(binary), 'original_binary_sha256': digest(source / relative),
              'files': len(files), 'warning': 'Code-only overlay; do not modify linked files in place.'}
    output.with_suffix('.overlay.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
