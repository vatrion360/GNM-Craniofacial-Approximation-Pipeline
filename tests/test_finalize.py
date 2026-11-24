import json

import numpy as np
import pytest

from cranio.backend import GNMBackend
from cranio.config import PipelineConfig
from cranio.finalize import finalize_snapshot
from cranio.io_csv import write_marker_csv_v3
from cranio.pipeline import run_pipeline


@pytest.fixture
def case(model_file):
    model = GNMBackend(str(model_file)).load(dtype=np.float32)
    xyz = model.mu.astype(float) + np.random.default_rng(48).normal(size=model.mu.shape)
    snap = dict(labels=[f'P{i}' for i in range(len(xyz))], verts=np.arange(len(xyz)),
                targets=xyz, weights=np.linspace(.5, 1., len(xyz)), sigma_n=[1.]*len(xyz),
                sigma_t=[1.]*len(xyz), constraints=['FULL']*len(xyz), normals=[None]*len(xyz), chords=[])
    settings = dict(identity_subspace='all', prior_strength=1., prior_weight=1.)
    return model, snap, settings


@pytest.mark.skip(reason='removed in Task 9')  # TPS-corrected CLI parity; replaced by test_preview_solver.py
def test_matches_cli_with_actual_corrected_geometry(case, model_file, tmp_path):
    model, snap, settings = case
    stored, record = finalize_snapshot(model, snap, settings)
    json.dumps(record, allow_nan=False)
    assert record['local_displacement']['max_mm'] > .1
    csv, obj = tmp_path/'markers.csv', tmp_path/'face.obj'
    write_marker_csv_v3(csv, [dict(label=l, vertex=int(i), placed=1, x=x, y=y, z=z, weight=w)
        for l, i, (x,y,z), w in zip(snap['labels'], snap['verts'], snap['targets'], snap['weights'])])
    assert run_pipeline(PipelineConfig(input=str(csv), npz=str(model_file), output=str(obj),
                         regularization='adaptive', skip_tps=False)) == 0
    coords = np.array([line.split()[1:] for line in obj.read_text().splitlines() if line.startswith('v ')], float)
    assert np.linalg.norm(stored-coords, axis=1).max() < .01
    assert stored.dtype == np.float32
    assert record['preparation']['counts']['markers'] == len(snap['labels'])
    np.testing.assert_allclose(record['final_marker_residuals_mm'], np.linalg.norm(stored-snap['targets'],axis=1))
    assert not record['geometry_quality']['anatomical_accuracy_established']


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
