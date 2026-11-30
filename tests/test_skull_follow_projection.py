import numpy as np
import pytest

from cranio.skull_follow.mesh import BoneMesh
from cranio.skull_follow.nearest import ClosestPointIndex
from cranio.skull_follow.projection import (
    C2_TOLERANCE_MM, _clearance, c2_count, skin_ids, step3_projection)
from tests.skull_follow_synthetic import BONE_R, FACE_R, bone_mesh, setup


def test_no_skin_left_inside_bone():
    model, _, index, field, obs = setup()
    res = step3_projection(model, model.mu, index, field, {o.vertex for o in obs})
    assert res.c2_before > 0 and res.c2_after == 0 and res.moved_count > 0
    assert res.conflicts == () and res.open_boundary_skipped == 0
    after = index.query(res.vertices[skin_ids(model)]).signed_mm
    assert after.min() >= -C2_TOLERANCE_MM


def _dmin(model, index, field, vertices, v):
    ids = np.array([v])
    return float(_clearance(model, ids, index.query(vertices[ids]), field)[0])


def test_field_vertices_reach_delta_min():
    model, _, index, field, obs = setup()               # d about 5, sigma a little above 1
    res = step3_projection(model, model.mu, index, field, {o.vertex for o in obs})
    xpole = int(np.argmax(model.mu[:, 0]))
    want = _dmin(model, index, field, model.mu, xpole)
    assert 2.5 < want < 3.0
    assert index.query(res.vertices[[xpole]]).signed_mm[0] == pytest.approx(want, abs=1e-6)


def test_marker_vertices_stay_fixed_and_conflicts_are_reported():
    model, _, index, field, obs = setup()
    xpole = int(np.argmax(model.mu[:, 0]))              # 3 mm inside the bone
    res = step3_projection(model, model.mu, index, field, {o.vertex for o in obs} | {xpole})
    assert np.array_equal(res.vertices[xpole], model.mu[xpole])
    assert [c['vertex'] for c in res.conflicts] == [xpole]
    assert res.conflicts[0]['signed_mm'] < 0
    assert res.conflicts[0]['delta_min_mm'] == pytest.approx(_dmin(model, index, field, model.mu, xpole))
    assert res.c2_after == 1                             # the marker itself, reported


def test_open_boundary_vertices_are_not_projected():
    model, bone, _, field, obs = setup()
    centre = bone.vertices[bone.triangles].mean(axis=1)
    keep = centre[:, 0] < .97 * centre[:, 0].max()       # cut a hole around the +x pole
    holed = ClosestPointIndex(BoneMesh(bone.vertices, bone.triangles[keep]))
    xpole = int(np.argmax(model.mu[:, 0]))
    res = step3_projection(model, model.mu, holed, field, {o.vertex for o in obs})
    assert res.open_boundary_skipped >= 1
    assert np.array_equal(res.vertices[xpole], model.mu[xpole])


def test_unzoned_skin_projects_to_zero_clearance_only():
    model, _, _, field, obs = setup()
    index = ClosestPointIndex(bone_mesh((BONE_R, 88.0, BONE_R)))   # bone pushes out along y
    res = step3_projection(model, model.mu, index, field, {o.vertex for o in obs})
    ypos, yneg = int(np.argmax(model.mu[:, 1])), int(np.argmin(model.mu[:, 1]))
    s = index.query(res.vertices[[ypos, yneg]]).signed_mm
    assert s[0] == pytest.approx(_dmin(model, index, field, model.mu, ypos), abs=1e-6)  # zoned
    assert -C2_TOLERANCE_MM <= s[1] <= .5                 # unzoned cap: only out of the bone
    assert res.c2_after == 0


def test_projection_is_deterministic_and_leaves_clear_skin_alone():
    model, _, index, field, obs = setup()
    a = step3_projection(model, model.mu, index, field, {o.vertex for o in obs})
    b = step3_projection(model, model.mu, index, field, {o.vertex for o in obs})
    assert np.array_equal(a.vertices, b.vertices)
    ids = skin_ids(model)
    near = index.query(model.mu[ids])
    clear = ids[np.argmax(near.signed_mm - _clearance(model, ids, near, field))]
    assert np.array_equal(a.vertices[clear], model.mu[clear])
    assert c2_count(model, model.mu, index) == a.c2_before
    assert FACE_R - BONE_R == 5.0
