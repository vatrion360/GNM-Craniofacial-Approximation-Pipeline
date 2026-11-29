"""The 80-marker catalog is a menu: only used markers (placed, included, depth entered) carry requirements."""
import pytest

from cranio import workflow
from cranio.io_csv import read_marker_csv
from cranio.landmarks import LANDMARK_ORDER
from conftest import placed_row, ready_state_data, unplaced_row
from test_label_aliases import GEOM_SHA, MODEL_SHA, OLD, _row, _workflow_fixture, _write


def ready_until_fit(state):
    """Every blocker before the diagnostic: the bone-side steps, then the GNM correspondences."""
    workflow.require_ready(state, through='marker_checks')
    workflow.require_correspondences(state)


def _menu(state, used=6):
    """Keep the first `used` markers as they are; the rest of the catalog is untouched menu."""
    for index, label in enumerate(LANDMARK_ORDER):
        if index >= used:
            state['markers'][label] = unplaced_row()
    return state


def test_unplaced_catalog_rows_require_nothing(ready_state):
    _menu(ready_state)
    ready_until_fit(ready_state)
    ready_state['markers'].pop(LANDMARK_ORDER[-1])        # absent from the scene is equally free
    ready_until_fit(ready_state)


def test_placed_without_depth_is_warning_only(ready_state):
    ready_state['markers']['Bregma'] = placed_row(depth=None)
    issues = [i for g in workflow.evaluate(ready_state) for i in g if i.label == 'Bregma']
    assert issues and all(i.warning for i in issues)
    assert [i.message for i in issues] == ['Enter depth to use this marker']
    assert workflow.marker_status(ready_state['markers']['Bregma']) == 'Depth not entered'
    ready_until_fit(ready_state)


def test_depth_zero_counts_as_entered(ready_state):   # Review Focus 3
    row = placed_row(ready_state['markers']['Bregma']['vertex'], depth=0.0)
    assert workflow.depth_entered(row) and workflow.is_used(row)
    assert not workflow.depth_entered(placed_row(depth=None))
    ready_state['markers']['Bregma'] = row
    assert not [i for g in workflow.evaluate(ready_state) for i in g if i.label == 'Bregma']
    assert workflow.marker_status(row) == 'Ready'


def test_is_used_needs_placed_included_and_depth():
    assert workflow.is_used(placed_row())
    assert not workflow.is_used(placed_row(included=False))
    assert not workflow.is_used(placed_row(placed=False))
    assert not workflow.is_used(placed_row(depth=None))


def test_excluded_with_depth_needs_reason(ready_state):
    ready_state['markers']['Inion'] = placed_row(depth=6.0, included=False, exclusion='')
    with pytest.raises(ValueError, match='Document exclusion'):
        workflow.require_ready(ready_state)
    ready_state['markers']['Inion']['exclusion'] = 'Damaged'
    ready_until_fit(ready_state)


def test_excluded_without_depth_or_placement_needs_no_reason(ready_state):
    ready_state['markers']['Inion'] = placed_row(depth=None, included=False, exclusion='')
    ready_state['markers']['Bregma'] = unplaced_row(included=False)
    ready_until_fit(ready_state)


def test_used_markers_still_carry_their_requirements(ready_state):
    ready_state['markers']['Bregma']['sigma_n'] = None
    with pytest.raises(ValueError, match=f"Step {workflow.number('markers')}"):
        workflow.require_ready(ready_state)
    ready_state['markers']['Bregma']['sigma_n'] = 1.
    ready_state['markers']['Bregma']['mapping_reviewed'] = False
    with pytest.raises(ValueError, match=f"Step {workflow.number('gnm_fit')}"):
        workflow.require_ready(ready_state)


def test_minimum_counts_only_used_markers(ready_state):
    state = _menu(ready_state, used=0)
    labels = list(LANDMARK_ORDER)
    for index, label in enumerate(labels[:4]):
        state['markers'][label] = placed_row(index)
    for index, label in enumerate(labels[4:14], 4):       # ten placed, no depth: not counted
        state['markers'][label] = placed_row(index, depth=None)
    ready_until_fit(state)
    state['markers'][labels[0]]['depth'] = None           # now only three are used
    with pytest.raises(ValueError, match='four placed constraints'):
        ready_until_fit(state)
    state['markers'][labels[0]]['depth'] = 2.
    for label in labels[:2]:
        state['markers'][label]['constraint'] = 'MINIMUM'
    with pytest.raises(ValueError, match='three full-position'):
        ready_until_fit(state)


