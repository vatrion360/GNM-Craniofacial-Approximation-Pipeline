import numpy as np
import pytest

from cranio.backend import GNMBackend
from cranio.finalize import finalize_snapshot
from cranio.solver import Observation


@pytest.fixture
def case(model_file):
    model = GNMBackend(str(model_file)).load(dtype=np.float32)
    xyz = model.mu.astype(float) + np.random.default_rng(48).normal(size=model.mu.shape)
    snap = dict(labels=[f'P{i}' for i in range(len(xyz))], verts=np.arange(len(xyz)),
                targets=xyz, weights=np.linspace(.5, 1., len(xyz)), sigma_n=[1.]*len(xyz),
                sigma_t=[1.]*len(xyz), constraints=['FULL']*len(xyz), normals=[None]*len(xyz), chords=[])
    settings = dict(identity_subspace='all', prior_strength=1., prior_weight=1.)
    return model, snap, settings


@pytest.mark.parametrize('problem', ['few', 'out_of_bounds', 'duplicate', 'collinear', 'bad_weight'])
def test_no_result_on_invalid_input(case, problem):
    model, snap, settings = case
    if problem=='few':
        for key in ('labels', 'verts', 'targets', 'weights', 'sigma_n', 'sigma_t', 'constraints', 'normals'):
            snap[key] = snap[key][:3]
    if problem=='out_of_bounds': snap['verts'][0] = model.vertex_count
    if problem=='duplicate': snap['verts'][1] = snap['verts'][0]
    if problem=='collinear': snap['targets'][:,1:] = 0
    if problem=='bad_weight': snap['weights'][0] = np.inf
    with pytest.raises(ValueError): finalize_snapshot(model, snap, settings)


def test_repeat_refit_from_current_inputs_not_previous_output(case):
    model, snap, settings = case
    initial = finalize_snapshot(model, snap, settings)[0]
    snap['targets'][0] += [2., 0., 0.]
    changed = finalize_snapshot(model, snap, settings)[0]
    assert np.linalg.norm(initial-changed, axis=1).max() > .1
    np.testing.assert_array_equal(changed, finalize_snapshot(model, snap, settings)[0])


def test_finalize_blocks_flagged_eye_observation(case):
    model, snap, settings = case
    for key in ('labels', 'verts', 'targets', 'weights', 'sigma_n', 'sigma_t', 'constraints', 'normals'):
        snap[key] = snap[key][:8]
    vertex = 10
    base, _ = finalize_snapshot(model, snap, settings)
    eye = Observation(label='EYE_TEST', vertex=vertex, target=tuple(base[vertex] + [40., 0., 0.]),
                      sigma_n=.1, sigma_t=.1)
    with pytest.raises(ValueError, match='exceed their fit limit'):
        finalize_snapshot(model, dict(snap, feature_observations=[eye]), settings)
    ok = Observation(label='EYE_TEST', vertex=vertex, target=tuple(base[vertex]), sigma_n=5., sigma_t=5.)
    stored, diagnostics = finalize_snapshot(model, dict(snap, feature_observations=[ok]), settings)
    assert 'EYE_TEST' in [m['label'] for m in diagnostics['solver']['markers']]


def test_flagged_guyomarch_eye_gets_the_eye_message(case):
    """A C1-flagged eye names its own remedy, never the marker 'reposition or exclude'."""
    from cranio.eye_observations import EYE_FLAGGED_MESSAGE, EYE_LABEL
    model, snap, settings = case
    for key in ('labels', 'verts', 'targets', 'weights', 'sigma_n', 'sigma_t', 'constraints', 'normals'):
        snap[key] = snap[key][:8]
    vertex = 10
    base, _ = finalize_snapshot(model, snap, settings)
    eye = Observation(label=EYE_LABEL['L'], vertex=vertex, target=tuple(base[vertex] + [40., 0., 0.]),
                      sigma_n=.1, sigma_t=.1)
    with pytest.raises(ValueError) as error:
        finalize_snapshot(model, dict(snap, feature_observations=[eye]), settings)
    message = str(error.value)
    assert f"{EYE_LABEL['L']}: {EYE_FLAGGED_MESSAGE}" in message
    assert not any(EYE_LABEL['L'] in part and 'reposition' in part for part in message.split('. '))
