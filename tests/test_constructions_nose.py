import numpy as np
import pytest
from pytest import approx

from cranio.constructions.nose import rynn_2010, tedeschi_oliveira_2016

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
