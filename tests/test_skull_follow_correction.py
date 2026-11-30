"""Step 2 on audit scenario E8: a smooth 4 mm bump of radius 20 mm, outside the model basis."""
from functools import lru_cache

import numpy as np
import pytest

from cranio.skull_follow.correction import (
    GCV_SCALES, SmoothedSpline, TRANSITION_RINGS, ring_weights, select_scale, step2_correction)
from cranio.solver import Observation
from tests.skull_follow_synthetic import FACE_R, face_model

CENTRE = FACE_R * np.array([1.0, 1.0, 1.0]) / np.sqrt(3.0)
CAP_MM = 50.0


@lru_cache(maxsize=1)
def _dense_face():
    """About 3.3 mm vertex spacing, like the GNM face zones."""
    return face_model(5)


def _scenario(noise=0.0, sigma=0.5, seed=4):
    model = _dense_face()
    x = model.mu.copy()                                      # the step-1 face
    n = x / np.linalg.norm(x, axis=1, keepdims=True)
    rho = np.linalg.norm(x - CENTRE, axis=1) / 20.0
    truth = x + (4.0 * np.clip(1 - rho ** 2, 0, None) ** 2)[:, None] * n
    rng = np.random.default_rng(seed)
    pole = np.argsort(-x[:, 2], kind='stable')[:6]
    markers = []
    for v in pole:
        t = truth[v] + noise * rng.normal() * n[v]
        markers.append(Observation(f'M{v}', int(v), tuple(t), sigma, sigma, 'FULL', tuple(n[v])))
    cap = np.flatnonzero(np.linalg.norm(x - CENTRE, axis=1) < CAP_MM)
    cap = np.setdiff1d(cap, pole)
    free = cap[::4]                                          # held out: never a data point
    data = np.setdiff1d(cap, free)
    targets = truth[data] + (noise * rng.normal(size=len(data)))[:, None] * n[data]
    field = (data, targets, n[data], np.full(len(data), sigma))
    return model, x, truth, field, markers, cap, free


def _rms(a, b, ids):
    return float(np.sqrt(np.mean(np.sum((a[ids] - b[ids]) ** 2, axis=1))))


def test_correction_reduces_error_without_noise():
    model, x, truth, field, markers, cap, free = _scenario()
    res = step2_correction(model, x, field, markers, cap)
    assert res.applied and res.reason == 'applied' and res.scale in GCV_SCALES and res.rms_z > 1
    before, after = _rms(x, truth, free), _rms(x + res.displacement, truth, free)
    assert after < .1 * before


def test_correction_does_not_increase_error_at_sigma_two():
    before, after = [], []
    for seed in range(1, 7):
        model, x, truth, field, markers, cap, free = _scenario(noise=2.0, sigma=2.0, seed=seed)
        res = step2_correction(model, x, field, markers, cap)
        before.append(_rms(x, truth, free))
        after.append(_rms(x + res.displacement, truth, free))
        assert after[-1] <= before[-1] + 1e-9
    assert np.mean(after) < np.mean(before)


def test_no_correction_when_residuals_within_noise():
    model, x, truth, field, markers, cap, _ = _scenario()
    res = step2_correction(model, truth, field, markers, cap)     # the face already is the truth
    assert not res.applied and res.reason == 'residuals within noise' and res.scale is None
    assert not res.displacement.any()


def test_correction_is_zero_outside_eligible_and_transition():
    model, x, truth, field, markers, cap, _ = _scenario()
    res = step2_correction(model, x, field, markers, cap)
    w = ring_weights(model.triangles, len(x), np.concatenate([cap, [m.vertex for m in markers]]))
    moved = np.any(res.displacement != 0, axis=1)
    assert moved.any() and not moved[w == 0].any()
    assert set(np.unique(w).round(6)) <= {0, .25, .5, .75, 1}
    assert TRANSITION_RINGS == 3


def test_ring_weights_on_a_strip():
    tris = np.array([[i, i + 1, i + 2] for i in range(8)])     # vertex i touches i +- 2
    w = ring_weights(tris, 10, [0])
    assert w.tolist() == [1, .75, .75, .5, .5, .25, .25, 0, 0, 0]


def test_spline_reproduces_affine_field_exactly():
    rng = np.random.default_rng(9)
    c = rng.uniform(-50, 50, (40, 3))
    a, b = rng.normal(size=(3, 3)), rng.normal(size=3)
    for scale in (GCV_SCALES[0], 1.0, GCV_SCALES[-1]):
        s = SmoothedSpline(c, c @ a.T + b, np.full(40, 1.5), scale)
        q = rng.uniform(-60, 60, (25, 3))
        assert s(q) == pytest.approx(q @ a.T + b, abs=1e-9)


def test_spline_is_smoothing_not_interpolating():
    rng = np.random.default_rng(10)
    c = rng.uniform(-50, 50, (60, 3))
    v = rng.normal(size=(60, 3))
    small = SmoothedSpline(c, v, np.ones(60), GCV_SCALES[0])
    large = SmoothedSpline(c, v, np.ones(60), GCV_SCALES[-1])
    assert np.abs(small(c) - v).max() < np.abs(large(c) - v).max()


def test_gcv_ties_go_to_the_larger_scale():
    rng = np.random.default_rng(11)
    c = rng.uniform(-50, 50, (30, 3))
    affine = c @ rng.normal(size=(3, 3)).T                     # every scale fits it exactly
    scale, _, scores = select_scale(c, affine, np.ones(30))
    assert np.allclose(scores, 0) and scale == GCV_SCALES[-1]


def test_singular_spline_raises():
    flat = np.column_stack([np.arange(10.), np.arange(10.) ** 2, np.zeros(10)])
    with pytest.raises(ValueError):
        SmoothedSpline(flat, np.zeros((10, 3)), np.ones(10), 1.0)


def test_markers_enter_along_their_normal_only():
    from dataclasses import replace
    from cranio.skull_follow.correction import _marker_residuals
    model, x, truth, field, markers, cap, free = _scenario()
    m = markers[0]
    n = np.asarray(m.normal)
    t1 = np.cross(n, [1.0, 0, 0]) if abs(n[0]) < .9 else np.cross(n, [0, 1.0, 0])
    t1 /= np.linalg.norm(t1)
    sideways = replace(m, target=tuple(x[m.vertex] + 20.0 * t1 + 1.5 * n))   # 20 mm along the surface
    no_normal = replace(markers[1], normal=None, sigma_t=markers[1].sigma_n)
    ids, res, sig, dof, without = _marker_residuals(x, [sideways, no_normal])
    assert ids.tolist() == [m.vertex] and without == [no_normal.label]
    assert res[0] == pytest.approx(1.5 * n, abs=1e-9) and dof.tolist() == [1.0] and sig[0] == m.sigma_n
    res2 = step2_correction(model, x, field, [sideways] + markers[1:], cap)
    assert res2.markers_without_normal == ()
    moved = res2.displacement[m.vertex]
    assert abs(moved @ t1) < 1.0                     # no 20 mm drag along the surface
