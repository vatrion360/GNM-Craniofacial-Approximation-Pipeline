"""Live preview and finalize go through the unified solver, same as the CLI."""
from types import SimpleNamespace

import numpy as np
import pytest

from cranio import craniometry as cm
from cranio import solver
from cranio.backend import GNMBackend
from cranio.finalize import finalize_snapshot
from cranio.identity import active_components
from cranio.io_csv import MarkerTarget
from cranio.observations import NORMAL_SKIP_REASON, SIGMA_SKIP_REASON, from_csv
from cranio.preview import fit_preview, fitted_markers, observations_from_snapshot
from cranio.solver import Chord, Observation, build_prior, solve
from tests.test_craniometry import case


@pytest.fixture
def model(model_file):
    return GNMBackend(str(model_file)).load(dtype=np.float32)


def snapshot_for(model, n=6, seed=48, noise=.5, sigma=1.):
    rng = np.random.default_rng(seed)
    verts = np.linspace(0, model.vertex_count - 1, n).astype(int)
    targets = model.mu[verts].astype(float) + rng.normal(size=(n, 3)) * noise
    return dict(labels=[f'P{i}' for i in range(n)], verts=verts, targets=targets, weights=[1.] * n,
                sigma_n=[sigma] * n, sigma_t=[sigma] * n, constraints=['FULL'] * n,
                normals=[None] * n, chords=[])


SETTINGS = dict(identity_subspace='all', prior_strength=1., prior_weight=1.)


def test_preview_skips_markers_without_sigma(model):
    snap = snapshot_for(model)
    snap['sigma_n'][1] = None
    snap['sigma_n'][4] = None
    solution, skipped = fit_preview(model, snap, SETTINGS)
    assert skipped == [('P1', SIGMA_SKIP_REASON), ('P4', SIGMA_SKIP_REASON)]
    assert [m.label for m in solution.markers] == ['P0', 'P2', 'P3', 'P5']


def test_preview_skips_full_marker_without_tangent_sigma_and_normal_marker_without_normal(model):
    snap = snapshot_for(model)
    snap['sigma_t'][0] = None
    snap['constraints'][2] = 'NORMAL'
    _, skipped = observations_from_snapshot(snap)
    assert skipped == [('P0', SIGMA_SKIP_REASON), ('P2', NORMAL_SKIP_REASON)]


def test_preview_needs_three_full_markers(model):
    snap = snapshot_for(model, n=2)
    with pytest.raises(ValueError, match='three non-collinear FULL markers'):
        fit_preview(model, snap, SETTINGS)


def test_preview_equals_cli_solver_for_same_inputs(model):
    snap = snapshot_for(model, n=8)
    live, skipped = fit_preview(model, snap, SETTINGS)
    observations = [Observation(label=l, vertex=int(v), target=tuple(float(c) for c in t), sigma_n=1.,
                                sigma_t=1.) for l, v, t in zip(snap['labels'], snap['verts'], snap['targets'])]
    direct = solve(model, observations, (), build_prior(None, active_components(model, 'all')))
    assert skipped == []
    assert np.array_equal(live.vertices, direct.vertices)
    assert np.array_equal(live.coefficients, direct.coefficients)


def test_preview_prior_matches_cli_construction(model):
    names = ([f'head_{i:03d}' for i in range(170)] + [f'eyes_{i:03d}' for i in range(3)]
             + [f'teeth_{i:03d}' for i in range(80)])
    snap = snapshot_for(model, n=8)
    basis = np.zeros((253,) + model.mu.shape, dtype=model.basis.dtype)
    basis[:3] = model.basis
    model = SimpleNamespace(mu=model.mu, basis=basis, identity_dim=253, identity_names=names)
    prior = dict(mean=np.full(model.identity_dim, .3), scale=np.full(model.identity_dim, 2.))
    settings = dict(identity_subspace='head', prior_strength=2., prior_weight=.5)
    live, _ = fit_preview(model, snap, settings, prior)
    observations, _ = observations_from_snapshot(snap)
    expected = solve(model, observations, (), solver.Prior(
        mean=prior['mean'], scale=prior['scale'], strength=2. * .5,
        active=active_components(model, 'head')))
    assert np.array_equal(live.vertices, expected.vertices)
    assert live.prior_strength == 1.
    # without a prior, prior_weight does not scale the strength
    plain, _ = fit_preview(model, snap, dict(settings, prior_weight=.5))
    assert plain.prior_strength == 2.


def test_finalize_returns_solver_face_without_correction(model):
    snap = snapshot_for(model, n=8)
    stored, record = finalize_snapshot(model, snap, SETTINGS)
    solution, _ = fit_preview(model, snap, SETTINGS)
    assert stored.dtype == np.float32
    assert np.array_equal(stored, solution.vertices.astype(np.float32))
    assert record['method'] == solver.SOLVER_REVISION == 'gnm-joint-1'
    assert 'acceptance' in record and record['solver']['converged']
    assert record['skipped'] == []


