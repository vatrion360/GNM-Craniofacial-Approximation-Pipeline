import math

import numpy as np
import pytest

from cranio.backend.base import FaceModelData
from cranio.skull_follow.depth_field import (
    DepthField, FieldMarker, face_zones, field_markers, zone_neighbours)
from cranio.solver import Observation


def _model():
    """Six vertices: forehead {0,1,2}, chin {3,4}, vertex 5 unzoned; no shared triangle."""
    names = ['skin_exterior', 'forehead_region', 'chin_region']
    groups = np.zeros((3, 6))
    groups[0] = 1
    groups[1, [0, 1, 2]] = 1
    groups[2, [3, 4]] = 1
    mu = np.arange(18, dtype=float).reshape(6, 3)
    return FaceModelData(mu=mu, basis=np.zeros((1, 6, 3)), triangles=np.array([[0, 1, 2], [3, 4, 5]]),
                         mirror_indices=np.arange(6), vertex_groups=groups, vertex_group_names=names)


def _field(markers, radius=20.0, model=None):
    model = model or _model()
    zones = face_zones(model)
    return DepthField(markers, zones, zone_neighbours(model, zones), radius)


def _m(label, vertex, bone, depth, sigma=1.0):
    return FieldMarker(label, vertex, tuple(bone), depth, sigma, 'FULL')


def test_zones_and_neighbours():
    model = _model()
    zones = face_zones(model)
    assert list(zones) == ['forehead_region', 'chin_region']
    near = zone_neighbours(model, zones)
    assert near['forehead_region'] == {'forehead_region'}
    assert near['chin_region'] == {'chin_region'}


def test_hand_computed_two_markers():
    field = _field([_m('A', 0, (0, 0, 0), 4.0), _m('B', 1, (10, 0, 0), 6.0)])
    r = field.evaluate([2, 2, 2], [[5, 0, 0], [25, 0, 0], [40, 0, 0]])
    assert r.valid.tolist() == [True, True, False]
    assert r.depth_mm[0] == pytest.approx(5.0, abs=1e-12)
    assert r.sigma_mm[0] == pytest.approx(math.sqrt(2.0), abs=1e-12)
    assert r.depth_mm[1] == pytest.approx(6.0, abs=1e-12)
    assert r.sigma_mm[1] == pytest.approx(1.0, abs=1e-12)
    assert math.isnan(r.depth_mm[2]) and math.isnan(r.sigma_mm[2])
    assert r.contributors.tolist() == [2, 1, 0]
    assert r.dominant.tolist() == [0, 1, -1]


def test_weight_kernel_uses_only_r():
    field = _field([_m('A', 0, (0, 0, 0), 4.0), _m('B', 1, (10, 0, 0), 6.0)])
    w = field.weights([2], [[2, 0, 0]])[0]
    assert w[0] == pytest.approx((1 - (2 / 20) ** 2) ** 2, abs=1e-15)
    assert w[1] == pytest.approx((1 - (8 / 20) ** 2) ** 2, abs=1e-15)


def test_zone_filter_blocks_distant_markers():
    field = _field([_m('Chin', 3, (0, 0, 0), 9.0)], radius=500.0)
    r = field.evaluate([0, 4], [[1, 0, 0], [1, 0, 0]])
    assert r.valid.tolist() == [False, True]          # forehead vertex 0 gets nothing


def test_neighbouring_zone_contributes():
    model = _model()
    model.triangles = np.array([[0, 1, 2], [2, 3, 4], [3, 4, 5]])   # forehead touches chin
    field = _field([_m('Chin', 3, (0, 0, 0), 9.0)], model=model)
    assert field.evaluate([0], [[1, 0, 0]]).valid.tolist() == [True]


def test_unzoned_marker_does_not_contribute():
    field = _field([_m('Eurion', 5, (0, 0, 0), 5.0)], radius=500.0)
    assert field.markers == ()
    assert not field.evaluate([0, 3], [[0, 0, 0], [0, 0, 0]]).valid.any()


