import csv

import pytest

from cranio.io_csv import V4_FIELDS, V4_MAGIC, read_marker_csv, write_marker_csv_v4
from cranio.observations import SIGMA_SKIP_REASON, from_csv


def row(i, **change):
    base = dict(label=f'P{i}', vertex=i, placed=1, x=float(i), y=0., z=0., weight=1,
                tissue_source='synthetic', sigma_n_mm=0.5, sigma_t_mm=1.0, constraint='FULL',
                normal_x=0., normal_y=0., normal_z=1.)
    base.update(change)
    return base


def write_raw(path, rows, header=V4_FIELDS):
    with open(path, 'w', newline='', encoding='utf-8') as stream:
        stream.write(V4_MAGIC + '\n# {"version": 4, "units": "mm", "coordinate_space": "world"}\n')
        writer = csv.DictWriter(stream, fieldnames=header, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def test_v4_round_trip(tmp_path):
    path = tmp_path / 'm.csv'
    rows = [row(0), row(1, constraint='NORMAL', sigma_t_mm='', normal_x=0., normal_y=1., normal_z=0.),
            row(2, sigma_n_mm='', sigma_t_mm='', normal_x='', normal_y='', normal_z='')]
    meta = write_marker_csv_v4(path, rows, {'case': 'x'})
    assert meta['version'] == 4
    targets, skipped, metadata = read_marker_csv(path, {}, {})
    assert metadata['version'] == 4 and [t.label for t in targets] == ['P0', 'P1', 'P2']
    records = metadata['marker_records']
    assert records['P0']['sigma_n_mm'] == 0.5 and records['P0']['sigma_t_mm'] == 1.0
    assert records['P0']['constraint'] == 'FULL' and records['P0']['normal'] == [0., 0., 1.]
    assert records['P1']['constraint'] == 'NORMAL' and records['P1']['sigma_t_mm'] is None
    assert records['P2']['sigma_n_mm'] is None and records['P2']['normal'] is None


@pytest.mark.parametrize('change', [
    dict(constraint='SLIDE'), dict(sigma_n_mm=-1.), dict(sigma_t_mm=-.5), dict(sigma_t_mm='inf'),
    dict(sigma_n_mm='nan'), dict(normal_x=0.1, normal_y=0.1, normal_z=0.1),
    dict(normal_x=1., normal_y='', normal_z=''),
])
def test_v4_rejects_bad_values(tmp_path, change):
    path = tmp_path / 'm.csv'
    write_raw(path, [row(0), row(1, **change)])
    with pytest.raises(ValueError, match='row 2'):
        read_marker_csv(path, {}, {})


@pytest.mark.parametrize('zero', [0, 0., '0', '0.0', '-0'])
def test_v4_sigma_zero_is_not_entered(tmp_path, zero):
    """Spec 5.3: an empty or 0 sigma is not entered, so the marker is skipped, never refused."""
    path = tmp_path / 'm.csv'
    write_raw(path, [row(0), row(1, sigma_n_mm=zero), row(2, sigma_t_mm=zero),
                     row(3, constraint='NORMAL', sigma_t_mm=zero, normal_x=0., normal_y=1., normal_z=0.)])
    targets, _, metadata = read_marker_csv(path, {}, {})
    records = metadata['marker_records']
    assert records['P1']['sigma_n_mm'] is None and records['P1']['sigma_t_mm'] == 1.0
    assert records['P2']['sigma_n_mm'] == 0.5 and records['P2']['sigma_t_mm'] is None
    assert records['P3']['sigma_t_mm'] is None
    observations, skipped, _ = from_csv(targets, metadata)
    assert skipped == [('P1', SIGMA_SKIP_REASON), ('P2', SIGMA_SKIP_REASON)]
    assert [obs.label for obs in observations] == ['P0', 'P3'] and observations[1].sigma_t is None


def test_v4_requires_the_new_columns(tmp_path):
    path = tmp_path / 'm.csv'
    header = V4_FIELDS[:7]
    write_raw(path, [{k: v for k, v in row(0).items() if k in header}], header=header)
    with pytest.raises(ValueError, match='missing required columns'):
        read_marker_csv(path, {}, {})


def test_v4_weight_column_is_read(tmp_path):
    path = tmp_path / 'm.csv'
    write_marker_csv_v4(path, [row(0, weight=0.4)])
    targets, _, _ = read_marker_csv(path, {}, {})
    assert targets[0].weight == pytest.approx(0.4)

def test_v4_bone_without_depth_is_reported_as_depth_not_entered(tmp_path):
    # Manual test 2026-11-29: a marker whose bone was placed but whose depth was not entered was
    # reported as "not placed". The export keeps its bone in unused_bones_mm; say what is missing.
    path = tmp_path / 'm.csv'
    rows = [row(0), row(1), row(2), row(3), row(4, placed=0, x='', y='', z=''), row(5, placed=0, x='', y='', z='')]
    write_marker_csv_v4(path, rows, {'unused_bones_mm': {'P4': [1., 2., 3.]}})
    _, skipped, _ = read_marker_csv(path, {}, {})
    assert ('P4', 'bone placed, depth not entered') in skipped
    assert ('P5', 'not placed') in skipped
