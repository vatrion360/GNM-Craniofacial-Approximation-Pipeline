"""Skin follows skull on a recorded run folder: the CLI off and on, C2 measured exactly.

Usage:
    python tools/skull_follow_manual_check.py <run-folder> <gnm_head.npz> --radius-mm R --output-dir DIR
        [--skull skull.ply] [--table tissue_table.csv]

The run folder is one the add-on wrote (markers.csv, run.log, optional selected_prior.npz and the
skull). The prior settings of run.log are replayed. Outputs go to --output-dir only; the run folder
is never written. C2 counts skin_exterior vertices more than 0.05 mm inside the bone among those
within 30 mm of it, with the exact closest point on the skull triangles and its pseudo-normal sign.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cranio.backend import GNMBackend  # noqa: E402
from cranio.skull_follow.mesh import canonical_bone_mesh  # noqa: E402
from cranio.skull_follow.nearest import ClosestPointIndex  # noqa: E402
from cranio.skull_follow.projection import C2_SET_DISTANCE_MM, C2_TOLERANCE_MM  # noqa: E402

REPLAYED = ('--prior-strength', '--identity-subspace', '--prior-weight')


def _replayed_arguments(folder):
    """The prior settings of the recorded CLI call (run.log), with the prior file of the run folder."""
    log = folder / 'run.log'
    if not log.exists():
        return []
    for line in log.read_text(encoding='utf-8', errors='replace').splitlines():
        if line.startswith('Command arguments:'):
            argv = json.loads(line.split(':', 1)[1])
            out = []
            for i, arg in enumerate(argv):
                if arg in REPLAYED:
                    out += [arg, argv[i + 1]]
                elif arg == '--prior':
                    out += ['--prior', str(folder / Path(argv[i + 1]).name)]
            return out
    return []


def _vertices(obj):
    return np.array([line.split()[1:4] for line in Path(obj).read_text().splitlines()
                     if line.startswith('v ')], dtype=float)


def _c2(index, skin, vertices):
    r = index.query(vertices[skin], max_distance_mm=C2_SET_DISTANCE_MM)
    inside = r.found & (r.signed_mm < -C2_TOLERANCE_MM)
    depth = -r.signed_mm[inside]
    return dict(set_size=int(r.found.sum()), inside=int(inside.sum()),
                deeper_than_1mm=int(np.sum(depth > 1)), deeper_than_2mm=int(np.sum(depth > 2)),
                deeper_than_5mm=int(np.sum(depth > 5)), max_depth_mm=float(depth.max()) if len(depth) else 0.)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('folder')
    parser.add_argument('npz')
    parser.add_argument('--radius-mm', type=float, required=True)
    parser.add_argument('--output-dir', required=True)
    parser.add_argument('--skull', default=None, help='Skull mesh (default: skull.ply in the run folder)')
    parser.add_argument('--table', default=None, help='Also run with this background tissue table (--skull-follow-table)')
    args = parser.parse_args(argv)
    folder, out = Path(args.folder), Path(args.output_dir)
    skull = Path(args.skull) if args.skull else folder / 'skull.ply'
    base = [sys.executable, str(ROOT / 'gnm_reconstruct.py'), '--input', str(folder / 'markers.csv'),
            '--npz', args.npz, '--skull', str(skull), '--skull-normals-reviewed', '--overwrite',
            *_replayed_arguments(folder)]
    runs = {'off': [], 'on': ['--skull-follow', '--depth-radius-mm', repr(args.radius_mm)]}
    if args.table:
        runs['table'] = runs['on'] + ['--skull-follow-table', str(Path(args.table).resolve())]
    for name, extra in runs.items():
        result = subprocess.run(base + ['--output', str(out / name / 'face.obj')] + extra,
                                capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            print(result.stdout[-4000:], result.stderr[-4000:])
            raise SystemExit(f'CLI {name} failed with exit code {result.returncode}')

    import trimesh
    mesh = trimesh.load(str(skull), process=False)
    index = ClosestPointIndex(canonical_bone_mesh(np.asarray(mesh.vertices), np.asarray(mesh.faces)))
    model = GNMBackend(args.npz).load()
    skin = model.group_mask('skin_exterior')
    off, on = _vertices(out / 'off' / 'face.obj'), _vertices(out / 'on' / 'face.obj')
    report = json.loads((out / 'on' / 'face_report.json').read_text(encoding='utf-8'))['skull_follow']
    summary = dict(radius_mm=args.radius_mm, c2_off=_c2(index, skin, off), c2_on=_c2(index, skin, on),
                   out_of_model=report['out_of_model'], step2=report['step2'],
                   conflicts=report['step3']['conflicts'], timings_s=report['timings_s'],
                   c1_flagged_on=[row['label'] for row in report['c1_after'] if row['flagged']],
                   field_markers=report['field_marker_count'], eligible=report['eligible_count'])
    if args.table:
        table = json.loads((out / 'table' / 'face_report.json').read_text(encoding='utf-8'))['skull_follow']
        summary['table'] = dict(c2=_c2(index, skin, _vertices(out / 'table' / 'face.obj')),
                                eligible=table['eligible_count'], background=table['background'],
                                out_of_model=table['out_of_model'], step2=table['step2'],
                                conflicts=table['step3']['conflicts'],
                                c1_flagged=[row['label'] for row in table['c1_after'] if row['flagged']])
    (out / 'skull_follow_manual_check.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(f"C2 off: {summary['c2_off']['inside']} of {summary['c2_off']['set_size']} skin vertices within "
          f"{C2_SET_DISTANCE_MM:g} mm are more than {C2_TOLERANCE_MM} mm inside the bone "
          f"(>1 mm {summary['c2_off']['deeper_than_1mm']}, >2 mm {summary['c2_off']['deeper_than_2mm']}, "
          f">5 mm {summary['c2_off']['deeper_than_5mm']})")
    print(f"C2 on:  {summary['c2_on']['inside']} (fixed marker vertices: {len(summary['conflicts'])} conflicts)")
    oom = summary['out_of_model']
    print(f"Out-of-model displacement: max {oom['max_mm']:.2f} mm, mean {oom['mean_mm']:.2f} mm, "
          f"{oom['percent_skin_moved']:.1f}% of skin moved; correction {summary['step2']['reason']}")
    print('C1 flagged on the final face: ' + (', '.join(summary['c1_flagged_on']) or 'none'))
    if args.table:
        t = summary['table']
        print(f"With the table: {len(t['background']['markers'])} population depths, eligible {t['eligible']} "
              f"(case only: {summary['eligible']}); C2 {t['c2']['inside']}; out-of-model max "
              f"{t['out_of_model']['max_mm']:.2f} mm, mean {t['out_of_model']['mean_mm']:.2f} mm, "
              f"{t['out_of_model']['percent_skin_moved']:.1f}% of skin moved; C1 flagged {len(t['c1_flagged'])}")
    print('Report: ' + str(out / 'skull_follow_manual_check.json'))


if __name__ == '__main__':
    main()
