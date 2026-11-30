"""Plane and frame helpers shared by the nose and eye constructions."""
import numpy as np

from ..restoration import fit_reference_plane

EPS = 1e-9


def unit(v, name):
    v = np.asarray(v, dtype=float)
    norm = float(np.linalg.norm(v))
    if norm < EPS:
        raise ValueError(f'{name}: zero-length direction')
    return v / norm


def mean_plane(points):
    """Least-squares plane through ``points``: (centre, unit normal, rms)."""
    centre, normal, rms = fit_reference_plane(points)
    return np.asarray(centre, dtype=float), unit(normal, 'plane normal'), float(rms)


def plane_through(a, b, c):
    """Plane through three points: (origin ``a``, unit normal)."""
    a, b, c = (np.asarray(p, dtype=float) for p in (a, b, c))
    return a, unit(np.cross(b - a, c - a), 'plane through collinear points')


def project_onto_plane(v, normal):
    """Component of ``v`` lying in the plane with the given normal."""
    v = np.asarray(v, dtype=float)
    n = unit(normal, 'plane normal')
    return v - (v @ n) * n


def solve_planes(normals, offsets):
    """Intersection point of three planes ``normals @ x = offsets``."""
    normals = np.asarray(normals, dtype=float)
    offsets = np.asarray(offsets, dtype=float)
    if abs(np.linalg.det(normals)) < EPS:
        raise ValueError('planes do not intersect in one point')
    return np.linalg.solve(normals, offsets)


def deviation(fitted, predicted, axes):
    """``fitted - predicted`` in world mm: its norm, the vector and its component on each named axis.

    The report form of the CLI and Blender: {'norm', 'world', 'axes': {name: mm}}.
    """
    vector = np.asarray(fitted, dtype=np.float64) - np.asarray(predicted, dtype=np.float64)
    return dict(norm=float(np.linalg.norm(vector)), world=vector.tolist(),
                axes={name: float(vector @ np.asarray(axis, dtype=np.float64)) for name, axis in axes.items()})
