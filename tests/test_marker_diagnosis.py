from dataclasses import replace

import numpy as np
import pytest

from cranio.marker_diagnosis import diagnose, text_lines
from cranio.solver import solve
from tests.skull_follow_synthetic import face_model, marker_vertices
from cranio.solver import Observation


def _case():
    """Markers on the mean sphere face; one moved along the surface, one moved outward."""
    model = face_model(3)
    ids = marker_vertices(model, 8)
    unit = model.mu / np.linalg.norm(model.mu, axis=1, keepdims=True)
    obs = []
    for v in ids:
        n = unit[v]
        obs.append(Observation(label=f'M{v}', vertex=int(v), target=tuple(model.mu[v]), sigma_n=.5, sigma_t=.5,
                               constraint='FULL', normal=tuple(n)))
    # 'Slid': its label maps to a vertex ~2 rings away from where its target sits on the surface.
    slid_vertex = int(ids[3])
    other = int(np.argsort(np.linalg.norm(model.mu - model.mu[slid_vertex], axis=1))[12])
    obs[3] = replace(obs[3], label='Slid', target=tuple(model.mu[other]))
    # 'High': its target is 9 mm out along its normal.
    obs[5] = replace(obs[5], label='High', target=tuple(model.mu[ids[5]] + 9.0 * unit[ids[5]]))
    sol = solve(model, obs)
    return model, obs, sol, other


def test_split_and_proposals():
    model, obs, sol, other = _case()
    report = diagnose(model, sol.vertices, obs, sol.markers, labels=['Slid', 'High'])
    rows = {r['label']: r for r in report['rows']}
    assert rows['Slid']['dominant'] == 'tangential' and 'correspondence' in rows['Slid']['hint']
    p = rows['Slid']['proposal']
    assert p is not None and p['target_distance_mm'] < p['current_target_distance_mm']
    assert p['vertex'] not in {o.vertex for o in obs if o.label != 'Slid'}
    assert rows['High']['dominant'] == 'normal' and rows['High']['proposal'] is None
    assert 'outside the fitted skin' in rows['High']['hint']
    assert report['counts']['tangential'] == 1 and report['counts']['normal'] == 1 and report['proposals'] == 1
    assert any('Slid' in line and 'proposal vertex' in line for line in text_lines(report))


def test_defaults_to_flagged_markers_and_is_deterministic():
    model, obs, sol, _ = _case()
    a = diagnose(model, sol.vertices, obs, sol.markers)
    assert {r['label'] for r in a['rows']} == set(sol.flagged)
    b = diagnose(model, sol.vertices, obs[::-1], list(sol.markers)[::-1])
    assert a == b


def test_no_proposal_onto_a_taken_vertex():
    model, obs, sol, other = _case()
    # Put another marker on the vertex the slid target sits on: the proposal must avoid it.
    obs2 = [replace(o, vertex=other) if o.label == obs[0].label else o for o in obs]
    sol2 = solve(model, obs2)
    rows = {r['label']: r for r in diagnose(model, sol2.vertices, obs2, sol2.markers, labels=['Slid'])['rows']}
    p = rows['Slid']['proposal']
    assert p is None or p['vertex'] != other


def test_a_proposal_must_gain_at_least_the_marker_sigma():
    model, obs, sol, other = _case()
    wide = [replace(o, sigma_t=50.0, sigma_n=50.0) if o.label == 'Slid' else o for o in obs]
    rows = {r['label']: r for r in diagnose(model, sol.vertices, wide, sol.markers, labels=['Slid'])['rows']}
    assert rows['Slid']['proposal'] is None and rows['Slid']['proposal_min_gain_mm'] == 50.0
