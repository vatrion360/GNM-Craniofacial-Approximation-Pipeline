"""Exercise the packaged NumPy engine in actual Blender; no anatomy claims."""
import numpy as np


def run_uncertainty_checks(addon):
    engine = addon._core_module('uncertainty')
    backend = addon._core_module('backend')
    marker = addon._core_module('io_csv').MarkerTarget
    rng = np.random.default_rng(7)
    mu = rng.normal(size=(8, 3))*30
    model = backend.FaceModelData(mu, rng.normal(size=(2, 8, 3)),
        np.array([[0, 1, 2]]), np.arange(8), np.ones((1, 8)), ['synthetic'])
    targets = [marker(str(i), i, p, 1.) for i, p in enumerate(mu)]
    placement = dict(schema_version=1, placement={str(i): dict(sigma_mm=.1, source='synthetic') for i in range(8)})
    sigma = dict(sigma_n_mm=1., sigma_t_mm=1.)
    result = engine.monte_carlo_identity(model, targets, {'version': 3}, placement=placement, samples=2, **sigma)
    assert result == engine.monte_carlo_identity(model, targets, {'version': 3}, placement=placement, samples=2, **sigma)
    assert result['calibration_status'] == 'uncalibrated'
    assert len(result['variants']['off']['samples']) == 2
    print('BLENDER_UNCERTAINTY_NUMPY_PASS')
    # Summary must use the same world-frame sample geometry, without SciPy.
    outputs = addon._core_module('uncertainty_export').summarize_ensemble(model, result)
    rows = result['variants']['off']['samples']
    vertices = np.array([r['scale']*(model.generate(r['coefficients']) @ np.array(r['rotation']).T)
                         + r['translation_mm'] for r in rows])
    np.testing.assert_allclose(outputs['off']['mean'], vertices.mean(axis=0), atol=1e-12)
    np.testing.assert_allclose(outputs['off']['sd_xyz'], vertices.std(axis=0, ddof=1), atol=1e-12)
    print('BLENDER_UNCERTAINTY_SUMMARY_PASS')
    linear = addon._core_module('linear_uncertainty')
    diagnostic = linear.linear_gaussian([[2]], [4], [[9]], [1], [[4]])
    np.testing.assert_allclose(diagnostic.mean, [41/25])
    np.testing.assert_allclose(diagnostic.posterior_covariance, [[36/25]])
    np.testing.assert_allclose(diagnostic.estimator_covariance, [[576/625]])
    projected = linear.propagate_covariance(np.ones((2, 3, 1)), diagnostic.posterior_covariance)
    np.testing.assert_allclose(projected['sd_xyz_mm'], 1.2)
    print('BLENDER_LINEAR_COVARIANCE_PASS')
    calibration = addon._core_module('calibration')
    factor = calibration.fit_multiplier([1., 2., 3., 4.], [1., 1., 1., 1.], .75)
    assert factor == 4.
    assert calibration.coverage_metrics([0., 1., 3.], [0., 0., 1.], 2.)['coverage'] == 1/3
    print('BLENDER_CALIBRATION_NUMPY_PASS')
