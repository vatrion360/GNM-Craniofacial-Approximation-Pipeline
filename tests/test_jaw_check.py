"""An open mandible is named once, before the fit: one rule and one frozen table for the CLI and Blender."""
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest

from cranio import workflow
from cranio.catalog import BY_ID
from cranio.checks import (JAW_OPEN, JAW_PAIRS, REFERENCE_DISTANCES_MM, open_jaw_pairs, pairs_text,
                           placement_warnings)
from cranio.landmarks import CONSISTENCY_PAIRS, MANDIBULAR_LANDMARKS, PLACEMENT_HINTS
from cranio.report import offline_summary
from cranio.workflow_ro import _ro
from conftest import placed_row, ready_state_data

OPEN = [('Prosthion', 'Pogonion'), ('Prosthion', 'Infradentale')]
CRANIAL = [p for p in CONSISTENCY_PAIRS
           if p[0].rsplit('_', 1)[0] == p[1].rsplit('_', 1)[0] and p[0] not in MANDIBULAR_LANDMARKS]
OPENED = (1.47, 1.19, 1.14, 2.69)       # the pair ratios of a mandible open by about 8 degrees
# A chin vertex, 39.7 mm from Prosthion on the mean face; the catalog's for Infradentale lies at 13.2 mm. Judged
# with it, the longest pair of OPENED would read as short and the rule would stay silent.
OTHER_VERTEX = 12260


def targets(pr_pog, n_pog, n_me, pr_id, cranial=6):
    """Synthetic targets with these ratios to the reference; the cranial pairs sit exactly on it."""
    ref, out = REFERENCE_DISTANCES_MM, {}
    for n, (a, b) in enumerate(CRANIAL[:cranial]):
        out[a], out[b] = [-ref[a, b] / 2, 100. + n, 0.], [ref[a, b] / 2, 100. + n, 0.]
    r1, r2, span = pr_pog * ref['Prosthion', 'Pogonion'], n_pog * ref['Nasion', 'Pogonion'], 70.
    y = (r2**2 - r1**2 + span**2) / (2 * span)      # Pogonion: where the circles of Nasion and Prosthion meet
    out.update(Nasion=[0., 0., 0.], Prosthion=[0., -span, 0.], Pogonion=[0., -y, math.sqrt(r2**2 - y**2)],
               Menton=[0., -n_me * ref['Nasion', 'Menton'], 0.],
               Infradentale=[0., -span - pr_id * ref['Prosthion', 'Infradentale'], 0.])
    return out


@pytest.mark.parametrize('ratios, expected', [
    (OPENED, OPEN), ((1.28, 1.13, 1.10, 2.21), OPEN),                     # open; still open after closing by 4 degrees
    ((1.09, 1.06, 1.04, 1.81), []), ((1., 1., 1., 2.), []),               # closed by 8.2 degrees; one long pair
    ((.6, .6, 1., 1.), []), ((1., 1., 1., 1.), [])])                      # shortened pairs; normal
def test_rule(ratios, expected):
    assert open_jaw_pairs(targets(*ratios)) == expected


def test_the_rule_needs_four_pairs_that_do_not_cross_the_jaw():
    assert open_jaw_pairs(targets(*OPENED, cranial=2)) == []
    assert open_jaw_pairs(targets(*OPENED, cranial=3)) == OPEN            # Pogonion–Menton is the fourth pair


def test_the_rule_ignores_the_scale_of_the_case():
    scaled = {label: [1.3 * c for c in xyz] for label, xyz in targets(*OPENED).items()}
    assert open_jaw_pairs(scaled) == OPEN


def test_without_mandibular_markers_there_is_nothing_to_judge():
    jaw = ('Pogonion', 'Menton', 'Infradentale')
    assert open_jaw_pairs({k: v for k, v in targets(*OPENED).items() if k not in jaw}) == []
    assert open_jaw_pairs({}) == []


def test_the_pairs_that_cross_the_jaw():
    assert set(JAW_PAIRS) == {('Prosthion', 'Pogonion'), ('Nasion', 'Pogonion'), ('Nasion', 'Menton'),
                              ('Prosthion', 'Infradentale')}
    assert list(JAW_PAIRS) == [p for p in CONSISTENCY_PAIRS if p in JAW_PAIRS]
    assert tuple(REFERENCE_DISTANCES_MM) == tuple(CONSISTENCY_PAIRS)
    assert pairs_text(OPEN) == 'Prosthion–Pogonion · Prosthion–Infradentale'


