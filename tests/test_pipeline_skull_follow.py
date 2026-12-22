"""The CLI with skin follows skull, on the synthetic sphere face and ellipsoid bone."""
import json

import numpy as np
import pytest
import trimesh

import gnm_reconstruct
from cranio import craniometry as cm
from cranio.backend import GNMBackend
from cranio.io_csv import write_marker_csv_v4
from cranio.report import offline_summary
from cranio.skull_follow import settings as sf
from cranio.skull_follow.nearest import ClosestPointIndex
from cranio.validation import sha256_file
from tests.skull_follow_synthetic import bone_mesh, face_model, marker_vertices


@pytest.fixture
def sphere_case(tmp_path):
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
    near = index.query(mu[ids])
    rows = []
    for v, b in zip(ids, near.closest):
        t = mu[v]
        rows.append(dict(label=f'P{v}', vertex=v, placed=1, x=t[0], y=t[1], z=t[2], weight=1,
                         bone_x=b[0], bone_y=b[1], bone_z=b[2], tissue_depth_mm=float(np.linalg.norm(t - b)),
                         tissue_source='synthetic software fixture', bone_status='observed',
                         sigma_n_mm=1, sigma_t_mm=1, constraint='FULL'))
    csv = tmp_path / 'markers.csv'
    write_marker_csv_v4(csv, rows, dict(model_sha256=sha256_file(npz), synthetic=True))
    return tmp_path, npz, skull, csv, index


def _run(tmp, npz, csv, *options, name):
    out = tmp / name / 'face.obj'
    code = gnm_reconstruct.main(['--input', str(csv), '--npz', str(npz), '--output', str(out), *options])
    path = out.with_name('face_report.json')
    return code, out, json.loads(path.read_text(encoding='utf-8')) if path.exists() else None


def _inside(index, obj):
    v = trimesh.load(obj, process=False).vertices
    r = index.query(np.asarray(v), max_distance_mm=30.0)
    return int(np.sum(r.found & (r.signed_mm < -0.05)))


def test_off_keeps_the_face_and_report_unchanged(sphere_case):
    tmp, npz, skull, csv, index = sphere_case
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed', name='off')
    assert code == 0
    assert out.read_bytes() == out.with_name('face_statistical.obj').read_bytes()
    assert 'skull_follow' not in report
    assert 'skull_follow' not in report['config'] and 'depth_radius_mm' not in report['config']
    assert not out.with_name('face_skull_follow_correction.ply').exists()
    assert _inside(index, out) > 0          # the mean face sinks into the ellipsoid at +-x


def test_on_removes_skin_in_bone(sphere_case):
    tmp, npz, skull, csv, index = sphere_case
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed',
                             '--skull-follow', '--depth-radius-mm', '500', name='on')
    assert code == 0
    r = report['skull_follow']
    assert r['step3']['c2_after'] == 0                       # measured before step 3 too: c2_before
    assert _inside(index, out) == 0
    code, off, _ = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed', name='baseline')
    assert code == 0 and _inside(index, off) > 0              # the same case without the feature
    acted = r['step2']['applied'] or r['step3']['moved_count'] > 0
    assert (out.read_bytes() != out.with_name('face_statistical.obj').read_bytes()) == acted
    ply = out.with_name('face_skull_follow_correction.ply')
    assert ply.exists() and r['correction_ply']['sha256'] == sha256_file(str(ply))
    assert report['config']['skull_follow'] is True and report['config']['depth_radius_mm'] == 500.0


def _statistics(out):
    return out.with_name('face_statistici.txt').read_text(encoding='utf-8')


def test_the_report_counts_skin_inside_the_supplied_bone(sphere_case):
    tmp, npz, skull, csv, index = sphere_case
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed', name='counted')
    count = _inside(index, out)
    assert code == 0 and count > 0
    assert report['skin_in_bone'] == dict(count=count, reason=None, tolerance_mm=.05, within_mm=30.)
    assert (f'Skin in bone: {count} skin_exterior vertices more than 0.05 mm inside the bone, within 30 mm'
            in _statistics(out))
    assert offline_summary(report)['skin_in_bone'] == count
    # The number is informative: it adds no warning and leaves the QC state alone.
    assert not any('in bone' in text or 'inside the bone' in text for text in report['warnings'])
    # Inward normals the user declared reversed give the same count.
    mesh = trimesh.load(skull, process=False)
    reversed_skull = tmp / 'reversed.ply'
    trimesh.Trimesh(mesh.vertices, mesh.faces[:, ::-1], process=False).export(reversed_skull)
    code, _, report = _run(tmp, npz, csv, '--skull', str(reversed_skull), '--skull-normals-reviewed',
                           '--skull-flip-normals', name='flipped')
    assert code == 0 and report['skin_in_bone']['count'] == count