def _exchange_fixture(tmp_path, spell, bare=()):
    """Like test_label_aliases._workflow_fixture, but `bare` labels are placed without a depth
    (state: placed, depth None; CSV: placed=0 and no target)."""
    case = ready_state_data()
    case['markers'] = {spell(k): v for k, v in case['markers'].items()}
    case['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=MODEL_SHA)
    rows = []
    for index, (label, row) in enumerate(case['markers'].items()):
        no_depth = label in bare
        row.update(vertex=index, weight=1.0, bone=[float(index), 2.0, 1.0], bone_status='observed',
                   bone_source_id='s1', placement_sha256=GEOM_SHA,
                   target=[float(index), 2.0, 3.0], depth=None if no_depth else 2.0)
        extra = dict(mapping_reviewed='1', bone_x=str(float(index)), bone_y='2', bone_z='1',
                     bone_status='observed', bone_source_id='s1', bone_source_geometry_sha256=GEOM_SHA)
        if no_depth:
            csv_row = _row(label, index, x=float(index), **extra)
            csv_row.update(placed='0', x='', y='', z='')
        else:
            csv_row = _row(label, index, x=float(index), tissue_depth_mm='2', tissue_source='Fixture', **extra)
        rows.append(csv_row)
    case['settings'].update(placement_revision=1)
    case.update(schema=1, method='manual_donor', diagnostic=dict(geometry={'s1': GEOM_SHA}, findings=[]))
    case['diagnostic']['inputs'] = workflow.input_digest(case)
    meta = dict(case_id='c1', observer_id='o1', protocol_id='p1', model_sha256=MODEL_SHA,
                bone_sources=[dict(id='s1', geometry_sha256=GEOM_SHA)], workflow=case)
    return _write(tmp_path, rows, meta), case


def test_exchange_accepts_placed_without_depth_as_unplaced_row(tmp_path):
    path, case = _exchange_fixture(tmp_path, lambda k: k, bare=('Bregma',))
    assert case['markers']['Bregma']['placed'] and case['markers']['Bregma']['depth'] is None
    _, _, meta = read_marker_csv(path, {}, {})            # runs the real validate_exchange
    assert 'Bregma' not in meta['marker_records'] and 'Nasion' in meta['marker_records']


def test_exchange_rejects_a_record_for_a_marker_without_depth(tmp_path):
    path, case = _exchange_fixture(tmp_path, lambda k: k)
    case['markers']['Bregma']['depth'] = None             # CSV still says placed=1 with depth
    case['diagnostic']['inputs'] = workflow.input_digest(case)
    with pytest.raises(ValueError, match='placement differs from CSV'):   # the writer validates too
        _write(tmp_path, [_row(l, i, x=float(i), tissue_depth_mm='2', tissue_source='Fixture',
                                  mapping_reviewed='1', bone_x=str(float(i)), bone_y='2', bone_z='1',
                                  bone_status='observed', bone_source_id='s1',
                                  bone_source_geometry_sha256=GEOM_SHA)
                          for i, l in enumerate(case['markers'])],
                  dict(case_id='c1', observer_id='o1', protocol_id='p1', model_sha256=MODEL_SHA,
                       bone_sources=[dict(id='s1', geometry_sha256=GEOM_SHA)], workflow=case), name='bad.csv')


def test_old_48_label_state_still_ready(tmp_path):
    """A ready state keyed by the old aliases validates as-is and re-keys to catalog IDs."""
    path, case = _workflow_fixture(tmp_path, lambda k: OLD.get(k, k))
    assert set(OLD.values()) <= set(case['markers']) and not set(OLD) & set(case['markers'])
    ready_until_fit(case)
    _, _, meta = read_marker_csv(path, {}, {})            # real validate_exchange, old spelling
    assert set(meta['marker_records']) == set(LANDMARK_ORDER)
    assert not set(meta['marker_records']) & set(OLD.values())


def _bare_custom(vertex=None):
    return placed_row(vertex, mapping_reviewed=False, sigma_n=None, sigma_t=None, direction='',
                      source='', note='')


def test_unbound_state_does_not_require_a_used_custom_marker_to_be_valued(ready_state):
    ready_state['markers']['case:custom'] = _bare_custom()
    assert ready_state['settings'].get('correspondence_revision') != 1
    ready_until_fit(ready_state)


def test_bound_state_requires_a_used_custom_marker_to_be_valued(ready_state):
    from cranio.mapping import OFFICIAL_V3_SHA256, correspondence_key
    ready_state['settings']['correspondence_revision'] = 1
    ready_state['case']['donor_hash'] = OFFICIAL_V3_SHA256
    for label, row in ready_state['markers'].items():
        row['mapping_receipt'] = correspondence_key(label, row['vertex'], OFFICIAL_V3_SHA256)
    ready_until_fit(ready_state)
    ready_state['markers']['case:custom'] = _bare_custom()
    with pytest.raises(ValueError, match='case:custom'):
        ready_until_fit(ready_state)


def test_unbound_state_still_checks_a_used_catalog_marker_under_an_old_spelling(ready_state):
    ready_state['markers']['Orbita_Dr_Ext'] = placed_row(200, mapping_reviewed=False)
    with pytest.raises(ValueError, match='Orbita_Dr_Ext Review skin correspondence'):
        ready_until_fit(ready_state)
    ready_state['markers']['Orbita_Dr_Ext'] = placed_row(200, sigma_n=None)
    with pytest.raises(ValueError, match=f"Step {workflow.number('markers')}.*Orbita_Dr_Ext"):
        ready_until_fit(ready_state)
