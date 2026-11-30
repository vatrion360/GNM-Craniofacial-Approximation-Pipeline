"""Acceptance criteria C1 and C3-C6 on the synthetic solver model (no GNM asset needed)."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from cranio.acceptance import (C1_GLOBAL_LIMIT, C3_COMPONENT_LIMIT, C4_SCALE_LIMIT, asymmetry_mm,
                               chi2_quantile, evaluate)
from cranio.solver import Chord, solve
from test_solver import K, _model, _observations, _truth

VERTICES = range(30)


def _fit(declared=1.):
    """Noise drawn at (2, 1) mm; the declared sigmas are `declared` times smaller."""
    model = _model()
    observations = [replace(o, sigma_n=2. / declared, sigma_t=1. / declared)
                    for o in _observations(model, VERTICES, 2., 1.)]
    return model, observations, solve(model, observations)


def test_chi2_quantile_known_values():
    assert chi2_quantile(0.99, 253) == pytest.approx(308.3, abs=0.1)
    assert chi2_quantile(0.999, 3) == pytest.approx(16.266, abs=0.01)
    assert chi2_quantile(0.999, 1) == pytest.approx(10.828, abs=0.01)
    assert round(float(np.sqrt(chi2_quantile(0.999, 3))), 2) == 4.03
    assert round(float(np.sqrt(chi2_quantile(0.999, 1))), 2) == 3.29


def test_c1_global_flags_underdeclared_sigma():
    model, observations, solution = _fit(declared=4.)
    result = evaluate(model, solution, observations)
    assert result['c1']['status'] == 'flag'
    assert result['c1']['value'] > C1_GLOBAL_LIMIT
    assert any('C1' in flag for flag in result['flags'])
    model, observations, solution = _fit()
    result = evaluate(model, solution, observations)
    assert result['c1']['status'] == 'pass'
    assert result['c1']['value'] <= C1_GLOBAL_LIMIT
    assert result['c1']['limit'] == C1_GLOBAL_LIMIT


def test_blocking_markers_are_c1_flagged_labels():
    model, observations, solution = _fit(declared=4.)
    result = evaluate(model, solution, observations)
    assert solution.flagged
    assert result['blocking_markers'] == list(solution.flagged)


def test_c3_flags_large_coefficients():
    model, observations, solution = _fit()
    ok = evaluate(model, solution, observations)['c3']
    assert ok['status'] == 'pass'
    assert ok['components'] == K
    beta = np.array([.5, -.5, 3.5, .2, 0.])
    result = evaluate(model, replace(solution, coefficients=beta), observations)
    assert result['c3']['status'] == 'flag'
    assert result['c3']['max_abs'] == pytest.approx(3.5)
    assert result['c3']['max_limit'] == C3_COMPONENT_LIMIT
    assert result['c3']['components'] == 4      # the exact zero is an inactive component
    assert any('C3' in flag for flag in result['flags'])


def test_c3_flags_large_norm():
    model, observations, solution = _fit()
    beta = np.full(K, 2.9)                      # every component below 3, but |beta|^2 = 42 > chi2_5(0.99)
    result = evaluate(model, replace(solution, coefficients=beta), observations)['c3']
    assert result['status'] == 'flag'
    assert result['norm_squared'] > result['norm_limit']


def test_c4_flags_scale_error():
    model = _model()
    observations = _observations(model, VERTICES, 2., 1.)
    centre = np.mean([o.target for o in observations], axis=0)
    scaled = [replace(o, target=tuple(centre + 1.15 * (np.asarray(o.target) - centre)), normal=None,
                      sigma_n=2., sigma_t=2.) for o in observations]
    result = evaluate(model, solve(model, scaled), scaled)['c4']
    assert result['status'] == 'flag'
    assert abs(result['scale'] - 1) > C4_SCALE_LIMIT
    plain = evaluate(model, solve(model, observations), observations)['c4']
    assert plain['status'] == 'pass'
    assert abs(plain['scale'] - 1) <= C4_SCALE_LIMIT


def test_c4_scale_not_assessed_below_three_full():
    model, observations, solution = _fit()
    result = evaluate(model, solution, observations[:2])['c4']
    assert result['scale'] is None
    assert result['status'] == 'not_assessed'


def test_c4_flags_chord_over_two_sigma():
    model = _model()
    truth = _truth(model)
    length = float(np.linalg.norm(truth[3] - truth[11]))
    observations = _observations(model, VERTICES, 2., 1.)
    assert evaluate(model, solve(model, observations), observations)['c4']['chords'] == []
    # A weak chord 30 mm off the markers: the fit keeps most of that error, far beyond 2 sigma.
    chord = Chord('far', (3, 11), length + 30., 1.0, influence=1e-4)
    result = evaluate(model, solve(model, observations, (chord,)), observations)
    assert result['c4']['status'] == 'flag'
    assert result['c4']['chords'][0]['flagged']
    assert any('C4' in flag for flag in result['flags'])
    # The same chord at the true length is within 2 sigma.
    chord = Chord('near', (3, 11), length, 1.0)
    result = evaluate(model, solve(model, observations, (chord,)), observations)
    assert not result['c4']['chords'][0]['flagged']


def test_c5_not_assessed_without_mirror_or_groups():
    model, observations, solution = _fit()
    result = evaluate(model, solution, observations)
    assert result['c5']['status'] == 'not_assessed'
    assert result['c5']['value'] is None
    assert asymmetry_mm(model, solution.coefficients) is None


def test_c5_not_assessed_when_the_model_lacks_the_groups():
    from cranio.backend import FaceModelData
    mu = np.arange(12.).reshape(4, 3)
    model = FaceModelData(mu=mu, basis=np.zeros((1, 4, 3)), triangles=np.array([[0, 1, 2]]),
                          mirror_indices=np.arange(4), vertex_groups=np.ones((1, 4)), vertex_group_names=['skin'])
    assert asymmetry_mm(model, np.zeros(1)) is None


def _mirror_model(asymmetric):
    """Points symmetric in x; the first component moves one side only (a shear, not a rigid shift) when `asymmetric`."""
    rng = np.random.default_rng(3)
    half = rng.normal(size=(20, 3)) * 50.
    mu = np.vstack([half, half * (-1, 1, 1)])
    mirror = np.concatenate([np.arange(20, 40), np.arange(20)])
    basis = np.zeros((2, 40, 3))
    basis[0, :20, 0] = np.linspace(-4., 4., 20)
    if not asymmetric:
        basis[0, 20:, 0] = -np.linspace(-4., 4., 20)
    mask = np.ones(40, bool)
    return SimpleNamespace(mu=mu, basis=basis, mirror_indices=mirror, group_mask=lambda name: mask)


def test_c5_asymmetry_on_mirror_model():
    assert asymmetry_mm(_mirror_model(False), np.zeros(2)) == pytest.approx(0., abs=1e-9)
    assert asymmetry_mm(_mirror_model(False), np.array([1., 0.])) == pytest.approx(0., abs=1e-9)
    assert asymmetry_mm(_mirror_model(True), np.array([1., 0.])) > 0.1


def test_c6_flags_nonconverged():
    model, observations, solution = _fit()
    assert evaluate(model, solution, observations)['c6']['status'] == 'pass'
    result = evaluate(model, replace(solution, converged=False), observations)
    assert result['c6']['status'] == 'flag'
    assert any('C6' in flag for flag in result['flags'])
