import csv
import io
import os

import numpy as np
import pytest

from cranio import workflow
from cranio.backend import GNMBackend
from cranio.donor_fit import deform
from conftest import ready_state_data


state = ready_state_data


@pytest.mark.parametrize(('change', 'status'), [
    ({}, 'Ready'), ({'placed': False}, 'Unplaced'),
    ({'placement_issue': 'Checking placement source'}, 'Checking placement source'),
    ({'placement_issue': 'Source changed', 'normal_reviewed': False}, 'Check placement'),
    ({'normal_reviewed': False}, 'Review surface normal'), ({'kind': ''}, 'Choose landmark type'),
    # Bone-side status: the correspondence is reviewed in the GNM head step.
    ({'mapping_reviewed': False}, 'Ready'), ({'sigma_t': None}, 'Missing values'),
    # NORMAL and MINIMUM fit the normal direction only: the tangent sigma is not required.
    ({'constraint': 'NORMAL', 'sigma_t': None}, 'Ready'), ({'constraint': 'MINIMUM', 'sigma_t': None}, 'Ready'),
    ({'constraint': 'NORMAL', 'sigma_n': None}, 'Missing values'),
    ({'target_consistent': False}, 'Check target'), ({'included': False, 'placed': False}, 'Excluded'),
])
def test_manual_marker_status(change, status):
    row = dict(state()['markers']['Nasion'], **change)
    assert workflow.marker_status(row) == status


def test_steps_and_versioned_acknowledgement():
    case = state()
    workflow.require_ready(case, through='marker_checks')
    workflow.require_correspondences(case)
    with pytest.raises(ValueError, match=f"Step {workflow.number('gnm_fit')}"):
        workflow.require_ready(case)
    report = dict(inputs=workflow.input_digest(case), findings=[dict(message='Inspect fold')])
    case.update(diagnostic=report, acknowledgement='Inspected', accepted_report=workflow.digest(report))
    assert workflow.evaluate(case)[workflow.number('gnm_fit') - 1][0].warning
    workflow.require_ready(case)
    case['markers']['Nasion']['sigma_t'] = 1.5
    with pytest.raises(ValueError, match='current inputs'):
        workflow.require_ready(case)


def test_correspondence_reviews_follow_the_exact_donor_vertex_and_custom_control():
    from cranio.mapping import OFFICIAL_V3_SHA256, correspondence_key
    case = state()
    case['settings']['correspondence_revision'] = 1
    case['case']['donor_hash'] = OFFICIAL_V3_SHA256
    rows = case['markers']
    rows['Cranio_eu'] = dict(rows['Nasion'], vertex=123)
    for label, row in rows.items():
        row['mapping_receipt'] = correspondence_key(label, row['vertex'], OFFICIAL_V3_SHA256)
    assert not list(workflow.donor_checks(case))
    row = rows['Cranio_eu']
    row['vertex'] += 1
    assert [i.label for i in workflow.donor_checks(case)] == ['Cranio_eu']
    row['vertex'] = 17821
    assert 'outside' in next(workflow.donor_checks(case)).message
    row['included'] = False
    assert not list(workflow.donor_checks(case))
    rows['Nasion']['mapping_receipt'] = rows['Pogonion']['mapping_receipt']
    assert [i.label for i in workflow.donor_checks(case)] == ['Nasion']


