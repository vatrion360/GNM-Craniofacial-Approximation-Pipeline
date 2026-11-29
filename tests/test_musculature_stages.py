import json

import numpy as np
import pytest
import trimesh

from cranio.musculature import stages as st
from cranio.musculature.manifest import LABEL, LAYERS, sha256_file
from tests.musculature_synthetic import bone_mesh, write_set


def test_stage_visibility_is_cumulative():
    assert st.stage_visibility('00_craniu') == (True, frozenset(), None)
    assert st.stage_visibility('02_Mimica_profunda') == (True, frozenset(LAYERS[:2]), None)
    assert st.stage_visibility('04_Scalp') == (True, frozenset(LAYERS), None)
    assert st.stage_visibility('05_piele_transparenta') == (True, frozenset(LAYERS), st.SKIN_ALPHA)
    assert st.stage_visibility('06_piele') == (False, frozenset(), 1.0)
    with pytest.raises(ValueError):
        st.stage_visibility('07_hair')


def test_muscle_stages_carry_the_generic_label():
    assert LABEL in st.stage_label('01_Masticatie') and LABEL in st.stage_label('05_piele_transparenta')
    assert st.stage_label('00_craniu') == '00_craniu' and st.stage_label('06_piele') == '06_piele'


@pytest.mark.parametrize('encoding', ['binary', 'ascii'])
def test_ply_reader_round_trips_trimesh(tmp_path, encoding):
    bone = bone_mesh()
    path = tmp_path / f'bone_{encoding}.ply'
    trimesh.Trimesh(bone.vertices, bone.triangles, process=False).export(path, encoding=encoding)
    mesh = st.read_ply_mesh(path)
    assert np.array_equal(mesh.triangles, bone.triangles)
    assert np.abs(mesh.vertices - bone.vertices).max() < 1e-4


def _report(tmp_path, *, state='current', muscles=True):
    tmp_path.mkdir(parents=True, exist_ok=True)
    bone = bone_mesh()
    skull = tmp_path / 'skull.ply'
    trimesh.Trimesh(bone.vertices, bone.triangles, process=False).export(skull)
    inputs = {'skull': {'path': str(skull), 'sha256': sha256_file(skull)}}
    if muscles:
        m = write_set(tmp_path / 'set')
        inputs['muscles'] = {'path': str(m), 'sha256': sha256_file(m)}
    return {'inputs': inputs, 'musculature': {'status': {'state': state}}}


def test_stage_inputs_load_and_pin(tmp_path):
    bone, muscles, pins, summary = st.load_stage_inputs(_report(tmp_path))
    assert len(bone.triangles) == len(bone_mesh().triangles) and len(muscles) == 2
    assert summary['stages'] == list(st.STAGES) and summary['label'] == LABEL
    assert len(pins) == 4                                   # skull, manifest, two meshes


def test_stage_inputs_refusals(tmp_path):
    with pytest.raises(ValueError, match='--skull and --muscles'):
        st.load_stage_inputs(_report(tmp_path / 'a', muscles=False))
    with pytest.raises(ValueError, match='current'):
        st.load_stage_inputs(_report(tmp_path / 'b', state='stale'))
    report = _report(tmp_path / 'c')
    with open(report['inputs']['skull']['path'], 'ab') as stream:
        stream.write(b'\n')
    with pytest.raises(ValueError, match='skull input changed'):
        st.load_stage_inputs(report)


def test_capture_request_refuses_stages_without_muscles(tmp_path):
    from cranio import capture_job
    from cranio.record import _digest
    report = tmp_path / 'face_report.json'
    report.write_text('{}', encoding='utf-8')
    decision = tmp_path / 'export_decision.json'
    decision.write_text(json.dumps({'kind': 'saved_fit_export', 'status': 'completed',
                                    'source_report_sha256': _digest(report.read_bytes())}), encoding='utf-8')
    with pytest.raises((ValueError, KeyError, TypeError)):
        capture_job.prepare_request(report, decision, stages=True)
