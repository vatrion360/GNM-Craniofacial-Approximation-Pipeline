"""Proportional eyeball placement of Guyomarc'h et al. 2012.

Guyomarc'h P, Dutailly B, Charton J, Santos F, Desbarats P, Coqueugniot H.
J Forensic Sci 57(5):1271-1275. The most anterior point of the eyeball (oa) is
the intersection of three planes: 44.1 % of the orbital height (OBH) below sk,
57.6 % of the orbital breadth (OBB) lateral from d, and 51.3 % of OBH anterior
from dlom, in a frame built on the four-point Frankfort plane.
"""
import numpy as np

from . import Construction, Primitive, line, segment, xyz
from .frames import mean_plane, project_onto_plane, solve_planes, unit

GUYOMARCH_CODES = ('po_R', 'po_L', 'or_R', 'or_L', 'd_R', 'd_L', 'ec_R', 'ec_L',
                   'sk_R', 'sk_L', 'dlom_R', 'dlom_L')
FH_CODES = ('po_R', 'po_L', 'or_R', 'or_L')

SI_FRACTION = 0.441
ML_FRACTION = 0.576
AP_FRACTION = 0.513

SAMPLE_RANGE_MM = {'OBH_R': (29.0, 44.1), 'OBH_L': (28.4, 45.6),
                   'OBB_R': (33.0, 45.3), 'OBB_L': (33.2, 45.6)}
PUBLISHED_SEE_MM = {'superoinferior': 1.4, 'mediolateral': 1.3, 'anteroposterior': 2.3}

_SAGITTAL_NOTE = ('sagittal orientation: porion-porion direction projected on FH '
                  '(interpretation; the article does not specify it)')


def guyomarch_2012(points):
    """Predict the eyeball apex ``oa_L`` / ``oa_R`` from craniometric points."""
    pts = {c: np.asarray(points[c], dtype=float) for c in GUYOMARCH_CODES if c in points}
    missing = tuple(sorted(c for c in GUYOMARCH_CODES if c not in pts))
    method = 'eyes_guyomarch_2012'

    if any(c not in pts for c in FH_CODES):
        return Construction(method, {}, (), {}, {}, missing, ())

    centre, n_fh, rms = mean_plane([pts[c] for c in FH_CODES])
    left = unit(project_onto_plane(pts['po_L'] - pts['po_R'], n_fh), 'porion-porion on FH')
    measures = {'FH_rms_mm': rms}
    notes = [_SAGITTAL_NOTE]
    primitives = [Primitive('FH', 'plane', 'axis', (xyz(centre), xyz(n_fh)))]

    sk_present = [pts[c] for c in ('sk_R', 'sk_L') if c in pts]
    d_present = [pts[c] for c in ('d_R', 'd_L') if c in pts]
    if not sk_present or not d_present:
        return Construction(method, {}, tuple(primitives), {}, measures, missing, tuple(notes))

    or_mean = (pts['or_R'] + pts['or_L']) / 2
    superior = n_fh if n_fh @ (np.mean(sk_present, axis=0) - or_mean) > 0 else -n_fh
    anterior = unit(np.cross(superior, left), 'anterior')
    po_mid = (pts['po_R'] + pts['po_L']) / 2
    if anterior @ (np.mean(d_present, axis=0) - po_mid) < 0:
        anterior = -anterior
    axes = {'superior': xyz(superior), 'left': xyz(left), 'anterior': xyz(anterior)}

    predicted = {}
    for s in ('L', 'R'):
        d, ec, sk, dlom, orb = (pts.get(f'{c}_{s}') for c in ('d', 'ec', 'sk', 'dlom', 'or'))
        if d is None or ec is None or sk is None or dlom is None:
            continue
        lat = left if s == 'L' else -left
        # The superior sign must put sk above or on every computed orbit; an orbit
        # that disagrees is refused, never absorbed into an out-of-range note.
        if (sk - orb) @ superior <= 0:
            raise ValueError(f'sk_{s} is not above or_{s}: left/right labels mirrored '
                             'or sk/or misplaced')
        if (ec - d) @ lat <= 0:
            raise ValueError(f'ec_{s} is not lateral to d_{s}: left/right swapped or misplaced')
        obh = float((sk - orb) @ superior)
        obb = float(np.linalg.norm(ec - d))
        oa = solve_planes(
            [superior, lat, anterior],
            [superior @ sk - SI_FRACTION * obh,
             lat @ d + ML_FRACTION * obb,
             anterior @ dlom + AP_FRACTION * obh])
        predicted[f'oa_{s}'] = xyz(oa)
        measures[f'OBH_{s}'] = obh
        measures[f'OBB_{s}'] = obb
        for name, value in ((f'OBH_{s}', obh), (f'OBB_{s}', obb)):
            lo, hi = SAMPLE_RANGE_MM[name]
            if not lo <= value <= hi:
                notes.append(f'{name} = {value:.1f} mm outside the article sample range [{lo}, {hi}]')
        primitives += [
            line(f'SOM_{s}', sk, lat), line(f'IOM_{s}', orb, lat),
            line(f'MOM_{s}', d, superior), line(f'LOM_{s}', ec, superior),
            line(f'DLOM_{s}', dlom, superior),
            segment(f'OBH_{s}', 'measure', sk, sk - obh * superior),
            segment(f'OBB_{s}', 'measure', d, ec),
            Primitive(f'oa_{s}', 'point', 'prediction', (xyz(oa),)),
        ]

    return Construction(method, predicted, tuple(primitives), axes, measures, missing,
                        tuple(notes))