@pytest.mark.parametrize(('key', 'change'), [
    ('case', lambda s: s['case'].update(modality='  ')),
    ('skull', lambda s: s['skull'].update(metric=False)),
    ('skull', lambda s: s['skull'].update(measured_mm=11.)),
    ('skull', lambda s: s['skull'].update(unregistered=['fragment'])),
    ('markers', lambda s: s['markers']['Nasion'].update(normal_reviewed=False)),
    ('markers', lambda s: s['markers']['Nasion'].update(kind='')),
    ('markers', lambda s: s['markers']['Nasion'].update(sigma_t=0.)),
    ('markers', lambda s: s['markers']['Nasion'].update(sigma_t=None)),
    ('markers', lambda s: s['markers']['Nasion'].update(constraint='NORMAL', sigma_n=None)),
    ('markers', lambda s: s['markers']['Nasion'].update(sigma_n=float('inf'))),
    ('markers', lambda s: s['markers']['Nasion'].update(note='')),
    ('marker_checks', lambda s: s['markers']['Nasion'].update(included=False, exclusion='')),
    ('marker_checks', lambda s: s['markers']['Nasion'].update(target_consistent=False)),
    ('gnm_fit', lambda s: s['markers']['Nasion'].update(vertex=None)),
    ('gnm_fit', lambda s: s['markers']['Nasion'].update(mapping_reviewed=False)),
])
def test_each_blocker_is_navigable(key, change):
    case = state()
    change(case)
    step = workflow.number(key)
    issues = workflow.evaluate(case)[step-1]
    assert issues and (key in ('case', 'skull') or issues[0].label == 'Nasion')
    with pytest.raises(ValueError, match=f'Step {step}'):
        workflow.require_ready(case)


def test_value_table_partial_edits_and_invalid_last_row():
    stream = io.StringIO()
    writer = csv.DictWriter(stream, ['label', *workflow.VALUE_FIELDS])
    writer.writeheader()
    writer.writerow(dict(label='Nasion', depth='0', source='a,b', note='line one\nline two'))
    row = workflow.read_values(io.StringIO(stream.getvalue()), ['Nasion'])['Nasion']
    assert row['depth'] == 0 and row['sigma_n'] is None and row['note'].endswith('two')
    writer.writerow(dict(label='Pogonion', sigma_t='NaN'))
    with pytest.raises(ValueError, match='Pogonion'):
        workflow.read_values(io.StringIO(stream.getvalue()), ['Nasion', 'Pogonion'])


def test_uncertainty_and_unilateral_constraints(model_file):
    model = GNMBackend(model_file).load()
    case = state()
    case['markers'] = dict(list(case['markers'].items())[:6])
    for row in case['markers'].values():
        row.update(weight=1., target=model.mu[row['vertex']].tolist(), normal=[0., 0., 1.])
    row = list(case['markers'].values())[-1]
    row['constraint'] = 'MINIMUM'
    row['target'][2] -= 5.
    surface, _, report = deform(model, case, diagnostic=True)
    np.testing.assert_allclose(surface, model.mu, atol=1e-8)
    assert report['identity_span_rms_mm'] < 1e-8
    row['target'][2] += 15.
    strong, _, _ = deform(model, case)
    row['sigma_n'] = 15.
    weak, _, _ = deform(model, case)
    index = row['vertex']
    assert strong[index, 2] > weak[index, 2] > model.mu[index, 2]
    row.update(constraint='FULL', sigma_n=1., sigma_t=.1)
    row['target'][0] += 10.
    tight, _, _ = deform(model, case)
    row['sigma_t'] = 20.
    loose, _, _ = deform(model, case)
    assert abs(tight[index, 0]-row['target'][0]) < abs(loose[index, 0]-row['target'][0])


def test_independent_distances_deform_without_endpoint_markers(model_file):
    model = GNMBackend(model_file).load()
    case = state()
    case['markers'] = dict(list(case['markers'].items())[:5])
    for row in case['markers'].values():
        row.update(weight=1., target=model.mu[row['vertex']].tolist(), normal=[0., 0., 1.])
    initial, _, _ = deform(model, case)
    length = float(np.linalg.norm(initial[7] - initial[6]))
    control = dict(name='A–B', vertices=[6, 7], bone_mm=length, offset_mm=6., sigma_mm=.25)
    case['skull']['donor_distances'] = [control]
    with pytest.raises(ValueError, match='solver revision'):
        deform(model, case)
    case['settings']['donor_revision'] = workflow.DISTANCE_DONOR_REVISION
    fitted, _, report = deform(model, case)
    achieved = np.linalg.norm(fitted[7] - fitted[6])
    assert abs(achieved - (length + 6.)) < .25
    assert report['donor_distances'][0]['fitted_mm'] == pytest.approx(achieved)
    np.testing.assert_allclose(fitted[:5], initial[:5], atol=1e-8)
    control.update(vertices=[8, 6], offset_mm=-2., bone_mm=float(np.linalg.norm(initial[8]-initial[6])))
    case['skull']['donor_distances'].append(dict(control, name='A–B', vertices=[6, 7], bone_mm=length, offset_mm=6.))
    fitted, _, report = deform(model, case)
    assert max(abs(r['residual_mm']) for r in report['donor_distances']) < .25
    control['vertices'] = [6, 6]
    with pytest.raises(ValueError, match='distinct'):
        deform(model, case)
    assert any('distinct' in i.message for i in workflow.craniometry_checks(case))
    del case['skull']['donor_distances']
    case['settings']['donor_revision'] = workflow.DONOR_REVISION
    np.testing.assert_array_equal(deform(model, case)[0], initial)


