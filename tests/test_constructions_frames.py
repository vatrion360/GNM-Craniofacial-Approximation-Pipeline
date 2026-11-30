import json
from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from cranio.constructions import Construction, Primitive
from cranio.constructions.frames import mean_plane, plane_through, solve_planes


def test_construction_is_frozen_and_serializable():
    c = Construction('m', {'p': (1., 2., 3.)}, (Primitive('p', 'point', 'prediction', ((1., 2., 3.),)),),
                     {'anterior': (0., 1., 0.)}, {'X': 1.5}, (), ('n',))
    with pytest.raises(FrozenInstanceError):
        c.method = 'x'
    assert json.loads(json.dumps(c.as_dict()))['predicted']['p'] == [1., 2., 3.]


def test_mean_plane_of_coplanar_points():
    centre, normal, rms = mean_plane([(-60, 0, 0), (60, 0, 0), (-35, 70, 0), (35, 70, 0)])
    assert rms == pytest.approx(0, abs=1e-12) and abs(normal[2]) == pytest.approx(1)


def test_plane_through_collinear_raises():
    with pytest.raises(ValueError):
        plane_through((0, 0, 0), (1, 0, 0), (2, 0, 0))


def test_solve_planes_axis_aligned():
    assert solve_planes(np.eye(3), [1., 2., 3.]).tolist() == [1., 2., 3.]


def test_solve_planes_parallel_raises():
    with pytest.raises(ValueError, match='one point'):
        solve_planes([[0, 0, 1], [0, 0, 1], [1, 0, 0]], [0, 1, 2])
