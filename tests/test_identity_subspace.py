"""Engineering invariants for restricted identity; no anatomical accuracy claims."""
from types import SimpleNamespace

import numpy as np
import pytest
from numpy.testing import assert_allclose

from cranio.backend import GNMBackend
from cranio.identity import active_components
from cranio.solver import Observation, Prior, solve
from cranio.preview import fit_preview
from gnm_reconstruct import parse_args


def names():
    return ([f'head_{i:03d}' for i in range(170)] + [f'eyes_{i:03d}' for i in range(3)] +
            [f'teeth_{i:03d}' for i in range(80)])


def problem():
    rng = np.random.default_rng(19)
    mu = rng.normal(size=(20, 3))*30
    basis = rng.normal(size=(3, 20, 3))*2
    target = mu + np.einsum('i,ivk->vk', [.4, -.2, 1.5], basis)
    return mu, basis, np.arange(20), target, np.ones(20)


def solver_problem():
    """A model with three identity components and unit-sigma observations of all 20 vertices."""
    rng = np.random.default_rng(19)
    mu = rng.normal(size=(20, 3))*30
    basis = rng.normal(size=(3, 20, 3))*2
    target = mu + np.einsum('i,ivk->vk', [.4, -.2, 1.5], basis)
    model = SimpleNamespace(mu=mu, basis=basis, identity_dim=3)
    observations = [Observation(label=f'P{i}', vertex=i, target=tuple(target[i]), sigma_n=1., sigma_t=1.)
                    for i in range(20)]
    return model, observations


def test_component_selection_uses_names_not_offsets():
    model = SimpleNamespace(identity_dim=253, identity_names=names())
    assert active_components(model) is None
    assert active_components(model, 'head').tolist() == list(range(170))
    model.identity_names = model.identity_names[::-1]
    assert active_components(model, 'head').tolist() == list(range(83, 253))
    for invalid in (None, names()[:-1], ['unknown']*253):
        model.identity_names = invalid
        with pytest.raises(ValueError, match='identity_names'):
            active_components(model, 'head')
    with pytest.raises(ValueError, match='all or head'):
        active_components(model, 'teeth')


@pytest.mark.parametrize('indices', [[], [-1], [3], [0, 0], [0.5], [True], [[0, 1]]])
def test_bad_subspace_is_rejected(indices):
    model, observations = solver_problem()
    with pytest.raises(ValueError, match='active components'):
        solve(model, observations, (), Prior(active=np.asarray(indices)))


@pytest.mark.parametrize('with_prior', [False, True])
def test_inactive_coefficients_are_exactly_zero_even_with_nonzero_prior(with_prior):
    model, observations = solver_problem()
    options = dict(mean=np.array([.1, -.1, 9.]), scale=np.ones(3)) if with_prior else {}
    restricted = solve(model, observations, (), Prior(active=np.array([0, 1]), **options))
    unrestricted = solve(model, observations, (), Prior(**options))
    assert restricted.coefficients.shape == (3,)
    assert restricted.coefficients[2] == 0
    assert abs(unrestricted.coefficients[2]) > .5


def test_all_default_is_exactly_the_explicit_full_subspace():
    model, observations = solver_problem()
    default = solve(model, observations, (), Prior())
    explicit = solve(model, observations, (), Prior(active=np.arange(3)))
    np.testing.assert_array_equal(default.coefficients, explicit.coefficients)


def test_named_head_preview_matches_solver_with_prior_and_chord():
    from cranio.solver import Chord, Observation, Prior, solve
    mu, small_basis, ids, target, weights = problem()
    basis = np.zeros((253, len(mu), 3))
    basis[:2] = small_basis[:2]
    basis[170] = small_basis[2]
    model = SimpleNamespace(mu=mu, basis=basis, identity_dim=253, identity_names=names())
    prior = dict(mean=np.full(253, .2), scale=np.ones(253))
    chords = [Chord(name='pair', vertices=(0, 1), target_mm=float(np.linalg.norm(target[0]-target[1]))+2,
                    sigma_mm=2., influence=1.)]
    snapshot = dict(labels=[str(i) for i in ids], verts=ids, targets=target, weights=weights,
                    sigma_n=[1.]*len(ids), sigma_t=[1.]*len(ids), constraints=['FULL']*len(ids),
                    normals=[None]*len(ids), chords=chords)
    settings = {'identity_subspace': 'head', 'prior_strength': 1., 'prior_weight': 1.}
    live, skipped = fit_preview(model, snapshot, settings, prior)
    observations = [Observation(label=str(i), vertex=int(i), target=tuple(t), sigma_n=1., sigma_t=1., weight=float(w))
                    for i, t, w in zip(ids, target, weights)]
    direct = solve(model, observations, chords, Prior(mean=prior['mean'], scale=prior['scale'],
                                                      active=np.arange(170)))
    assert skipped == []
    assert_allclose(live.coefficients, direct.coefficients, atol=1e-12)
    assert np.count_nonzero(live.coefficients[170:]) == 0


def test_unnamed_models_remain_readable_but_cannot_claim_head_subspace(model_file):
    model = GNMBackend(model_file).load()
    assert model.identity_names is None and active_components(model) is None
    with pytest.raises(ValueError, match='identity_names'):
        active_components(model, 'head')


@pytest.mark.parametrize('invalid', [np.array([1, 2, 3]), np.array(['a', 'a', 'b']), np.array(['a'])])
def test_backend_rejects_inconsistent_identity_metadata(model_file, invalid):
    with np.load(model_file, allow_pickle=False) as z:
        arrays = dict(z)
    arrays['identity_names'] = invalid
    np.savez(model_file, **arrays)
    with pytest.raises(ValueError, match='identity_names'):
        GNMBackend(model_file).load()


def test_cli_defaults_to_all_and_accepts_head():
    assert parse_args(['--input', 'case.csv']).identity_subspace == 'all'
    assert parse_args(['--input', 'case.csv', '--identity-subspace', 'head']).identity_subspace == 'head'


def test_holdout_refits_the_selected_subspace_without_target_leakage():
    from cranio.evaluation import landmark_holdout
    mu, small, ids, targets, weights = problem()
    full = np.zeros((253, len(mu), 3))
    full[:2], full[170] = small[:2], small[2]
    model = SimpleNamespace(mu=mu, basis=full, identity_dim=253, identity_names=names(),
                            generate=lambda c: mu+np.einsum('i,ivk->vk', c, full))
    from cranio.solver import Observation

    def observed(points):
        return [Observation(f'P{i}', int(v), tuple(p), 1., 1.) for i, (v, p) in enumerate(zip(ids, points))]
    first = landmark_holdout(model, observed(targets), identity_subspace='head')
    changed = targets.copy()
    changed[0] += 100
    second = landmark_holdout(model, observed(changed), identity_subspace='head')
    assert first['identity_subspace'] == 'head'
    assert_allclose(first['predictions_mm'][0], second['predictions_mm'][0], atol=1e-12)
