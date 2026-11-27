import numpy as np
import pytest
from cranio.backend import GNMBackend
from cranio.evaluation import landmark_holdout, main
from cranio.export import _heat_color
from cranio.solver import Observation, Prior, solve


def observations(targets):
    return [Observation(f'P{i}', i, tuple(p), 1., 1.) for i, p in enumerate(targets)]


def test_holdout_does_not_leak_excluded_target(model_file):
    model = GNMBackend(str(model_file)).load()
    targets = model.mu.astype(float)
    original = landmark_holdout(model, observations(targets))
    targets[0] += [20, 10, 15]
    perturbed = landmark_holdout(model, observations(targets))
    np.testing.assert_allclose(original['predictions_mm'][0], perturbed['predictions_mm'][0], atol=1e-10)
    assert perturbed['errors_mm'][0] > 20
    assert 'fold_lambdas' not in original


def test_holdout_refits_with_solver(model_file):
    model = GNMBackend(str(model_file)).load()
    obs = observations(model.mu.astype(float) + np.linspace(-1, 1, 36).reshape(12, 3))
    prior = Prior(strength=2.)
    result = landmark_holdout(model, obs, prior)
    assert result['fold_converged'] == [True] * 12
    for held_out in (0, 7):
        direct = solve(model, obs[:held_out] + obs[held_out + 1:], prior=prior)
        np.testing.assert_array_equal(result['predictions_mm'][held_out], direct.vertices[held_out])
        assert result['errors_mm'][held_out] == pytest.approx(
            np.linalg.norm(direct.vertices[held_out] - np.asarray(obs[held_out].target)), abs=0)
    assert landmark_holdout(model, obs, Prior(strength=100.))['predictions_mm'] != result['predictions_mm']


def test_holdout_needs_five_observations(model_file):
    model = GNMBackend(str(model_file)).load()
    with pytest.raises(ValueError, match='at least 5'):
        landmark_holdout(model, observations(model.mu[:4].astype(float)))


def test_evaluation_cli_declares_sigma_and_refuses_retired_options(model_file, marker_file, tmp_path, capsys):
    out = tmp_path/'holdout.json'
    base = ['--input', str(marker_file), '--npz', str(model_file), '--output', str(out)]
    assert main(base) == 2                        # no sigma declared: nothing is assumed
    assert not out.exists()
    assert main(base + ['--sigma-n-mm', '1', '--sigma-t-mm', '1']) == 0
    assert 'fold_lambdas' not in out.read_text(encoding='utf-8')
    for option, value in (('--regularization', '30'), ('--max-iter', '5')):
        with pytest.raises(SystemExit) as stop:
            main(base + [option, value])
        assert stop.value.code == 2
        assert 'retired in 5.3.0a1' in capsys.readouterr().err


def test_heatmap_maximum_is_red():
    assert _heat_color(1) == (255, 0, 0)
    assert _heat_color(0) == (0, 0, 255)


def test_skull_sampling_is_reproducible(tmp_path):
    import trimesh
    from cranio.geometry import load_skull_samples
    path = tmp_path / 'sphere.stl'
    trimesh.creation.icosphere(radius=80).export(path)
    _, first, normals = load_skull_samples(path, 100, seed=8)
    _, second, _ = load_skull_samples(path, 100, seed=8)
    np.testing.assert_array_equal(first, second)
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1)
