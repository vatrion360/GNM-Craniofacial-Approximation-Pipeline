"""Eyes in the CLI fit and the nose constructions in the CLI report.

The official-model cases are synthetic engineering checks, not anatomical validation: the
craniometry points are a similarity copy of the hand fixture, placed so that oa lands 3 mm
anterior of each template cornea, and the whole case is rigidly moved off the model axes.
"""
import json
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from pytest import approx

from cranio import craniometry as cm
from cranio.eye_observations import CORNEA_VERTEX, EYE_LABEL, EYE_LABELS, RULE_ID
from cranio.pipeline import EYES_LEFT_OUT, _marker_count
from cranio.solver import Observation
from test_constructions_eyes import P, _rot

NOSE_METHODS = ['nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010', 'nose_tedeschi_oliveira_2016']
PRONASALE_VERTEX = 12296
SHA = 'e' * 64
R0 = _rot([1, 3, .5], 15)
T0 = np.array([4., -12., 25.])
AGE = dict(schema_version=1, range_years=[30, 50], method='synthetic method',
           source='synthetic fixture', reviewed=True)
# P is (lateral-left, anterior, superior); the GNM model frame is (left, up, anterior).
P_TO_MODEL = np.array([[1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
P_OA_MID = np.array([0., 80.468, 20.124])  # mean of the hand-computed oa_L and oa_R
P_OA_SPAN = 71.232  # oa_L - oa_R in the hand fixture
OA_OFFSET_MM = np.array([0., 0., 3.])  # model anterior
LEFT_ORBIT = ('d_L', 'ec_L', 'sk_L', 'dlom_L')


def test_marker_count_ignores_eye_observations():
    markers = [Observation(f'P{i}', i, (0., 0., float(i)), 1., 1.) for i in range(3)]
    eyes = [Observation(EYE_LABEL[s], CORNEA_VERTEX[s], (0., 0., 0.), 2.3, 1.4, normal=(0., 0., 1.))
            for s in 'LR']
    assert _marker_count(markers + eyes) == 3
    assert _marker_count(eyes) == 0


def _model_path():
    path = os.environ.get('GNM_MODEL_PATH')
    if not path or not Path(path).is_file():
        pytest.skip('Set GNM_MODEL_PATH to the reviewed official v3 asset')
    return path


def _world(points):
    return np.asarray(points, dtype=float) @ R0.T + T0


def _write_profile(path, model, mu):
    """A reviewed synthetic profile constraint 2 mm anterior of one midline template edge.

    The marker-preservation weight is zero, so an accepted refinement moves the whole face,
    corneas included, away from the solver's vertices.
    """
    from cranio.backend.gnm_backend import OFFICIAL_V3_SHA256
    from cranio.profile import empty_manifest
    median = model.mirror_indices == np.arange(model.vertex_count)
    tri = np.asarray(model.triangles)
    edges = np.concatenate([tri[:, [i, j]] for i, j in ((0, 1), (1, 2), (2, 0))])
    a, b = (int(v) for v in edges[median[edges[:, 0]] & median[edges[:, 1]]][0])
    manifest = empty_manifest()
    manifest.update(model_sha256=OFFICIAL_V3_SHA256, case_id='eyes-case', source='Synthetic pipeline fixture',
                    mapping_reviewed=True, mandible_reviewed=True,
                    plane=dict(origin_mm=_world(mu[a]).tolist(), normal_world=(R0 @ [1., 0., 0.]).tolist(),
                               source='Synthetic wide plane band', reviewed=True),
                    plane_tolerance_mm=1000., segments=[[a, b]], strength=30., delta_regularization=1.,
                    marker_preservation_weight=0., marker_displacement_limit_mm=1000.)
    manifest['samples'] = [dict(label=label, bone_xyz_mm=_world(mu[v] + [0., 0., 2.]).tolist(),
                                normal_world=(R0 @ [0., 0., 1.]).tolist(), source_id='vault',
                                source_geometry_sha256=SHA, status='observed', reviewed=True, depth_mm=0.,
                                sd_mm=1., tissue_source='Synthetic zero offset', direction='bone_normal')
                           for label, v in (('Glabella', a), ('Menton', b))]
    path.write_text(json.dumps(manifest), encoding='utf-8')


def _write_case(directory, model_path, *, in_fit, left_shift_mm=0., manifest=True, age=AGE, profile=False):
    """Template markers with 5 mm bone positions, a craniometry document and a declared adult age.

    `manifest` writes the current bone-source manifest into the CSV metadata; the document's own
    bone_sources never decide on their own whether a bone point is current. `profile` adds a
    reviewed profile constraint (profile.json) and the case fields it requires.
    """
    from cranio.backend import GNMBackend
    from cranio.backend.gnm_backend import OFFICIAL_V3_SHA256
    from cranio.io_csv import write_marker_csv_v3
    directory.mkdir(parents=True)
    backend = GNMBackend(model_path)
    model = backend.load()
    mu = model.mu.astype(float)
    centre = mu.mean(axis=0)
    rows = []
    for label, vertex in backend.landmark_vertex_map.items():
        skin = mu[vertex]
        bone = skin - 5. * (skin - centre) / np.linalg.norm(skin - centre)
        (x, y, z), (bx, by, bz) = _world(skin), _world(bone)
        rows.append(dict(label=label, vertex=int(vertex), placed=1, x=x, y=y, z=z, weight=1,
                         bone_x=bx, bone_y=by, bone_z=bz, tissue_depth_mm=5.,
                         tissue_source='synthetic test'))
    markers = directory / 'markers.csv'
    metadata = {'model_sha256': OFFICIAL_V3_SHA256}
    if manifest:
        metadata['bone_sources'] = [dict(id='vault', geometry_sha256=SHA)]
    if profile:
        metadata.update(case_id='eyes-case', mandible_articulation_reviewed=True)
        _write_profile(directory / 'profile.json', model, mu)
    write_marker_csv_v3(markers, rows, metadata)

    scale = np.linalg.norm(mu[CORNEA_VERTEX['L']] - mu[CORNEA_VERTEX['R']]) / P_OA_SPAN
    cornea_mid = (mu[CORNEA_VERTEX['L']] + mu[CORNEA_VERTEX['R']]) / 2
    origin = cornea_mid + OA_OFFSET_MM - scale * P_TO_MODEL @ P_OA_MID
    anterior = R0 @ np.array([0., 0., 1.])
    document = cm.empty_document('eyes-case')
    document['bone_sources'] = [dict(id='vault', geometry_sha256=SHA)]
    base = dict(source_id='vault', source_geometry_sha256=SHA, definition_reviewed=True,
                definition_text='Synthetic definition, not anatomical evidence',
                definition_source='Synthetic software test', status='observed')
    document['points'] = []
    for code, xyz in P.items():
        point = _world(origin + scale * P_TO_MODEL @ np.asarray(xyz, dtype=float))
        if code in LEFT_ORBIT:
            point = point + left_shift_mm * anterior
        document['points'].append(dict(base, code=code, xyz_mm=point.tolist()))
    document['feature_rules'] = {RULE_ID: {'in_fit': in_fit, 'sigma_ap_mm': 2.3,
                                           'sigma_frontal_mm': 1.4}}
    craniometry = directory / 'craniometry.json'
    craniometry.write_text(json.dumps(document), encoding='utf-8')
    case = directory / 'case.json'
    case.write_text(json.dumps({'age_at_death_estimate': age}), encoding='utf-8')
    return markers, craniometry, case


def _run(directory, model_path, *, in_fit=True, left_shift_mm=0., exclude_outliers=False, manifest=True,
         age=AGE, profile=False):
    from cranio.config import PipelineConfig
    from cranio.pipeline import run_pipeline
    markers, craniometry, case = _write_case(directory, model_path, in_fit=in_fit, left_shift_mm=left_shift_mm,
                                             manifest=manifest, age=age, profile=profile)
    cfg = PipelineConfig(input=str(markers), npz=model_path, output=str(directory / 'face.obj'),
                         output_stats=str(directory / 'report.txt'), sigma_n_mm=1., sigma_t_mm=1.,
                         craniometry=str(craniometry), case_metadata=str(case),
                         exclude_outliers=exclude_outliers,
                         profile_constraint=str(directory / 'profile.json') if profile else None)
    code = run_pipeline(cfg)
    assert code == 0
    report = json.loads(Path(cfg.output_json).read_text(encoding='utf-8'))
    vertices = np.array([[float(v) for v in line.split()[1:]]
                         for line in Path(cfg.output).read_text().splitlines() if line.startswith('v ')])
    return SimpleNamespace(code=code, report=report, vertices=vertices,
                           text=Path(cfg.output_stats).read_text(encoding='utf-8'))


@pytest.fixture(scope='module')
def eye_runs(tmp_path_factory):
    model_path = _model_path()
    root = tmp_path_factory.mktemp('eyes')
    return dict(in_fit=_run(root / 'in_fit', model_path, in_fit=True),
                disabled=_run(root / 'disabled', model_path, in_fit=False))


@pytest.mark.integration
def test_eyes_enter_fit(eye_runs):
    fitted, disabled = eye_runs['in_fit'], eye_runs['disabled']
    eyes = fitted.report['feature_constructions']['eyes']
    assert [row['status'] for row in eyes] == ['in_fit', 'in_fit']
    assert [row['label'] for row in eyes] == [EYE_LABEL['L'], EYE_LABEL['R']]
    assert [row['status'] for row in disabled.report['feature_constructions']['eyes']] == ['not_in_fit'] * 2
    assert all(row['reason'] == 'eyes not enabled for the fit'
               for row in disabled.report['feature_constructions']['eyes'])
    markers = {m['label']: m for m in fitted.report['solver']['markers']}
    for row in eyes:
        vertex = CORNEA_VERTEX[row['side']]
        target = np.array(row['predicted_mm'])
        assert np.linalg.norm(fitted.vertices[vertex] - target) < np.linalg.norm(disabled.vertices[vertex] - target)
        assert row['fitted_mm'] == approx(fitted.vertices[vertex].tolist(), abs=1e-5)
        assert row['z'] == markers[row['label']]['z']
        residual = np.array(row['fitted_mm']) - target
        axes = row['residual_axes_mm']
        assert set(axes) == {'superoinferior', 'mediolateral', 'anteroposterior'}
        assert axes['anteroposterior'] == approx(residual @ np.array(row['axes']['anterior']))
        assert np.linalg.norm(list(axes.values())) == approx(np.linalg.norm(residual))
        assert not any(note.startswith('declared age') for note in row['notes'])
    assert [o['label'] for o in fitted.report['landmarks']].count(EYE_LABEL['L']) == 0
    assert 'Guyomarch2012_OculusAnterius_Left' in fitted.text
    assert 'eyes not enabled for the fit' in disabled.text


@pytest.mark.integration
def test_eye_residuals_use_the_exported_face_after_profile_refinement(eye_runs, tmp_path):
    """fitted_mm / residual_axes_mm come from face.obj (v_final), like the nose deviations; z stays the solver's."""
    from cranio.pipeline import EYE_REFINED_NOTE
    run = _run(tmp_path / 'profile', _model_path(), profile=True)
    assert run.report['marker_metadata']['profile_constraint']['status'] == 'accepted'
    markers = {m['label']: m for m in run.report['solver']['markers']}
    unrefined = {row['side']: row for row in eye_runs['in_fit'].report['feature_constructions']['eyes']}
    for row in run.report['feature_constructions']['eyes']:
        assert row['status'] == 'in_fit'
        assert row['fitted_mm'] == approx(run.vertices[CORNEA_VERTEX[row['side']]].tolist(), abs=1e-5)
        # The accepted refinement moved the cornea: face.obj is not the solver's face here.
        assert np.linalg.norm(np.subtract(row['fitted_mm'], unrefined[row['side']]['fitted_mm'])) > 1e-3
        residual = np.subtract(row['fitted_mm'], row['predicted_mm'])
        assert row['residual_axes_mm']['anteroposterior'] == approx(residual @ np.array(row['axes']['anterior']))
        assert row['z'] == markers[row['label']]['z']
        assert EYE_REFINED_NOTE in row['notes']
    assert EYE_REFINED_NOTE in run.text
    assert not any(EYE_REFINED_NOTE in row['notes'] for row in unrefined.values())


@pytest.mark.integration
def test_unreviewed_or_old_age_is_noted_not_refused(tmp_path):
    from cranio.rules.eyes import AGE_NOT_REVIEWED_NOTE
    above = 'declared age upper bound 100 years exceeds the article sample (18-95 years)'
    run = _run(tmp_path / 'old', _model_path(), age=dict(AGE, range_years=[60, 100], reviewed=False))
    eyes = run.report['feature_constructions']['eyes']
    assert [row['status'] for row in eyes] == ['in_fit', 'in_fit']
    for row in eyes:
        assert AGE_NOT_REVIEWED_NOTE in row['notes'] and above in row['notes']
    assert AGE_NOT_REVIEWED_NOTE in run.text and above in run.text


@pytest.mark.integration
def test_the_case_step_age_gives_the_face_of_a_documented_age(tmp_path):
    from cranio.age_context import step_estimate
    typed = _run(tmp_path / 'typed', _model_path(), age=step_estimate('30'))
    documented = _run(tmp_path / 'documented', _model_path(), age=dict(AGE, range_years=[30, 30]))
    for run in (typed, documented):
        assert [row['status'] for row in run.report['feature_constructions']['eyes']] == ['in_fit', 'in_fit']
        assert _eye_warnings(run) == []
    np.testing.assert_array_equal(typed.vertices, documented.vertices)


@pytest.mark.integration
def test_eyes_left_out_without_an_age_name_the_remedy(tmp_path):
    run = _run(tmp_path / 'no_age', _model_path(), age=None)
    assert _eye_warnings(run) == [
        EYES_LEFT_OUT + f"{EYE_LABEL['L']} (age not declared); {EYE_LABEL['R']} (age not declared). "
        'Enter the age in years at the Case step before the export, or pass --case-metadata']


@pytest.mark.integration
def test_eyes_left_out_by_an_age_file_without_a_range(tmp_path):
    """Neither the Case step, which the chosen file overrules, nor another age file, a conflict, can help."""
    run = _run(tmp_path / 'no_range', _model_path(), age=dict(AGE, range_years=None, reviewed=False))
    warning, = _eye_warnings(run)
    assert warning.endswith('(age not declared). The age file has no range in years. Add it to the file, or clear '
                            'the file in Blender to use the years of the Case step; then run diagnostics again and '
                            'export')


@pytest.mark.integration
def test_eye_points_need_the_current_csv_manifest(tmp_path):
    """A CSV without a bone-source manifest refuses the eye points, as it refuses the chords."""
    run = _run(tmp_path / 'no_manifest', _model_path(), manifest=False)
    for row in run.report['feature_constructions']['eyes']:
        assert row['status'] == 'not_in_fit'
        assert row['reason'].startswith('bone point refused: ')
        assert '(missing or stale bone source)' in row['reason']
    assert not EYE_LABELS & {m['label'] for m in run.report['solver']['markers']}
    assert 'bone point refused: ' in run.text
    left, right = run.report['feature_constructions']['eyes']
    assert _eye_warnings(run) == [EYES_LEFT_OUT + f"{EYE_LABEL['L']} ({left['reason']}); "
                                  f"{EYE_LABEL['R']} ({right['reason']})"]


def _eye_warnings(run):
    return [w for w in run.report['warnings'] if w.startswith(EYES_LEFT_OUT)]


@pytest.mark.integration
def test_eye_warning_only_when_an_enabled_eye_stays_out(eye_runs):
    assert _eye_warnings(eye_runs['in_fit']) == [] and _eye_warnings(eye_runs['disabled']) == []


@pytest.mark.integration
def test_excluded_eye_is_reported(tmp_path):
    run = _run(tmp_path / 'excluded', _model_path(), left_shift_mm=30., exclude_outliers=True)
    left, right = run.report['feature_constructions']['eyes']
    assert left['status'] == 'excluded'
    assert left['reason'] == f"excluded by --exclude-outliers (z = {left['z']:.2f})"
    assert left['z'] > 4.03 and left['fitted_mm'] is None
    assert right['status'] == 'in_fit'
    fitted = [m['label'] for m in run.report['solver']['markers']]
    assert EYE_LABEL['L'] not in fitted and EYE_LABEL['R'] in fitted
    assert len(run.report['landmarks']) == 80
    assert 'excluded by --exclude-outliers' in run.text
    assert _eye_warnings(run) == [EYES_LEFT_OUT + f"{EYE_LABEL['L']} ({left['reason']})"]
    assert _eye_warnings(run)[0] in run.text


@pytest.mark.integration
def test_nose_constructions_reported(eye_runs):
    run = eye_runs['in_fit']
    nose = run.report['feature_constructions']['nose']
    assert [r['method'] for r in nose] == NOSE_METHODS
    for row in nose[1:]:
        assert 'source not verified' in row['notes']
    # No skull: the upper tangent is the exploratory Nasion->Rhinion fallback, and the report says so.
    assert 'upper tangent: no skull samples - Nasion->Rhinion direction' in nose[0]['notes']
    assert 35. < nose[0]['measures']['dist_rhinion_mm'] < 40.
    assert not any('Gerasimov pronasale estimate is implausible' in w for w in run.report['warnings'])
    for row in nose:
        assert row['source'] == 'source not verified'
        deviation = run.vertices[PRONASALE_VERTEX] - np.array(row['predicted_mm'])
        assert row['deviation_mm']['norm'] == approx(np.linalg.norm(deviation), abs=1e-4)
        for name, axis in row['axes'].items():
            assert row['deviation_mm']['axes'][name] == approx(deviation @ np.array(axis), abs=1e-4)
        assert row['method'] in run.text
    assert 'source not verified' in run.text and 'source verified' in run.text