def test_finalize_blocks_flagged_markers(model):
    snap = snapshot_for(model, n=8, noise=.05, sigma=.1)
    snap['targets'][3] += [50., 0., 0.]
    with pytest.raises(ValueError, match='P3') as error:
        finalize_snapshot(model, snap, SETTINGS)
    assert 'reposition or exclude with a reason' in str(error.value)


def test_finalize_needs_four_included_markers(model):
    snap = snapshot_for(model, n=5)
    snap['sigma_n'][0] = snap['sigma_n'][1] = None
    with pytest.raises(ValueError, match='four|4'):
        finalize_snapshot(model, snap, SETTINGS)


@pytest.mark.parametrize('field', ['verts', 'targets', 'weights', 'sigma_n', 'sigma_t', 'constraints', 'normals'])
def test_snapshot_lists_of_different_length_are_refused(model, field):
    snap = snapshot_for(model, n=8)
    snap[field] = snap[field][:5]
    with pytest.raises(ValueError, match=f"'{field}' has 5 entries but 'labels' has 8"):
        observations_from_snapshot(snap)
    with pytest.raises(ValueError):
        finalize_snapshot(model, snap, SETTINGS)


def test_chords_resolve_against_the_fitted_markers_as_the_cli_does():
    """C6: a reviewed binding whose skin endpoint has no sigma is skipped by preview and CLI alike."""
    doc, records, bones = case()
    doc['bindings'][0].update(target_mode='reviewed_prediction', target_mm=130., sigma_mm=1.5)
    labels = ['right', 'left', 'P2', 'P3']
    targets = [[65., 0., 0.], [-65., 0., 0.], [0., 70., 0.], [0., 0., 80.]]
    snap = dict(labels=labels, verts=np.arange(4), targets=np.asarray(targets), weights=[1.] * 4,
                sigma_n=[1., None, 1., 1.], sigma_t=[1., None, 1., 1.], constraints=['FULL'] * 4,
                normals=[None] * 4)

    def cli_chords():
        """pipeline.chords_for: the v4 reader's observations of the same rows, then their chords."""
        rows = [MarkerTarget(label, i, np.asarray(xyz), 1.) for i, (label, xyz) in enumerate(zip(labels, targets))]
        meta = dict(version=4, marker_records={
            label: dict(sigma_n_mm=n, sigma_t_mm=t, constraint='FULL', normal=None)
            for label, n, t in zip(labels, snap['sigma_n'], snap['sigma_t'])})
        fitted, _, _ = from_csv(rows, meta)
        return cm.resolve_chords(doc, [o.label for o in fitted], [o.vertex for o in fitted],
                                 [o.target for o in fitted], records, bones, 'a' * 64)

    live = cm.resolve_chords(doc, *fitted_markers(snap), records, bones, 'a' * 64)
    assert live == cli_chords() == ([], [('eu-eu', 'skin endpoint not included in fit')])
    # Every snapshot label, the former add-on rule, would keep the chord the CLI skips.
    every = cm.resolve_chords(doc, labels, list(range(4)), targets, records, bones, 'a' * 64)
    assert [chord.name for chord in every[0]] == ['eu-eu']
    snap['sigma_n'][1] = snap['sigma_t'][1] = 1.
    live = cm.resolve_chords(doc, *fitted_markers(snap), records, bones, 'a' * 64)
    assert live == cli_chords() == ([Chord('eu-eu', (0, 1), 130., 1.5)], [])


def _free_vertex(snap, model):
    return next(v for v in range(model.vertex_count) if v not in set(int(i) for i in snap['verts']))


def test_preview_appends_feature_observations(model):
    snap = snapshot_for(model, n=6)
    vertex = _free_vertex(snap, model)
    eye = Observation(label='EYE_TEST', vertex=vertex, target=tuple(float(c) for c in model.mu[vertex]),
                      sigma_n=1., sigma_t=1.)
    plain, _ = fit_preview(model, snap, SETTINGS)
    assert 'EYE_TEST' not in [m.label for m in plain.markers]
    absent, _ = fit_preview(model, dict(snap, feature_observations=[]), SETTINGS)
    assert np.array_equal(plain.vertices, absent.vertices)
    live, _ = fit_preview(model, dict(snap, feature_observations=[eye]), SETTINGS)
    assert sorted(m.label for m in live.markers) == sorted([f'P{i}' for i in range(6)] + ['EYE_TEST'])
    assert fitted_markers(dict(snap, feature_observations=[eye]))[0] == [f'P{i}' for i in range(6)]
    direct = solve(model, observations_from_snapshot(snap)[0] + [eye], (), build_prior(None, active_components(model, 'all')))
    assert np.array_equal(live.vertices, direct.vertices)
