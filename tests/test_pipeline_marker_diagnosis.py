"""The CLI with --marker-diagnosis: a review aid in the report, never a change of correspondence."""
import numpy as np
import trimesh

from cranio.backend import GNMBackend
from cranio.io_csv import write_marker_csv_v4
from cranio.skull_follow.nearest import ClosestPointIndex
from cranio.validation import sha256_file
from tests.skull_follow_synthetic import bone_mesh, face_model, marker_vertices
from tests.test_pipeline_skull_follow import _run


def _case(tmp_path):
    model = face_model(3)
    npz = tmp_path / 'sphere.npz'
    np.savez(npz, template_vertex_positions=(model.mu / 1000).astype(np.float32),
             vertex_identity_basis=(model.basis / 1000).astype(np.float32),
             triangles=model.triangles.astype(np.int32), mirror_indices=np.arange(len(model.mu), dtype=np.int32),
             vertex_groups=model.vertex_groups.astype(np.float32),
             vertex_group_names=np.asarray(model.vertex_group_names))
    mu = np.asarray(GNMBackend(str(npz)).load().mu, dtype=np.float64)
    bone = bone_mesh()
    skull = tmp_path / 'skull.ply'
    trimesh.Trimesh(bone.vertices, bone.triangles, process=False).export(skull)
    index = ClosestPointIndex(bone)
    ids = marker_vertices(model, 8)
    slid = ids[3]
    other = int(np.argsort(np.linalg.norm(mu - mu[slid], axis=1))[12])     # ~2 rings away on the surface
    rows = []
    for v in ids:
        t = mu[other] if v == slid else mu[v]
        b = index.query(t[None]).closest[0]
        rows.append(dict(label=f'P{v}', vertex=v, placed=1, x=t[0], y=t[1], z=t[2], weight=1,
                         bone_x=b[0], bone_y=b[1], bone_z=b[2], tissue_depth_mm=float(np.linalg.norm(t - b)),
                         tissue_source='synthetic software fixture', bone_status='observed',
                         sigma_n_mm=1, sigma_t_mm=1, constraint='FULL'))
    csv = tmp_path / 'markers.csv'
    write_marker_csv_v4(csv, rows, dict(model_sha256=sha256_file(npz), synthetic=True))
    return tmp_path, npz, skull, csv, f'P{slid}', other


def test_off_adds_nothing(tmp_path):
    tmp, npz, skull, csv, _, _ = _case(tmp_path)
    code, out, report = _run(tmp, npz, csv, name='off')
    assert code == 0 and 'marker_diagnosis' not in report and 'marker_diagnosis' not in report['config']


def test_on_explains_the_slid_marker_without_changing_the_face(tmp_path):
    tmp, npz, skull, csv, slid, other = _case(tmp_path)
    code, off, _ = _run(tmp, npz, csv, name='plain')
    code_on, out, report = _run(tmp, npz, csv, '--marker-diagnosis', name='on')
    assert code == code_on == 0 and out.read_bytes() == off.read_bytes()
    d = report['marker_diagnosis']
    rows = {r['label']: r for r in d['rows']}
    assert slid in rows and rows[slid]['dominant'] == 'tangential'
    assert rows[slid]['proposal'] is not None and rows[slid]['mapping_source']
    assert {r['label'] for r in d['rows']} <= {m['label'] for m in report['solver']['markers'] if m['flagged']}
    text = out.with_name('face_statistici.txt').read_text(encoding='utf-8')
    assert 'Marker diagnosis (flagged markers' in text and slid in text