@pytest.mark.skipif(not os.environ.get('GNM_MODEL_PATH'), reason='Set GNM_MODEL_PATH to the official GNM v3 asset')
def test_reference_distances_match_the_official_mean_face():
    asset = np.load(Path(os.environ['GNM_MODEL_PATH']))
    mean = np.asarray(asset['template_vertex_positions'], dtype=float)
    mean = mean * 1000. if np.ptp(mean, axis=0).max() < 5 else mean      # metres in the asset
    skin = {label: mean[BY_ID[label].gnm_vertex] for pair in CONSISTENCY_PAIRS for label in pair}
    assert REFERENCE_DISTANCES_MM == {(a, b): round(float(np.linalg.norm(skin[a] - skin[b])), 2)
                                      for a, b in CONSISTENCY_PAIRS}
    assert open_jaw_pairs(skin) == []


def jaw_state(**pogonion):
    """A ready state whose fitted markers are the synthetic ones of an open mandible."""
    state = ready_state_data()
    for label, (x, y, z) in targets(*OPENED).items():
        state['markers'][label].update(target=[x, y, z], bone=[x, y, z - 2.], normal=[0., 0., 1.], weight=1.)
    state['markers']['Pogonion'].update(pogonion)
    return state


def jaw_issues(state):
    return [issue for issue in workflow.review_checks(state) if issue.message == JAW_OPEN]


def test_the_marker_checks_warn_once_and_never_block():
    state = jaw_state()
    assert jaw_issues(state) == [workflow.Issue(JAW_OPEN, warning=True, step='skull', detail=pairs_text(OPEN))]
    workflow.require_ready(state, through='marker_checks')
    assert JAW_OPEN in _ro


def test_the_verdict_uses_the_catalog_vertices_not_the_ones_of_the_case():
    state = jaw_state()
    state['markers']['Infradentale']['vertex'] = OTHER_VERTEX
    assert [issue.detail for issue in jaw_issues(state)] == [pairs_text(OPEN)]


@pytest.mark.parametrize('change', [dict(included=False, exclusion='Fixture'), dict(sigma_n=None), dict(depth=None)])
def test_only_markers_the_fit_uses_count(change):
    assert jaw_issues(jaw_state(**change)) == []


def test_the_marker_checks_need_no_gnm_head():
    state = jaw_state()
    state['donor_verified'] = False
    for row in state['markers'].values():
        row['vertex'] = None
    assert [issue.detail for issue in jaw_issues(state)] == [pairs_text(OPEN)]


@pytest.mark.parametrize('change', [dict(target=None), dict(bone=None), dict(normal=[0., 0., 0.]), dict(normal=None),
                                    dict(sigma_n=0.), dict(sigma_t=0.), dict(constraint='NORMAL', normal=None, bone=None)])
def test_a_half_entered_marker_never_breaks_the_panel(change):
    list(workflow.review_checks(jaw_state(**change)))


SUSPECTED = 'Marker suspected of misplacement: '


def suspected(warnings):
    return [text[len(SUSPECTED):].split('.')[0].split(' (')[0] for text in warnings if text.startswith(SUSPECTED)]


def test_placement_warnings():
    rows = [('Prosthion', 'Pogonion', 52., 35.86, .45, True), ('Prosthion', 'Infradentale', 30.4, 13.21, 1.3, True),
            ('Zygion_Right', 'Zygion_Left', 169.3, 135.4, .25, True), ('Nasion', 'Menton', 89.5, 120.97, -.26, True),
            ('Nasion', 'Rhinion', 29.3, 29.31, 0., False)]
    suspect = {label for a, b, _, _, _, flag in rows if flag for label in (a, b)}
    # An open mandible lengthens its pairs: it explains neither a shortened pair nor one on the cranium.
    first, *rest = placement_warnings(rows, suspect, OPEN)
    assert first == f'{JAW_OPEN} {pairs_text(OPEN)}'
    assert suspected(rest) == ['Menton', 'Nasion', 'Zygion_Left', 'Zygion_Right'] and len(rest) == 4
    # Without the verdict: the texts of 5.3.1, for every suspected marker.
    today = placement_warnings(rows, suspect, [])
    assert suspected(today) == sorted(suspect)
    tail = ' (check in Blender; you can use --exclude or --exclude-outliers)'
    assert today == [f'{SUSPECTED}{label}. Correct position: {PLACEMENT_HINTS[label]}{tail}'
                     for label in sorted(suspect)]
    pair = ('Coronale_Right', 'Coronale_Left')            # catalog markers without a placement hint
    assert placement_warnings([(*pair, 200., 139., .4, True)], set(pair), []) == [
        f'{SUSPECTED}Coronale_Left{tail}', f'{SUSPECTED}Coronale_Right{tail}']
    assert placement_warnings([], set(), []) == []


