"""The CLI with --muscles: a diagnostic zonal check that never changes the face."""
import json

from cranio.musculature.manifest import bone_fingerprint
from tests.musculature_synthetic import cap, slab, write_set
from tests.skull_follow_synthetic import BONE_R
from tests.test_pipeline_skull_follow import _run, sphere_case  # noqa: F401  (fixture)
from tools.muscle_set_from_transfer import skull_mesh

MUSCLES = {
    ('S1', 'plate_on_bone', 'midline', '01_Masticatie'): slab([0, 0, BONE_R], [0, 0, 1], 14.0, 2.0, base=.3),
    ('S2', 'right_cap_through_skin', 'right', '02_Mimica_profunda'): cap([1, 0, 0], 88.0, 4.0, 18.0),
}


def _set(tmp, skull, fingerprint=None):
    return write_set(tmp / 'muscle_set', fingerprint or bone_fingerprint(skull_mesh(skull)), muscles=MUSCLES)


def test_off_adds_nothing(sphere_case):  # noqa: F811
    tmp, npz, skull, csv, _ = sphere_case
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed', name='off')
    assert code == 0 and 'musculature' not in report and 'muscles' not in report['config']
    assert not out.with_name('face_muscle_gap.ply').exists()


def test_on_reports_without_changing_the_face(sphere_case):  # noqa: F811
    tmp, npz, skull, csv, _ = sphere_case
    muscles = _set(tmp, skull)
    base = ['--skull', str(skull), '--skull-normals-reviewed']
    code, off, _ = _run(tmp, npz, csv, *base, name='plain')
    code_on, out, report = _run(tmp, npz, csv, *base, '--muscles', str(muscles), name='on')
    assert code == code_on == 0
    assert out.read_bytes() == off.read_bytes()
    m = report['musculature']
    assert m['status']['state'] == 'current' and m['label'].startswith('Generic atlas')
    assert m['marker_counts']['consistent'] >= 1
    rows = {r['name']: r for r in m['muscles']}
    assert rows['right_cap_through_skin']['outside_fraction'] > .5
    ply = out.with_name('face_muscle_gap.ply')
    assert ply.exists() and m['gap_ply']['sha256']
    assert report['config']['muscles'].endswith('muscle_set.json')
    assert report['inputs']['muscles']['sha256'] == m['set']['manifest_sha256']
    text = out.with_name('face_statistici.txt').read_text(encoding='utf-8')
    assert 'Musculature: Generic atlas' in text and 'muscles outside the skin' in text
    assert any(w.startswith('Musculature: right_cap_through_skin') for w in report['warnings'])


def test_stale_set_is_reported_not_measured(sphere_case):  # noqa: F811
    tmp, npz, skull, csv, _ = sphere_case
    muscles = _set(tmp, skull, fingerprint='0' * 64)
    code, out, report = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed',
                             '--muscles', str(muscles), name='stale')
    assert code == 0 and report['musculature']['status']['state'] == 'stale'
    assert report['musculature']['markers'] == [] and not out.with_name('face_muscle_gap.ply').exists()
    assert any('not measured' in w for w in report['warnings'])


def test_muscles_need_the_skull(sphere_case):  # noqa: F811
    tmp, npz, skull, csv, _ = sphere_case
    code, out, _ = _run(tmp, npz, csv, '--muscles', str(_set(tmp, skull)), name='noskull')
    assert code == 2 and not out.exists()


def test_changed_mesh_stops_the_run(sphere_case):  # noqa: F811
    tmp, npz, skull, csv, _ = sphere_case
    muscles = _set(tmp, skull)
    data = json.loads(muscles.read_text(encoding='utf-8'))
    mesh = muscles.parent / data['muscles'][0]['file']
    mesh.write_text(mesh.read_text() + 'v 0 0 0\n')
    code, out, _ = _run(tmp, npz, csv, '--skull', str(skull), '--skull-normals-reviewed',
                        '--muscles', str(muscles), name='changed')
    assert code == 2 and not out.exists() and not out.with_name('face_statistical.obj').exists()
