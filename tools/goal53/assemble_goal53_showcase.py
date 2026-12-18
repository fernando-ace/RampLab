"""Assemble a captioned review film from genuine packaged-runtime footage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal53-demo-readiness-20261206/video-tooling'))
import imageio_ffmpeg

# Source seconds refer to the v240 Windows Graphics Capture recording.
CUTS = ((0, 26), (34, 63), (66, 77), (78.5, 84))
CHAPTERS = (
    (0, 3, 'Synthetic airport operations'),
    (3, 12, 'Aircraft taxi | simulator routes'),
    (12, 20, 'Turnarounds | shared service resources'),
    (20, 26, 'Baggage cart unavailable | backup assigned'),
    (26, 34, 'Recovery | authoritative C++23 state'),
    (34, 40.5, 'Baggage handling | service in progress'),
    (40.5, 55, 'Departures | simulator-controlled taxi'),
    (55, 63.6, 'Final departure | surface operations'),
    (63.6, 66, 'Three flight objectives completed'),
    (66, 71.5, 'RampLab | synthetic demonstration'),
)
LEGACY_CHAPTERS = (
    (0, 3, 'Synthetic airport operations'), (3, 12, 'Aircraft taxi | simulator routes'),
    (12, 20, 'Turnarounds | shared service resources'), (20, 26, 'Baggage outage | backup reassigned'),
    (26, 34, 'Recovery | authoritative C++23 state'), (34, 40.5, 'Baggage handling | service in progress'),
    (40.5, 55.5, 'Departures | simulator-controlled taxi'), (55.5, 62, 'Final departure | surface operations'),
    (62, 66.5, 'Three flight objectives completed'), (66.5, 72, 'RampLab | synthetic demonstration'),
)

# v263 was recorded at 45×. These cuts retain the outage, recovery and all
# three departures while removing the longest repeated service composition.
PEARL_CUTS = ((0, 31), (38, 69), (74, 82))
PEARL_CHAPTERS = (
    (0, 3, 'Synthetic airport operations'),
    (3, 12, 'Aircraft taxi | simulator routes'),
    (12, 21, 'Turnarounds | shared service resources'),
    (21, 31, 'Baggage cart unavailable | backup assigned'),
    (31, 45, 'Recovery | authoritative C++23 state'),
    (45, 56, 'Departures | simulator-controlled taxi'),
    (56, 62, 'Surface operations | departures'),
    (62, 68, 'Final departure | simulator route'),
    (68, 70, 'Three flight objectives completed'),
)

# Each shot names its actual packaged capture and source interval.
GROUNDED_SHOTS = (('main', 0, 26), ('baggage', 32, 41),
                  ('main', 42, 69), ('main', 74, 80), ('main', 8, 13))
GROUNDED_CHAPTERS = (
    (0, 3, 'Synthetic airport operations'),
    (3, 12, 'Aircraft taxi | simulator routes'),
    (12, 20, 'Turnarounds | shared service resources'),
    (20, 26, 'Baggage cart unavailable | backup assigned'),
    (26, 35, 'Baggage recovery | assigned train'),
    (35, 45, 'Service completion | C++23 state'),
    (45, 56, 'Departures | simulator-controlled taxi'),
    (56, 62, 'Surface operations | departures'),
    (62, 67, 'Final departure | simulator route'),
    (67, 68, 'Three flight objectives completed'),
    (68, 73, 'RampLab | deterministic airside simulation'),
)


# Cuts from the native viewport stream, reviewed against the simulator event log.
VIEWPORT_SHOTS = (('main', 0, 23), ('baggage', 40, 48), ('main', 35, 60), ('main', 63, 82))
VIEWPORT_CHAPTERS = (
    (0, 3, 'Synthetic airport operations'),
    (3, 11, 'Airport surface | simulator routes'),
    (11, 19, 'Aircraft taxi | deterministic state'),
    (19, 23, 'Turnaround | shared ground services'),
    (23, 27, 'Cart unavailable | backup assigned'),
    (27, 35, 'Baggage service | assigned resources'),
    (35, 43, 'Turnaround | service completion'),
    (43, 51, 'Aircraft surface movement'),
    (51, 57, 'Taxi-out | simulator-controlled'),
    (57, 64, 'Departure | shared runway'),
    (64, 71, 'Aircraft departures'),
    (71, 75, 'Final departure | RampLab'),
)


# The detail capture follows the simulator's reassigned baggage task.
RECOVERY_CHAPTERS = tuple(
    (start, end, title) for start, end, title in VIEWPORT_CHAPTERS
    if start not in (23, 27)
)
RECOVERY_CHAPTERS = tuple(sorted(RECOVERY_CHAPTERS + (
    (23, 29, 'Cart outage | backup reassigned'),
    (29, 35, 'Baggage service | recovery underway'),
)))

# Presenter captions explain the recorded simulator story in plain language.
PRESENTATION_CHAPTERS = (
    (0, 3, 'RampLab | Airside simulation'),
    (3, 11, '01  Taxi | C++23 route state'),
    (11, 19, '02  Aircraft movement | deterministic replay'),
    (19, 23, '03  Turnaround | shared ground resources'),
    (23, 27, '04  Baggage cart unavailable'),
    (27, 29, '05  Backup assigned | simulator recovery'),
    (29, 35, '06  Baggage service | backup en route'),
    (35, 43, '07  Turnaround | service completion'),
    (43, 51, '08  Aircraft surface movement'),
    (51, 57, '09  Taxi-out | simulator-controlled'),
    (57, 64, '10  Departures | shared runway'),
    (64, 71, '11  Aircraft departures'),
    (71, 75, 'RampLab | C++23 simulation + Unreal viewer'),
)


# The equipment insert is explicitly identified as static staging.
EQUIPMENT_CHAPTERS = (
    (0, 4, 'RampLab | Airside simulation'),
    (4, 8, 'Equipment yard | staged belt loader'),
    (8, 15, '01  Taxi | C++23 route state'),
    (15, 19, '02  Aircraft movement | deterministic replay'),
) + PRESENTATION_CHAPTERS[3:]


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cinematic-workload', action='store_true', help='Use the five-aircraft showcase caption')
    parser.add_argument('--service-motion-captions', action='store_true', help='Align captions with the normal-speed service edit')
    parser.add_argument('--presentation-titles', action='store_true', help='Use larger titles and explanatory captions for the v589 presentation edit')
    parser.add_argument('--baggage-side-edit', action='store_true', help='Favor the close side view during recovery')
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timeline', choices=('current', 'v247', 'v263', 'v271', 'v315', 'v344', 'v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589'), default='current')
    parser.add_argument('--baggage-input', type=Path)
    parser.add_argument('--taxi-input', type=Path)
    parser.add_argument('--baggage-detail-input', type=Path)
    parser.add_argument('--equipment-input', type=Path)
    parser.add_argument('--static-yard-caption', action='store_true', help='Label the equipment insert as static staging')
    parser.add_argument('--hero-input', type=Path)
    parser.add_argument('--live-baggage-input', type=Path)
    parser.add_argument('--establishing-input', type=Path)
    parser.add_argument('--stand-input', type=Path, help='Optional packaged overhead stand shot for the v589 edit')
    parser.add_argument('--close-baggage-input', type=Path, help='Optional packaged close baggage-train shot for the v589 edit')
    parser.add_argument('--service-detail-input', type=Path, help='Optional packaged front-quarter service view for the v589 edit')
    parser.add_argument('--context-input', type=Path, help='Optional packaged terminal-context service shot')
    parser.add_argument('--service-detail-start', type=float, default=3, help='Source start for the service shot')
    parser.add_argument('--context-start', type=float, default=5, help='Source start for the context shot')
    parser.add_argument('--departure-input', type=Path, help='Optional packaged departure tracking shot')
    parser.add_argument('--late-service-input', type=Path, help='Optional packaged late service shot')
    parser.add_argument('--late-hero-input', type=Path, help='Optional packaged late hero shot')
    args = parser.parse_args()
    if args.presentation_titles and not (args.timeline == 'v589' and args.service_motion_captions):
        parser.error('--presentation-titles requires v589 and --service-motion-captions')
    if args.service_detail_start < 0 or args.context_start < 0:
        parser.error('Shot start times must be nonnegative')
    chapters = {'current': CHAPTERS, 'v247': LEGACY_CHAPTERS, 'v263': PEARL_CHAPTERS,
                'v271': GROUNDED_CHAPTERS, 'v315': VIEWPORT_CHAPTERS, 'v344': VIEWPORT_CHAPTERS,
                'v348': VIEWPORT_CHAPTERS, 'v356': VIEWPORT_CHAPTERS, 'v400': RECOVERY_CHAPTERS,
                'v462': PRESENTATION_CHAPTERS, 'v570': EQUIPMENT_CHAPTERS, 'v581': EQUIPMENT_CHAPTERS, 'v585': EQUIPMENT_CHAPTERS, 'v589': EQUIPMENT_CHAPTERS}[args.timeline]
    if args.service_motion_captions:
        chapters = tuple((start, end,
            '08  Baggage transfer | assigned equipment' if start == 43 else
            '09  Aircraft | simulator surface state' if start == 51 else
            '10  Taxi-out | simulator route' if start == 57 else title)
            for start, end, title in chapters)
    if args.static_yard_caption:
        chapters = tuple((start, end, 'Equipment yard | static staging' if start == 4 else title)
                         for start, end, title in chapters)
    cuts = PEARL_CUTS if args.timeline == 'v263' else CUTS
    source, output = args.input.resolve(), args.output.resolve()
    if not source.is_file() or output.exists() or output.with_suffix('.json').exists():
        parser.error('Input must exist and output and metadata must be new')
    if args.timeline in ('v271', 'v315', 'v344', 'v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589'):
        if not args.baggage_input or not args.baggage_input.is_file():
            parser.error('v271 requires an existing --baggage-input capture')
        shots = VIEWPORT_SHOTS if args.timeline in ('v315', 'v344', 'v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589') else GROUNDED_SHOTS
        sources = {'main': source, 'baggage': args.baggage_input.resolve()}
        if args.timeline in ('v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589'):
            if not args.taxi_input or not args.taxi_input.is_file():
                parser.error('v348 requires an existing --taxi-input capture')
            sources['taxi'] = args.taxi_input.resolve()
            shots = (('main', 0, 7), ('taxi', 0, 8), ('main', 15, 23),
                     ('baggage', 40, 48), ('main', 35, 60), ('main', 63, 82))
        if args.timeline in ('v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589'):
            if not args.baggage_detail_input or not args.baggage_detail_input.is_file():
                parser.error('v356 requires an existing --baggage-detail-input capture')
            sources['baggage_detail'] = args.baggage_detail_input.resolve()
            shots = (('main', 0, 7), ('taxi', 0, 8), ('main', 15, 23),
                     ('baggage_detail', 1, 7), ('baggage', 40, 42),
                     ('main', 35, 60), ('main', 63, 82))
        if args.timeline in ('v570', 'v581', 'v585', 'v589'):
            if not args.equipment_input or not args.equipment_input.is_file():
                parser.error('v570 requires an existing --equipment-input capture')
            sources['equipment'] = args.equipment_input.resolve()
            shots = (('main', 0, 4), ('equipment', 0, 4), ('taxi', 0, 7),
                     ('main', 15, 23), ('baggage_detail', 1, 7), ('baggage', 40, 42),
                     ('main', 35, 60), ('main', 63, 82))
        if args.timeline in ('v585', 'v589'):
            if not args.hero_input or not args.hero_input.is_file() or not args.live_baggage_input or not args.live_baggage_input.is_file():
                parser.error('v585 requires existing --hero-input and --live-baggage-input captures')
            sources['hero'] = args.hero_input.resolve()
            sources['live_baggage'] = args.live_baggage_input.resolve()
            shots = (('main', 0, 4), ('equipment', 0, 4), ('taxi', 0, 7),
                     ('main', 15, 19), ('hero', 0, 4), ('hero', 4, 8),
                     ('live_baggage', 0, 2), ('live_baggage', 2, 8),
                     ('main', 35, 51), ('main', 51, 60), ('main', 63, 74), ('hero', 8, 12))
        if args.timeline == 'v589':
            if not args.establishing_input or not args.establishing_input.is_file():
                parser.error('v589 requires an existing --establishing-input capture')
            sources['establishing'] = args.establishing_input.resolve()
            shots = (('establishing', 0, 4),) + shots[1:]
            if args.stand_input:
                if not args.stand_input.is_file():
                    parser.error('--stand-input must be an existing packaged capture')
                sources['stand'] = args.stand_input.resolve()
                shots = shots[:4] + (('stand', 0, 4),) + shots[5:]
            if args.close_baggage_input:
                if not args.close_baggage_input.is_file():
                    parser.error('--close-baggage-input must be an existing packaged capture')
                sources['close_baggage'] = args.close_baggage_input.resolve()
                shots = shots[:5] + (('close_baggage', 0, 4),) + shots[6:]
                chapters = tuple((start, end,
                    '04  Baggage cart outage | backup train' if start == 23 else
                    '05  AX101 | baggage service' if start == 27 else title)
                    for start, end, title in chapters)
            if args.service_detail_input:
                if not args.service_detail_input.is_file():
                    parser.error('--service-detail-input must be an existing packaged capture')
                sources['service_detail'] = args.service_detail_input.resolve()
                # Replace four seconds of the repeated service view while preserving
                # the 75-second timeline and its simulator-event captions.
                shots = shots[:8] + (('service_detail', args.service_detail_start, args.service_detail_start + 4), ('main', 39, 51)) + shots[9:]
    else:
        shots = tuple(('main', start, end) for start, end in cuts)
        sources = {'main': source}
    if args.baggage_side_edit:
        if args.timeline != 'v589' or 'close_baggage' not in sources:
            parser.error('--baggage-side-edit requires the v589 close baggage capture')
        # Keep the same 12-second recovery interval. The side view makes the
        # articulated train legible before the wider aircraft approach.
        shots = shots[:6] + (('close_baggage', 4, 8), ('live_baggage', 6, 10)) + shots[8:]
    if args.context_input:
        if args.timeline != 'v589' or not args.context_input.is_file():
            parser.error('--context-input requires v589 and an existing packaged capture')
        sources['context'] = args.context_input.resolve()
        shots = shots[:3] + (('context', args.context_start, args.context_start + 4),) + shots[4:]
        chapters = tuple((start, end, '02  Airport context | service activity' if start == 15 else title)
                         for start, end, title in chapters)
    if args.departure_input:
        if args.timeline != 'v589' or not args.departure_input.is_file():
            parser.error('--departure-input requires v589 and an existing capture')
        sources['departure'] = args.departure_input.resolve()
        shots = tuple(('departure', 0, 11) if shot == ('main', 63, 74) else shot for shot in shots)
    for name, path, original, replacement in (
        ('late_service', args.late_service_input, ('main', 39, 51), ('late_service', 0, 12)),
        ('late_hero', args.late_hero_input, ('main', 51, 60), ('late_hero', 0, 9)),
    ):
        if path:
            if args.timeline != 'v589' or not path.is_file() or original not in shots:
                parser.error('Late shots require the v589 service edit and an existing capture')
            sources[name] = path.resolve()
            shots = tuple(replacement if shot == original else shot for shot in shots)
    font = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/segoeuib.ttf'
    if not font.is_file():
        parser.error('Segoe UI Bold is required')
    font_arg = font.as_posix().replace(':', r'\:')
    command = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'warning',
               '-filter_complex_threads', '2']
    filters = []
    for index, (name, start, end) in enumerate(shots):
        command += ['-threads', '3', '-ss', str(start), '-t', str(end - start), '-i', str(sources[name])]
        resize = 'scale=1920:1200:flags=lanczos,' if args.timeline in ('v581', 'v585', 'v589') else ''
        filters.append(f'[{index}:v]{resize}setpts=PTS-STARTPTS,setsar=1[v{index}]')
    inputs = ''.join(f'[v{i}]' for i in range(len(shots)))
    overlay = [f"drawbox=x=40:y=38:w=770:h=102:color=0x111d27@0.80:t=fill",
               'drawbox=x=40:y=38:w=5:h=102:color=0xeab34d:t=fill',
               f"drawtext=fontfile='{font_arg}':text='RAMPLAB  /  AIRSIDE SIMULATION':"
               'x=64:y=49:fontsize=19:fontcolor=0xeab34d']
    if args.timeline in ('v315', 'v344', 'v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589'):
        overlay = [
            'drawbox=x=40:y=ih-132:w=690:h=92:color=0x111d27@0.86:t=fill',
            'drawbox=x=40:y=ih-132:w=5:h=92:color=0xeab34d:t=fill',
            f"drawtext=fontfile='{font_arg}':text='RAMPLAB  /  AIRSIDE SIMULATION':"
            'x=62:y=h-122:fontsize=17:fontcolor=0xeab34d',
        ]
    if args.timeline in ('v462', 'v570', 'v581', 'v585', 'v589'):
        overlay = [
            'drawbox=x=40:y=ih-154:w=790:h=114:color=0x111d27@0.90:t=fill',
            'drawbox=x=40:y=ih-154:w=5:h=114:color=0xeab34d:t=fill',
            f"drawtext=fontfile='{font_arg}':text='RAMPLAB  /  DETERMINISTIC AIRSIDE SIMULATION':"
            'x=62:y=h-144:fontsize=17:fontcolor=0xeab34d',
        ]
        notes = (
            'Synthetic airport  /  packaged Unreal runtime',
            'Aircraft poses follow authoritative simulator snapshots',
            'Repeatable scenario  /  seed 42',
            'Service assignments are owned by the C++23 engine',
            'The simulator reports the unavailable baggage resource',
            'The simulator reassigns the task to a backup cart',
            'The assigned baggage train approaches the aircraft',
            'Ground services advance the turnaround state',
            'Completed services permit the next operation',
            'Taxi movement follows the simulator route',
            'Runway use is coordinated by the simulator',
            ('Five turnarounds completed in the full replay' if args.cinematic_workload
             else 'Three synthetic flights complete their departures'),
            'Presentation viewer renders simulator state  /  synthetic demo',
        )
        if args.timeline in ('v570', 'v581', 'v585', 'v589'):
            notes = (notes[0], 'Static equipment staged in the synthetic yard',
                     notes[1], notes[2], *notes[3:])
        for (start, end, _), note in zip(chapters, notes, strict=True):
            note_y = '116' if args.timeline in ('v581', 'v585', 'v589') else 'h-78'
            overlay.append(f"drawtext=fontfile='{font_arg}':text='{note}':x=62:y={note_y}:"
                           f"fontsize=17:fontcolor=0xd2dce2:enable='gte(t,{start})*lt(t,{end})'")
    if args.timeline in ('v581', 'v585', 'v589'):
        # Keep editorial captions above the scene. The bottom-left panel in
        # the main capture is rendered by the live simulator presenter HUD.
        overlay = [
            'drawbox=x=40:y=38:w=790:h=114:color=0x111d27@0.90:t=fill',
            'drawbox=x=40:y=38:w=5:h=114:color=0xeab34d:t=fill',
            f"drawtext=fontfile='{font_arg}':text='RAMPLAB  /  DETERMINISTIC AIRSIDE SIMULATION':"
            'x=62:y=48:fontsize=17:fontcolor=0xeab34d',
        ]
        if args.presentation_titles:
            overlay = [
                'drawbox=x=40:y=38:w=1100:h=148:color=0x111d27@0.90:t=fill',
                'drawbox=x=40:y=38:w=5:h=148:color=0xeab34d:t=fill',
                f"drawtext=fontfile='{font_arg}':text='RAMPLAB  /  DETERMINISTIC AIRSIDE SIMULATION':"
                'x=64:y=48:fontsize=21:fontcolor=0xeab34d',
            ]
            for (start, end, _), note in zip(chapters, notes, strict=True):
                overlay.append(f"drawtext=fontfile='{font_arg}':text='{note}':x=64:y=132:"
                               f"fontsize=23:fontcolor=0xd2dce2:enable='gte(t,{start})*lt(t,{end})'")
    for start, end, title in chapters:
        position = 'x=62:y=h-95:fontsize=25' if args.timeline in ('v315', 'v344', 'v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589') else 'x=64:y=82:fontsize=30'
        if args.timeline in ('v462', 'v570', 'v581', 'v585', 'v589'):
            position = 'x=62:y=h-116:fontsize=27'
        if args.timeline in ('v581', 'v585', 'v589'):
            position = 'x=62:y=74:fontsize=27'
        if args.presentation_titles:
            position = 'x=64:y=78:fontsize=37'
        overlay.append(f"drawtext=fontfile='{font_arg}':text='{title}':{position}:"
                       f"fontcolor=white:enable='gte(t,{start})*lt(t,{end})'")
    filters.append(f'{inputs}concat=n={len(shots)}:v=1:a=0[cut]')
    filters.append('[cut]' + ','.join(overlay) + '[out]')
    output.parent.mkdir(parents=True, exist_ok=True)
    timing = (['-r', '24', '-fps_mode', 'cfr'] if args.timeline in ('v344', 'v348', 'v356', 'v400', 'v462', 'v570', 'v581', 'v585', 'v589') else
              ['-r', '30', '-fps_mode', 'cfr'] if args.timeline in ('v271', 'v315') else ['-fps_mode', 'vfr'])
    command += ['-filter_complex', ';'.join(filters), '-map', '[out]', '-an',
                *timing, '-c:v', 'libx264', '-threads', '8', '-preset', 'fast', '-crf', '20',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)]
    subprocess.run(command, check=True)
    metadata = {'status': 'Review draft from packaged runtime',
                'source_video': source.relative_to(ROOT).as_posix() if source.is_relative_to(ROOT) else str(source),
                'output_video': output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output),
                'source_sha256': sha256(source),
                'output_sha256': sha256(output), 'cuts_source_seconds': shots,
                'source_captures': {name: {'path': str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
                                           'sha256': sha256(path)} for name, path in sources.items()},
                'chapters_output_seconds': chapters, 'duration_seconds': sum(b-a for _,a,b in shots),
                'processing': 'Source cuts and text overlays; constant-rate output may repeat captured frames. No generated scene frames.',
                'visual_acceptance': 'Requires direct review', 'spend_usd': 0}
    output.with_suffix('.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
