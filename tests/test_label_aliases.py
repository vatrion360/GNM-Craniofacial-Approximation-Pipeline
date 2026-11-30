"""Legacy marker labels are resolved at every file/metadata read boundary."""
import copy
import hashlib
import json

import pytest

from cranio import catalog, scenarios, tissue, tissue_directions, workflow
from cranio.backend.gnm_backend import INDEX_TO_LABEL, LABEL_TO_VERTEX
from cranio.io_csv import V3_FIELDS, read_marker_csv, write_marker_csv_v3
from cranio.landmarks import LANDMARK_ORDER
from test_manual_workflow import state as ready_state

MODEL_SHA = 'a' * 64
GEOM_SHA = 'b' * 64
OLD = {lm.id: lm.aliases[0] for lm in catalog.CATALOG if lm.aliases}


def _row(label, vertex, x=1.0, **extra):
    row = {k: '' for k in V3_FIELDS}
    row.update(label=label, vertex=str(vertex), placed='1', x=str(x), y='2', z='3', weight='1',
               use_for_fit='1', **extra)
    return row


def _write(tmp_path, rows, meta=None, name='m.csv'):
    path = tmp_path / name
    write_marker_csv_v3(path, rows, meta)
    return path


def test_v3_old_labels_read_as_new_ids():
    targets, _, meta = read_marker_csv('examples/synthetic_markers.csv', INDEX_TO_LABEL, LABEL_TO_VERTEX)
    assert targets
    assert all(t.label in LANDMARK_ORDER for t in targets)
    assert set(meta['marker_records']) <= set(LANDMARK_ORDER)


def test_same_marker_under_old_and_new_label_rejected(tmp_path):
    new = next(i for i in OLD if i in LANDMARK_ORDER)
    path = tmp_path / 'dup.csv'
    path.write_text('# gnm-marker-csv v3\n# ' + json.dumps(dict(units='mm', coordinate_space='world', version=3))
                    + '\n' + ','.join(V3_FIELDS) + '\n'
                    + ','.join([OLD[new], '10', '1', '1', '2', '3', '1'] + [''] * 13 + ['']) + '\n'
                    + ','.join([new, '11', '1', '4', '5', '6', '1'] + [''] * 14) + '\n', encoding='utf-8')
    with pytest.raises(ValueError, match='duplicate label'):
        read_marker_csv(path, {}, {})


def test_unknown_label_passes_through(tmp_path):
    path = _write(tmp_path, [_row('case:custom', 5000)])
    targets, _, meta = read_marker_csv(path, {}, {})
    assert [t.label for t in targets] == ['case:custom']
    assert set(meta['marker_records']) == {'case:custom'}


def test_old_and_new_spelling_give_identical_targets(tmp_path):
    new = next(i for i in OLD if i in LANDMARK_ORDER)
    a = read_marker_csv(_write(tmp_path, [_row(OLD[new], 7)], name='a.csv'), {}, {})
    b = read_marker_csv(_write(tmp_path, [_row(new, 7)], name='b.csv'), {}, {})
    assert [t.label for t in a[0]] == [t.label for t in b[0]] == [new]
    assert a[2]['marker_records'] == b[2]['marker_records']


