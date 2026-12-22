"""The guided workflow on the unified solver; signed manual donor cases replay through donor_fit."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from cranio import craniometry as cm
from cranio import donor_fit, guided_solver, workflow
from cranio.age_context import step_estimate
from cranio.backend import GNMBackend
from cranio.export import export_obj
from cranio.io_csv import write_marker_csv_v3, write_marker_csv_v4
from cranio.observations import NORMAL_SKIP_REASON, SIGMA_SKIP_REASON
from cranio.solver import Observation, Prior, SOLVER_REVISION, posed_mean, solve
from cranio.validation import sha256_file
from conftest import placed_row, ready_state_data, unplaced_row

ROOT = Path(__file__).resolve().parents[1]
GEOMETRY = 'b' * 64
LABELS = ('Nasion', 'Pogonion', 'Glabella', 'Rhinion', 'Gonion_Right', 'Gonion_Left',
          'Eurion_Right', 'Eurion_Left')


@pytest.fixture
def mm_model(tmp_path):
    """A 40-vertex head-sized synthetic model (stored in metres, loaded in mm) with every group the diagnostics read."""
    rng = np.random.default_rng(71)
    points = rng.normal(size=(40, 3)) * .04
    groups = ['skin', 'skin_exterior', 'hockey_mask']
    path = tmp_path / 'mm_model.npz'
    np.savez(path, template_vertex_positions=points.astype(np.float32),
             vertex_identity_basis=(rng.normal(size=(3, 40, 3)) * .002).astype(np.float32),
             triangles=np.array([[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11], [12, 13, 14]], dtype=np.int32),
             mirror_indices=np.arange(40, dtype=np.int32),
             vertex_groups=np.ones((len(groups), 40), dtype=np.float32), vertex_group_names=np.asarray(groups))
    return path


def solver_state(model, offsets=None, depth=2.):
    """A ready guided state on the solver: eight markers, each 2 mm out along +z from its bone point."""
    state = ready_state_data()
    state['markers'] = {}
    offsets = offsets or {}
    for index, label in enumerate(LABELS):
        vertex = 3 * index + 1
        target = (np.asarray(model.mu[vertex], dtype=float) + offsets.get(label, 0.)).tolist()
        bone = (np.asarray(target) - [0., 0., depth]).tolist()
        state['markers'][label] = placed_row(vertex, weight=1., target=target, bone=bone, depth=depth,
                                             normal=[0., 0., 1.], bone_status='observed', bone_source_id='vault',
                                             placement_sha256=GEOMETRY, mapping_receipt='')
    state.update(schema=workflow.SOLVER_STATE_SCHEMA, method=workflow.SOLVER_METHOD, settings=workflow.solver_settings())
    return state


def test_state_markers_become_observations():
    state = ready_state_data()
    normal = [0., 0.6, 0.8]
    state['markers'] = {
        'Nasion': placed_row(4, weight=.5, target=[1., 2., 3.], bone=[1., 2., 1.], normal=normal,
                             sigma_n=1.5, sigma_t=2.5),
        'Pogonion': placed_row(9, weight=1., target=[4., 5., 6.], bone=[4., 5., 4.], normal=normal,
                               constraint='NORMAL', sigma_n=.8, sigma_t=None),
        'Glabella': placed_row(2, weight=1., target=[0., 0., 5.], bone=[0., 0., 3.], normal=[0., 0., 0.],
                               depth=2., sigma_n=1., sigma_t=2.),
        'Rhinion': placed_row(3, weight=1., target=[0., 0., 5.], bone=[0., 0., 5.], normal=[0., 0., 0.],
                              depth=0., constraint='MINIMUM', sigma_n=1., sigma_t=None),
        'Gnathion': placed_row(5, weight=1., target=[1., 1., 1.], bone=[1., 1., 0.], normal=normal, sigma_n=None),
        'Gonion_Right': unplaced_row(7),
        'Gonion_Left': placed_row(8, weight=1., target=[1., 1., 1.], bone=[1., 1., 0.], normal=normal,
                                  included=False, exclusion='Fixture'),
    }
    observations, skipped = guided_solver.observations_from_state(state)
    assert observations == [
        Observation('Glabella', 2, (0., 0., 5.), 1., 2., 'FULL', (0., 0., 1.), 1.),
        Observation('Nasion', 4, (1., 2., 3.), 1.5, 2.5, 'FULL', tuple(normal), .5),
        Observation('Pogonion', 9, (4., 5., 6.), .8, None, 'NORMAL', tuple(normal), 1.)]
    assert sorted(skipped) == [('Gnathion', SIGMA_SKIP_REASON), ('Rhinion', NORMAL_SKIP_REASON)]


def test_value_errors_do_not_require_sigma_t_for_normal_and_minimum():
    for constraint in ('NORMAL', 'MINIMUM'):
        row = placed_row(constraint=constraint, sigma_t=None)
        assert not list(workflow.value_errors(row)), constraint
        assert workflow.marker_status(row) == 'Ready'
        assert 'Enter positive tangent sigma' in workflow.value_errors(dict(row, sigma_t=0.))
    assert 'Enter positive tangent sigma' in workflow.value_errors(placed_row(sigma_t=None))
    assert 'Enter positive normal sigma' in workflow.value_errors(placed_row(constraint='NORMAL', sigma_n=None))


def _accept(state, report, reason='Reviewed'):
    report = json.loads(json.dumps(dict(report, inputs=workflow.input_digest(state))))
    state.update(diagnostic=report, acknowledgement=reason, accepted_report=workflow.digest(report))
    return state


def test_flagged_marker_is_blocking_finding(mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = solver_state(model, offsets={'Pogonion': [0., 25., 0.]})
    for row in state['markers'].values():
        row.update(sigma_n=.2, sigma_t=.2)
    _, _, report = guided_solver.deform(model, state)
    blocking = [f for f in report['findings'] if f.get('blocking')]
    assert blocking and {f['label'] for f in blocking} <= set(LABELS)
    assert all('reposition or exclude with a reason' in f['message'] for f in blocking)
    flagged = {label for label, row in report['markers'].items() if row['flagged']}
    assert {f['label'] for f in blocking} == flagged
    assert report['protected_markers'] == {}
    _accept(state, report)
    with pytest.raises(ValueError, match=f"Step {workflow.number('gnm_fit')}.*reposition or exclude with a reason"):
        workflow.require_ready(state)


def test_c3_to_c6_flags_are_acceptable_findings(mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = solver_state(model)
    centre = np.mean([row['target'] for row in state['markers'].values()], axis=0)
    for row in state['markers'].values():
        # A 15% scale error (wrong units): C4 flags the free scale; sigma is wide, so no marker is flagged.
        target = centre + 1.15 * (np.asarray(row['target']) - centre)
        row.update(target=target.tolist(), bone=(target - [0., 0., 2.]).tolist(), sigma_n=50., sigma_t=50.)
    _, _, report = guided_solver.deform(model, state)
    assert report['acceptance']['c4']['status'] == 'flag'
    assert report['findings'] and not any(f.get('blocking') for f in report['findings'])
    assert any(f['message'].startswith('C4 ') for f in report['findings'])
    _accept(state, report)
    issues = workflow.evaluate(state)[workflow.number('gnm_fit') - 1]
    assert issues and all(issue.warning for issue in issues)
    workflow.require_ready(state)


def test_solver_report_keeps_the_keys_of_the_ui(mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = solver_state(model, offsets={'Gonion_Right': [-3., 0., 0.]})
    _, _, report = guided_solver.deform(model, state, diagnostic=True)
    assert report['method'] == workflow.SOLVER_METHOD and report['solver_revision'] == SOLVER_REVISION
    assert set(report['markers']) == set(LABELS)
    for row in report['markers'].values():
        assert set(row) >= {'residual_mm', 'sigma_units'}
    # As in the donor report, a pair is keyed by its alphabetically first label.
    assert set(report['pairs']) == {'Eurion_Left', 'Gonion_Left'}
    assert report['pairs']['Gonion_Left']['partner'] == 'Gonion_Right'
    assert report['protected_markers'] == {} and isinstance(report['findings'], list)
    assert set(report['acceptance']) >= {'c1', 'c3', 'c4', 'c5', 'c6', 'flags'}
    assert report['chords'] == [] and report['chords_skipped'] == []
    assert isinstance(report['reversed_or_collapsed_faces'], int)
    assert report['self_contacts']['scope'] == 'skin_exterior'
    assert 'identity_span_rms_mm' not in report
    json.dumps(report, allow_nan=False)


def test_pair_direction_uses_the_posed_mean(mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = solver_state(model)
    right, left = state['markers']['Gonion_Right'], state['markers']['Gonion_Left']
    right['target'], left['target'] = left['target'], right['target']
    for row in (right, left):
        row.update(sigma_n=30., sigma_t=30.)
    _, _, report = guided_solver.deform(model, state)
    observations, _ = guided_solver.observations_from_state(state)
    posed = posed_mean(model, solve(model, observations, (), Prior()))
    donor_width = posed[right['vertex']] - posed[left['vertex']]
    target_width = np.subtract(right['target'], left['target'])
    assert float(target_width @ donor_width) <= 0
    assert report['pairs']['Gonion_Left']['reversed'] is True
    assert {'label': 'Gonion_Left', 'message': 'Pair direction opposes the posed mean face'} in report['findings']
    assert not report['pairs']['Eurion_Left']['reversed']


def test_magnitudes_are_displacement_from_posed_mean(mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = solver_state(model, offsets={'Nasion': [0., 0., 4.], 'Pogonion': [2., 0., 0.]})
    vertices, magnitudes, _ = guided_solver.deform(model, state)
    observations, _ = guided_solver.observations_from_state(state)
    solution = solve(model, observations, (), Prior())
    np.testing.assert_array_equal(vertices, solution.vertices)
    np.testing.assert_array_equal(magnitudes, np.linalg.norm(solution.vertices - posed_mean(model, solution), axis=1))
    assert magnitudes.max() > 0


def donor_state(model, revision=workflow.EXACT_DONOR_REVISION):
    """A ready manual donor state on seven markers, as add-ons before 22.0 recorded it."""
    state = ready_state_data()
    state['markers'] = dict(list(state['markers'].items())[:7])
    state['settings'].update(donor_revision=revision, protect=False)
    state.update(schema=1, method='manual_donor')
    for i, row in enumerate(state['markers'].values()):
        target = np.asarray(model.mu[row['vertex']], dtype=float) + [i % 3, -i, 4. * (i % 2)]
        row.update(weight=.7, sigma_n=1.5, sigma_t=2., target=target.tolist(), normal=[0., 0., 1.],
                   bone=(target - [0., 0., 2.]).tolist())
    return state


def signed(model, state):
    _, _, report = donor_fit.deform(model, state, diagnostic=True)
    return _accept(state, report, 'Signed before the unified solver')


def test_signed_legacy_case_replays_donor_bit_identical(model_file):
    model = GNMBackend(str(model_file)).load()
    state = signed(model, donor_state(model))
    assert workflow.is_signed_donor_case(state)
    vertices, magnitudes, report = guided_solver.deform_case(model, state)
    expected = donor_fit.deform(model, state)
    np.testing.assert_array_equal(vertices, expected[0])
    np.testing.assert_array_equal(magnitudes, expected[1])
    assert report['donor_revision'] == workflow.EXACT_DONOR_REVISION and 'solver_revision' not in report
    assert guided_solver.deform_case(model, state, diagnostic=True)[2] == donor_fit.deform(model, state, diagnostic=True)[2]


def test_edited_signed_case_moves_to_solver(model_file):
    model = GNMBackend(str(model_file)).load()
    state = signed(model, donor_state(model))
    state['markers']['Glabella']['target'][0] += .01
    assert not workflow.is_signed_donor_case(state)
    vertices, _, report = guided_solver.deform_case(model, state)
    assert report['method'] == workflow.SOLVER_METHOD and report['solver_revision'] == SOLVER_REVISION
    np.testing.assert_array_equal(vertices, guided_solver.deform(model, state)[0])


@pytest.mark.parametrize('change', [
    lambda s: s.update(accepted_report=''),
    lambda s: s.update(accepted_report='0' * 64),
    lambda s: s['diagnostic'].update(inputs='0' * 64),
    lambda s: s.update(diagnostic=None),
])
def test_only_an_accepted_report_for_the_current_inputs_signs(model_file, change):
    model = GNMBackend(str(model_file)).load()
    state = signed(model, donor_state(model))
    change(state)
    assert not workflow.is_signed_donor_case(state)


@pytest.mark.parametrize('change', [
    lambda s: s['settings'].update(donor_revision=5),
    lambda s: s.update(method=workflow.SOLVER_METHOD),
    lambda s: s['settings'].update(solver_revision=SOLVER_REVISION),
])
def test_only_a_manual_donor_revision_1_to_4_is_a_signed_donor_case(model_file, change):
    model = GNMBackend(str(model_file)).load()
    state = signed(model, donor_state(model))
    change(state)
    _accept(state, state['diagnostic'])
    assert not workflow.is_signed_donor_case(state)
    del state['settings']['donor_revision']   # revision 1: states older than the revision key
    state.update(method='manual_donor')
    state['settings'].pop('solver_revision', None)
    _accept(state, state['diagnostic'])
    assert workflow.is_signed_donor_case(state)


def test_donor_state_strips_keys_added_after_signing():
    """R13: rows written since 22.0 carry sigma_confirmed; a signed state never held it."""
    old = [dict(name='g – op', vertices=[6, 7], offset_mm=1., sigma_mm=2., bone_mm=90., endpoints=[])]
    current = [dict(old[0], sigma_confirmed=False)]
    assert workflow.donor_distance_rows(current) == old
    assert current[0]['sigma_confirmed'] is False   # the scene rows are not modified
    before, after = ready_state_data(), ready_state_data()
    before['skull']['donor_distances'] = copy.deepcopy(old)
    after['skull']['donor_distances'] = workflow.donor_distance_rows(current)
    assert workflow.input_digest(after) == workflow.input_digest(before)
    assert workflow.legacy_confidence('Nasion') == 1. and workflow.legacy_confidence('MidSupraorbital_Left') == .5


def _official_model():
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        pytest.skip('Set GNM_MODEL_PATH: donor_fit.main replays only on the official GNM v3 asset')
    return path


def test_donor_main_replays_signed_csv(tmp_path):
    from cranio.backend.gnm_backend import OFFICIAL_V3_SHA256
    path = _official_model()
    model = GNMBackend(path).load(dtype=np.float32)
    state = donor_state(model)
    vertices = [100, 2000, 5000, 9000, 12000, 15000, 17000]
    rows = []
    for vertex, (label, row) in zip(vertices, state['markers'].items()):
        target = np.asarray(model.mu[vertex], dtype=float) + [0., 0., 3.]
        row.update(vertex=vertex, target=target.tolist(), bone=(target - [0., 0., 2.]).tolist(),
                   bone_status='observed', source='Fixture')
        rows.append(dict(label=label, vertex=vertex, placed=1, x=target[0], y=target[1], z=target[2],
                         weight=row['weight'], bone_x=row['bone'][0], bone_y=row['bone'][1], bone_z=row['bone'][2],
                         tissue_depth_mm=2., tissue_source='Fixture', use_for_fit=1, bone_status='observed',
                         mapping_reviewed=1))
    state['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=OFFICIAL_V3_SHA256)
    state = signed(model, state)
    state['diagnostic']['geometry'] = {}
    state = _accept(state, state['diagnostic'])
    assert workflow.is_signed_donor_case(state)
    csv = tmp_path / 'signed.csv'
    write_marker_csv_v3(csv, rows, dict(case_id='c1', observer_id='o1', protocol_id='p1',
                                        model_sha256=OFFICIAL_V3_SHA256, bone_sources=[], workflow=state))
    output = tmp_path / 'replay.obj'
    subprocess.run([sys.executable, '-m', 'cranio.donor_fit', '--input', str(csv), '--npz', path,
                    '--output', str(output)], cwd=ROOT, check=True)
    expected = tmp_path / 'expected.obj'
    export_obj(expected, donor_fit.deform(model, state)[0], model.triangles)
    assert output.read_bytes() == expected.read_bytes()


def test_donor_main_refuses_a_solver_workflow_csv(tmp_path, mm_model, capsys):
    model = GNMBackend(str(mm_model)).load()
    csv, _ = exported_case(tmp_path, mm_model, model)
    with pytest.raises(SystemExit):
        donor_fit.main(['--input', str(csv), '--npz', str(mm_model), '--output', str(tmp_path / 'x.obj')])
    assert 'gnm_reconstruct.py' in capsys.readouterr().err


def chord_case(model, model_sha256):
    """A ready solver state with one enabled donor distance and one reviewed skin binding."""
    state = solver_state(model)
    state['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=model_sha256)
    rows = state['markers']
    points = [dict(code=code, xyz_mm=rows[label]['bone'], status='observed', definition_reviewed=True,
                   notes='', source_id='vault', source_geometry_sha256=GEOMETRY)
              for code, label in (('eu_R', 'Eurion_Right'), ('eu_L', 'Eurion_Left'))]
    ends = [[10., 60., 0.], [10., -35., 0.]]
    points += [dict(code=code, xyz_mm=xyz, status='observed', definition_reviewed=True, notes='',
                    source_id='vault', source_geometry_sha256=GEOMETRY) for code, xyz in zip(('g', 'op'), ends)]
    span = float(np.linalg.norm(np.subtract(model.mu[30], model.mu[33])))
    bone_mm = float(np.linalg.norm(np.subtract(*ends)))
    distance = dict(name='g – op', vertices=[30, 33], offset_mm=span + 2. - bone_mm, sigma_mm=.5,
                    sigma_confirmed=True, bone_mm=bone_mm,
                    endpoints=[dict(code=code, xyz_mm=xyz, source_id='vault', source_geometry_sha256=GEOMETRY)
                               for code, xyz in zip(('g', 'op'), ends)])
    skin = float(np.linalg.norm(np.subtract(rows['Eurion_Right']['target'], rows['Eurion_Left']['target'])))
    document = cm.empty_document('c1')
    document.update(observer_id='o1', protocol_id='p1', model_sha256=model_sha256, points=points,
                    bone_sources=[dict(id='vault', geometry_sha256=GEOMETRY)], donor_distances=[distance],
                    bindings=[dict(measurement='eu-eu', enabled=True, marker_a='Eurion_Right',
                                   marker_b='Eurion_Left', target_mode='reviewed_prediction', target_mm=skin - 3.,
                                   sigma_mm=1., sigma_confirmed=True, influence=1., method='Synthetic prediction',
                                   mapping_reviewed=True)])
    state['skull'].update(donor_distances=document['donor_distances'], craniometry=document)
    state['diagnostic'] = dict(geometry={'vault': GEOMETRY}, findings=[])
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    return state


FRAME = dict(status='current', input_signature='c' * 64, configuration=dict(orbitale='or_L'))


def exported_rows(state, frame=None):
    """Rows and metadata of the guided CSV v4, as addon._export_markers writes them from the state.

    `frame`: the reference-frame snapshot the exporter adds to the state's document (R19).
    """
    rows = []
    for label, row in state['markers'].items():
        normal = row['normal'] if np.linalg.norm(row['normal']) >= .5 else ('', '', '')
        rows.append(dict(label=label, vertex=row['vertex'], placed=1, x=row['target'][0], y=row['target'][1],
                         z=row['target'][2], weight=row['weight'], bone_x=row['bone'][0], bone_y=row['bone'][1],
                         bone_z=row['bone'][2], tissue_depth_mm=row['depth'], tissue_source=row['source'],
                         use_for_fit=int(row['included']), bone_status=row['bone_status'],
                         mapping_reviewed=int(row['mapping_reviewed']), mapping_source='operator-selected',
                         marker_notes='', bone_source_id=row['bone_source_id'],
                         bone_source_geometry_sha256=row['placement_sha256'], bone_anatomy='CRANIUM',
                         articulation_reviewed=1, sigma_n_mm=row['sigma_n'],
                         sigma_t_mm='' if row['sigma_t'] is None else row['sigma_t'], constraint=row['constraint'],
                         normal_x=normal[0], normal_y=normal[1], normal_z=normal[2]))
    document = state['skull'].get('craniometry')
    if document is not None and frame is not None:
        document = dict(document, reference_frame=frame)
    meta = dict(case_id='c1', observer_id='o1', protocol_id='p1', model_sha256=state['case']['donor_hash'],
                bone_sources=[dict(id='vault', name='Vault', geometry_sha256=GEOMETRY)], workflow=state,
                fit_settings=dict(guided_solver.FIT_SETTINGS,
                                  craniometry_sha256=None if document is None else cm.document_sha256(document)))
    if document is not None:
        meta['craniometry'] = document
    return rows, meta


def exported_case(tmp_path, model_path, model, frame=None):
    state = chord_case(model, sha256_file(model_path))
    rows, meta = exported_rows(state, frame)
    csv = tmp_path / 'markers.csv'
    write_marker_csv_v4(csv, rows, meta)
    return csv, state


def test_guided_export_equals_cli_on_exported_csv(tmp_path, mm_model, monkeypatch):
    """C6 in one runtime: the guided face and the CLI on the exported CSV v4 are bit-identical."""
    import gnm_reconstruct
    from cranio import pipeline
    model = GNMBackend(str(mm_model)).load()
    # The CSV document carries the reference frame, as the exporter writes it; its SHA-256 covers it.
    csv, state = exported_case(tmp_path, mm_model, model, frame=FRAME)
    guided, _, report = guided_solver.deform(model, state)
    assert sorted(chord['name'] for chord in report['chords']) == ['eu-eu', 'g – op']
    faces = []
    real = pipeline.export_obj

    def capture(path, vertices, triangles, **kwargs):
        faces.append(np.array(vertices, copy=True))
        return real(path, vertices, triangles, **kwargs)
    monkeypatch.setattr(pipeline, 'export_obj', capture)
    output = tmp_path / 'cli' / 'face.obj'
    assert gnm_reconstruct.main(['--input', str(csv), '--npz', str(mm_model), '--output', str(output)]) == 0
    assert faces and all(np.array_equal(face, guided) for face in faces)
    cli = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    assert sorted(chord['name'] for chord in cli['solver']['chords']) == ['eu-eu', 'g – op']
    assert not any('Fit settings differ' in warning for warning in cli.get('warnings', []))
    # A solver workflow is not a signed donor case: no donor replay notice.
    assert not any('cranio.donor_fit' in warning for warning in cli.get('warnings', []))


@pytest.mark.parametrize('extra_mm, signs', [(0., '='), (-3., '<'), (3., '')])
def test_cli_warns_once_about_a_skin_distance_without_room_for_tissue(tmp_path, mm_model, extra_mm, signs):
    import gnm_reconstruct
    state = chord_case(GNMBackend(str(mm_model)).load(), sha256_file(mm_model))
    bone = float(np.linalg.norm(np.subtract(state['markers']['Eurion_Right']['bone'],
                                            state['markers']['Eurion_Left']['bone'])))
    state['skull']['craniometry']['bindings'][0]['target_mm'] = bone + extra_mm
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    csv, output = tmp_path / 'markers.csv', tmp_path / 'cli' / 'face.obj'
    write_marker_csv_v4(csv, *exported_rows(state))
    assert gnm_reconstruct.main(['--input', str(csv), '--npz', str(mm_model), '--output', str(output)]) == 0
    cli = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    named = [warning for warning in cli['warnings'] if warning.startswith(cm.BONE_LENGTH_TARGET)]
    assert named == [f'{cm.BONE_LENGTH_TARGET}: eu-eu · {bone + extra_mm:.2f} {sign} {bone:.2f} mm' for sign in signs]
    assert not any(cm.BONE_LENGTH_OFFSET in warning for warning in cli['warnings'])     # g – op is no pair
    assert 'eu-eu' in [chord['name'] for chord in cli['solver']['chords']]


def test_v4_exchange_checks_sigma_constraint_and_normal(tmp_path, mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = chord_case(model, sha256_file(mm_model))
    for field, value in (('sigma_n_mm', 1.25), ('sigma_t_mm', 3.), ('constraint', 'NORMAL'), ('normal_y', .1)):
        rows, meta = exported_rows(state)
        rows[0][field] = value
        with pytest.raises(ValueError, match='Nasion'):
            write_marker_csv_v4(tmp_path / 'changed.csv', rows, meta)


def test_exchange_ignores_only_the_reference_frame(tmp_path, mm_model):
    """R19: the export adds the reference-frame snapshot the state leaves out; nothing else may differ."""
    model = GNMBackend(str(mm_model)).load()
    state = chord_case(model, sha256_file(mm_model))
    rows, meta = exported_rows(state, frame=FRAME)
    write_marker_csv_v4(tmp_path / 'framed.csv', rows, meta)
    # Ignored on both sides: a state document with another frame, a CSV document with or without one.
    state['skull']['craniometry']['reference_frame'] = dict(FRAME, status='stale')
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    rows, meta = exported_rows(state, frame=FRAME)
    write_marker_csv_v4(tmp_path / 'other-frame.csv', rows, meta)
    meta['craniometry'] = {k: v for k, v in meta['craniometry'].items() if k != 'reference_frame'}
    write_marker_csv_v4(tmp_path / 'no-frame.csv', rows, meta)
    for change in (lambda doc: doc['points'][0].update(notes='Moved after review'),
                   lambda doc: doc.update(observer_id='o2'),
                   lambda doc: doc['bone_sources'].append(dict(id='extra', geometry_sha256='d' * 64))):
        rows, meta = exported_rows(state, frame=FRAME)
        meta['craniometry'] = copy.deepcopy(meta['craniometry'])
        change(meta['craniometry'])
        with pytest.raises(ValueError, match='Craniometry document differs'):
            write_marker_csv_v4(tmp_path / 'changed.csv', rows, meta)


def test_exchange_refuses_a_craniometry_document_other_than_the_reviewed_one(tmp_path, mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = chord_case(model, sha256_file(mm_model))
    rows, meta = exported_rows(state)
    meta['craniometry'] = copy.deepcopy(meta['craniometry'])
    meta['craniometry']['bindings'][0]['sigma_mm'] = 2.5
    with pytest.raises(ValueError, match='[Cc]raniometry'):
        write_marker_csv_v4(tmp_path / 'changed.csv', rows, meta)
    # A state without its own document: the CSV document must not bring chords into the fit.
    state = solver_state(model)
    state['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=sha256_file(mm_model))
    state['diagnostic'] = dict(geometry={'vault': GEOMETRY}, findings=[])
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    rows, meta = exported_rows(state)
    write_marker_csv_v4(tmp_path / 'plain.csv', rows, meta)
    document = chord_case(model, sha256_file(mm_model))['skull']['craniometry']
    del document['donor_distances']      # only the enabled reviewed binding is left
    meta['craniometry'] = document
    with pytest.raises(ValueError, match='chords'):
        write_marker_csv_v4(tmp_path / 'chords.csv', rows, meta)


def test_cli_fits_a_v3_manual_donor_csv_with_the_solver(tmp_path, monkeypatch):
    """R16: a workflow CSV runs the pipeline; only python -m cranio.donor_fit replays the donor."""
    import gnm_reconstruct
    from cranio import pipeline
    called = []
    monkeypatch.setattr(pipeline, '_run_pipeline', lambda cfg: called.append(cfg.input) or 0)
    monkeypatch.setattr(donor_fit, 'main', lambda argv=None: pytest.fail('routed to the donor replay'))
    csv = tmp_path / 'workflow.csv'
    csv.write_text('# gnm-marker-csv v3\n# ' + json.dumps({'workflow': {'method': 'manual_donor'}}) + '\n',
                   encoding='utf-8')
    assert gnm_reconstruct.main(['--input', str(csv)]) == 0
    assert called == [str(csv)]


@pytest.mark.filterwarnings('ignore:Install `pyyaml`:UserWarning')  # numpy show_config in the report
def test_cli_on_a_signed_v3_manual_donor_csv_warns_and_names_the_donor_replay(tmp_path, model_file, caplog):
    """R16 + R21: the real pipeline fits a signed donor CSV with the solver and says the face differs."""
    import gnm_reconstruct
    model = GNMBackend(str(model_file)).load()
    state = donor_state(model)
    rows = []
    for label, row in state['markers'].items():
        row.update(bone_status='observed', source='Fixture')
        rows.append(dict(label=label, vertex=row['vertex'], placed=1, x=row['target'][0], y=row['target'][1],
                         z=row['target'][2], weight=row['weight'], bone_x=row['bone'][0], bone_y=row['bone'][1],
                         bone_z=row['bone'][2], tissue_depth_mm=row['depth'], tissue_source='Fixture', use_for_fit=1,
                         bone_status='observed', mapping_reviewed=1))
    digest = sha256_file(model_file)
    state['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=digest)
    state = signed(model, state)
    state['diagnostic']['geometry'] = {}
    state = _accept(state, state['diagnostic'])
    assert workflow.is_signed_donor_case(state)
    csv = tmp_path / 'signed.csv'
    write_marker_csv_v3(csv, rows, dict(case_id='c1', observer_id='o1', protocol_id='p1', model_sha256=digest,
                                        bone_sources=[], workflow=state))
    output = tmp_path / 'cli' / 'face.obj'
    with caplog.at_level('WARNING', logger='cranio.pipeline'):
        assert gnm_reconstruct.main(['--input', str(csv), '--npz', str(model_file), '--output', str(output)]) == 0
    replay = f'python -m cranio.donor_fit --input {csv}'
    console = [r.getMessage() for r in caplog.records if r.levelname == 'WARNING' and replay in r.getMessage()]
    assert len(console) == 1 and 'differs from the signed donor face' in console[0], caplog.text
    report = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    notice, = [warning for warning in report['warnings'] if replay in warning]
    assert notice in console[0] and notice in output.with_name('face_statistici.txt').read_text(encoding='utf-8')
    assert report['solver']['revision'] == SOLVER_REVISION


EYE_RULE = 'eyes_guyomarch_2012'
EYE_AGE = dict(schema_version=1, range_years=[30, 50], method='Synthetic age method',
               source='Synthetic age source', reviewed=True)


def eye_document(model_sha256, points, in_fit=True):
    """A craniometry document with the twelve Guyomarc'h points on the 'vault' source."""
    document = cm.empty_document('c1')
    document.update(observer_id='o1', protocol_id='p1', model_sha256=model_sha256,
                    bone_sources=[dict(id='vault', geometry_sha256=GEOMETRY)])
    document['points'] = [dict(code=code, xyz_mm=[float(v) for v in xyz], status='observed',
                               definition_reviewed=True, notes='', source_id='vault',
                               source_geometry_sha256=GEOMETRY,
                               definition_text='Synthetic definition, not anatomical evidence',
                               definition_source='Synthetic software test') for code, xyz in points.items()]
    document['feature_rules'] = {EYE_RULE: dict(in_fit=in_fit, sigma_ap_mm=2.3, sigma_frontal_mm=1.4)}
    return document


