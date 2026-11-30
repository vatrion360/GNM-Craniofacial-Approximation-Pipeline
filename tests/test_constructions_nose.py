import numpy as np
import pytest
from pytest import approx

from cranio.constructions.nose import gerasimov, rynn_2010, tedeschi_oliveira_2016
from cranio.geometry import gerasimov_pronasale

RYNN = {'Nasion': (0, 90, 30), 'Inion': (0, -90, 20), 'Bregma': (0, 0, 110),
        'Prosthion': (0, 90, -40), 'Acanthion': (0, 102, -5), 'Rhinion': (0, 105, 0),
        'Subspinale': (0, 96, -40)}
TEDESCHI = {'Nasion': (0, 90, 30), 'Rhinion': (0, 100, 0), 'Prosthion': (0, 100, -40),
            'Acanthion': (0, 104, -22), 'Subspinale': (0, 98, -30)}


def _rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


def _move(points, r, t):
    return {k: tuple(r @ np.asarray(v, float) + t) for k, v in points.items()}


def test_rynn_hand_computed():
    c = rynn_2010(RYNN)
    assert c.method == 'nose_rynn_2010'
    assert c.predicted['pronasale'] == approx((0, 120.53, -1.3), abs=1e-9)
    assert c.measures['X'] == approx(37, abs=1e-9)
    assert c.measures['Y'] == approx(41, abs=1e-9)
    assert c.measures['PA'] == approx(30.53, abs=1e-9)
    assert c.measures['PV'] == approx(31.3, abs=1e-9)
    assert c.axes['anterior'] == approx((0, 1, 0), abs=1e-9)
    assert c.axes['inferior'] == approx((0, 0, -1), abs=1e-9)
    assert abs(c.axes['lateral'][0]) == approx(1)
    names = {p.name for p in c.primitives}
    assert {'INB', 'NPP', 'line1', 'line2', 'PA', 'PV', 'pronasale'} <= names


def test_tedeschi_hand_computed():
    c = tedeschi_oliveira_2016(TEDESCHI)
    assert c.method == 'nose_tedeschi_oliveira_2016'
    assert c.predicted['pronasale'] == approx((0, 120, -20), abs=1e-9)
    assert ('isosceles apex: choice of the source folder; '
            'the method requires only a right angle at pronasale') in c.notes
    assert set(c.axes) == {'anterior', 'superior', 'lateral'}


@pytest.mark.parametrize('method, pts', [(rynn_2010, RYNN), (tedeschi_oliveira_2016, TEDESCHI)])
def test_rigid_motion(method, pts):
    r = _rot([1, 2, -1], 37)
    t = np.array([10, -20, 5.0])
    base = method(pts)
    moved = method(_move(pts, r, t))
    assert moved.predicted['pronasale'] == approx(
        tuple(r @ np.asarray(base.predicted['pronasale']) + t), abs=1e-9)


def test_missing_inputs():
    c = rynn_2010({k: v for k, v in RYNN.items() if k != 'Inion'})
    assert c.predicted == {} and 'Inion' in c.missing
    c = tedeschi_oliveira_2016({k: v for k, v in TEDESCHI.items() if k != 'Prosthion'})
    assert c.predicted == {} and 'Prosthion' in c.missing


GERASIMOV = {'Nasion': (0.2, 100, 10), 'Rhinion': (0.0, 90, 20),
             'Acanthion': (-0.1, 50, 15), 'PiriformAperture_Right': (-12, 40, 5),
             'PiriformAperture_Left': (12, 40, 5)}
GERASIMOV_PARALLEL = {'Nasion': (0, 100, 10), 'Rhinion': (0, 90, 20),
                      'Acanthion': (0, 60, 10), 'PiriformAperture_Right': (-12, 70, 0),
                      'PiriformAperture_Left': (12, 70, 0)}


def _gerasimov_direct(points):
    return gerasimov_pronasale(
        points['Nasion'], points['Rhinion'], points['Acanthion'],
        points['PiriformAperture_Right'], points['PiriformAperture_Left'])


def test_gerasimov_identity_pose_is_bitwise():
    direct = _gerasimov_direct(GERASIMOV)
    assert direct['ok']
    c = gerasimov(GERASIMOV, None, np.eye(3), np.zeros(3))
    assert c.method == 'nose_gerasimov_ullrich_stephan_2011'
    assert np.array_equal(c.predicted['pronasale'], direct['pronasale_xyz'])
    assert c.measures['angle_deg'] == direct['angle_deg']
    assert c.measures['dist_rhinion_mm'] == direct['dist_rhinion_mm']
    assert c.axes['superior'] == (0.0, 1.0, 0.0)
    assert c.axes['anterior'] == (0.0, 0.0, 1.0)
    assert 'computed after the fit in the fitted pose frame; depends on the pose' in c.notes
    names = {p.name for p in c.primitives}
    assert {'upper_tangent', 'lower_tangent', 'pronasale'} <= names
    tip = c.predicted['pronasale']
    for p in c.primitives:
        if p.name in ('upper_tangent', 'lower_tangent'):
            assert p.coordinates[1] == approx(tip, abs=1e-12)


def test_gerasimov_world_conversion():
    r = _rot((1, 2, 3), 37)
    t = np.array([5.0, -7.0, 11.0])
    direct = _gerasimov_direct(GERASIMOV)['pronasale_xyz']
    c = gerasimov(GERASIMOV, None, r, t)
    assert c.predicted['pronasale'] == approx(direct @ r.T + t, abs=1e-9)
    assert c.axes['superior'] == approx(r @ np.array([0, 1, 0.0]), abs=1e-12)
    assert c.axes['anterior'] == approx(r @ np.array([0, 0, 1.0]), abs=1e-12)
    for p in c.primitives:
        if p.name == 'upper_tangent':
            assert p.coordinates[1] == approx(c.predicted['pronasale'], abs=1e-9)


def test_gerasimov_unavailable_reason():
    c = gerasimov(GERASIMOV_PARALLEL, None, np.eye(3), np.zeros(3))
    assert c.predicted == {}
    assert any('near-parallel tangents' in n for n in c.notes)


def test_gerasimov_missing_codes():
    pts = {k: v for k, v in GERASIMOV.items() if k not in ('Rhinion', 'Acanthion')}
    c = gerasimov(pts, None, np.eye(3), np.zeros(3))
    assert c.predicted == {}
    assert c.missing == ('Acanthion', 'Rhinion')


def test_tedeschi_lateral_does_not_follow_the_svd_normal_sign(monkeypatch):
    """lateral = superior x anterior (the subject's left on a real skull), whatever sign
    the least-squares MSP normal comes back with."""
    from cranio.constructions import nose
    base = tedeschi_oliveira_2016(TEDESCHI)
    sup, ant, lat = (np.asarray(base.axes[k]) for k in ('superior', 'anterior', 'lateral'))
    assert tuple(lat) == approx(tuple(np.cross(sup, ant)), abs=1e-12)
    assert tuple(lat) == approx((-1, 0, 0), abs=1e-12)
    real_mean_plane = nose.mean_plane

    def flipped(points):
        centre, normal, rms = real_mean_plane(points)
        return centre, -normal, rms

    monkeypatch.setattr(nose, 'mean_plane', flipped)
    assert tedeschi_oliveira_2016(TEDESCHI).axes == base.axes
