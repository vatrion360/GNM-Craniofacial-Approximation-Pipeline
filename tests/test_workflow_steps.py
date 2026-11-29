"""The workflow order is declared once (cranio.workflow.STEPS); everything else names a step by its key."""
from pathlib import Path
import re
from types import SimpleNamespace

import pytest

from cranio import workflow
from conftest import ready_state_data

CRANIO = Path(__file__).resolve().parents[1] / 'cranio'


def test_the_nine_steps_in_their_order():
    assert workflow.KEYS == ('case', 'skull', 'craniometry', 'markers', 'marker_checks', 'musculature',
                             'gnm_fit', 'anatomy', 'export')
    assert [s.key for s in workflow.STEPS if s.optional] == ['musculature', 'anatomy']


def test_marker_readiness_needs_no_gnm_head():
    """Steps 1-5 use bone-side checks only: no model and no correspondence before the GNM head step."""
    case = ready_state_data()
    case['donor_verified'] = False
    for row in case['markers'].values():
        row.update(vertex=None, mapping_reviewed=False)
    workflow.require_ready(case, through='musculature')
    assert all(workflow.marker_status(row) == 'Ready' for row in case['markers'].values() if row['included'])
    with pytest.raises(ValueError, match=f"Step {workflow.number('gnm_fit')}"):
        workflow.require_correspondences(case)


def test_an_old_solver_state_is_refused():
    state = dict(ready_state_data(), schema=1, method=workflow.SOLVER_METHOD)
    with pytest.raises(ValueError, match='earlier version'):
        workflow.validate_exchange(dict(workflow=state, version=4), [], {})


def test_keys_are_unique_and_positions_round_trip():
    assert len(set(workflow.KEYS)) == len(workflow.STEPS)
    for n, key in enumerate(workflow.KEYS, 1):
        assert workflow.number(key) == n and workflow.step_key(n) == key
    assert workflow.LAST == workflow.KEYS[-1] == 'export'
    assert set(workflow.PREVIEW_STEPS) <= set(workflow.KEYS)


def test_panel_ids_and_current_step_follow_the_order():
    assert workflow.panel_id('skull') == f"GNM_PT_workflow_{workflow.number('skull')}"
    context = SimpleNamespace(scene=SimpleNamespace(workflow=SimpleNamespace(step=workflow.number('markers'))))
    assert workflow.at_step(context, 'markers') and not workflow.at_step(context, 'values')
    assert not workflow.at_step(SimpleNamespace(scene=SimpleNamespace()), 'markers')


def test_require_ready_takes_a_key_or_a_position():
    case = ready_state_data()
    workflow.require_ready(case, through='marker_checks')
    workflow.require_ready(case, through=workflow.number('marker_checks'))
    with pytest.raises(ValueError, match=f"Step {workflow.number('gnm_fit')}"):
        workflow.require_ready(case)        # default: every step before the export


def test_an_optional_step_never_blocks(monkeypatch):
    blocker = workflow.Issue('optional finding')
    steps = tuple(workflow.Step(s.key, s.title, (lambda state: [blocker]) if s.key == 'marker_checks' else s.check,
                                optional=s.key == 'marker_checks') for s in workflow.STEPS)
    monkeypatch.setattr(workflow, 'STEPS', steps)
    case = ready_state_data()
    workflow.require_ready(case, through='marker_checks')
    issues = workflow.evaluate(case)
    assert blocker in issues[workflow.number('marker_checks') - 1]
    assert blocker not in issues[-1]        # the export lists earlier blockers, not optional findings


def test_no_step_number_outside_the_declaration():
    """Panels and adapters name steps by key, so reordering STEPS is the only edit a reorder needs."""
    patterns = [re.compile(p) for p in (r"GNM_PT_workflow_\d", r"workflow\.step\s*(==|<=|>=|<|>|in)\s*[\d(]",
                                        r"\bstep\s*=\s*\d\b", r"through\s*=\s*\d")]
    offenders = [f'{path.name}:{n}: {line.strip()}'
                 for path in sorted(CRANIO.rglob('*.py')) if path.name != 'workflow.py'
                 for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1)
                 if any(p.search(line) for p in patterns)]
    assert not offenders, offenders


def test_every_step_reference_names_a_declared_step():
    named = re.compile(r"""(?:panel_id|number|at_step\(context,)\s*\(?\s*['"](\w+)['"]""")
    unknown = {f'{path.name}: {key}' for path in sorted(CRANIO.rglob('*.py'))
               for key in named.findall(path.read_text(encoding='utf-8')) if key not in workflow.KEYS}
    assert not unknown, unknown