def _open_mouth_state(backend, change):
    """The catalog markers on the official mean face, the mandibular ones turned open by 8 degrees."""
    from cranio.validation import sha256_file
    from test_guided_solver import GEOMETRY
    mean = backend.load().mu.astype(float)
    left, right = (mean[BY_ID[label].gnm_vertex] for label in ('Porion_Left', 'Porion_Right'))
    (kx, ky, kz), angle = (left - right) / np.linalg.norm(left - right), math.radians(8.)
    cross = np.array([[0., -kz, ky], [kz, 0., -kx], [-ky, kx, 0.]])
    turn = np.eye(3) + math.sin(angle) * cross + (1. - math.cos(angle)) * cross @ cross
    state = ready_state_data()
    state['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=sha256_file(backend.npz_path))
    state['markers'], centre = {}, mean.mean(axis=0)
    for label, vertex in backend.landmark_vertex_map.items():
        skin = mean[vertex]
        if label in MANDIBULAR_LANDMARKS:
            skin = (skin - right) @ turn.T + right
        out = (skin - centre) / np.linalg.norm(skin - centre)
        state['markers'][label] = placed_row(
            int(vertex), weight=1., target=skin.tolist(), bone=(skin - 5. * out).tolist(), depth=5.,
            normal=out.tolist(), bone_status='observed', bone_source_id='vault', placement_sha256=GEOMETRY,
            mapping_receipt='')
    change(state['markers'])
    return state


def _move_zygion(markers):
    row = markers['Zygion_Right']                       # the subject's right is -x: 40 mm outwards
    row.update({key: [row[key][0] - 40., *row[key][1:]] for key in ('bone', 'target')})


@pytest.mark.integration
@pytest.mark.parametrize('change, expected, suspects', [
    (lambda markers: None, OPEN, []),
    (lambda markers: markers['Infradentale'].update(vertex=OTHER_VERTEX), OPEN, ['Infradentale', 'Prosthion']),
    (lambda markers: markers['Pogonion'].update(sigma_n=None), [], ['Infradentale', 'Prosthion']),
    (_move_zygion, OPEN, ['Zygion_Left', 'Zygion_Right'])],
    ids=['open', 'other-vertex', 'no-sigma', 'zygion-moved'])
def test_cli_and_step_five_agree(tmp_path, change, expected, suspects):
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        pytest.skip('Set GNM_MODEL_PATH to the official GNM v3 asset')
    import gnm_reconstruct
    from cranio.backend import GNMBackend
    from cranio.io_csv import write_marker_csv_v4
    from test_guided_solver import exported_rows
    state = _open_mouth_state(GNMBackend(path), change)
    rows, meta = exported_rows(state)
    del meta['workflow']                                # the CLI judges the plain CSV rows on its own
    for row in rows:
        row['sigma_n_mm'] = '' if row['sigma_n_mm'] is None else row['sigma_n_mm']
    csv, output = tmp_path / 'markers.csv', tmp_path / 'out' / 'face.obj'
    write_marker_csv_v4(csv, rows, meta)
    assert gnm_reconstruct.main(['--input', str(csv), '--npz', path, '--output', str(output)]) == 0
    report = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    assert [tuple(pair) for pair in report['jaw_open_pairs']] == expected
    assert [issue.detail for issue in workflow.jaw_checks(state)] == ([pairs_text(expected)] if expected else [])
    assert [text for text in report['warnings'] if text.startswith(JAW_OPEN)] == (
        [f'{JAW_OPEN} {pairs_text(expected)}'] if expected else [])
    assert suspected(report['warnings']) == suspects
    summary = offline_summary(report)                   # what the panel shows of this very report
    assert [tuple(pair) for pair in summary['jaw_open']] == expected
    assert summary['blocking_markers'] == report['acceptance']['blocking_markers']
    assert not [text for text in summary['warnings'] if text.startswith((JAW_OPEN, 'Acceptance '))]
    assert suspected(summary['warnings']) == suspects
