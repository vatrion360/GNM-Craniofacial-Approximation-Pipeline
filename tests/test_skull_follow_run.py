import json

import numpy as np
import pytest

from cranio.skull_follow.run import (
    SkullFollowSettings, flagged_after, json_safe, marker_z, skull_follow_fit)
from cranio.solver import Prior, solve
from tests.skull_follow_synthetic import setup

REPORT_KEYS = {'radius_mm', 'field_marker_count', 'eligible_count', 'field_sample', 'passes',
               'step2', 'step3', 'c1_after', 'out_of_model'}


def _inputs():
    model, bone, index, field, obs = setup()
    records = {m.label: {'use_for_fit': True, 'bone_status': 'observed',
                         'tissue_depth_mm': m.depth_mm, 'bone_xyz_mm': list(m.bone_xyz)}
               for m in field.markers}
    return model, bone, obs, records


def test_run_end_to_end_synthetic():
    model, bone, obs, records = _inputs()
    res = skull_follow_fit(model, obs, (), Prior(), bone, records, {}, SkullFollowSettings(500.0, 40))
    r = res.report
    assert REPORT_KEYS <= set(r)
    assert r['field_marker_count'] == len(obs) and r['passes'] == 3
    assert r['step3']['c2_before'] >= 0 and r['step3']['c2_after'] == 0
    assert set(r['step2']) == {'applied', 'reason', 'scale', 'rms_z', 'point_count', 'marker_residuals',
                               'markers_without_normal'}
    assert {'max_mm', 'mean_mm', 'percent_vertices_over_sigma', 'per_zone'} <= set(r['out_of_model'])
    assert [row['label'] for row in r['c1_after']] == sorted((o.label for o in obs),
                                                             key=lambda s: int(s[1:]))
    assert np.allclose(res.final_vertices - res.statistical.vertices, res.correction)
    json.dumps(json_safe(r), allow_nan=False)


def test_live_runs_step1_only():
    model, bone, obs, records = _inputs()
    res = skull_follow_fit(model, obs, (), Prior(), bone, records, {},
                           SkullFollowSettings.for_preview(500.0))
    assert res.report['step2'] is None and res.report['step3'] is None and res.report['passes'] == 1
    assert np.array_equal(res.final_vertices, res.statistical.vertices)
    assert not res.correction.any()


def test_run_is_bitwise_deterministic():
    model, bone, obs, records = _inputs()
    s = SkullFollowSettings(500.0, 40)
    a = skull_follow_fit(model, obs, (), Prior(), bone, records, {}, s)
    b = skull_follow_fit(model, obs[::-1], (), Prior(), bone, records, {}, s)
    assert np.array_equal(a.final_vertices, b.final_vertices)
    assert np.array_equal(a.statistical.vertices, b.statistical.vertices)


def test_marker_z_matches_the_solver_on_its_own_face():
    model, _, obs, _ = _inputs()
    sol = solve(model, obs)
    mine = {row['label']: row['z'] for row in marker_z(sol.vertices, obs)}
    for m in sol.markers:
        assert mine[m.label] == pytest.approx(m.z, abs=1e-9)


def test_flagged_after_reads_c1_after():
    assert flagged_after({'c1_after': [{'label': 'A', 'flagged': True},
                                       {'label': 'B', 'flagged': False}]}) == ['A']
    assert flagged_after({}) == []


@pytest.mark.parametrize('bad', [{'radius_mm': 0.0}, {'radius_mm': 5.0, 'field_sample': 0},
                                 {'radius_mm': 5.0, 'field_sample': 2.5}])
def test_settings_are_validated(bad):
    with pytest.raises(ValueError):
        SkullFollowSettings(**bad)


def test_depth_mismatch_marker_feeds_neither_field_nor_correction(monkeypatch):
    from dataclasses import replace
    from cranio.skull_follow import run as run_module
    model, bone, obs, records = _inputs()
    odd = obs[0].label
    records[odd] = dict(records[odd], tissue_depth_mm=records[odd]['tissue_depth_mm'] + 8.0)
    seen = {}
    real = run_module.step2_correction

    def spy(model, x, field_points, markers, eligible):
        seen['labels'] = [o.label for o in markers]
        return real(model, x, field_points, markers, eligible)
    monkeypatch.setattr(run_module, 'step2_correction', spy)
    res = skull_follow_fit(model, obs, (), Prior(), bone, records, {}, SkullFollowSettings(500.0, 40))
    r = res.report
    assert [row['label'] for row in r['depth_mismatch']] == [odd]
    assert odd not in r['field_markers'] and r['field_marker_count'] == len(obs) - 1
    assert odd not in seen['labels'] and len(seen['labels']) == len(obs) - 1
    assert odd in {m.label for m in res.statistical.markers}          # still in the fit
    clean = skull_follow_fit(model, obs, (), Prior(), bone, _inputs()[3], {}, SkullFollowSettings(500.0, 40))
    assert clean.report['depth_mismatch'] == []
