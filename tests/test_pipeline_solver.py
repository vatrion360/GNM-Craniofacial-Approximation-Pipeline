"""The command-line pipeline on the unified statistical solver."""
from dataclasses import fields
import json

import numpy as np
import pytest

import gnm_reconstruct
from cranio.backend import GNMBackend
from cranio.config import PipelineConfig
from cranio.io_csv import write_marker_csv_v3, write_marker_csv_v4
from cranio.validation import sha256_file

RETIRED_FIELDS = (
    'regularization', 'lambda_base', 'lambda_min', 'lambda_max', 'skip_tps', 'max_correction_mm', 'face_cap_mm',
    'protect_damping', 'scalp_offset_mm', 'dense_weight', 'dense_samples', 'tps_scalp_centres', 'tps_face_centres',
    'no_face_dense', 'no_dense_fit', 'no_dense_tps', 'symmetry_weight', 'distance_weight', 'measurement_weight',
    'prior_soft_sigma', 'prior_soft_weight', 'max_iter', 'tolerance', 'clip_sigma', 'dense_max_rows',
    'dense_nose_weight', 'depth_weighting')


def marker_rows(model_file, displaced=(), depth=None):
    """One row per fixture vertex, at the template; `displaced` maps a label to a shift in mm."""
    mu = np.asarray(GNMBackend(str(model_file)).load().mu, dtype=float)
    centre = mu.mean(axis=0)
    rows = []
    for i, point in enumerate(mu):
        target = point + np.asarray(dict(displaced).get(f'P{i}', np.zeros(3)), dtype=float)
        row = dict(label=f'P{i}', vertex=i, placed=1, x=target[0], y=target[1], z=target[2], weight=1,
                   tissue_source='synthetic software fixture')
        if depth is not None:
            bone = target - depth * (target - centre) / np.linalg.norm(target - centre)
            row.update(bone_x=bone[0], bone_y=bone[1], bone_z=bone[2], tissue_depth_mm=depth)
        rows.append(row)
    return rows


def write_v4(path, model_file, rows=None, **metadata):
    """A v4 CSV with sigma_n = sigma_t = 1 mm on every row."""
    rows = marker_rows(model_file) if rows is None else rows
    for row in rows:
        row.update(sigma_n_mm=1, sigma_t_mm=1, constraint='FULL')
    write_marker_csv_v4(path, rows, dict(model_sha256=sha256_file(model_file), synthetic=True, **metadata))
    return path


def run(tmp_path, model_file, csv, *options, name='run'):
    """Run the CLI; return (exit code, face.obj path, JSON report or None)."""
    output = tmp_path / name / 'face.obj'
    code = gnm_reconstruct.main(['--input', str(csv), '--npz', str(model_file), '--output', str(output), *options])
    report_path = output.with_name('face_report.json')
    report = json.loads(report_path.read_text(encoding='utf-8')) if report_path.exists() else None
    return code, output, report


def test_cli_fits_v4_and_reports_solver(tmp_path, model_file):
    csv = write_v4(tmp_path / 'markers.csv', model_file)
    code, output, report = run(tmp_path, model_file, csv)
    assert code == 0
    assert report['solver']['revision'] == 'gnm-joint-1'
    assert report['solver']['converged'] is True
    assert report['acceptance']['c1']['status'] in ('pass', 'flag', 'not_assessed')
    assert report['sigma_provenance']['sigma_source'] == 'per_marker_csv'
    assert report['chords_skipped'] == []
    assert 'excluded_markers' not in report
    assert report['transform']['scale'] == 1.0
    assert output.read_bytes() == output.with_name('face_statistical.obj').read_bytes()
    assert output.with_name('face_heatmap.ply').exists()


@pytest.mark.parametrize('option', [['--max-iter', '10'], ['--regularization', 'auto'], ['--local-correction'],
                                    ['--depth-weighting', 'sd'], ['--measurement-weight', '1']])
def test_cli_refuses_retired_options(tmp_path, model_file, capsys, option):
    csv = write_v4(tmp_path / 'markers.csv', model_file)
    with pytest.raises(SystemExit) as stop:
        gnm_reconstruct.main(['--input', str(csv), '--npz', str(model_file), *option])
    assert stop.value.code == 2
    assert '5.3.0a1' in capsys.readouterr().err
    assert not list(tmp_path.glob('*.obj'))


def test_every_retired_option_is_refused_and_no_config_field_remains(capsys):
    from cranio.pipeline import RETIRED_OPTIONS
    for option, explanation in RETIRED_OPTIONS.items():
        assert option.startswith('--') and explanation
        with pytest.raises(SystemExit):
            gnm_reconstruct.parse_args(['--input', 'markers.csv', option])
        assert option in capsys.readouterr().err
    assert not set(RETIRED_FIELDS) & {f.name for f in fields(PipelineConfig)}
    defaults = PipelineConfig()
    assert (defaults.sigma_n_mm, defaults.sigma_t_mm, defaults.prior_strength) == (None, None, 1.0)


