import json

import numpy as np
import pytest

from cranio.export import export_obj
from cranio.musculature import manifest as mm
from cranio.skull_follow.mesh import canonical_bone_mesh, read_bone_obj
from tests.musculature_synthetic import bone_mesh, read_manifest, write_set


def test_loads_a_valid_set(tmp_path):
    path = write_set(tmp_path / 'set')
    s = mm.load_muscle_set(path)
    assert [m.layer for m in s.muscles] == ['01_Masticatie', '02_Mimica_profunda']
    assert s.contact_corrected and len(s.sha256) == 64
    status = mm.set_status(s, bone_mesh())
    assert status['state'] == 'current' and status['reasons'] == []
    assert any('not reviewed' in w for w in status['warnings'])
    summary = mm.summary(s)
    assert summary['label'] == mm.LABEL and summary['layers']['01_Masticatie'] == 1


def test_changed_mesh_is_refused(tmp_path):
    path = write_set(tmp_path / 'set')
    mesh = next((tmp_path / 'set' / 'meshes').glob('S1_*.obj'))
    mesh.write_text(mesh.read_text() + 'v 0 0 0\n')
    with pytest.raises(ValueError, match='changed since the manifest'):
        mm.load_muscle_set(path)


def test_other_bone_makes_the_set_stale(tmp_path):
    s = mm.load_muscle_set(write_set(tmp_path / 'set'))
    status = mm.set_status(s, bone_mesh((80.0, 80.0, 80.0)))
    assert status['state'] == 'stale' and 'bounding box' in status['reasons'][0]
    moved = bone_mesh()
    moved = type(moved)(moved.vertices + [0.0, 0.0, 0.02], moved.triangles)
    assert 'differs by more than' in mm.set_status(s, moved)['reasons'][0]


def test_float32_and_obj_copies_of_the_bone_match(tmp_path):
    s = mm.load_muscle_set(write_set(tmp_path / 'set'))
    bone = bone_mesh()
    f32 = type(bone)(bone.vertices.astype(np.float32).astype(np.float64), bone.triangles)
    assert mm.set_status(s, f32)['state'] == 'current'
    export_obj(str(tmp_path / 'b.obj'), bone.vertices, bone.triangles)
    assert mm.set_status(s, read_bone_obj(tmp_path / 'b.obj'))['state'] == 'current'


def test_uncorrected_set_warns(tmp_path):
    s = mm.load_muscle_set(write_set(tmp_path / 'set', contact_corrected=False))
    assert any('contact correction' in w for w in mm.set_status(s, bone_mesh())['warnings'])


@pytest.mark.parametrize('field,value', [('layer', '05_Skin'), ('side', 'up'), ('status', 'measured'),
                                         ('sha256', 'x' * 64), ('review', {'reviewed': 'yes'})])
def test_malformed_rows_are_refused(tmp_path, field, value):
    path = write_set(tmp_path / 'set')
    data = read_manifest(path)
    data['muscles'][0][field] = value
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError):
        mm.load_muscle_set(path)


def test_mesh_outside_the_folder_is_refused(tmp_path):
    path = write_set(tmp_path / 'set')
    data = read_manifest(path)
    data['muscles'][0]['file'] = '../elsewhere.obj'
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='inside the muscle set folder'):
        mm.load_muscle_set(path)


def test_fingerprint_is_the_same_for_obj_and_canonical(tmp_path):
    bone = bone_mesh()
    rng = np.random.default_rng(3)
    v = bone.vertices + rng.normal(0, 1e-3, bone.vertices.shape)
    export_obj(str(tmp_path / 'bone.obj'), v, bone.triangles)
    assert mm.bone_fingerprint(read_bone_obj(tmp_path / 'bone.obj')) == \
        mm.bone_fingerprint(canonical_bone_mesh(v, bone.triangles))


def test_obj_quads_become_fans(tmp_path):
    p = tmp_path / 'quad.obj'
    p.write_text('v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1/1 2/2 3/3 4/4\n')
    mesh = mm.read_mesh_obj(p)
    assert mesh.triangles.tolist() == [[0, 1, 2], [0, 2, 3]]


def test_tool_builds_a_current_set(tmp_path):
    from tools import muscle_set_from_transfer as tool
    transfer = tmp_path / 'transfer'
    (transfer / 'meshes').mkdir(parents=True)
    src = write_set(tmp_path / 'src')
    rows = []
    for row in read_manifest(src)['muscles']:
        name = row['file'].split('/')[-1]
        (transfer / 'meshes' / name).write_bytes((tmp_path / 'src' / row['file']).read_bytes())
        rows.append(dict(name=row['name'], file=name, layer=row['layer']))
    (transfer / 'fit_report.json').write_text(json.dumps(dict(status='preliminary', muscles=rows)))
    bone = bone_mesh()
    export_obj(str(tmp_path / 'skull.obj'), bone.vertices, bone.triangles)
    manifest = tool.build(transfer, tmp_path / 'skull.obj', tmp_path / 'out')
    assert manifest['transfer']['contact_corrected'] is False
    s = mm.load_muscle_set(tmp_path / 'out' / 'muscle_set.json')
    assert mm.set_status(s, read_bone_obj(tmp_path / 'skull.obj'))['state'] == 'current'
    assert {m.side for m in s.muscles} == {'midline', 'right'}
    with pytest.raises(ValueError, match='Output exists'):
        tool.build(transfer, tmp_path / 'skull.obj', tmp_path / 'out')
