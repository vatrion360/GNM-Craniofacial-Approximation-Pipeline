"""The craniometry step warns when the eye rule has no age, or when the two places that hold one disagree."""
import pytest

from cranio import workflow
from cranio.workflow_ro import _ro
from conftest import ready_state_data

NO_YEARS = ('Eyes in the fit: no age in years. Enter it at the Case step (30 or 30-35). '
            'If an age file is chosen, run diagnostics to read it')
FILE_UNREAD = ('Eyes in the fit: the chosen age file is not read or has no range. '
               'Run diagnostics to read it, or clear the file to use the Case step age')
DIFFERENT = 'The Case step and the age file name different ages. The eyes use the file'


def eye_state(text, *used):
    state = ready_state_data()
    state['case']['age_range'] = text
    if used:
        state['skull']['eye_age_range_years'] = used[0]
    return state


@pytest.mark.parametrize('text, used, expected', [
    ('declared', None, workflow.Issue(NO_YEARS, warning=True, step='case')),
    ('30', None, workflow.Issue(FILE_UNREAD, warning=True)),
    ('30', [50, 60], workflow.Issue(DIFFERENT, warning=True, step='case', detail='30 · 50–60')),
    ('70-80', [50.5, 60], workflow.Issue(DIFFERENT, warning=True, step='case', detail='70–80 · 50.5–60')),
    ('30-55', [50, 60], None), ('30-50', [50, 60], None), ('30', [30, 30], None), ('12-15', [12, 15], None),
    ('declared', [30, 50], None)])
def test_eye_age_checks(text, used, expected):
    state = eye_state(text, used)
    issues = [] if expected is None else [expected]
    assert list(workflow.eye_age_checks(state)) == issues
    assert workflow.evaluate(state)[workflow.number('craniometry') - 1] == issues
    workflow.require_ready(state, through='craniometry')


@pytest.mark.parametrize('text', ['declared', '30'])
def test_without_eyes_in_the_fit_the_age_is_not_checked(text):
    assert list(workflow.eye_age_checks(eye_state(text))) == []


def test_the_age_messages_have_romanian_text():
    assert all(message in _ro for message in (NO_YEARS, FILE_UNREAD, DIFFERENT))