def test_cli_v3_needs_declaration(tmp_path, model_file, caplog):
    csv = tmp_path / 'markers.csv'
    write_marker_csv_v3(csv, marker_rows(model_file, depth=5.), dict(model_sha256=sha256_file(model_file)))
    code, output, _ = run(tmp_path, model_file, csv, name='undeclared')
    assert code == 2 and not output.exists()
    assert '--sigma-n-mm' in caplog.text
    code, _, report = run(tmp_path, model_file, csv, '--sigma-n-mm', '2', '--sigma-t-mm', '1', name='declared')
    assert code == 0
    assert report['sigma_provenance']['sigma_source'] == 'case_declaration'
    assert report['sigma_provenance']['declared'] == {'sigma_n_mm': 2., 'sigma_t_mm': 1.}
    assert len(report['solver']['markers']) == 12


def test_cli_flags_outlier_without_dropping(tmp_path, model_file):
    rows = marker_rows(model_file, displaced={'P3': [15., 0., 0.]})
    code, _, report = run(tmp_path, model_file, write_v4(tmp_path / 'markers.csv', model_file, rows))
    assert code == 0
    assert report['geometry_quality']['status'] == 'needs_review'
    assert 'P3' in report['acceptance']['blocking_markers']
    assert any('P3' in warning for warning in report['warnings'])
    assert 'P3' in [row['label'] for row in report['landmarks']]
    assert 'P3' in [marker['label'] for marker in report['solver']['markers']]
    assert report['auto_excluded'] == [] and 'excluded_markers' not in report


def test_cli_exclude_outliers_is_sequential_and_reported(tmp_path, model_file):
    rows = marker_rows(model_file, displaced={'P3': [15., 0., 0.], 'P7': [0., 0., -25.]})
    csv = write_v4(tmp_path / 'markers.csv', model_file, rows)
    code, _, report = run(tmp_path, model_file, csv, '--exclude-outliers')
    assert code == 0
    excluded = report['excluded_markers']
    assert [row['label'] for row in excluded] == ['P7', 'P3']
    assert all(row['z'] > row['limit'] for row in excluded)
    assert report['auto_excluded'] == excluded
    fitted = [marker['label'] for marker in report['solver']['markers']]
    assert len(fitted) == 10 and not {'P3', 'P7'} & set(fitted)
    assert not {'P3', 'P7'} & {row['label'] for row in report['landmarks']}
    assert report['solver']['flagged'] == [] and report['acceptance']['flags'] == []
    assert any('P7' in warning and 'P3' in warning for warning in report['warnings'])


def test_cli_warns_when_settings_differ_from_metadata(tmp_path, model_file):
    settings = dict(prior_strength=2, prior_weight=None, identity_subspace='all', prior_sha256=None,
                    craniometry_sha256=None)
    csv = write_v4(tmp_path / 'markers.csv', model_file, fit_settings=settings)
    code, _, report = run(tmp_path, model_file, csv)
    assert code == 0
    assert any('prior_strength' in warning for warning in report['warnings'])
    code, _, report = run(tmp_path, model_file, csv, '--prior-strength', '2', name='matching')
    assert code == 0
    assert not any('Fit settings differ' in warning for warning in report['warnings'])
    assert report['solver']['prior_strength'] == 2.0


@pytest.mark.filterwarnings('ignore:Install `pyyaml`:UserWarning')  # numpy show_config in the report
def test_cli_warns_when_prior_weight_differs_from_metadata(tmp_path, model_file):
    """With a demographic prior, preview and finalize use prior_strength x prior_weight: both are compared."""
    prior = tmp_path / 'prior.npz'
    np.savez(prior, mean=np.array([.6, -.4, .2]), scale=np.ones(3), n_samples=12)
    settings = dict(prior_strength=1., prior_weight=.5, identity_subspace='all', prior_sha256=sha256_file(prior),
                    craniometry_sha256=None)
    csv = write_v4(tmp_path / 'markers.csv', model_file, fit_settings=settings)
    code, _, report = run(tmp_path, model_file, csv, '--prior', str(prior))
    assert code == 0
    assert any('prior_weight = 0.5 in the CSV, 1.0 here' in warning for warning in report['warnings']), report['warnings']
    code, _, report = run(tmp_path, model_file, csv, '--prior', str(prior), '--prior-weight', '0.5', name='matching')
    assert code == 0
    assert not any('Fit settings differ' in warning for warning in report['warnings'])
    assert report['solver']['prior_strength'] == .5


@pytest.mark.filterwarnings('ignore:Install `pyyaml`:UserWarning')  # numpy show_config in the report
def test_prior_weight_without_prior_is_refused(tmp_path, model_file):
    """--prior-weight multiplies only a demographic prior; without --prior it would silently do nothing."""
    csv = write_v4(tmp_path / 'markers.csv', model_file)
    code, output, _ = run(tmp_path, model_file, csv, '--prior-weight', '2')
    assert code == 2 and not output.exists()
    cfg = PipelineConfig(input=str(csv), npz=str(model_file), output=str(tmp_path / 'face.obj'), prior_weight=2.)
    cfg.fill_default_outputs()
    with pytest.raises(ValueError, match='--prior-weight needs --prior'):
        cfg.validate()
    cfg.prior_weight = 1.
    cfg.validate()
