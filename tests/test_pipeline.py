import json
import socket
import numpy as np
import pytest
from cranio.config import PipelineConfig
from cranio.pipeline import run_pipeline, _nose_constructions, _source_labels
from cranio.validation import sha256_file


def test_complete_offline_run(tmp_path, model_file, marker_file, monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError('Reconstruction must not access the network')
    monkeypatch.setattr(socket, 'create_connection', blocked)
    cfg = PipelineConfig(input=str(marker_file), npz=str(model_file),
                         output=str(tmp_path / 'output' / 'face.obj'), sigma_n_mm=1., sigma_t_mm=1., strict=True)
    assert run_pipeline(cfg) == 0
    report = json.loads(open(cfg.output_json).read())
    assert report['status'] == 'completed'
    assert report['metrics']['final_fit']['rmse_mm'] < .001
    assert report['outputs']['output']['sha256'] == sha256_file(cfg.output)
    assert report['inputs']['model']['sha256'] == sha256_file(model_file)
    assert report['local_correction']['enabled'] is False
    assert report['lambda_selection']['independent_validation'] is False
    assert report['lambda_selection']['method'] == 'fixed prior multiplier'
    assert report['solver']['revision'] == 'gnm-joint-1'
    assert len(report['identity_coefficients']) == 3
    assert run_pipeline(cfg) == 2  # Never silently replace a case.


def test_orientation_provenance_survives_offline_report(tmp_path, model_file, marker_file):
    lines = marker_file.read_text().splitlines()
    metadata = json.loads(lines[1][1:])
    orientation = {'Nasion': {'matches_current_marker': False, 'current_direction': [0., 0., 1.],
        'applied_estimate': {'method_version': 'connected-area-pca-v1', 'radius_mm': 3.,
                            'warnings': ['Boundary needs review'], 'normal': [.6, 0., .8]}}}
    metadata['marker_orientation'] = orientation
    lines[1] = '# '+json.dumps(metadata)
    marker_file.write_text('\n'.join(lines)+'\n')
    cfg = PipelineConfig(input=str(marker_file), npz=str(model_file),
                         output=str(tmp_path/'orientation.obj'), sigma_n_mm=1., sigma_t_mm=1.)
    assert run_pipeline(cfg) == 0
    report = json.loads(open(cfg.output_json).read())
    assert report['marker_metadata']['marker_orientation'] == orientation


@pytest.mark.parametrize('setting,value', [('prior_strength', 0), ('prior_strength', float('nan')),
                                          ('prior_weight', -1.), ('seed', -2), ('sigma_n_mm', -1.),
                                          ('sigma_t_mm', float('inf')), ('sigma_t_mm', None)])
def test_config_failures_are_actionable(tmp_path, model_file, marker_file, setting, value):
    cfg = PipelineConfig(input=str(marker_file), npz=str(model_file), output=str(tmp_path / 'face.obj'),
                         sigma_n_mm=1., sigma_t_mm=1.)
    setattr(cfg, setting, value)
    assert run_pipeline(cfg) == 2
    assert not (tmp_path / 'face.obj').exists()


def test_output_input_collision(tmp_path, model_file, marker_file):
    original = marker_file.read_bytes()
    cfg = PipelineConfig(input=str(marker_file), npz=str(model_file), output=str(marker_file), overwrite=True,
                         sigma_n_mm=1., sigma_t_mm=1.)
    assert run_pipeline(cfg) == 2
    assert marker_file.read_bytes() == original


def test_model_mismatch_fails_before_export(tmp_path, model_file, marker_file):
    text = marker_file.read_text().replace(sha256_file(model_file), '0' * 64)
    marker_file.write_text(text)
    cfg = PipelineConfig(input=str(marker_file), npz=str(model_file), output=str(tmp_path / 'bad.obj'),
                         sigma_n_mm=1., sigma_t_mm=1.)
    assert run_pipeline(cfg) == 2
    assert not (tmp_path / 'bad.obj').exists()


def test_nose_constructions_do_not_fabricate_bone_points():
    rows = _nose_constructions({}, {}, None, np.eye(3), np.zeros(3), np.zeros(3), _source_labels())
    assert [row['method'] for row in rows] == ['nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010',
                                               'nose_tedeschi_oliveira_2016']
    for row in rows:
        assert row['predicted_mm'] is None and row['deviation_mm'] is None and row['primitives'] == []
        assert row['missing'] and 'no explicit bone positions in the marker CSV' in row['notes']


@pytest.mark.parametrize('source', ['   ', '\t', ' UnSpEcIfIeD ', ' LEGACY-UNVALIDATED '])
def test_strict_rejects_disguised_placeholder_sources(tmp_path, model_file, marker_file, source):
    marker_file.write_text(marker_file.read_text().replace('synthetic software fixture', source))
    cfg = PipelineConfig(input=str(marker_file), npz=str(model_file),
                         output=str(tmp_path/'face.obj'), strict=True, sigma_n_mm=1., sigma_t_mm=1.)
    assert run_pipeline(cfg) == 2
    assert not (tmp_path/'face.obj').exists()
    # Ordinary research runs remain usable, but the warning and original text
    # must survive so an undocumented source never becomes silently approved.
    cfg.strict = False
    assert run_pipeline(cfg) == 0
    report = json.loads(open(cfg.output_json).read())
    assert any('Unreviewed tissue sources' in item for item in report['warnings'])
    assert report['marker_metadata']['marker_records']['P0']['tissue_source'] == source

