"""Used markers that nearly coincide are a Marker checks warning, never a blocker."""
from itertools import combinations
import os
from pathlib import Path

import numpy as np
import pytest

from cranio import workflow
from cranio.catalog import BY_ID, MARKERS
from conftest import ready_state_data


def _warnings(state):
    return {i.label: i.message for i in workflow.review_checks(state) if i.warning}


def test_bone_points_closer_than_the_limit_warn_both_markers():
    state = ready_state_data()
    for n, row in enumerate(state['markers'].values()):
        row['bone'] = [20. * n, 0., 0.]                     # far apart
    state['markers']['Pogonion']['bone'] = [0., 0., 50.]
    state['markers']['Gnathion']['bone'] = [0., 3.6, 50.]    # the manual case: 3.6 mm
    assert _warnings(state) == {'Gnathion': workflow.NEAR_BONE, 'Pogonion': workflow.NEAR_BONE}
    workflow.require_ready(state, through='marker_checks')   # a warning never blocks
    state['markers']['Gnathion']['bone'] = [0., workflow.NEAR_BONE_MM, 50.]
    assert _warnings(state) == {}


def test_an_excluded_marker_does_not_count():
    state = ready_state_data()
    for n, row in enumerate(state['markers'].values()):
        row['bone'] = [20. * n, 0., 0.]
    state['markers']['Gnathion']['bone'] = list(state['markers']['Pogonion']['bone'])
    state['markers']['Gnathion'].update(included=False, exclusion='Same point as Pogonion')
    assert 'Pogonion' not in _warnings(state)


def test_catalog_pairs_on_the_same_gnm_point_warn_while_their_vertices_are_the_catalog_ones():
    state = ready_state_data()
    for row in state['markers'].values():
        row['vertex'] = None
    for label in ('Acanthion', 'Nasospinale'):
        state['markers'][label]['vertex'] = BY_ID[label].gnm_vertex
    assert _warnings(state) == {'Acanthion': workflow.NEAR_GNM, 'Nasospinale': workflow.NEAR_GNM}
    state['markers']['Nasospinale']['vertex'] = 123          # a reviewed correspondence elsewhere
    assert _warnings(state) == {}


@pytest.mark.skipif(not os.environ.get('GNM_MODEL_PATH'), reason='Set GNM_MODEL_PATH to the official GNM v3 asset')
def test_gnm_near_pairs_match_the_official_mean_face():
    asset = np.load(Path(os.environ['GNM_MODEL_PATH']))
    mean = np.asarray(asset['template_vertex_positions'], dtype=float)
    mean = mean * 1000. if np.ptp(mean, axis=0).max() < 5 else mean      # metres in the asset
    rows = [(lm.id, lm.gnm_vertex) for lm in MARKERS if lm.gnm_vertex is not None]
    near = {tuple(sorted((a, b))) for (a, va), (b, vb) in combinations(rows, 2)
            if np.linalg.norm(mean[va] - mean[vb]) < workflow.NEAR_GNM_MM}
    assert near == {tuple(sorted(pair)) for pair in workflow.GNM_NEAR_PAIRS}