@pytest.mark.parametrize('with_distance', [False, True])
def test_hard_tips_and_projected_constraints(model_file, with_distance):
    model = GNMBackend(model_file).load()
    case = state()
    case['markers'] = dict(list(case['markers'].items())[:7])
    case['settings'].update(donor_revision=workflow.EXACT_DONOR_REVISION, protect=False)
    for i, row in enumerate(case['markers'].values()):
        target = model.mu[i] + np.array([i % 3, -i, 4. * (i % 2)])
        row.update(weight=.4, sigma_n=6., sigma_t=10., target=target.tolist(), normal=[0., 0., 1.])
    rows = list(case['markers'].values())
    rows[5]['constraint'] = 'NORMAL'
    rows[6]['constraint'] = 'MINIMUM'
    if with_distance:
        case['skull']['donor_distances'] = [dict(name='AB', vertices=[8, 9],
            bone_mm=float(np.linalg.norm(model.mu[8] - model.mu[9])), offset_mm=1., sigma_mm=1.)]
    surface, _, report = deform(model, case, diagnostic=True)
    np.testing.assert_allclose(surface[:5], [r['target'] for r in rows[:5]], atol=1e-5, rtol=0)
    assert surface[5, 2] == pytest.approx(rows[5]['target'][2], abs=1e-5)
    assert surface[6, 2] >= rows[6]['target'][2] - 1e-5
    assert report['donor_revision'] == workflow.EXACT_DONOR_REVISION


def test_directional_pose_recovers_similarity_in_world_coordinates():
    from cranio.donor_pose import fit_pose
    from cranio.optimize import weighted_umeyama
    rng = np.random.default_rng(182)
    points = rng.normal(size=(24, 3)) * 40
    rotation = np.array([[0., 0., 1.], [1., 0., 0.], [0., 1., 0.]])
    targets = 1.7 * points @ rotation.T + [1200., -3400., 700.]
    normals = rng.normal(size=points.shape)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    weights = np.linspace(.3, 2., len(points))
    sn = np.linspace(.5, 1.5, len(points))
    scale, rot, t = fit_pose(points, targets, normals, weights, sn, sn[::-1])
    np.testing.assert_allclose(scale * points @ rot.T + t, targets, atol=1e-9, rtol=0)
    assert abs(np.linalg.det(rot) - 1.) < 1e-12
    targets[1, 0] += 15.
    for value, ref in zip(fit_pose(points, targets, normals, weights, sn, sn),
                          weighted_umeyama(points, targets, weights / sn**2)):
        np.testing.assert_array_equal(value, ref)
    # Rotating the observed frame must rotate the fit and its uncertainty axes together.
    scale, rot, t = fit_pose(points, targets, normals, weights, sn, sn[::-1])
    pred = scale * points @ rot.T + t
    displacement = pred - targets
    along = normals * np.sum(normals * displacement, axis=1, keepdims=True)
    forces = weights[:, None] * (along / sn[:, None]**2 +
                                 (displacement - along) / sn[::-1, None]**2)
    # At a fitted similarity, translation, rotation and scale have zero first variation.
    arms = pred - pred.mean(axis=0)
    np.testing.assert_allclose(forces.sum(axis=0), 0., atol=1e-6)
    np.testing.assert_allclose(np.cross(arms, forces).sum(axis=0), 0., atol=1e-4)
    assert abs(np.sum(arms * forces)) < 1e-4
    scale, rot, t = fit_pose(points, targets @ rotation.T, normals @ rotation.T, weights, sn, sn[::-1])
    np.testing.assert_allclose(scale * points @ rot.T + t, pred @ rotation.T, atol=1e-7, rtol=0)


