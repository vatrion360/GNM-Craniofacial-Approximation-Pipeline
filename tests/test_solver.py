"""Unified statistical solver on a small synthetic model (no GNM asset needed)."""
import json
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from cranio import solver
from cranio.solver import Chord, Observation, Prior, Z_LIMIT, posed_mean, solve, validate_observations

V, K = 40, 5
RADII = np.array([70., 90., 100.])


def _rotation(axis, degrees):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    angle = np.radians(degrees)
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


TRUE_BETA = np.array([.8, -1.2, .5, 1.5, -.4])
TRUE_R = _rotation([1, 2, -1], 10)
TRUE_T = np.array([1., -2., 2.]) * 20 / 3


def _model(seed=20261124):
    """Points on an ellipsoid; the basis is in sigma units (about 2 mm per component)."""
    rng = np.random.default_rng(seed)
    directions = rng.normal(size=(V, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    mu = directions * RADII
    normals = mu / RADII**2
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    return SimpleNamespace(mu=mu, basis=rng.normal(size=(K, V, 3)) * 2., normals=normals)


def _truth(model):
    return (model.mu + np.tensordot(TRUE_BETA, model.basis, axes=1)) @ TRUE_R.T + TRUE_T


def _tangents(n):
    t1 = np.cross(n, [0., 0., 1.] if abs(n[2]) < .9 else [1., 0., 0.])
    t1 /= np.linalg.norm(t1)
    return t1, np.cross(n, t1)


def _observations(model, vertices, sigma_n, sigma_t, seed=7, noise=True):
    """FULL observations of the true posed face, with noise along the world normal and tangents."""
    rng = np.random.default_rng(seed)
    truth = _truth(model)
    result = []
    for v in vertices:
        n = TRUE_R @ model.normals[v]
        t1, t2 = _tangents(n)
        target = truth[v]
        if noise:
            target = target + sigma_n * rng.normal() * n + sigma_t * (rng.normal() * t1 + rng.normal() * t2)
        result.append(Observation(label=f'M{v:02d}', vertex=int(v), target=tuple(target), sigma_n=sigma_n,
                                  sigma_t=sigma_t, constraint='FULL', normal=tuple(n)))
    return result


def _marker(solution, label):
    return next(m for m in solution.markers if m.label == label)


def test_recovers_identity_and_pose_without_noise():
    model = _model()
    # Isotropic sigma: the normal is optional.
    observations = [replace(o, normal=None) for o in _observations(model, range(25), .01, .01, noise=False)]
    sol = solve(model, observations)
    assert sol.converged
    assert np.allclose(sol.vertices, _truth(model), atol=1e-3)


def test_converges_in_few_iterations():
    model = _model()
    sol = solve(model, _observations(model, range(30), 2., 1.))
    assert sol.converged and sol.iterations <= 10


def test_matches_closed_form_ridge_at_final_pose():
    model = _model()
    observations = [replace(o, weight=.5) if i % 3 == 0 else o
                    for i, o in enumerate(_observations(model, range(30), 2., 1.))]
    sol = solve(model, observations)
    rot, trans = sol.rotation, sol.translation
    # Default prior: lambda = 1, mean 0, scale 1. The precision w (n n^T / sn^2 + (I - n n^T) / st^2)
    # does not depend on how the solver picks the tangent axes.
    lhs, rhs = np.eye(K), np.zeros(K)
    for o in observations:
        n = np.asarray(o.normal)
        precision = o.weight * (np.outer(n, n) / o.sigma_n**2 + (np.eye(3) - np.outer(n, n)) / o.sigma_t**2)
        jacobian = rot @ model.basis[:, o.vertex].T
        gap = np.asarray(o.target) - rot @ model.mu[o.vertex] - trans
        lhs += jacobian.T @ precision @ jacobian
        rhs += jacobian.T @ precision @ gap
    assert sol.converged
    np.testing.assert_allclose(sol.coefficients, np.linalg.solve(lhs, rhs), atol=1e-8, rtol=0)


def test_normal_constraint_ignores_tangent_offset():
    model = _model()
    observations = _observations(model, range(20), 2., 1.)
    v = 30
    n = TRUE_R @ model.normals[v]
    target = _truth(model)[v] + 1.5 * n
    marker = Observation('N30', v, tuple(target), 2., None, 'NORMAL', tuple(n))
    moved = replace(marker, target=tuple(target + 5. * _tangents(n)[0]))
    a = solve(model, observations + [marker])
    b = solve(model, observations + [moved])
    np.testing.assert_allclose(a.vertices, b.vertices, atol=1e-9, rtol=0)
    # The marker does take part in the fit.
    assert not np.allclose(a.vertices, solve(model, observations).vertices, atol=1e-6)


def test_minimum_inactive_outside_and_active_inside():
    # MINIMUM is active when (x - p).n < 0: the target lies outside the skin, so the skin falls short.
    # Skin outside the target: inactive. Skin inside the target: active.
    model = _model()
    observations = _observations(model, range(25), 2., 1.)
    reference = solve(model, observations)
    v = 32
    n = reference.rotation @ model.normals[v]
    skin = reference.vertices[v]

    def with_minimum(offset):
        marker = Observation('MIN', v, tuple(skin + offset * n), 1., None, 'MINIMUM', tuple(n))
        return solve(model, observations + [marker])

    outside = with_minimum(3.)
    assert outside.converged and outside.minimum_active == ('MIN',)
    # Without the marker the skin is 3 mm short along the normal.
    assert abs(_marker(outside, 'MIN').normal_mm) < 3.
    inside = with_minimum(-3.)
    assert inside.converged and inside.minimum_active == ()
    # Same fit as without the marker, up to rounding. Not bitwise: at the initial pose (beta = 0) the
    # target lies outside the skin, so the first iteration uses the row; and one more marker changes the
    # array sizes, hence the BLAS rounding.
    np.testing.assert_allclose(inside.vertices, reference.vertices, atol=1e-9, rtol=0)
    assert _marker(inside, 'MIN').z == 0.


def test_chord_moves_length_toward_target():
    model = _model()
    observations = _observations(model, range(25), 2., 1.)
    a, b = 33, 37
    free = solve(model, observations)
    length = np.linalg.norm(free.vertices[a] - free.vertices[b])
    sol = solve(model, observations, chords=[Chord('width', (a, b), length + 4., 1.)])
    fitted = np.linalg.norm(sol.vertices[a] - sol.vertices[b])
    assert sol.converged and fitted > length
    assert sol.chords[0].name == 'width' and abs(sol.chords[0].residual_mm) < 4.
    assert sol.chords[0].fitted_mm == pytest.approx(fitted, abs=1e-9)


def test_iteration_cap_reports_not_converged(monkeypatch):
    monkeypatch.setattr(solver, 'MAX_ITERATIONS', 2)
    model = _model()
    sol = solve(model, _observations(model, range(25), 2., 1.))
    assert not sol.converged and sol.iterations == 2


def test_singular_normal_equations_raise_value_error(monkeypatch):
    def singular(a, b):
        raise np.linalg.LinAlgError('Singular matrix')
    monkeypatch.setattr(solver.np.linalg, 'solve', singular)
    model = _model()
    with pytest.raises(ValueError, match='singular'):
        solve(model, _observations(model, range(25), 2., 1.))


def test_collapsed_chord_is_named():
    model = _model()
    model.mu[39] = model.mu[38]
    model.basis[:, 39] = model.basis[:, 38]
    with pytest.raises(ValueError, match='nasal_width'):
        solve(model, _observations(model, range(25), 2., 1.),
              chords=[Chord('nasal_width', (38, 39), 30., 1.)])


def test_validated_observations_solve_bitwise():
    model = _model()
    observations = _observations(model, range(30), 2., 1.)
    # Some normals far from unit length, so both the normalizing and the keeping path run.
    observations[::4] = [replace(o, normal=tuple(1.7 * np.asarray(o.normal))) for o in observations[::4]]
    once = validate_observations(observations)
    assert validate_observations(once) == once
    a, b = solve(model, observations), solve(model, once)
    assert np.array_equal(a.vertices, b.vertices)
    assert np.array_equal(a.coefficients, b.coefficients)


def test_order_invariance_is_bitwise():
    model = _model()
    observations = _observations(model, range(30), 2., 1.)
    observations[5] = replace(observations[5], constraint='NORMAL', sigma_t=None)
    observations[9] = replace(observations[9], constraint='MINIMUM', sigma_t=None)
    truth = _truth(model)
    chords = [Chord(name, (a, b), float(np.linalg.norm(truth[a] - truth[b])) + 1., 2.)
              for name, (a, b) in (('first', (31, 35)), ('second', (36, 32)))]
    a = solve(model, observations, chords)
    order = np.random.default_rng(3).permutation(len(observations))
    b = solve(model, [observations[i] for i in order], chords[::-1])
    assert np.array_equal(a.vertices, b.vertices)
    assert np.array_equal(a.coefficients, b.coefficients)
    assert a.markers == b.markers and a.chords == b.chords


def test_inactive_components_are_exactly_zero():
    model = _model()
    sol = solve(model, _observations(model, range(25), 2., 1.), prior=Prior(active=np.array([0, 2])))
    assert np.all(sol.coefficients[[1, 3, 4]] == 0)
    assert np.all(sol.coefficients[[0, 2]] != 0)


def test_prior_mean_shifts_solution():
    model = _model()
    observations = _observations(model, [0, 11, 23], 2., 1.)
    mean = np.array([1.5, -1., 2., .5, -2.])
    null = solve(model, observations)
    shifted = solve(model, observations, prior=Prior(mean=mean, scale=np.ones(K)))
    assert np.linalg.norm(shifted.coefficients - mean) < np.linalg.norm(null.coefficients - mean)


def test_needs_three_noncollinear_full_markers():
    model = _model()
    observations = _observations(model, range(7), 2., 1.)
    observations[2:] = [replace(o, constraint='NORMAL', sigma_t=None) for o in observations[2:]]
    with pytest.raises(ValueError, match='Pose needs three non-collinear FULL markers'):
        solve(model, observations)
    collinear = enumerate(_observations(model, range(3), 2., 1.))
    line = [replace(o, target=(10. * i, 0., 0.)) for i, o in collinear]
    with pytest.raises(ValueError, match='Pose needs three non-collinear FULL markers'):
        solve(model, line)


def test_outlier_is_flagged_not_dropped():
    model = _model()
    observations = _observations(model, range(30), 2., 1.)
    bad = observations[12]
    observations[12] = replace(bad, target=tuple(np.asarray(bad.target) + 15. * np.asarray(bad.normal)))
    sol = solve(model, observations)
    assert sol.flagged == (bad.label,)
    assert len(sol.markers) == 30
    marker = _marker(sol, bad.label)
    assert marker.flagged and marker.z > Z_LIMIT['FULL'] and marker.dof == 3 and marker.limit == 4.03


@pytest.mark.parametrize('change', [
    dict(sigma_n=0.), dict(sigma_n=-1.), dict(sigma_n=float('inf')), dict(sigma_t=0.), dict(sigma_t=None),
    dict(constraint='SURFACE'), dict(constraint='NORMAL', sigma_t=None, normal=None),
    dict(constraint='MINIMUM', sigma_t=None, normal=None), dict(normal=None), dict(normal=(0., .1, .2)),
    dict(vertex=1), dict(weight=0.), dict(weight=1.5), dict(target=(0., float('nan'), 0.)),
], ids=lambda change: ','.join(f'{k}={v}' for k, v in change.items()))
def test_validation_errors(change):
    model = _model()
    observations = _observations(model, range(5), 2., 1.)
    observations[3] = replace(observations[3], label='Bad', **change)
    with pytest.raises(ValueError, match='Bad'):
        validate_observations(observations)


def test_to_dict_is_json_safe_and_omits_vertices():
    model = _model()
    observations = [replace(o, normal=None, sigma_t=2.) for o in _observations(model, range(25), 2., 1.)]
    sol = solve(model, observations, chords=[Chord('span', (30, 31), 50., 2.)])
    data = json.loads(json.dumps(sol.to_dict(), allow_nan=False))
    assert 'vertices' not in data
    assert data['converged'] is True and data['iterations'] == sol.iterations
    assert data['coefficients'] == sol.coefficients.tolist()
    # Without a normal, the split into normal and tangent parts is undefined.
    assert data['markers'][0]['normal_mm'] is None and data['markers'][0]['tangent_mm'] is None
    assert data['markers'][0]['residual_mm'] == sol.markers[0].residual_mm
    assert data['chords'][0]['vertices'] == [30, 31]
    assert data['flagged'] == list(sol.flagged) and data['prior_strength'] == 1.


def test_posed_mean_is_the_rigidly_posed_template():
    model = _model()
    sol = solve(model, _observations(model, range(25), 2., 1.))
    np.testing.assert_allclose(sol.rotation @ sol.rotation.T, np.eye(3), atol=1e-12)
    assert np.linalg.det(sol.rotation) == pytest.approx(1.)
    np.testing.assert_allclose(posed_mean(model, sol), model.mu @ sol.rotation.T + sol.translation,
                               atol=1e-12, rtol=0)