def _workflow_fixture(tmp_path, spell):
    """A 'ready' manual-donor workflow written as v3; spell(label) picks old or new labels."""
    case = ready_state()
    case['markers'] = {spell(k): v for k, v in case['markers'].items()}
    case['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=MODEL_SHA)
    rows = []
    for index, (label, row) in enumerate(case['markers'].items()):
        row.update(vertex=index, target=[float(index), 2.0, 3.0], bone=[float(index), 2.0, 1.0],
                   weight=1.0, bone_status='observed', bone_source_id='s1', placement_sha256=GEOM_SHA)
        rows.append(_row(label, index, x=float(index), tissue_depth_mm='2', tissue_source='Fixture',
                         mapping_reviewed='1', bone_x=str(float(index)), bone_y='2', bone_z='1',
                         bone_status='observed', bone_source_id='s1',
                         bone_source_geometry_sha256=GEOM_SHA))
    case['settings'].update(placement_revision=1)
    case.update(schema=1, method='manual_donor',
                diagnostic=dict(geometry={'s1': GEOM_SHA}, findings=[]))
    case['diagnostic']['inputs'] = workflow.input_digest(case)
    meta = dict(case_id='c1', observer_id='o1', protocol_id='p1', model_sha256=MODEL_SHA,
                bone_sources=[dict(id='s1', geometry_sha256=GEOM_SHA)], workflow=case)
    return _write(tmp_path, rows, meta), case


def test_workflow_metadata_validates_and_records_use_new_ids(tmp_path):
    path, case = _workflow_fixture(tmp_path, lambda k: k)
    _, _, meta = read_marker_csv(path, {}, {})
    assert set(meta['marker_records']) == set(LANDMARK_ORDER)
    assert meta['workflow'] == json.loads(json.dumps(case))


def test_workflow_exchange_is_validated_on_the_original_labels(tmp_path, monkeypatch):
    """Stored digests cover the labels as written, so validation must precede re-keying.

    (A workflow state keyed by old aliases cannot pass the workflow's own LANDMARK_ORDER
    rules until Task 6; here only the ordering contract is checked.)
    """
    seen = {}
    monkeypatch.setattr(workflow, 'validate_exchange',
                        lambda meta, rows, records: seen.update(rows=[r['label'] for r in rows],
                                                                 records=set(records), state=set(meta['workflow']['markers'])))
    path, _ = _workflow_fixture(tmp_path, lambda k: OLD.get(k, k))
    seen.clear()
    _, _, meta = read_marker_csv(path, {}, {})
    assert any(label in OLD.values() for label in seen['rows'])
    assert seen['records'] == set(seen['rows']) == seen['state']
    assert set(meta['marker_records']) == set(LANDMARK_ORDER)


def test_user_tissue_table_and_direction_manifest_with_old_keys(tmp_path):
    new = next(i for i in OLD if i in LANDMARK_ORDER)
    document = tissue.empty_table('t')
    document['landmarks'][OLD[new]] = dict(central_mm=5.0, measurement_direction='bone_normal')
    table = tissue.parse_table(json.dumps(document).encode())
    assert list(table.document['landmarks']) == [new]
    both = copy.deepcopy(document)
    both['landmarks'][new] = dict(central_mm=6.0)
    with pytest.raises(ValueError, match='Duplicate'):
        tissue.parse_table(json.dumps(both).encode())
    manifest = dict(schema_version=1, units='mm', coordinate_space='world', table_sha256s=['c' * 64],
                    frame=None, landmarks={OLD[new]: dict(bone_xyz_mm=[0, 0, 0])})
    path = tmp_path / 'dir.json'
    path.write_text(json.dumps(manifest), encoding='utf-8')
    assert list(tissue_directions.load_directions(path).document['landmarks']) == [new]


def test_scenario_custom_with_old_labels(tmp_path):
    new = next(i for i in OLD if i in LANDMARK_ORDER and i not in scenarios.MANDIBULAR_LANDMARKS)
    custom = dict(case_id='c', scenario='partial', exclude=[OLD[new]], weights={}, required_policy_ids=[],
                  source='documented')
    spec = scenarios.configure('partial', 'c', 'note', custom)
    assert spec['custom']['exclude'] == [new]
    assert scenarios.validate(spec)['custom']['exclude'] == [new]
    old_spec = {**spec, 'custom': custom}
    assert scenarios.validate(old_spec)['custom']['exclude'] == [new]
    assert scenarios.decision(old_spec, new, 'observed', True, 1.0)[2] == 'case exclusion'


def _reviewed(entries):
    from cranio.backend.gnm_backend import OFFICIAL_V3_SHA256
    return dict(schema_version=1, model_sha256=OFFICIAL_V3_SHA256, landmarks=entries), OFFICIAL_V3_SHA256


def test_reviewed_map_with_old_keys_resolves_to_new_ids():
    from cranio.mapping import reviewed_vertices
    new = next(i for i in OLD if i in LANDMARK_ORDER)
    doc, sha = _reviewed({OLD[new]: dict(vertex_index=12, reviewed=True)})
    assert reviewed_vertices(doc, sha, 17821) == {new: 12}
    doc, sha = _reviewed({OLD[new]: dict(vertex_index=12, reviewed=True),
                          new: dict(vertex_index=13, reviewed=True)})
    with pytest.raises(ValueError, match='Duplicate'):
        reviewed_vertices(doc, sha, 17821)


def test_placement_json_with_old_keys_is_keyed_by_new_ids():
    from cranio.uncertainty import placement_config
    new = next(i for i in OLD if i in LANDMARK_ORDER)
    row = dict(sigma_mm=None, source=None)
    result = placement_config(dict(schema_version=1, placement={OLD[new]: row}), [new, 'case:custom'])
    assert set(result) == {new, 'case:custom'}
    with pytest.raises(ValueError, match='Duplicate'):
        placement_config(dict(schema_version=1, placement={OLD[new]: row, new: row}), [new])
