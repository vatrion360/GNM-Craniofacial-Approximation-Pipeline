"""B1 in the offline fit (spec 5.4c): depths older versions wrote are fitted only once confirmed."""
import csv
import json
import logging

import pytest

from cranio.catalog import LEGACY_TABLE2_SOURCE
from cranio.config import PipelineConfig
from cranio.io_csv import PLACEHOLDER_SKIP_REASON, write_marker_csv_v3
from cranio.pipeline import run_pipeline
from gnm_reconstruct import parse_args

SKIP_REASON = 'unconfirmed legacy depth'


def _rows(marker_file):
    lines = marker_file.read_text(encoding='utf-8').splitlines()
    return list(csv.DictReader(lines[2:])), json.loads(lines[1][1:])


def _legacy_csv(marker_file, confirmed=None):
    """P0..P3 carry the depths an old add-on wrote; P4 has a 0.0 mm placeholder; the rest are documented."""
    rows, meta = _rows(marker_file)
    rows[0].update(tissue_source='legacy-unvalidated', tissue_depth_mm=5.)
    rows[1].update(tissue_source=LEGACY_TABLE2_SOURCE, tissue_depth_mm=6.)
    rows[2].update(tissue_source='', tissue_depth_mm=4.)
    rows[3].update(tissue_source=' Unspecified ', tissue_depth_mm=3.)
    rows[4].update(tissue_source='unspecified', tissue_depth_mm=0.)
    if confirmed is not None:
        meta['confirmed_legacy_depths'] = confirmed
    write_marker_csv_v3(marker_file, rows, meta)
    return marker_file


def _run(tmp_path, marker_file, **settings):
    cfg = PipelineConfig(input=str(marker_file), npz=str(settings.pop('npz')), output=str(tmp_path/'face.obj'),
                         sigma_n_mm=1., sigma_t_mm=1., **settings)
    code = run_pipeline(cfg)
    report = json.loads(open(cfg.output_json, encoding='utf-8').read()) if code == 0 else None
    return code, report


def test_unconfirmed_legacy_depths_are_skipped_and_reported(tmp_path, model_file, marker_file):
    code, report = _run(tmp_path, _legacy_csv(marker_file), npz=model_file)
    assert code == 0
    fitted = [row['label'] for row in report['landmarks']]
    # The 0.0 mm placeholder older code wrote with no source is not a value either: never fitted by default.
    assert fitted == ['P5', 'P6', 'P7', 'P8', 'P9', 'P10', 'P11']
    assert [label for label, reason in report['skipped'] if reason == SKIP_REASON] == ['P0', 'P1', 'P2', 'P3']
    assert [label for label, reason in report['skipped'] if reason == PLACEHOLDER_SKIP_REASON] == ['P4']
    assert any('P0, P1, P2, P3' in w and '--accept-legacy-depths' in w for w in report['warnings'])
    # Off by default, the option is absent from the report (baselines recorded before it compare equal).
    assert 'accept_legacy_depths' not in report['config']
    stats = (tmp_path/'face_statistici.txt').read_text(encoding='utf-8')
    assert f'  - P1: {SKIP_REASON}' in stats


def test_accept_legacy_depths_fits_them(tmp_path, model_file, marker_file):
    code, report = _run(tmp_path, _legacy_csv(marker_file), npz=model_file, accept_legacy_depths=True)
    assert code == 0
    assert len(report['landmarks']) == 12 and not report['skipped']
    assert report['config']['accept_legacy_depths'] is True
    assert any('--accept-legacy-depths' in w and 'P0, P1, P2, P3' in w for w in report['warnings'])


def test_confirmed_legacy_depths_metadata_fits_listed_rows(tmp_path, model_file, marker_file):
    code, report = _run(tmp_path, _legacy_csv(marker_file, confirmed=['P0', 'P2']), npz=model_file)
    assert code == 0
    assert [label for label, reason in report['skipped'] if reason == SKIP_REASON] == ['P1', 'P3']
    assert {'P0', 'P2'} <= {row['label'] for row in report['landmarks']}


def test_confirmed_legacy_depths_must_list_labels(tmp_path, model_file, marker_file):
    code, _ = _run(tmp_path, _legacy_csv(marker_file, confirmed='P0'), npz=model_file)
    assert code == 2


@pytest.mark.parametrize('source', ['legacy-unvalidated', LEGACY_TABLE2_SOURCE])
@pytest.mark.parametrize('confirmed', [False, True])
def test_strict_rejects_both_automatic_sources(tmp_path, model_file, marker_file, source, confirmed):
    rows, meta = _rows(marker_file)
    rows[0].update(tissue_source=source, tissue_depth_mm=5.)
    if confirmed:
        meta['confirmed_legacy_depths'] = ['P0']
    write_marker_csv_v3(marker_file, rows, meta)
    code, _ = _run(tmp_path, marker_file, npz=model_file, strict=True)
    assert code == 2
    assert not (tmp_path/'face.obj').exists()


def test_strict_rejects_an_unconfirmed_placeholder_value(tmp_path, model_file, marker_file):
    rows, meta = _rows(marker_file)
    rows[0].update(tissue_source='', tissue_depth_mm=4.)
    write_marker_csv_v3(marker_file, rows, meta)
    assert _run(tmp_path, marker_file, npz=model_file, strict=True)[0] == 2


def test_too_few_markers_after_skipping_is_a_clear_error(tmp_path, model_file, marker_file, caplog):
    rows, meta = _rows(marker_file)
    for row in rows[:9]:
        row.update(tissue_source='legacy-unvalidated', tissue_depth_mm=5.)
    write_marker_csv_v3(marker_file, rows, meta)
    with caplog.at_level(logging.ERROR, logger='cranio'):
        code, _ = _run(tmp_path, marker_file, npz=model_file)
    assert code == 2
    message = ' '.join(record.getMessage() for record in caplog.records)
    assert 'Too few valid markers (3)' in message
    assert '9 skipped as unconfirmed legacy depths' in message and '--accept-legacy-depths' in message


def test_a_selected_table_value_replaces_the_legacy_depth(tmp_path, model_file, marker_file):
    from cranio.tissue import empty_table, write_table
    rows, meta = _rows(marker_file)
    for row in rows:
        row.update(bone_x=row['x'], bone_y=row['y'], bone_z=float(row['z']) - 2., tissue_depth_mm=2.)
    rows[0]['tissue_source'] = rows[1]['tissue_source'] = 'legacy-unvalidated'
    write_marker_csv_v3(marker_file, rows, meta)
    doc = empty_table('synthetic_replacement')
    doc['citation'] = 'Synthetic fixture only'
    doc['landmarks'] = {'P0': dict(central_mm=3., sd_mm=None)}
    table = tmp_path/'table.json'
    write_table(table, doc)
    code, report = _run(tmp_path, marker_file, npz=model_file, tissue_table=str(table), tissue_labels=['P0'],
                        tissue_axis='existing')
    assert code == 0
    # P0 is fitted at the table value the user selected; P1 keeps its unconfirmed legacy depth.
    assert 'P0' in {row['label'] for row in report['landmarks']}
    assert [label for label, reason in report['skipped'] if reason == SKIP_REASON] == ['P1']


def test_cli_flag_sets_the_option(tmp_path):
    path = tmp_path/'markers.csv'
    assert parse_args(['--input', str(path), '--accept-legacy-depths']).accept_legacy_depths is True
    assert parse_args(['--input', str(path)]).accept_legacy_depths is False


def test_option_must_be_boolean(tmp_path, model_file, marker_file):
    assert _run(tmp_path, marker_file, npz=model_file, accept_legacy_depths='yes')[0] == 2
