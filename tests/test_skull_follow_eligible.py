import numpy as np
import pytest

from cranio.backend.base import FaceModelData
from cranio.skull_follow.depth_field import DepthField, FieldMarker, face_zones, zone_neighbours
from cranio.skull_follow.eligible import (
    COVERAGE_MARGIN_MM, eligible_field_vertices, sample_vertices)
from cranio.skull_follow.mesh import BoneMesh
from cranio.skull_follow.nearest import ClosestPointIndex


def box(lo, hi):
    """Closed axis-aligned box with outward normals."""
    v = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tris = []
    for a, b, c, d in quads:
        tris += [[a, c, b], [a, d, c]]
    return BoneMesh(v, np.array(tris))


DEPTH = 5.0
# vertex: (z above the bone top at z=0, groups)
LAYOUT = [
    (5.0, ['skin_exterior', 'forehead_region']),                    # 0 eligible
    (DEPTH + 11.5, ['skin_exterior', 'forehead_region']),           # 1 eligible, just covered
    (DEPTH + 12.5, ['skin_exterior', 'forehead_region']),           # 2 too far from bone
    (5.0, ['skin_exterior', 'forehead_region', 'upper_lip']),       # 3 excluded group
    (5.0, ['skin_exterior']),                                       # 4 unzoned
    (5.0, ['skin_exterior', 'forehead_region']),                    # 5 marker vertex
    (5.0, ['forehead_region']),                                     # 6 not skin_exterior
    (5.0, ['skin_exterior', 'forehead_region']),                    # 7 eye vertex
    (-2.0, ['skin_exterior', 'forehead_region']),                   # 8 inside bone: eligible
    (5.0, ['skin_exterior', 'forehead_region', 'ears']),            # 9 excluded group
]
NAMES = ['skin_exterior', 'forehead_region', 'upper_lip', 'ears']


def _setup():
    n = len(LAYOUT)
    groups = np.zeros((len(NAMES), n))
    mu = np.zeros((n, 3))
    for i, (z, gs) in enumerate(LAYOUT):
        mu[i] = (i * 3.0 - 10.0, 0.0, z)
        for g in gs:
            groups[NAMES.index(g), i] = 1
    tris = np.array([[i, i + 1, i + 2] for i in range(n - 2)])
    model = FaceModelData(mu=mu, basis=np.zeros((1, n, 3)), triangles=tris, mirror_indices=np.arange(n),
                          vertex_groups=groups, vertex_group_names=NAMES)
    zones = face_zones(model)
    field = DepthField([FieldMarker('M', 5, (0.0, 0.0, 0.0), DEPTH, 1.0, 'FULL')], zones,
                       zone_neighbours(model, zones), 500.0)
    index = ClosestPointIndex(box((-100, -100, -100), (100, 100, 0)))
    return model, field, index


def test_excluded_groups_and_unzoned_skin_are_not_eligible():
    model, field, index = _setup()
    e = eligible_field_vertices(model, model.mu, index, field, taken_vertices={5, 7})
    assert e.vertex_ids.tolist() == [0, 1, 8]
    assert e.bone[0] == pytest.approx([-10.0, 0.0, 0.0])
    assert e.signed_mm.tolist() == pytest.approx([5.0, DEPTH + 11.5, -2.0])
    assert e.field_value.depth_mm.tolist() == pytest.approx([DEPTH] * 3)
    assert e.normal[0] == pytest.approx([0, 0, 1])


def test_coverage_rule_drops_far_vertices():
    model, field, index = _setup()
    e = eligible_field_vertices(model, model.mu, index, field, taken_vertices=set())
    assert 1 in e.vertex_ids and 2 not in e.vertex_ids
    assert COVERAGE_MARGIN_MM == 12.0


def test_marker_and_eye_vertices_are_not_eligible():
    model, field, index = _setup()
    free = eligible_field_vertices(model, model.mu, index, field, taken_vertices=set())
    assert {5, 7} <= set(free.vertex_ids.tolist())
    taken = eligible_field_vertices(model, model.mu, index, field, taken_vertices={5, 7})
    assert not {5, 7} & set(taken.vertex_ids.tolist())


def test_open_boundary_closest_points_are_not_eligible():
    model, field, _ = _setup()
    sheet = BoneMesh(np.array([[-100, -100, 0], [100, -100, 0], [-100, 100, 0.0]]), np.array([[0, 1, 2]]))
    model.mu[0] = (-10.0, -103.0, 5.0)           # closest bone point on the sheet edge y = -100
    e = eligible_field_vertices(model, model.mu, ClosestPointIndex(sheet), field, taken_vertices={5, 7})
    assert 0 not in e.vertex_ids and 1 in e.vertex_ids


def test_sample_is_deterministic_and_sorted():
    ids = np.array([9, 3, 7, 1, 5, 11, 13, 15, 17, 19])
    s = sample_vertices(ids, 4)
    assert s.tolist() == [1, 5, 11, 15]
    assert np.array_equal(s, sample_vertices(ids[::-1], 4))
    assert sample_vertices(ids, 50).tolist() == sorted(ids.tolist())
    for bad in (0, -1, 2.5, True):
        with pytest.raises(ValueError):
            sample_vertices(ids, bad)