def _obs(label, vertex, constraint='FULL', sigma_n=1.0):
    return Observation(label=label, vertex=vertex, target=(0., 0., 0.), sigma_n=sigma_n,
                       sigma_t=1.0 if constraint == 'FULL' else None, constraint=constraint,
                       normal=(0., 0., 1.))


def _rec(depth=5.0, status='observed', fit=True):
    r = {'use_for_fit': fit, 'bone_status': status, 'bone_xyz_mm': [1.0, 2.0, 3.0]}
    if depth is not None:
        r['tissue_depth_mm'] = depth
    return r


def test_only_fitted_full_and_normal_markers_feed_the_field():
    obs = [_obs('Full', 0), _obs('Normal', 1, 'NORMAL'), _obs('Min', 2, 'MINIMUM'),
           _obs('NoDepth', 3), _obs('Unfit', 4), _obs('Rebuilt', 5), _obs('Unspec', 6),
           _obs('NoRecord', 7)]
    records = {'Full': _rec(), 'Normal': _rec(4.0), 'Min': _rec(), 'NoDepth': _rec(None),
               'Unfit': _rec(fit=False), 'Rebuilt': _rec(status='reconstructed'),
               'Unspec': _rec(status='unspecified')}
    got = field_markers(obs, records, {'Normal': [9.0, 9.0, 9.0]})
    assert [m.label for m in got] == ['Full', 'Normal']
    assert got[0].bone_xyz == (1.0, 2.0, 3.0) and got[0].depth_mm == 5.0
    assert got[1].bone_xyz == (9.0, 9.0, 9.0) and got[1].constraint == 'NORMAL'


def test_field_markers_do_not_depend_on_input_order():
    obs = [_obs('B', 4), _obs('A', 1)]
    records = {'A': _rec(), 'B': _rec()}
    assert field_markers(obs, records, {}) == field_markers(obs[::-1], records, {})
    assert [m.vertex for m in field_markers(obs, records, {})] == [1, 4]


@pytest.mark.parametrize('radius', [None, 0.0, -1.0, float('nan'), float('inf'), True])
def test_radius_is_required(radius):
    with pytest.raises(ValueError):
        _field([_m('A', 0, (0, 0, 0), 4.0)], radius=radius)


def test_evaluate_is_bitwise_deterministic():
    rng = np.random.default_rng(5)
    markers = [_m(f'M{i}', i % 3, rng.uniform(-10, 10, 3), rng.uniform(2, 8), rng.uniform(.5, 2))
               for i in range(6)]
    pts = rng.uniform(-15, 15, (50, 3))
    a = _field(markers).evaluate([2] * 50, pts)
    b = _field(markers).evaluate([2] * 50, pts)
    assert np.array_equal(a.depth_mm, b.depth_mm, equal_nan=True)
    assert np.array_equal(a.sigma_mm, b.sigma_mm, equal_nan=True)


def test_depth_mismatch_uses_the_markers_own_sigma():
    from cranio.skull_follow.depth_field import depth_mismatches
    from cranio.skull_follow.nearest import ClosestPointIndex
    from tests.test_skull_follow_eligible import box
    index = ClosestPointIndex(box((-100, -100, -100), (100, 100, 0)))   # bone top at z = 0
    markers = [FieldMarker('Ok', 0, (0., 0., 0.), 5.0, 1.0, 'FULL'),
               FieldMarker('Edge', 1, (10., 0., 0.), 6.9, 1.0, 'FULL'),     # 1.9 mm off: within 2 sigma
               FieldMarker('Off', 2, (20., 0., 0.), 12.0, 1.0, 'FULL'),     # 7 mm off
               FieldMarker('Wide', 3, (30., 0., 0.), 12.0, 4.0, 'FULL')]    # 7 mm off, sigma 4: within
    targets = {'Ok': (0., 0., 5.), 'Edge': (10., 0., 5.), 'Off': (20., 0., 5.), 'Wide': (30., 0., 5.)}
    rows = depth_mismatches(markers, targets, index)
    assert [r['label'] for r in rows] == ['Off']
    assert rows[0]['closest_mm'] == pytest.approx(5.0) and rows[0]['depth_mm'] == 12.0
    assert depth_mismatches(markers, {}, index) == []
