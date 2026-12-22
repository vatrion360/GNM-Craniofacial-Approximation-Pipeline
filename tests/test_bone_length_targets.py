"""Craniometric distances: a row that is not filled in yet, and a skin distance no longer than the bone."""
import pytest

from cranio import workflow
from cranio.craniometry import BONE_LENGTH_OFFSET, BONE_LENGTH_TARGET, bone_length_targets
from cranio.workflow_ro import _ro
from conftest import ready_state_data
from tests.test_chords import donor_row, reviewed_case

BREADTH = (BONE_LENGTH_TARGET, 'eu-eu · 120.00 = 120.00 mm')
FREE = (BONE_LENGTH_OFFSET, 'eu_R – eu_L · 100.00 = 100.00 mm')


def bound(target_mm, **changes):
    """One reviewed eu-eu binding; eu_R and eu_L lie 120 mm apart on the bone."""
    doc, _, _ = reviewed_case()
    doc['bindings'][0].update(target_mm=target_mm, **changes)
    return doc


def free(*codes, **changes):
    """One free distance of 100 mm between these bone points, and no binding."""
    row = donor_row(name=' – '.join(codes), endpoints=[dict(code=code) for code in codes], **changes)
    return dict(bound(130., enabled=False), donor_distances=[row])


@pytest.mark.parametrize('target_mm, compared', [
    (120., '120.00 = 120.00'), (120.5, '120.50 > 120.00'), (119.4, '119.40 < 120.00'), (95., '95.00 < 120.00'),
    (120.6, None), (123., None)])
def test_a_predicted_breadth_without_room_for_tissue(target_mm, compared):
    """The skin at the bone, within 0.5 mm, or inside it; the detail shows the skin and the bone."""
    expected = [] if compared is None else [(BONE_LENGTH_TARGET, f'eu-eu · {compared} mm')]
    assert bone_length_targets(bound(target_mm)) == expected


@pytest.mark.parametrize('excess_mm, named', [(0., True), (.5, True), (-.5, True), (-.6, False), (-12., False), (3., False)])
def test_the_eye_corners_can_lie_inside_the_orbital_rims(excess_mm, named):
    """The GNM vertex of Ectoconchion is the outer corner of the eye, so there only the bone length itself is named."""
    doc = bound(120. + excess_mm, measurement='ec-ec')
    for point in doc['points']:
        point['code'] = 'ec' + point['code'][2:]
    assert [name.split(' ')[0] for _, name in bone_length_targets(doc)] == ['ec-ec'] * named
    assert len(bone_length_targets(free('ec_R', 'ec_L', offset_mm=excess_mm))) == named


def test_only_enabled_and_valid_predictions_are_judged():
    assert bone_length_targets(bound(120., enabled=False)) == []
    assert bone_length_targets(bound(0.)) == []                         # the fit names the missing target itself
    assert bone_length_targets(bound(120., target_mode='skin_markers')) == []       # refused by the fit
    doc = bound(120.)
    doc['points'].pop()                                                 # the bone length is unknown
    assert bone_length_targets(doc) == []


@pytest.mark.parametrize('doc, expected', [
    (free('eu_R', 'eu_L', offset_mm=0.), [FREE]), (free('eu_R', 'eu_L', offset_mm=3.), []),
    (free('eu_R', 'eu_L', offset_mm=.4), [(BONE_LENGTH_OFFSET, 'eu_R – eu_L · 100.40 > 100.00 mm')]),
    (free('eu_L', 'eu_R', offset_mm=-3.), [(BONE_LENGTH_OFFSET, 'eu_L – eu_R · 97.00 < 100.00 mm')]),
    (free('n', 'ns', offset_mm=0.), []), (free('eu_R', 'zy_L', offset_mm=0.), []), (free(offset_mm=0.), []),
    (free('eu_R', 'eu_L', offset_mm=0., issue='eu_L: place and confirm the observed bone point', bone_mm=None), []),
    (free('eu_R', 'eu_L', offset_mm=0., bone_mm=None), [])],
    ids=['zero', 'adjusted', 'rounded', 'inside', 'midline', 'two-points', 'no-endpoints', 'issue', 'not-measured'])
def test_a_free_distance_whose_adjustment_leaves_no_room(doc, expected):
    assert bone_length_targets(doc) == expected


def test_across_the_tissue_the_skin_can_measure_as_much_as_the_bone():
    doc = bound(50., measurement='n-ns')
    doc['points'] += [dict(doc['points'][0], code=code, xyz_mm=xyz) for code, xyz in
                      (('n', [0., 0., 0.]), ('ns', [0., -50., 0.]))]
    assert bone_length_targets(doc) == []


def test_the_step_warns_and_never_blocks():
    state = ready_state_data()
    doc = free('eu_R', 'eu_L', offset_mm=0.)
    doc['bindings'][0].update(enabled=True, target_mm=120.)
    state['skull']['craniometry'] = doc
    issues = list(workflow.craniometry_checks(state))
    assert [(issue.message, issue.detail) for issue in issues] == [BREADTH, FREE]
    assert all(issue.warning and issue.message in _ro for issue in issues)


def test_an_unfinished_row_blocks_the_step_and_changes_the_inputs():
    state = ready_state_data()
    before = workflow.input_digest(state)
    state['skull']['craniometry_problem'] = 'zy-zy: document marker_a'
    issue, = workflow.craniometry_checks(state)
    assert (issue.message, issue.detail, issue.warning) == (
        workflow.CRANIOMETRY_INCOMPLETE, 'zy-zy: document marker_a', False)
    assert workflow.input_digest(state) != before           # an older diagnosis no longer reads as current
    assert workflow.CRANIOMETRY_INCOMPLETE in _ro
