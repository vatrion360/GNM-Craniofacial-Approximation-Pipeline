import numpy as np
import pytest

from cranio.backend import GNMBackend
from cranio.finalize import finalize_snapshot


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
