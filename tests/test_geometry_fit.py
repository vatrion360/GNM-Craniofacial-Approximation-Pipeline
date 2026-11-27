import numpy as np
import pytest
from numpy.testing import assert_allclose
from cranio.optimize import weighted_umeyama
from cranio.validation import rmse


def test_rmse_is_not_mean_distance():
    assert rmse([3, 4]) == pytest.approx(np.sqrt(12.5))
    assert rmse([3, 4]) != 3.5


@pytest.mark.parametrize('planar', [False, True])
def test_similarity_recovers_known_pose_including_planar_case(planar):
    rng = np.random.default_rng(5)
    src = rng.normal(size=(10, 3))
    if planar:
        src[:, 2] = 0
    angle = .8
    rotation = np.array([[np.cos(angle), 0, np.sin(angle)], [0, 1, 0],
                         [-np.sin(angle), 0, np.cos(angle)]])
    dst = 1.3 * (src @ rotation.T) + [50, -20, 80]
    scale, r, t = weighted_umeyama(src, dst, np.arange(1, 11))
    assert_allclose(scale * (src @ r.T) + t, dst, atol=1e-10)
    assert np.linalg.det(r) == pytest.approx(1)
    assert scale == pytest.approx(1.3)


def test_reflection_never_produces_improper_rotation():
    src = np.random.default_rng(1).normal(size=(20, 3))
    dst = src * [-1, 1, 1]
    scale, r, t = weighted_umeyama(src, dst, np.ones(20))
    assert np.linalg.det(r) == pytest.approx(1)
    assert rmse(np.linalg.norm(scale * (src @ r.T) + t - dst, axis=1)) > .2


@pytest.mark.parametrize('bad', [np.zeros((4, 3)), np.arange(12).reshape(4, 3), np.full((4, 3), np.nan)])
def test_degenerate_alignment_fails(bad):
    with pytest.raises(ValueError):
        weighted_umeyama(bad, bad, np.ones(4))


@pytest.mark.parametrize('weight', [0, -1, np.nan, np.inf])
def test_invalid_weight_fails(weight):
    pts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    with pytest.raises(ValueError):
        weighted_umeyama(pts, pts, [1, 1, 1, weight])


def test_weighted_rank_accepts_planarity_but_rejects_effective_collinearity():
    points = np.array([[0., 0, 0], [10, 0, 0], [20, 0, 0], [0, 10, 0]])
    with pytest.raises(ValueError, match='geometry'):
        weighted_umeyama(points, points, [1, 1, 1, 1e-20])
    scale, rotation, translation = weighted_umeyama(points, points, np.ones(4))
    assert_allclose(scale*(points @ rotation.T)+translation, points, atol=1e-12)
