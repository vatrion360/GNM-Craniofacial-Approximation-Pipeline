"""Write a case muscle set (muscle_set.json + meshes) from the author's atlas-transfer output.

Usage:
    python tools/muscle_set_from_transfer.py <transfer-folder> <skull> --output <folder>
        [--meshes meshes_contact_corrected|meshes] [--tool-script fit_test_skull.py]

<transfer-folder> holds fit_report.json and the mesh folder (meshes_contact_corrected/ from
verify_muscle_scene.py, or meshes/ from fit_test_skull.py before the contact correction).
<skull> is the bone the muscles were transferred onto; its canonical fingerprint is recorded so
a set is only used on that geometry. BodyParts3D data is CC BY-SA 2.1 JP: the output folder is
case data, never part of this repository.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cranio.musculature.manifest import LAYERS, bone_fingerprint, sha256_file, write_manifest  # noqa: E402
from cranio.skull_follow.mesh import canonical_bone_mesh, read_bone_obj  # noqa: E402

ATLAS = {'name': 'BodyParts3D', 'version': '3.0', 'license': 'CC BY-SA 2.1 JP',
         'citation': 'BodyParts3D, (c) The Database Center for Life Science (DBCLS), '
                     'licensed under CC Attribution-Share Alike 2.1 Japan',
         'source_url': 'https://dbarchive.biosciencedbc.jp/en/bodyparts3d/'}


def skull_mesh(path):
    path = Path(path)
    if path.suffix.lower() == '.obj':
        return read_bone_obj(path)
    import trimesh
    mesh = trimesh.load(str(path), process=False)
    if isinstance(mesh, trimesh.Scene):
        mesh = mesh.to_geometry()
    return canonical_bone_mesh(np.asarray(mesh.vertices), np.asarray(mesh.faces))


def side_of(name):
    if re.search(r'(^|_)right(_|$)', name):
        return 'right'
    if re.search(r'(^|_)left(_|$)', name):
        return 'left'
    return 'midline'


def build(transfer, skull, output, meshes_dir=None, tool_script=None):
    transfer, output = Path(transfer), Path(output)
    report = json.loads((transfer / 'fit_report.json').read_text(encoding='utf-8'))
    if meshes_dir is None:
        meshes_dir = 'meshes_contact_corrected' if (transfer / 'meshes_contact_corrected').is_dir() else 'meshes'
    source = transfer / meshes_dir
    if output.exists():
        raise ValueError(f'Output exists: {output}; choose a new folder')
    (output / 'meshes').mkdir(parents=True)
    rows = []
    for record in report['muscles']:
        if record['layer'] not in LAYERS:
            raise ValueError(f"{record['name']}: unknown layer {record['layer']}")
        src = source / record['file']
        if not src.is_file():
            raise ValueError(f'Missing mesh: {src}')
        dst = output / 'meshes' / record['file']
        shutil.copyfile(src, dst)
        rows.append(dict(fma=record['file'].split('_')[0], name=record['name'], side=side_of(record['name']),
                         layer=record['layer'], file=f"meshes/{record['file']}", sha256=sha256_file(dst),
                         review=dict(reviewed=False, note='')))
    script = Path(tool_script) if tool_script else transfer / 'fit_test_skull.py'
    transfer_record = dict(
        tool='MuscleFit atlas transfer (fit_test_skull.py, build_muscle_scene.py, verify_muscle_scene.py)',
        method='Affine ICP on atlas bones, regularized thin-plate warp to the nearest target vertices; '
               'muscles moved by the bone warp' + ('; contact correction against the skull'
                                                    if meshes_dir == 'meshes_contact_corrected' else ''),
        contact_corrected=meshes_dir == 'meshes_contact_corrected',
        report_sha256=sha256_file(transfer / 'fit_report.json'),
        status=str(report.get('status', '')))
    if script.is_file():
        transfer_record['script_sha256'] = sha256_file(script)
    manifest = write_manifest(output / 'muscle_set.json', atlas=ATLAS, transfer=transfer_record,
                              fingerprint=bone_fingerprint(skull_mesh(skull)), muscles=rows)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('transfer')
    parser.add_argument('skull')
    parser.add_argument('--output', required=True)
    parser.add_argument('--meshes', default=None, choices=('meshes_contact_corrected', 'meshes'))
    parser.add_argument('--tool-script', default=None)
    args = parser.parse_args(argv)
    manifest = build(args.transfer, args.skull, args.output, args.meshes, args.tool_script)
    print(f"Muscle set: {len(manifest['muscles'])} muscles, contact corrected = "
          f"{manifest['transfer']['contact_corrected']}, written to {Path(args.output) / 'muscle_set.json'}")


if __name__ == '__main__':
    main()
