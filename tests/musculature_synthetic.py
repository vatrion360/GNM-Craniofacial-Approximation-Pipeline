"""Synthetic muscle sets for the musculature tests (no atlas data).

The sphere face and ellipsoid bone of skull_follow_synthetic, plus muscles as thin closed slabs:
a plate on top of the bone near +z (inside the 5 mm tissue), and a cap over the +x pole that
pokes through the skin there (the mean face sinks into the bone at +-x).
"""
import json

import numpy as np

from cranio.export import export_obj
from cranio.musculature.manifest import bone_fingerprint, sha256_file, write_manifest
from tests.skull_follow_synthetic import BONE_R, bone_mesh, face_model, icosphere

ATLAS = {'name': 'Synthetic atlas', 'version': '0', 'license': 'test only', 'citation': 'software fixture'}


def slab(centre, normal, half, thickness, base=0.0):
    """A closed box: square of side 2*half in the plane normal to ``normal``, from base to base+thickness."""
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    t1 = np.cross(n, [1.0, 0, 0] if abs(n[0]) < .9 else [0, 1.0, 0])
    t1 /= np.linalg.norm(t1)
    t2 = np.cross(n, t1)
    c = np.asarray(centre, float)
    v = [c + n * h + t1 * a + t2 * b for h in (base, base + thickness) for a in (-half, half) for b in (-half, half)]
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tris = []
    for a, b, c_, d in quads:
        tris += [[a, b, c_], [a, c_, d]]
    return np.array(v), np.array(tris)


def cap(direction, radius, thickness, angle_deg):
    """A spherical shell patch (closed): radii [radius, radius+thickness] within angle of direction."""
    unit, tris = icosphere(3)
    d = np.asarray(direction, float) / np.linalg.norm(direction)
    keep = unit @ d > np.cos(np.radians(angle_deg))
    ids = np.flatnonzero(keep)
    remap = -np.ones(len(unit), int)
    remap[ids] = np.arange(len(ids))
    inner = unit[ids] * radius
    outer = unit[ids] * (radius + thickness)
    faces = [remap[t] for t in tris if keep[t].all()]
    faces = np.array(faces)
    v = np.concatenate([inner, outer])
    f = np.concatenate([faces[:, ::-1], faces + len(ids)])
    return v, f


def write_set(folder, fingerprint=None, *, contact_corrected=True, muscles=None):
    """A muscle set folder with muscle_set.json; returns its path."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'meshes').mkdir(exist_ok=True)
    if muscles is None:
        muscles = {
            ('S1', 'plate_on_bone', 'midline', '01_Masticatie'): slab([0, 0, BONE_R], [0, 0, 1], 15.0, 2.0),
            ('S2', 'right_cap_through_skin', 'right', '02_Mimica_profunda'): cap([1, 0, 0], 88.0, 4.0, 18.0),
        }
    rows = []
    for (fma, name, side, layer), (v, f) in muscles.items():
        file = f'meshes/{fma}_{name}.obj'
        export_obj(str(folder / file), v, f)
        rows.append(dict(fma=fma, name=name, side=side, layer=layer, file=file,
                         sha256=sha256_file(folder / file), review=dict(reviewed=False, note='')))
    write_manifest(folder / 'muscle_set.json', atlas=ATLAS,
                   transfer=dict(tool='synthetic', method='fixture', contact_corrected=contact_corrected),
                   fingerprint=fingerprint or bone_fingerprint(bone_mesh()), muscles=rows)
    return folder / 'muscle_set.json'


def read_manifest(path):
    return json.loads(path.read_text(encoding='utf-8'))


__all__ = ['slab', 'cap', 'write_set', 'face_model', 'bone_mesh', 'read_manifest']