@pytest.mark.integration
def test_official_donor_protected_lips_and_tangential_pogonion():
    from cranio.geometry import build_protected_mask
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        pytest.skip('Set GNM_MODEL_PATH for verified donor mapping')
    backend = GNMBackend(path)
    model = backend.load()
    case = state()
    rows = case['markers']
    for label, row in rows.items():
        vertex = backend.landmark_vertex_map[label]
        row.update(vertex=vertex, target=model.mu[vertex].tolist(), normal=[0., 0., 1.], weight=1.)
    # Exercise the original 48-marker case (the example CSV, old labels via aliases): with all 80
    # catalog markers pinned at the mean, the 32 extra anchors resist the free-lip displacement.
    from pathlib import Path
    from cranio.catalog import canonical_label
    sample = Path(__file__).resolve().parents[1] / 'examples' / 'synthetic_markers.csv'
    with open(sample, encoding='utf-8', newline='') as stream:
        legacy = {canonical_label(r['label']) for r in csv.DictReader(l for l in stream if not l.startswith('#'))}
    assert len(legacy) == 48
    for label in set(rows) - legacy:
        del rows[label]
    lips = {'Prosthion', 'Infradentale'}
    for label in lips:
        rows[label]['constraint'] = 'NORMAL'
        rows[label]['target'][2] += 10.
    surface, _, report = deform(model, case, diagnostic=True)
    assert {f['label'] for f in report['findings'] if f.get('blocking')} == lips
    for label in lips:
        assert report['protected_markers'][label]['sigma_units'] == pytest.approx(10.)
        np.testing.assert_allclose(surface[rows[label]['vertex']], model.mu[rows[label]['vertex']], atol=1e-8)
    report['inputs'] = workflow.input_digest(case)
    case.update(diagnostic=report, acknowledgement='Read', accepted_report=workflow.digest(report))
    with pytest.raises(ValueError, match=f"Step {workflow.number('gnm_fit')}.*Protected vertex"):
        workflow.require_ready(case)
    case['settings']['protect'] = False
    surface, _, report = deform(model, case)
    assert not report['protected_markers']
    for label in lips:
        assert surface[rows[label]['vertex'], 2] > model.mu[rows[label]['vertex'], 2] + 6.
        rows[label]['target'][2] -= 20.
        rows[label]['constraint'] = 'MINIMUM'
    case['settings']['protect'] = True
    _, _, report = deform(model, case)
    assert not any(f.get('blocking') for f in report['findings'])
    for label in lips:
        rows[label]['target'][2] += 10.
        rows[label]['constraint'] = 'FULL'
    chin = rows['Pogonion']
    chin['target'][0] += 12.
    chin.update(sigma_n=.1, sigma_t=1000.)
    mask = build_protected_mask(model.vertex_groups, model.vertex_group_names)
    def mean_protected_motion():
        surface, _, _ = deform(model, case)
        return np.linalg.norm(surface[mask] - model.mu[mask], axis=1).mean()
    loose = mean_protected_motion()
    del case['settings']['donor_revision']
    legacy = mean_protected_motion()
    chin['sigma_t'] = .5
    assert mean_protected_motion() == legacy
    case['settings']['donor_revision'] = workflow.DONOR_REVISION
    tight = mean_protected_motion()
    assert loose < .001 and tight > 100 * loose and legacy > 4.
    print(f'Protected region mean motion (mm): legacy={legacy:.6f}, tight={tight:.6f}, loose={loose:.9f}')
