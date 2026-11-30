"""Synthetic face model and bone shared by the skull-follow tests (no GNM asset needed).

The face is a sphere of radius FACE_R (icosphere, subdivision 2); every vertex is
skin_exterior and in one face zone, except a small cap around -y that is unzoned.
The bone is an ellipsoid (closed icosphere, subdivision 3) elongated along x, so the
mean face sinks into the bone at the +-x poles while it sits FACE_R - BONE_R above it
at the +z pole, where the markers are.
"""
import numpy as np

from cranio.backend.base import FaceModelData
from cranio.skull_follow.depth_field import DepthField, FieldMarker, face_zones, zone_neighbours
from cranio.skull_follow.mesh import BoneMesh
from cranio.skull_follow.nearest import ClosestPointIndex
from cranio.solver import Observation

FACE_R = 85.0
BONE_R = 80.0
BONE_X = 88.0           # bone half-axis along x: the face (85) is 3 mm inside it there
GROUPS = ['skin_exterior', 'forehead_region', 'upper_lip']


def icosphere(subdivisions):
    t = (1 + 5 ** .5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
         (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
         (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
         (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(subdivisions):
        cache, nf = {}, []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                m = v[a] + v[b]
                v.append(m / np.linalg.norm(m))
                cache[key] = len(v) - 1
            return cache[key]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return np.array(v), np.array(f, dtype=np.int64)


def face_model(subdivisions=2):
    unit, tris = icosphere(subdivisions)
    n = len(unit)
    mu = unit * FACE_R
    x, y, z = unit.T
    # Smooth radial modes, about 2 mm per unit coefficient.
    modes = [np.ones(n), x, y, z, x * x - .5 * (y * y + z * z), x * z, y * z]
    basis = np.stack([2.0 * m[:, None] * unit for m in modes])
    groups = np.zeros((len(GROUPS), n))
    groups[0] = 1
    groups[1] = y > -.9            # a small unzoned cap around -y
    return FaceModelData(mu=mu, basis=basis, triangles=tris, mirror_indices=np.arange(n),
                         vertex_groups=groups, vertex_group_names=list(GROUPS))


def bone_mesh(radii=(BONE_X, BONE_R, BONE_R)):
    unit, tris = icosphere(3)
    return BoneMesh(unit * np.asarray(radii, float), tris)


def marker_vertices(model, count=6):
    """The vertices nearest the +z pole: non-collinear, away from the +-x poles."""
    unit = model.mu / FACE_R
    order = np.argsort(-unit[:, 2], kind='stable')
    return [int(v) for v in order[:count]]


def setup(radius_mm=500.0, sigma=1.0):
    """(model, bone, index, field, marker observations) with the markers on the mean face."""
    model = face_model()
    bone = bone_mesh()
    index = ClosestPointIndex(bone)
    ids = marker_vertices(model)
    near = index.query(model.mu[ids])
    observations, markers = [], []
    for v, s, nrm in zip(ids, near.closest, near.normal):
        target = model.mu[v]
        depth = float(np.linalg.norm(target - s))
        observations.append(Observation(label=f'M{v}', vertex=v, target=tuple(target), sigma_n=sigma,
                                        sigma_t=sigma, constraint='FULL', normal=tuple(nrm)))
        markers.append(FieldMarker(f'M{v}', v, tuple(s), depth, sigma, 'FULL'))
    zones = face_zones(model)
    field = DepthField(markers, zones, zone_neighbours(model, zones), radius_mm)
    return model, bone, index, field, observations


def inside_count(index, vertices, ids, tolerance=0.05):
    r = index.query(np.asarray(vertices)[ids])
    return int((r.signed_mm < -tolerance).sum())
