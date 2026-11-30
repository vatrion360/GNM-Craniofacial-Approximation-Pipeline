import numpy as np
import pytest

from cranio.skull_follow.eligible import candidate_vertices, eligible_field_vertices, sample_vertices
from cranio.skull_follow.observations import (
    CORRESPONDENCE_PASSES, FIELD_LABEL, field_weights, fit_step1, step1_observations)
from cranio.solver import Prior, solve, validate_observations
from tests.skull_follow_synthetic import inside_count, setup


def _rows(sample_size=40):
    model, _, index, field, obs = setup()
    sol = solve(model, obs)
    taken = {o.vertex for o in obs}
    elig = eligible_field_vertices(model, sol.vertices, index, field, taken)
    sample = sample_vertices(elig.vertex_ids, sample_size)
    return model, obs, elig, sample, step1_observations(elig, sample)


def test_field_weights_rule():
    assert field_weights([0, 0, 1, 2, 2, 2]).tolist() == pytest.approx([.5, .5, 1, 1 / 3, 1 / 3, 1 / 3])
    with pytest.raises(ValueError):
        field_weights([0, -1])


def test_field_weight_never_exceeds_one_observation_per_marker():
    _, _, elig, _, rows = _rows()
    assert rows
    dom = {FIELD_LABEL.format(vertex=int(v)): int(k)
           for v, k in zip(elig.vertex_ids, elig.field_value.dominant)}
    total = {}
    for r in rows:
        total[dom[r.label]] = total.get(dom[r.label], 0.0) + r.weight
    assert max(total.values()) <= 1.0 + 1e-12
    assert all(0 < r.weight <= 1 for r in rows)


def test_rows_follow_the_sample_and_delta_min():
    _, _, elig, sample, rows = _rows()
    by_vertex = {r.vertex: r for r in rows}
    fv = elig.field_value
    for i, v in enumerate(elig.vertex_ids):
        r = by_vertex[int(v)]
        lift = np.dot(np.asarray(r.target) - elig.bone[i], r.normal)
        if v in sample:
            assert r.constraint == 'NORMAL' and lift == pytest.approx(fv.depth_mm[i])
        else:
            assert r.constraint == 'MINIMUM'
            assert lift == pytest.approx(max(0.0, fv.depth_mm[i] - 2 * fv.sigma_mm[i]))
        assert r.sigma_n == fv.sigma_mm[i] and r.sigma_t is None


def test_field_rows_never_reuse_marker_vertices():
    _, obs, _, _, rows = _rows()
    validate_observations(obs + rows)        # one observation per vertex


def _target_gap(result_vertices, rows):
    gaps = [abs(np.dot(result_vertices[r.vertex] - np.asarray(r.target), r.normal))
            for r in rows if r.constraint == 'NORMAL']
    return float(np.mean(gaps))


def test_step1_moves_skin_toward_field_targets():
    model, _, index, field, obs = setup()
    res = fit_step1(model, obs, (), Prior(), index, field, set(), sample_size=60)
    assert res.passes == CORRESPONDENCE_PASSES
    rows = res.field_observations
    assert _target_gap(res.solution.vertices, rows) < .5 * _target_gap(res.marker_only.vertices, rows)


def test_minimum_rows_pull_skin_out_of_bone():
    model, _, index, field, obs = setup()
    skin = candidate_vertices(model, set())
    res = fit_step1(model, obs, (), Prior(), index, field, set(), sample_size=10)
    before = inside_count(index, res.marker_only.vertices, skin)
    after = inside_count(index, res.solution.vertices, skin)
    assert before > 0 and after < before


def test_solution_reports_markers_only():
    model, _, index, field, obs = setup()
    res = fit_step1(model, obs, (), Prior(), index, field, set(), sample_size=20)
    labels = {m.label for m in res.solution.markers}
    assert labels == {o.label for o in obs}
    assert {m.label for m in res.field_results} == {r.label for r in res.field_observations}
    assert not any(label.startswith('SkullFollow_') for label in res.solution.minimum_active)


def test_live_searches_only_the_sample_and_adds_no_minimum_rows():
    model, _, index, field, obs = setup()
    res = fit_step1(model, obs, (), Prior(), index, field, set(), sample_size=15, passes=1, live=True)
    assert res.passes == 1
    assert 0 < len(res.field_observations) <= 15
    assert {r.constraint for r in res.field_observations} == {'NORMAL'}


def test_step1_is_bitwise_deterministic():
    model, _, index, field, obs = setup()
    a = fit_step1(model, obs, (), Prior(), index, field, set(), sample_size=30)
    b = fit_step1(model, obs[::-1], (), Prior(), index, field, set(), sample_size=30)
    assert np.array_equal(a.solution.vertices, b.solution.vertices)
    assert [r.label for r in a.field_observations] == [r.label for r in b.field_observations]
