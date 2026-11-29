"""The case muscle set: manifest, file hashes, layers and the target-bone fingerprint (spec 5.1).

The muscles are a generic atlas (BodyParts3D 3.0) transferred onto this case's skull by the
author's own tool; they are estimated, never case measurements. A set is "current" only for
the bone geometry it was transferred onto (the fingerprint of the canonical bone mesh).
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from ..skull_follow.mesh import BoneMesh

SCHEMA_VERSION = 1
LAYERS = ('01_Masticatie', '02_Mimica_profunda', '03_Mimica_superficiala', '04_Scalp')
SIDES = ('left', 'right', 'midline')
STATUS = 'estimated_generic'
LABEL = 'Generic atlas (BodyParts3D 3.0), estimated transfer'
_FINGERPRINT_PREFIX = b'gnm-bone-fingerprint-1\n'
# The target bone is matched geometrically, not by bits: the same skull read from a float32 PLY,
# from export_obj (6 decimals) or from the Blender scene (float64 world) differs by ~4e-6 mm.
SIGNATURE_SAMPLE = 1024
SIGNATURE_TOLERANCE_MM = 0.01


def bone_fingerprint(mesh) -> str:
    """SHA-256 of the canonical bone mesh arrays (float64 vertices, int64 triangles, little endian).

    The CLI, Blender and the manifest tool compute it with this one function on
    canonical_bone_mesh / read_bone_obj geometry, so the same geometry has the same fingerprint.
    """
    digest = hashlib.sha256(_FINGERPRINT_PREFIX)
    digest.update(np.ascontiguousarray(mesh.vertices, dtype='<f8').tobytes())
    digest.update(np.ascontiguousarray(mesh.triangles, dtype='<i8').tobytes())
    return digest.hexdigest()


def read_mesh_obj(path) -> BoneMesh:
    """OBJ ``v``/``f`` lines (1-based, ``a/b/c`` tokens accepted); polygons become triangle fans.

    Blender's exporter writes the evaluated polygons as they are, so quads are accepted here,
    unlike read_bone_obj (the bone OBJ comes from export_obj and is always triangular).
    """
    verts, tris = [], []
    with open(path, 'r', encoding='utf-8') as stream:
        for lineno, line in enumerate(stream, 1):
            parts = line.split()
            if not parts:
                continue
            if parts[0] == 'v':
                if len(parts) < 4:
                    raise ValueError(f'{path}:{lineno}: malformed vertex line')
                verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif parts[0] == 'f':
                ids = [int(tok.split('/')[0]) - 1 for tok in parts[1:]]
                if len(ids) < 3:
                    raise ValueError(f'{path}:{lineno}: face with fewer than 3 vertices')
                tris.extend((ids[0], ids[k], ids[k + 1]) for k in range(1, len(ids) - 1))
    return BoneMesh(np.array(verts, dtype=np.float64).reshape(-1, 3), np.array(tris, dtype=np.int64).reshape(-1, 3))


def bone_signature(mesh) -> dict:
    """Topology hash, vertex/triangle counts, bounding box, mean and a fixed vertex sample."""
    v = np.asarray(mesh.vertices, dtype=np.float64)
    t = np.ascontiguousarray(mesh.triangles, dtype='<i8')
    n = min(SIGNATURE_SAMPLE, len(v))
    idx = (np.arange(n, dtype=np.int64) * len(v)) // max(n, 1)
    return {'vertex_count': int(len(v)), 'triangle_count': int(len(t)),
            'triangles_sha256': hashlib.sha256(t.tobytes()).hexdigest(),
            'bbox_mm': [v.min(axis=0).tolist(), v.max(axis=0).tolist()], 'mean_mm': v.mean(axis=0).tolist(),
            'sample_mm': v[idx].tolist(), 'tolerance_mm': SIGNATURE_TOLERANCE_MM}


def signature_mismatch(signature, mesh):
    """None when ``mesh`` is the signed geometry within the tolerance; otherwise the reason."""
    current = bone_signature(mesh)
    for key, what in (('vertex_count', 'vertex count'), ('triangle_count', 'triangle count'),
                      ('triangles_sha256', 'triangle topology')):
        if current[key] != signature[key]:
            return f'the bone {what} differs from the one the muscles were transferred onto'
    tol = float(signature['tolerance_mm'])
    for key, what in (('bbox_mm', 'bounding box'), ('mean_mm', 'mean position'), ('sample_mm', 'vertex positions')):
        if np.abs(np.asarray(current[key]) - np.asarray(signature[key])).max() > tol:
            return f'the bone {what} differs by more than {tol:g} mm from the transfer target'
    return None


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _text(value, name):
    if not isinstance(value, str) or not value:
        raise ValueError(f'Muscle set: {name} must be non-empty text')
    return value


def _sha(value, name):
    if not (isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)):
        raise ValueError(f'Muscle set: {name} must be a SHA-256')
    return value


@dataclass(frozen=True, eq=False)
class Muscle:
    fma: str
    name: str
    side: str
    layer: str
    file: str
    sha256: str
    reviewed: bool
    note: str
    mesh: object        # BoneMesh (triangles of the muscle surface, world mm)


@dataclass(frozen=True, eq=False)
class MuscleSet:
    path: Path
    manifest: dict
    muscles: tuple
    sha256: str          # of the manifest file

    @property
    def target_fingerprint(self):
        return self.manifest['target_bone']['fingerprint']

    @property
    def target_signature(self):
        return self.manifest['target_bone']['signature']

    @property
    def contact_corrected(self):
        return bool(self.manifest['transfer']['contact_corrected'])


def validate_manifest(manifest):
    """Raise ValueError on any malformed field; returns the manifest."""
    if not isinstance(manifest, dict) or manifest.get('schema_version') != SCHEMA_VERSION:
        raise ValueError('Unsupported muscle set schema')
    if manifest.get('units') != 'mm' or manifest.get('coordinate_space') != 'world':
        raise ValueError('Muscle set must be in world mm')
    atlas = manifest.get('atlas')
    if not isinstance(atlas, dict):
        raise ValueError('Muscle set: atlas must be an object')
    for key in ('name', 'version', 'license', 'citation'):
        _text(atlas.get(key), f'atlas {key}')
    transfer = manifest.get('transfer')
    if not isinstance(transfer, dict) or type(transfer.get('contact_corrected')) is not bool:
        raise ValueError('Muscle set: transfer must record contact_corrected (true or false)')
    for key in ('tool', 'method'):
        _text(transfer.get(key), f'transfer {key}')
    bone = manifest.get('target_bone')
    if not isinstance(bone, dict):
        raise ValueError('Muscle set: target_bone must be an object')
    _sha(bone.get('fingerprint'), 'target_bone fingerprint')
    sig = bone.get('signature')
    keys = ('vertex_count', 'triangle_count', 'triangles_sha256', 'bbox_mm', 'mean_mm', 'sample_mm', 'tolerance_mm')
    if not isinstance(sig, dict) or set(sig) != set(keys):
        raise ValueError('Muscle set: target_bone signature must hold ' + ', '.join(keys))
    tol = sig['tolerance_mm']
    if not (isinstance(tol, (int, float)) and not isinstance(tol, bool) and math.isfinite(tol) and tol > 0):
        raise ValueError('Muscle set: target_bone signature tolerance must be positive')
    muscles = manifest.get('muscles')
    if not isinstance(muscles, list) or not muscles:
        raise ValueError('Muscle set: no muscles')
    seen = set()
    for row in muscles:
        if not isinstance(row, dict):
            raise ValueError('Muscle set: invalid muscle row')
        name = _text(row.get('name'), 'muscle name')
        _text(row.get('fma'), f'{name} fma')
        if row.get('side') not in SIDES:
            raise ValueError(f'{name}: side must be one of {", ".join(SIDES)}')
        if row.get('layer') not in LAYERS:
            raise ValueError(f'{name}: unknown layer {row.get("layer")!r}')
        if row.get('status') != STATUS:
            raise ValueError(f'{name}: status must be {STATUS}')
        _text(row.get('file'), f'{name} file')
        _sha(row.get('sha256'), f'{name} sha256')
        review = row.get('review')
        if not isinstance(review, dict) or type(review.get('reviewed')) is not bool \
                or not isinstance(review.get('note', ''), str):
            raise ValueError(f'{name}: review must be {{reviewed: bool, note: text}}')
        key = (row['fma'], name)
        if key in seen:
            raise ValueError(f'{name}: duplicate muscle')
        seen.add(key)
    return manifest


def load_muscle_set(path) -> MuscleSet:
    """Read and verify a muscle set: manifest fields, every mesh hash, every mesh geometry."""
    path = Path(path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    validate_manifest(manifest)
    base = path.parent
    muscles = []
    for row in manifest['muscles']:
        file = (base / row['file']).resolve()
        if base.resolve() not in file.parents:
            raise ValueError(f"{row['name']}: mesh file must be inside the muscle set folder")
        if not file.is_file():
            raise ValueError(f"{row['name']}: mesh file missing: {row['file']}")
        if sha256_file(file) != row['sha256']:
            raise ValueError(f"{row['name']}: mesh file changed since the manifest was written")
        mesh = read_mesh_obj(file)
        if not len(mesh.triangles):
            raise ValueError(f"{row['name']}: mesh has no triangle")
        muscles.append(Muscle(fma=row['fma'], name=row['name'], side=row['side'], layer=row['layer'],
                              file=row['file'], sha256=row['sha256'], reviewed=row['review']['reviewed'],
                              note=row['review'].get('note', ''), mesh=mesh))
    muscles.sort(key=lambda m: (LAYERS.index(m.layer), m.name))
    return MuscleSet(path=path, manifest=manifest, muscles=tuple(muscles), sha256=sha256_file(path))


def set_status(muscle_set: MuscleSet, bone) -> dict:
    """{'state': 'current' | 'stale', 'reasons': [...], 'warnings': [...]} against the case bone mesh."""
    reasons, warnings = [], []
    mismatch = signature_mismatch(muscle_set.target_signature, bone)
    if mismatch is not None:
        reasons.append('the muscles were transferred onto other bone geometry than the current skull: ' + mismatch)
    if not muscle_set.contact_corrected:
        warnings.append('muscle set without the contact correction: the fraction inside the bone '
                        'reflects the raw atlas transfer')
    unreviewed = [m.name for m in muscle_set.muscles if not m.reviewed]
    if unreviewed:
        warnings.append(f'{len(unreviewed)} of {len(muscle_set.muscles)} muscles not reviewed')
    return {'state': 'stale' if reasons else 'current', 'reasons': reasons, 'warnings': warnings}


def summary(muscle_set: MuscleSet) -> dict:
    """The manifest in brief, for reports: atlas, transfer, hashes and counts per layer."""
    counts = {layer: sum(m.layer == layer for m in muscle_set.muscles) for layer in LAYERS}
    return {'label': LABEL, 'manifest_sha256': muscle_set.sha256, 'atlas': dict(muscle_set.manifest['atlas']),
            'transfer': {k: v for k, v in muscle_set.manifest['transfer'].items()
                         if isinstance(v, (str, bool, int, float)) and not (isinstance(v, float) and not math.isfinite(v))},
            'target_bone_fingerprint': muscle_set.target_fingerprint, 'muscle_count': len(muscle_set.muscles),
            'layers': counts, 'reviewed': sum(m.reviewed for m in muscle_set.muscles)}


def write_manifest(path, *, atlas, transfer, bone, muscles):
    """Write a validated manifest for the target ``bone`` mesh. ``muscles`` rows: fma, name, side,
    layer, file, sha256, review."""
    manifest = {'schema_version': SCHEMA_VERSION, 'units': 'mm', 'coordinate_space': 'world',
                'atlas': atlas, 'transfer': transfer,
                'target_bone': {'fingerprint': bone_fingerprint(bone), 'signature': bone_signature(bone)},
                'muscles': [dict(row, status=STATUS) for row in muscles]}
    validate_manifest(manifest)
    Path(path).write_text(json.dumps(manifest, indent=1, ensure_ascii=False, sort_keys=True) + '\n',
                          encoding='utf-8')
    return manifest
