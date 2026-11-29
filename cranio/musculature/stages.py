"""Staged reconstruction captures (spec 5.2): skull, muscle layers, transparent skin, skin. NumPy only.

The stage inputs come from the saved run report: its pinned --skull and --muscles inputs, whose
SHA-256 must still match, and a musculature check that found the set current for that run.
"""
from pathlib import Path
import struct

import numpy as np

from ..skull_follow.mesh import BoneMesh, read_bone_obj
from .manifest import LABEL, LAYERS, load_muscle_set, sha256_file

STAGES = ('00_craniu', '01_Masticatie', '02_Mimica_profunda', '03_Mimica_superficiala', '04_Scalp',
          '05_piele_transparenta', '06_piele')
SKIN_ALPHA = 0.5          # opacity of the skin in the transparent stage (presentation constant)


def stage_visibility(stage):
    """(skull, set of visible muscle layers, skin opacity or None) for a stage."""
    if stage not in STAGES:
        raise ValueError(f'Unknown capture stage {stage!r}')
    if stage == '06_piele':
        return False, frozenset(), 1.0
    if stage == '05_piele_transparenta':
        return True, frozenset(LAYERS), SKIN_ALPHA
    upto = 0 if stage == '00_craniu' else LAYERS.index(stage) + 1
    return True, frozenset(LAYERS[:upto]), None


def stage_label(stage):
    """Text drawn on every staged image; muscle stages always say generic and estimated."""
    skull, layers, _ = stage_visibility(stage)
    return f'{stage} | {LABEL}' if layers else stage


_PLY_TYPES = {'char': 'b', 'int8': 'b', 'uchar': 'B', 'uint8': 'B', 'short': 'h', 'int16': 'h',
              'ushort': 'H', 'uint16': 'H', 'int': 'i', 'int32': 'i', 'uint': 'I', 'uint32': 'I',
              'float': 'f', 'float32': 'f', 'double': 'd', 'float64': 'd'}


def read_ply_mesh(path) -> BoneMesh:
    """Binary little-endian or ASCII PLY: vertex x/y/z (other scalar properties skipped) and faces
    as vertex-index lists (fans). Enough for the skull PLY Blender and trimesh write."""
    data = Path(path).read_bytes()
    end = data.index(b'end_header') + len(b'end_header')
    end = data.index(b'\n', end) + 1
    header = data[:end].decode('ascii', 'replace').splitlines()
    fmt, elements = None, []
    for line in header:
        parts = line.split()
        if not parts:
            continue
        if parts[0] == 'format':
            fmt = parts[1]
        elif parts[0] == 'element':
            elements.append([parts[1], int(parts[2]), []])
        elif parts[0] == 'property':
            elements[-1][2].append(parts[1:])
    if fmt not in ('binary_little_endian', 'ascii'):
        raise ValueError(f'{path}: unsupported PLY format {fmt}')
    verts, tris = None, []
    if fmt == 'ascii':
        lines = iter(data[end:].decode('ascii').split('\n'))
        for name, count, props in elements:
            rows = [next(lines).split() for _ in range(count)]
            if name == 'vertex':
                names = [p[-1] for p in props]
                cols = [names.index(a) for a in 'xyz']
                verts = np.array([[float(r[c]) for c in cols] for r in rows], dtype=np.float64)
            elif name == 'face':
                for r in rows:
                    ids = [int(x) for x in r[1:1 + int(r[0])]]
                    tris.extend((ids[0], ids[k], ids[k + 1]) for k in range(1, len(ids) - 1))
    else:
        offset = end
        for name, count, props in elements:
            if all(p[0] != 'list' for p in props):
                fmt_row = '<' + ''.join(_PLY_TYPES[p[0]] for p in props)
                size = struct.calcsize(fmt_row)
                block = np.frombuffer(data, dtype=np.dtype([(p[-1], '<' + _PLY_TYPES[p[0]]) for p in props]),
                                      count=count, offset=offset)
                offset += size * count
                if name == 'vertex':
                    verts = np.stack([block[a].astype(np.float64) for a in 'xyz'], axis=1)
            else:
                if len(props) != 1 or name != 'face':
                    raise ValueError(f'{path}: unsupported PLY list element {name}')
                _, count_t, index_t, _ = props[0]
                ct, it = _PLY_TYPES[count_t], _PLY_TYPES[index_t]
                cs, isz = struct.calcsize('<' + ct), struct.calcsize('<' + it)
                for _ in range(count):
                    n = struct.unpack_from('<' + ct, data, offset)[0]
                    ids = struct.unpack_from('<' + it * n, data, offset + cs)
                    offset += cs + isz * n
                    tris.extend((ids[0], ids[k], ids[k + 1]) for k in range(1, n - 1))
    if verts is None:
        raise ValueError(f'{path}: PLY without vertices')
    return BoneMesh(verts, np.array(tris, dtype=np.int64).reshape(-1, 3))


def read_skull(path) -> BoneMesh:
    suffix = Path(path).suffix.lower()
    if suffix == '.obj':
        return read_bone_obj(path)
    if suffix == '.ply':
        return read_ply_mesh(path)
    raise ValueError('Staged captures read the skull from OBJ or PLY; export the bone as OBJ')


def load_stage_inputs(report):
    """(bone, [(name, layer, mesh)], pins {path: sha256}, summary) from a saved run report."""
    inputs = report.get('inputs') or {}
    if 'skull' not in inputs or 'muscles' not in inputs:
        raise ValueError('Staged captures need a saved fit run with --skull and --muscles')
    state = ((report.get('musculature') or {}).get('status') or {}).get('state')
    if state != 'current':
        raise ValueError('Staged captures need a muscle set that was current for the saved run')
    pins = {}
    for key in ('skull', 'muscles'):
        path = inputs[key]['path']
        if sha256_file(path) != inputs[key]['sha256']:
            raise ValueError(f'The {key} input changed since the saved run')
        pins[path] = inputs[key]['sha256']
    muscle_set = load_muscle_set(inputs['muscles']['path'])
    for m in muscle_set.muscles:
        pins[str(muscle_set.path.parent / m.file)] = m.sha256
    muscles = [(m.name, m.layer, m.mesh) for m in muscle_set.muscles]
    summary = dict(label=LABEL, muscle_set_sha256=muscle_set.sha256, skull_sha256=inputs['skull']['sha256'],
                   stages=list(STAGES), skin_alpha=SKIN_ALPHA, muscle_count=len(muscles))
    return read_skull(inputs['skull']['path']), muscles, pins, summary
