"""Unified solver on the official GNM asset (skipped without GNM_MODEL_PATH)."""
import os
from pathlib import Path

import numpy as np
import pytest

from cranio.catalog import MARKERS
from cranio.solver import Observation, solve

CASES = 6
MARKER_COUNT = 48
SIGMA_N, SIGMA_T = 2., 1.


def compute_vertex_normals(vertices, triangles):
    """Unit per-vertex normals from accumulated face normals."""
    v0 = vertices[triangles[:, 0]]
    face_n = np.cross(vertices[triangles[:, 1]] - v0, vertices[triangles[:, 2]] - v0)
    vn = np.zeros_like(vertices)
    for k in range(3):
        np.add.at(vn, triangles[:, k], face_n)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


@pytest.fixture(scope='module')
def model():
    path = os.environ.get('GNM_MODEL_PATH')
    if not path or not Path(path).is_file():
        pytest.skip('Set GNM_MODEL_PATH to the reviewed official v3 asset')
    from cranio.backend import GNMBackend
    return GNMBackend(path).load()


def _rotation(degrees):
    """Rz @ Ry @ Rx for per-axis angles in degrees."""
    rx, ry, rz = np.radians(degrees)
    x = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)], [0, np.sin(rx), np.cos(rx)]])
    y = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0], [-np.sin(ry), 0, np.cos(ry)]])
    z = np.array([[np.cos(rz), -np.sin(rz), 0], [np.sin(rz), np.cos(rz), 0], [0, 0, 1]])
    return z @ y @ x


def _tangents(n):
    t1 = np.cross(n, [0., 0., 1.] if abs(n[2]) < .9 else [1., 0., 0.])
    t1 /= np.linalg.norm(t1)
    return t1, np.cross(n, t1)


def _synthetic_faces(model):
    """Fit six seeded faces from the first 48 catalog markers.

    Returns (rms_mm on skin_exterior and hockey_mask, iterations, flagged) per case.
    """
    rng = np.random.default_rng(20261124)
    markers = MARKERS[:MARKER_COUNT]
    mu = np.asarray(model.mu, dtype=np.float64)
    normals = compute_vertex_normals(mu, model.triangles)
    region = model.group_mask('skin_exterior') & model.group_mask('hockey_mask')
    results = []
    for _ in range(CASES):
        beta = rng.normal(size=model.identity_dim)
        rotation = _rotation(rng.uniform(-10., 10., size=3))
        translation = rng.uniform(-20., 20., size=3)
        truth = (mu + np.tensordot(beta, model.basis, axes=1)) @ rotation.T + translation
        observations = []
        for marker in markers:
            v = marker.gnm_vertex
            # Noise along the template normal at the vertex, carried into the world by the true pose.
            n = rotation @ normals[v]
            t1, t2 = _tangents(n)
            target = (truth[v] + rng.normal() * SIGMA_N * n
                      + rng.normal() * SIGMA_T * t1 + rng.normal() * SIGMA_T * t2)
            observations.append(Observation(marker.id, v, tuple(target), SIGMA_N, SIGMA_T, 'FULL', tuple(n)))
        sol = solve(model, observations)
        assert sol.converged
        rms = float(np.sqrt(np.mean(np.sum((sol.vertices[region] - truth[region])**2, axis=1))))
        results.append((rms, sol.iterations, sol.flagged))
    return results


@pytest.mark.integration
def test_synthetic_faces_n48(model):
    results = _synthetic_faces(model)
    assert np.mean([rms for rms, _, _ in results]) <= 1.5
    assert all(iterations <= 10 for _, iterations, _ in results)
    assert all(flagged == () for _, _, flagged in results)


def test_template_asymmetry_is_small(model):
    from cranio.acceptance import C5_ASYMMETRY_LIMIT_MM, asymmetry_mm
    value = asymmetry_mm(model, np.zeros(model.identity_dim))
    assert value is not None and value < C5_ASYMMETRY_LIMIT_MM
