import numpy as np
import pytest
from pytest import approx

from cranio.constructions.eyes import guyomarch_2012

P = {'po_R': (-60, 0, 0), 'po_L': (60, 0, 0), 'or_R': (-35, 70, 0), 'or_L': (35, 70, 0),
     'd_L': (12, 78, 20), 'ec_L': (52, 69, 20), 'sk_L': (32, 76, 36), 'dlom_L': (48, 62, 18),
     'd_R': (-12, 78, 20), 'ec_R': (-52, 69, 20), 'sk_R': (-32, 76, 36), 'dlom_R': (-48, 62, 18)}


def _rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


def _move(points, r, t):
    return {k: tuple(r @ np.asarray(v, float) + t) for k, v in points.items()}


def test_hand_computed_case():
    c = guyomarch_2012(P)
    assert c.method == 'eyes_guyomarch_2012'
    assert c.predicted['oa_L'] == approx((35.616, 80.468, 20.124), abs=1e-9)
    assert c.predicted['oa_R'] == approx((-35.616, 80.468, 20.124), abs=1e-9)
    assert c.measures['OBH_L'] == approx(36)
    assert c.measures['OBB_L'] == approx(41)
    assert c.axes['anterior'] == approx((0, 1, 0))


def test_rigid_motion_moves_prediction():
    r = _rot([1, 2, -1], 37)
    t = np.array([10, -20, 5.0])
    base = guyomarch_2012(P)
    moved = guyomarch_2012(_move(P, r, t))
    for k in ('oa_L', 'oa_R'):
        assert moved.predicted[k] == approx(tuple(r @ np.asarray(base.predicted[k]) + t), abs=1e-9)


def test_world_axes_do_not_matter():
    r = _rot([1, 0, 0], 90)
    moved = guyomarch_2012(_move(P, r, np.zeros(3)))
    expected = r @ np.asarray(guyomarch_2012(P).predicted['oa_L'])
    assert moved.predicted['oa_L'] == approx(tuple(expected), abs=1e-9)


def test_order_does_not_matter():
    a = guyomarch_2012(P)
    b = guyomarch_2012(dict(reversed(list(P.items()))))
    for k in a.predicted:
        assert np.array_equal(a.predicted[k], b.predicted[k])


def test_missing_fh_point_predicts_nothing():
    q = {k: v for k, v in P.items() if k != 'po_L'}
    c = guyomarch_2012(q)
    assert c.predicted == {}
    assert 'po_L' in c.missing


def test_one_complete_side():
    q = {k: v for k, v in P.items() if k != 'dlom_R'}
    c = guyomarch_2012(q)
    assert set(c.predicted) == {'oa_L'}
    assert c.missing == ('dlom_R',)


def test_coincident_porions_raise():
    q = dict(P)
    q['po_L'] = q['po_R']
    with pytest.raises(ValueError):
        guyomarch_2012(q)


def test_swapped_sides_raise():
    q = dict(P)
    q['ec_L'], q['ec_R'] = P['ec_R'], P['ec_L']
    with pytest.raises(ValueError, match='lateral'):
        guyomarch_2012(q)


def test_out_of_sample_range_is_noted():
    q = dict(P)
    q['sk_L'] = (32, 76, 50)
    c = guyomarch_2012(q)
    assert any('OBH_L' in n and '[28.4, 45.6]' in n for n in c.notes)
    assert 'oa_L' in c.predicted


def test_primitive_names():
    names = {p.name for p in guyomarch_2012(P).primitives}
    assert {'FH', 'SOM_L', 'IOM_L', 'MOM_L', 'LOM_L', 'DLOM_L', 'OBH_L', 'OBB_L', 'oa_L'} <= names


def test_no_sk_or_d_predicts_nothing_without_error():
    q = {k: v for k, v in P.items() if not k.startswith(('sk_', 'd_'))}
    c = guyomarch_2012(q)
    assert c.predicted == {}
    assert 'FH_rms_mm' in c.measures
    assert any('sagittal orientation' in n for n in c.notes)
    assert c.missing == ('d_L', 'd_R', 'sk_L', 'sk_R')


def _relabel(points):
    """Swap every left/right label, keeping the coordinates."""
    swap = {'L': 'R', 'R': 'L'}
    return {f'{k[:-1]}{swap[k[-1]]}': v for k, v in points.items()}


@pytest.mark.parametrize('code, point', [('sk_L', (32, 76, -10)), ('sk_R', (-32, 76, -10))])
def test_sk_below_or_on_one_orbit_raises(code, point):
    """An inverted orbit is refused, not reduced to an out-of-range OBH note."""
    side = code[-1]
    with pytest.raises(ValueError, match=f'sk_{side} is not above or_{side}: left/right labels mirrored'):
        guyomarch_2012(dict(P, **{code: point}))


def test_mirrored_case_gives_mirrored_prediction():
    asymmetric = dict(P, sk_L=(31, 75, 37), dlom_R=(-47, 63, 17), ec_L=(53, 68, 21))
    m = np.diag([-1.0, 1.0, 1.0])
    mirrored = _relabel({k: tuple(m @ np.asarray(v, float)) for k, v in asymmetric.items()})
    base = guyomarch_2012(asymmetric)
    out = guyomarch_2012(mirrored)
    assert out.predicted['oa_R'] == approx(tuple(m @ np.asarray(base.predicted['oa_L'])), abs=1e-9)
    assert out.predicted['oa_L'] == approx(tuple(m @ np.asarray(base.predicted['oa_R'])), abs=1e-9)
