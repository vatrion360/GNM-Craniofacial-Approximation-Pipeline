"""What the Blender panel keeps of a completed offline report (cranio.report.offline_summary)."""
import json

import pytest

from cranio.checks import JAW_OPEN, pairs_text
from cranio.report import offline_summary
from cranio.workflow_ro import _ro

PAIRS = [['Prosthion', 'Pogonion'], ['Prosthion', 'Infradentale']]
FLAGS = ['C1 global fit 1.30 exceeds 1; markers over their limit: Rhinion',
         'C4 scale 1.061 is off 1 by more than 0.05']
OTHER = ['Geometry/solver QC requires review; inspect the JSON diagnostics', 'Chords skipped: n-ns (sigma missing)']


def completed_report():
    """The parts of a completed face_report.json the summary reads, with more detail than it keeps."""
    return dict(
        status='completed', jaw_open_pairs=PAIRS,
        skin_in_bone=dict(count=1, reason=None, tolerance_mm=.05, within_mm=30.),
        acceptance=dict(c1=dict(status='flag', value=1.3, flagged_markers=['Rhinion']),
                        c3=dict(status='pass', max_abs=1.2), c4=dict(status='flag', scale=1.061, chords=[]),
                        c5=dict(status='not_assessed', value=float('nan')), c6=dict(status='pass', iterations=9),
                        flags=FLAGS, blocking_markers=['Rhinion']),
        warnings=[f'{JAW_OPEN} {pairs_text(PAIRS)}', OTHER[0], *('Acceptance ' + flag for flag in FLAGS), OTHER[1]])


def test_a_complete_report():
    summary = offline_summary(completed_report())
    assert summary == dict(
        schema=1, jaw_open=PAIRS, blocking_markers=['Rhinion'], skin_in_bone=1,
        acceptance=dict(c1={'status': 'flag'}, c3={'status': 'pass'}, c4={'status': 'flag'},
                        c5={'status': 'not_assessed'}, c6={'status': 'pass'}, flags=FLAGS),
        warnings=OTHER)                                 # what the panel already shows above is not repeated
    assert json.loads(json.dumps(summary, allow_nan=False)) == summary


def test_a_report_written_before_the_mandible_and_bone_keys():
    report = completed_report()
    del report['jaw_open_pairs'], report['skin_in_bone']
    report['warnings'] = list(OTHER)
    summary = offline_summary(report)
    assert summary['jaw_open'] == [] and summary['skin_in_bone'] is None and summary['warnings'] == OTHER
    assert summary['acceptance']['flags'] == FLAGS


def test_a_report_without_acceptance():
    report = completed_report()
    del report['acceptance']
    summary = offline_summary(report)
    assert summary['acceptance'] is None and summary['blocking_markers'] == [] and summary['jaw_open'] == PAIRS
    json.dumps(summary, allow_nan=False)


@pytest.mark.parametrize('before', [['Rhinion'], []], ids=['one-already-flagged', 'c1-passes'])
def test_a_marker_past_its_limit_only_after_the_skull_follow_correction(before):
    """It blocks finalize like the others, so it gets a button too. C1 is judged before the correction and does
    not name it: the sentence that explains it stays among the warnings."""
    report, late = completed_report(), 'Skin follows skull: markers past their C1 limit on the final face: Gonion_Right'
    report['acceptance']['blocking_markers'] = before
    report['skull_follow'] = dict(c1_after=[
        dict(label='Nasion', flagged=False), dict(label='Gonion_Right', flagged=True),
        *(dict(label=label, flagged=True) for label in before)])
    report['warnings'].append(late)
    summary = offline_summary(report)
    assert summary['blocking_markers'] == [*before, 'Gonion_Right'] and summary['warnings'] == [*OTHER, late]


def test_a_bone_that_could_not_be_assessed_has_no_count():
    report = completed_report()
    report['skin_in_bone'].update(count=None, reason='no bone supplied (--skull)')
    assert offline_summary(report)['skin_in_bone'] is None


def test_the_panel_texts_are_translated():
    assert {'Offline fit', 'The mandible seems open', 'Skin vertices in bone', 'not assessed', 'Other warnings',
            'Check the orbital points', 'Reposition or exclude', 'Previous result · inputs changed'} <= set(_ro)
