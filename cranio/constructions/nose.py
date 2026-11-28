"""Pronasale prediction from the bony nasal aperture region.

Rynn C, Wilkinson CM, Peters HL (2010), Forensic Sci Med Pathol 6:20-34: the
pronasale lies at ``PA`` anterior and ``PV`` inferior of nasion in the
nasion-prosthion plane (NPP), perpendicular to the inion-nasion-bregma plane
(INB). Tedeschi-Oliveira SV et al. (2016): pronasale is the apex of a right
isosceles triangle on the rhinion-prosthion segment, in the midsagittal plane.
All directions are derived from the points, never from world axes.
"""
import numpy as np

from . import Construction, Primitive, line, segment, xyz
from .frames import mean_plane, plane_through, unit

RYNN_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'Subspinale', 'Prosthion', 'Inion', 'Bregma')
TEDESCHI_REQUIRED = ('Nasion', 'Rhinion', 'Prosthion')
MIDLINE_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'Subspinale', 'Prosthion')

_ISOSCELES_NOTE = ('isosceles apex: choice of the source folder; '
                   'the method requires only a right angle at pronasale')


def _present(points, codes):
    pts = {c: np.asarray(points[c], dtype=float) for c in codes if c in points}
    return pts, tuple(sorted(c for c in codes if c not in pts))


def rynn_2010(points):
    """Predict ``pronasale`` with the Rynn 2010 PA / PV regressions."""
    pts, missing = _present(points, RYNN_CODES)
    method = 'nose_rynn_2010'
    if missing:
        return Construction(method, {}, (), {}, {}, missing, ())

    nasion, prosthion = pts['Nasion'], pts['Prosthion']
    inb_origin, n_inb = plane_through(pts['Inion'], nasion, pts['Bregma'])
    u1 = unit(np.cross(n_inb, prosthion - nasion), 'NPP normal')
    if u1 @ (nasion - pts['Inion']) < 0:
        u1 = -u1
    u2 = unit(np.cross(n_inb, u1), 'inferior direction')
    if u2 @ (prosthion - nasion) < 0:
        u2 = -u2

    x = float(np.linalg.norm(nasion - pts['Acanthion']))
    y = float(np.linalg.norm(pts['Rhinion'] - pts['Subspinale']))
    pa = 0.83 * y - 3.5
    pv = 0.9 * x - 2.0
    elbow = nasion + pa * u1
    pronasale = elbow + pv * u2

    primitives = (
        Primitive('INB', 'plane', 'axis', (xyz(inb_origin), xyz(n_inb))),
        Primitive('NPP', 'plane', 'axis', (xyz(nasion), xyz(u1))),
        line('line1', nasion, u1),
        line('line2', nasion, u2),
        segment('PA', 'measure', nasion, elbow),
        segment('PV', 'measure', elbow, pronasale),
        Primitive('pronasale', 'point', 'prediction', (xyz(pronasale),)),
    )
    return Construction(
        method, {'pronasale': xyz(pronasale)}, primitives,
        {'anterior': xyz(u1), 'inferior': xyz(u2), 'lateral': xyz(n_inb)},
        {'X': x, 'Y': y, 'PA': pa, 'PV': pv}, missing, ())


def tedeschi_oliveira_2016(points):
    """Predict ``pronasale`` as the right-angle apex over rhinion-prosthion."""
    pts, _ = _present(points, MIDLINE_CODES)
    missing = tuple(sorted(c for c in TEDESCHI_REQUIRED if c not in pts))
    method = 'nose_tedeschi_oliveira_2016'
    if missing:
        return Construction(method, {}, (), {}, {}, missing, ())

    centre, n_msp, rms = mean_plane(list(pts.values()))
    rhinion, prosthion, nasion = pts['Rhinion'], pts['Prosthion'], pts['Nasion']
    m = (rhinion + prosthion) / 2
    r = float(np.linalg.norm(prosthion - rhinion)) / 2
    p = unit(np.cross(n_msp, prosthion - rhinion), 'anterior direction')
    side = float((nasion - m) @ p)
    if abs(side) < 1e-9:
        raise ValueError('Nasion lies on the Rhinion-Prosthion line: apex side undefined')
    anterior = -p if side > 0 else p
    pronasale = m + r * anterior
    superior = unit(rhinion - prosthion, 'superior direction')

    primitives = (
        Primitive('MSP', 'plane', 'axis', (xyz(centre), xyz(n_msp))),
        segment('RP', 'axis', rhinion, prosthion),
        segment('apex_rhinion', 'measure', rhinion, pronasale),
        segment('apex_prosthion', 'measure', prosthion, pronasale),
        Primitive('pronasale', 'point', 'prediction', (xyz(pronasale),)),
    )
    return Construction(
        method, {'pronasale': xyz(pronasale)}, primitives,
        {'anterior': xyz(anterior), 'superior': xyz(superior), 'lateral': xyz(n_msp)},
        {'MSP_rms_mm': rms, 'RP_half_mm': r}, missing, (_ISOSCELES_NOTE,))