def eye_case(model, model_sha256, points, age=(30, 50)):
    """A ready solver state whose document puts the eyes in the fit, with the declared age it fitted."""
    state = solver_state(model)
    state['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=model_sha256)
    state['skull'].update(craniometry=eye_document(model_sha256, points),
                          eye_age_range_years=None if age is None else list(age))
    state['diagnostic'] = dict(geometry={'vault': GEOMETRY}, findings=[])
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    return state


def test_state_eyes_are_the_eye_observations_of_its_document():
    from cranio.eye_observations import eye_observations
    from test_constructions_eyes import P
    state = dict(skull=dict(craniometry=eye_document('a' * 64, P), eye_age_range_years=[30, 50]))
    expected = eye_observations(state['skull']['craniometry'], (30, 50), vertex_count=17821)
    assert len(expected[0]) == 2 and guided_solver.eyes_from_state(state, 17821) == expected
    # An unreviewed estimate the workflow recorded adds a note to the rows, the same observations.
    state['skull']['eye_age_reviewed'] = False
    observations, rows = guided_solver.eyes_from_state(state, 17821)
    assert observations == expected[0]
    assert all('declared age not reviewed' in note for row in rows for note in row['notes'][-1:])
    del state['skull']['eye_age_reviewed']
    state['skull']['eye_age_range_years'] = None
    observations, rows = guided_solver.eyes_from_state(state, 17821)
    assert observations == [] and [row['reason'] for row in rows] == ['age not declared'] * 2
    # Eyes out of the fit, or no document: no observation and no rows.
    state['skull']['craniometry']['feature_rules'][EYE_RULE]['in_fit'] = False
    assert guided_solver.eyes_from_state(state, 17821) == ([], None)
    assert guided_solver.eyes_from_state(dict(skull={}), 17821) == ([], None)


def test_eyes_out_of_the_fit_leave_the_guided_fit_unchanged(mm_model):
    model = GNMBackend(str(mm_model)).load()
    state = chord_case(model, sha256_file(mm_model))
    vertices, magnitudes, report = guided_solver.deform(model, state)
    assert 'eyes' not in report
    disabled = copy.deepcopy(state)
    disabled['skull']['craniometry']['feature_rules'] = {
        EYE_RULE: dict(in_fit=False, sigma_ap_mm=2.3, sigma_frontal_mm=1.4)}
    again, again_magnitudes, again_report = guided_solver.deform(model, disabled)
    np.testing.assert_array_equal(again, vertices)
    np.testing.assert_array_equal(again_magnitudes, magnitudes)
    assert again_report == report


def test_exchange_carries_the_eyes_of_the_reviewed_fit(tmp_path, mm_model):
    from test_constructions_eyes import P
    model = GNMBackend(str(mm_model)).load()
    digest = sha256_file(mm_model)
    state = eye_case(model, digest, P)
    rows, meta = exported_rows(state)
    meta['age_at_death_estimate'] = EYE_AGE
    write_marker_csv_v4(tmp_path / 'eyes.csv', rows, meta)
    # The CLI reads the age from the CSV: it must be the age the guided fit used.
    other = dict(meta, age_at_death_estimate=dict(EYE_AGE, range_years=[40, 60]))
    with pytest.raises(ValueError, match='Age declaration'):
        write_marker_csv_v4(tmp_path / 'other-age.csv', rows, other)
    undeclared = {key: value for key, value in meta.items() if key != 'age_at_death_estimate'}
    with pytest.raises(ValueError, match='Age declaration'):
        write_marker_csv_v4(tmp_path / 'no-age.csv', rows, undeclared)
    # The state's eye bone sources must be the reviewed source geometry.
    stale = copy.deepcopy(state)
    stale['skull']['craniometry']['bone_sources'][0]['geometry_sha256'] = 'c' * 64
    stale['diagnostic']['inputs'] = workflow.input_digest(stale)
    rows, meta = exported_rows(stale)
    meta['age_at_death_estimate'] = EYE_AGE
    with pytest.raises(ValueError, match='Eye bone sources'):
        write_marker_csv_v4(tmp_path / 'stale.csv', rows, meta)
    # A state without its own document: the CSV document must not bring the eyes into the fit.
    plain = solver_state(model)
    plain['case'].update(case_id='c1', observer_id='o1', protocol_id='p1', donor_hash=digest)
    plain['diagnostic'] = dict(geometry={'vault': GEOMETRY}, findings=[])
    plain['diagnostic']['inputs'] = workflow.input_digest(plain)
    rows, meta = exported_rows(plain)
    meta.update(craniometry=eye_document(digest, P), age_at_death_estimate=EYE_AGE)
    with pytest.raises(ValueError, match='Eyes in the fit'):
        write_marker_csv_v4(tmp_path / 'eyes-outside.csv', rows, meta)


def _exported_eye_case(path, model, estimate, csv):
    """A reviewed case with the eyes in the fit on the official model, exported to `csv`; returns its state."""
    from cranio.eye_observations import CORNEA_VERTEX
    from test_constructions_eyes import P
    mu = model.mu.astype(float)
    # The hand fixture P is (left, anterior, superior); the model frame is (left, up, anterior).
    # A similarity copy puts each oa 3 mm anterior of the template cornea.
    to_model = np.array([[1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
    scale = np.linalg.norm(mu[CORNEA_VERTEX['L']] - mu[CORNEA_VERTEX['R']]) / 71.232
    origin = ((mu[CORNEA_VERTEX['L']] + mu[CORNEA_VERTEX['R']]) / 2 + [0., 0., 3.]
              - scale * to_model @ np.array([0., 80.468, 20.124]))
    points = {code: origin + scale * to_model @ np.asarray(xyz, dtype=float) for code, xyz in P.items()}
    digest = sha256_file(path)
    years = None if estimate is None else estimate['range_years']
    state = eye_case(model, digest, points, age=years)
    if years is not None:
        state['skull']['eye_age_reviewed'] = estimate['reviewed']
    # On the official donor a reviewed correspondence carries its receipt.
    from cranio.mapping import correspondence_key
    for label, row in state['markers'].items():
        row['mapping_receipt'] = correspondence_key(label, row['vertex'], digest)
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    rows, meta = exported_rows(state)
    if estimate is not None:
        meta['age_at_death_estimate'] = estimate
    write_marker_csv_v4(csv, rows, meta)
    return state


@pytest.mark.integration
@pytest.mark.parametrize('estimate', [EYE_AGE, step_estimate('30')], ids=['age-file', 'case-step'])
def test_guided_eyes_equal_cli_on_exported_csv(tmp_path, monkeypatch, estimate):
    """C6 with the eyes in the fit: the guided face and the CLI on the exported CSV v4 are bit-identical."""
    import gnm_reconstruct
    from cranio import pipeline
    from cranio.eye_observations import EYE_LABELS
    path, csv = _official_model(), tmp_path / 'markers.csv'
    model = GNMBackend(path).load()
    state = _exported_eye_case(path, model, estimate, csv)
    guided, _, report = guided_solver.deform(model, state)
    assert set(EYE_LABELS) <= set(report['markers'])
    assert [row['status'] for row in report['eyes']] == ['in_fit', 'in_fit']
    faces = []
    real = pipeline.export_obj

    def capture(output, vertices, triangles, **kwargs):
        faces.append(np.array(vertices, copy=True))
        return real(output, vertices, triangles, **kwargs)
    monkeypatch.setattr(pipeline, 'export_obj', capture)
    output = tmp_path / 'cli' / 'face.obj'
    assert gnm_reconstruct.main(['--input', str(csv), '--npz', path, '--output', str(output)]) == 0
    assert faces and all(np.array_equal(face, guided) for face in faces)
    cli = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    assert [row['status'] for row in cli['feature_constructions']['eyes']] == ['in_fit', 'in_fit']
    assert set(EYE_LABELS) <= {marker['label'] for marker in cli['solver']['markers']}


@pytest.mark.integration
@pytest.mark.parametrize('estimate, cause', [
    (None, 'The case was reviewed without an age. Enter the years in Blender at the Case step'),
    (dict(EYE_AGE, range_years=None, reviewed=False), 'The age file has no range in years. Add it to the file, or clear '
                                                      'the file in Blender to use the years of the Case step')],
    ids=['no-age', 'file-without-range'])
def test_a_reviewed_case_without_an_age_goes_back_to_blender(tmp_path, estimate, cause):
    """--case-metadata would put the eyes in a face other than the reviewed one, so it is not the advice here."""
    import gnm_reconstruct
    path, csv, output = _official_model(), tmp_path / 'markers.csv', tmp_path / 'cli' / 'face.obj'
    _exported_eye_case(path, GNMBackend(path).load(), estimate, csv)
    assert gnm_reconstruct.main(['--input', str(csv), '--npz', path, '--output', str(output)]) == 0
    report = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    warning, = (text for text in report['warnings'] if 'age not declared' in text)
    assert warning.endswith(f'(age not declared). {cause}; then run diagnostics again and export')


@pytest.mark.integration
def test_flagged_guided_eye_gets_the_eye_message():
    """A C1-flagged eye blocks with its own remedy, not the marker 'reposition or exclude'."""
    from cranio.eye_observations import CORNEA_VERTEX, EYE_FLAGGED_MESSAGE, EYE_LABEL
    from test_constructions_eyes import P
    path = _official_model()
    model = GNMBackend(path).load()
    mu = model.mu.astype(float)
    to_model = np.array([[1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
    scale = np.linalg.norm(mu[CORNEA_VERTEX['L']] - mu[CORNEA_VERTEX['R']]) / 71.232
    origin = ((mu[CORNEA_VERTEX['L']] + mu[CORNEA_VERTEX['R']]) / 2 + [0., 0., 3.]
              - scale * to_model @ np.array([0., 80.468, 20.124]))
    # The left orbit 30 mm anterior: its oa lands far in front of any cornea the face can reach.
    points = {code: origin + scale * to_model @ np.asarray(xyz, dtype=float)
              + ([0., 0., 30.] if code in ('d_L', 'ec_L', 'sk_L', 'dlom_L') else 0.) for code, xyz in P.items()}
    _, _, report = guided_solver.deform(model, eye_case(model, sha256_file(path), points))
    assert report['markers'][EYE_LABEL['L']]['flagged']
    eye = [f for f in report['findings'] if f.get('label') == EYE_LABEL['L']]
    assert eye == [dict(label=EYE_LABEL['L'], blocking=True, message=EYE_FLAGGED_MESSAGE)]
    assert all('reposition' not in f['message'] for f in eye)