def test_the_skull_follow_count_is_reused(sphere_case, monkeypatch):
    from cranio.skull_follow import projection

    def refuse(*args):
        raise AssertionError('counted again')
    monkeypatch.setattr(projection, 'c2_count', refuse)
    tmp, npz, skull, csv, _ = sphere_case
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed',
                             '--skull-follow', '--depth-radius-mm', '500', name='reused')
    assert code == 0
    assert report['skin_in_bone'] == dict(count=report['skull_follow']['step3']['c2_after'], reason=None,
                                          tolerance_mm=.05, within_mm=30.)
    assert 'Skin in bone' not in _statistics(out)             # its own section already gives C2


def test_without_a_bone_nothing_is_counted(sphere_case):
    tmp, npz, _, csv, _ = sphere_case
    code, out, report = _run(tmp, npz, csv, name='no-bone')
    assert code == 0 and report['skin_in_bone']['count'] is None and '--skull' in report['skin_in_bone']['reason']
    assert 'Skin in bone' not in _statistics(out)


def _quad_bone(tmp, npz, skull, csv, monkeypatch):
    path = tmp / 'cube.obj'
    corners = [(x, y, z) for x in (-40, 40) for y in (-40, 40) for z in (-40, 40)]
    faces = [(1, 2, 4, 3), (5, 7, 8, 6), (1, 5, 6, 2), (3, 4, 8, 7), (1, 3, 7, 5), (2, 6, 8, 4)]
    path.write_text('\n'.join([f'v {x} {y} {z}' for x, y, z in corners]
                              + ['f ' + ' '.join(map(str, face)) for face in faces]) + '\n')
    return npz, path, csv


def _model_without_skin_group(tmp, npz, skull, csv, monkeypatch):
    path = tmp / 'renamed.npz'
    with np.load(npz) as asset:
        arrays = dict(asset)
    arrays['vertex_group_names'] = np.asarray(['skin_outer', *arrays['vertex_group_names'][1:].tolist()])
    np.savez(path, **arrays)
    markers = tmp / 'renamed.csv'
    markers.write_bytes(csv.read_bytes().replace(sha256_file(npz).encode(), sha256_file(path).encode()))
    return path, skull, markers


def _failing_count(tmp, npz, skull, csv, monkeypatch):
    from cranio.skull_follow import projection

    def fail(*args):
        raise RuntimeError('synthetic failure')
    monkeypatch.setattr(projection, 'c2_count', fail)
    return npz, skull, csv


@pytest.mark.parametrize('case, error', [(_quad_bone, 'ValueError'), (_model_without_skin_group, 'KeyError'),
                                         (_failing_count, 'RuntimeError')])
def test_unreadable_bone_never_stops_the_run(sphere_case, monkeypatch, case, error):
    tmp, npz, skull, csv, _ = sphere_case
    npz, skull, csv = case(tmp, npz, skull, csv, monkeypatch)
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed', name='unreadable')
    assert code == 0 and out.exists()
    assert report['skin_in_bone']['count'] is None and report['skin_in_bone']['reason'].startswith(error + ': ')
    assert f"Skin in bone: not assessed ({report['skin_in_bone']['reason']})" in _statistics(out)


def test_report_sections(sphere_case):
    tmp, npz, skull, csv, _ = sphere_case
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed',
                             '--skull-follow', '--depth-radius-mm', '500', name='text')
    assert code == 0
    text = out.with_name('face_statistici.txt').read_text(encoding='utf-8')
    assert 'Skin follows skull (radius R = 500 mm)' in text
    assert 'C2 (skin > 0.05 mm inside bone, within 30 mm)' in text
    assert 'GCV scale' in text and 'out-of-model displacement' in text
    for key in ('radius_mm', 'field_marker_count', 'eligible_count', 'step2', 'step3', 'c1_after', 'out_of_model'):
        assert key in report['skull_follow']


def test_document_block_enables_and_refuses_conflicting_flags(sphere_case):
    tmp, npz, skull, csv, _ = sphere_case
    doc = sf.with_block(cm.empty_document('synthetic-case'), True, 500.0)
    path = tmp / 'craniometry.json'
    path.write_text(json.dumps(doc), encoding='utf-8')
    code, _, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed',
                           '--craniometry', str(path), name='block')
    assert code == 0 and report['skull_follow']['radius_mm'] == 500.0
    code, out, _ = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed', '--craniometry',
                        str(path), '--skull-follow', '--depth-radius-mm', '20', name='conflict')
    assert code == 2 and not out.exists()


def test_skull_follow_needs_the_skull(sphere_case):
    tmp, npz, _, csv, _ = sphere_case
    code, out, _ = _run(tmp, npz, csv, '--skull-follow', '--depth-radius-mm', '20', name='noskull')
    assert code == 2 and not out.exists()
