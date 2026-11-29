import numpy as np
import pytest

from cranio.musculature.check import STATUSES, muscle_check
from cranio.musculature.manifest import bone_fingerprint, load_muscle_set
from cranio.skull_follow.nearest import ClosestPointIndex
from tests.musculature_synthetic import bone_mesh, face_model, slab, write_set
from tests.skull_follow_synthetic import BONE_R


def _case(tmp_path):
    model = face_model(3)
    bone = bone_mesh()
    muscles = {
        ('S1', 'plate_on_bone', 'midline', '01_Masticatie'): slab([0, 0, BONE_R], [0, 0, 1], 14.0, 2.0, base=.3),
        ('S2', 'right_cap_through_skin', 'right', '02_Mimica_profunda'):
            __import__('tests.musculature_synthetic', fromlist=['cap']).cap([1, 0, 0], 88.0, 4.0, 18.0),
    }
    muscle_set = load_muscle_set(write_set(tmp_path / 'set', muscles=muscles))
    index = ClosestPointIndex(bone)
    unit = model.mu / np.linalg.norm(model.mu, axis=1, keepdims=True)
    pole = [int(v) for v in np.argsort(-unit[:, 2], kind='stable')[:4]]
    near = index.query(model.mu[pole])
    records = {}
    for v, b in zip(pole, near.closest):
        t = model.mu[v]
        records[f'M{v}'] = dict(use_for_fit=True, bone_status='observed', tissue_depth_mm=float(np.linalg.norm(t - b)),
                                bone_xyz_mm=b.tolist(), target_xyz_mm=t.tolist())
    thin = pole[0]
    direction = (model.mu[thin] - near.closest[0]) / np.linalg.norm(model.mu[thin] - near.closest[0])
    records['Thin'] = dict(use_for_fit=True, bone_status='observed', tissue_depth_mm=1.5,
                           bone_xyz_mm=near.closest[0].tolist(), target_xyz_mm=(near.closest[0] + 1.5 * direction).tolist())
    records['Unfit'] = dict(records[f'M{pole[1]}'], use_for_fit=False)
    return model, bone, muscle_set, records


def test_marker_layers_and_statuses(tmp_path):
    model, bone, s, records = _case(tmp_path)
    report, gap = muscle_check(model, model.mu, bone, s, records, list(records), bone_fingerprint(bone))
    rows = {r['label']: r for r in report['markers']}
    assert 'Unfit' not in rows
    plate = [r for k, r in rows.items() if k.startswith('M')]
    assert plate and all(r['status'] == 'consistent' for r in plate)
    assert plate[0]['muscle_mm'] == pytest.approx(2.3, abs=1e-6)            # at the pole: base .3 + 2 mm
    assert all(2.3 - 1e-6 <= r['muscle_mm'] < r['depth_mm'] for r in plate)  # off the pole the bone curves away
    assert all(r['muscles'] == ['plate_on_bone'] and r['layers'] == ['01_Masticatie'] for r in plate)
    assert rows['Thin']['status'] == 'muscle_exceeds_depth'
    assert set(report['marker_counts']) == set(STATUSES) and sum(report['marker_counts'].values()) == len(rows)
    assert any(w.startswith('Thin: muscle exceeds depth') for w in report['warnings'])


def test_muscle_outside_skin_by_muscle_and_zone(tmp_path):
    model, bone, s, records = _case(tmp_path)
    report, gap = muscle_check(model, model.mu, bone, s, records, list(records), bone_fingerprint(bone))
    rows = {r['name']: r for r in report['muscles']}
    assert rows['plate_on_bone']['outside_fraction'] == 0
    cap = rows['right_cap_through_skin']
    assert cap['outside_fraction'] > .9 and cap['outside_max_mm'] == pytest.approx(7.0, abs=.3)
    assert rows['plate_on_bone']['in_bone_fraction'] == 0
    assert report['zones']['forehead_region']['muscles'] == ['right_cap_through_skin']
    assert any('right_cap_through_skin' in w and 'outside the skin' in w for w in report['warnings'])
    xpole = int(np.argmax(model.mu[:, 0]))
    zpole = int(np.argmax(model.mu[:, 2]))
    assert gap[xpole] < 0 and gap[zpole] > 0
    assert report['gap_map']['muscle_outside_skin_vertices'] > 0


def test_stale_set_is_not_measured(tmp_path):
    model, bone, s, records = _case(tmp_path)
    report, gap = muscle_check(model, model.mu, bone, s, records, list(records), '0' * 64)
    assert report['status']['state'] == 'stale' and gap is None
    assert report['markers'] == [] and any('not measured' in w for w in report['warnings'])


def test_check_is_deterministic(tmp_path):
    model, bone, s, records = _case(tmp_path)
    a = muscle_check(model, model.mu, bone, s, records, list(records), bone_fingerprint(bone))
    b = muscle_check(model, model.mu, bone, s, records, list(records)[::-1], bone_fingerprint(bone))
    assert a[0]['markers'] == b[0]['markers'] and a[0]['muscles'] == b[0]['muscles']
    assert np.array_equal(a[1], b[1], equal_nan=True)
