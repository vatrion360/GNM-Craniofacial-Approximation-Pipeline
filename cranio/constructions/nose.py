"""Pronasale prediction from the bony nasal aperture region.

Rynn C, Wilkinson CM, Peters HL (2010), Forensic Sci Med Pathol 6:20-34: the
pronasale lies at ``PA`` anterior and ``PV`` inferior of nasion in the
nasion-prosthion plane (NPP), perpendicular to the inion-nasion-bregma plane
(INB). Tedeschi-Oliveira SV et al. (2016): pronasale is the apex of a right
isosceles triangle on the rhinion-prosthion segment, in the midsagittal plane.
All directions are derived from the points, never from world axes.
"""
import numpy as np

from ..geometry import gerasimov_pronasale
from . import Construction, Primitive, line, segment, xyz
from .frames import mean_plane, plane_through, unit

RYNN_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'Subspinale', 'Prosthion', 'Inion', 'Bregma')
TEDESCHI_REQUIRED = ('Nasion', 'Rhinion', 'Prosthion')
GERASIMOV_CODES = ('Nasion', 'Rhinion', 'Acanthion',
                   'PiriformAperture_Right', 'PiriformAperture_Left')
MIDLINE_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'Subspinale', 'Prosthion')

_GERASIMOV_POSE_NOTE = ('computed after the fit in the fitted pose frame; '
                        'depends on the pose')
_ISOSCELES_NOTE = ('isosceles apex: choice of the source folder; '
                   'the method requires only a right angle at pronasale')


def _present(points, codes):
    pts = {c: np.asarray(points[c], dtype=float) for c in codes if c in points}
    return pts, tuple(sorted(c for c in codes if c not in pts))


def rynn_2010(points):
    """Predict ``pronasale`` with the Rynn 2010 PA / PV regressions.

    Pronasale = Nasion + PA * u1 + PV * u2. ``u1`` is the NPP normal (anterior),
    so pronasale lies PA mm off the NPP; ``u2`` is the in-INB direction along
    the NPP (inferior).
    """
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
    # Not the raw MSP normal, whose sign the SVD leaves arbitrary: superior x anterior
    # is the subject's left on a real skull and is the same on every LAPACK build.
    lateral = unit(np.cross(superior, anterior), 'lateral direction')

    primitives = (
        Primitive('MSP', 'plane', 'axis', (xyz(centre), xyz(n_msp))),
        segment('RP', 'axis', rhinion, prosthion),
        segment('apex_rhinion', 'measure', rhinion, pronasale),
        segment('apex_prosthion', 'measure', prosthion, pronasale),
        Primitive('pronasale', 'point', 'prediction', (xyz(pronasale),)),
    )
    return Construction(
        method, {'pronasale': xyz(pronasale)}, primitives,
        {'anterior': xyz(anterior), 'superior': xyz(superior), 'lateral': xyz(lateral)},
        {'MSP_rms_mm': rms, 'RP_half_mm': r}, missing, (_ISOSCELES_NOTE,))


def gerasimov(points_aligned, skull_points_aligned, rotation, translation):
    """Predict ``pronasale`` at the Gerasimov tangent intersection, in world space.

    The tangents are fitted in the pose-aligned frame (x lateral, y up, z
    anterior) by ``geometry.gerasimov_pronasale``; results are mapped back with
    ``world = aligned @ rotation.T + translation``.
    """
    pts, missing = _present(points_aligned, GERASIMOV_CODES)
    method = 'nose_gerasimov_ullrich_stephan_2011'
    if missing:
        return Construction(method, {}, (), {}, {}, missing, ())

    rot = np.asarray(rotation, dtype=float)
    trans = np.asarray(translation, dtype=float)

    def world(p):
        return np.asarray(p, dtype=float) @ rot.T + trans

    skull = None if skull_points_aligned is None else np.asarray(
        skull_points_aligned, dtype=float)
    res = gerasimov_pronasale(
        pts['Nasion'], pts['Rhinion'], pts['Acanthion'],
        pts['PiriformAperture_Right'], pts['PiriformAperture_Left'],
        profile_pts=skull)
    notes = [_GERASIMOV_POSE_NOTE]
    if not res['ok']:
        notes.append(res['reason'])
        return Construction(method, {}, (), {}, {}, missing, tuple(notes))

    tip_aligned = res['pronasale_xyz']
    tip = world(tip_aligned)
    x_med = float(tip_aligned[0])

    def tangent(name, anchor_yz):
        a = world((x_med, float(anchor_yz[0]), float(anchor_yz[1])))
        return segment(name, 'axis', a, tip)

    primitives = (
        tangent('upper_tangent', res['upper']['point']),
        tangent('lower_tangent', res['lower']['point']),
        segment('rhinion_pronasale', 'measure', world(pts['Rhinion']), tip),
        Primitive('pronasale', 'point', 'prediction', (xyz(tip),)),
    )
    axes = {'superior': xyz(rot @ np.array([0.0, 1.0, 0.0])),
            'anterior': xyz(rot @ np.array([0.0, 0.0, 1.0]))}
    measures = {'angle_deg': res['angle_deg'],
                'dist_rhinion_mm': res['dist_rhinion_mm']}
    return Construction(method, {'pronasale': xyz(tip)}, primitives, axes,
                        measures, missing, tuple(notes))
