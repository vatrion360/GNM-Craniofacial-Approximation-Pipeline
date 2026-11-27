"""B1 at every offline reader: a depth the user did not enter is used only once confirmed.

Covers the shared gate and the standalone analysis commands that read marker CSVs
(evaluation, Monte Carlo uncertainty, linear uncertainty), plus the 0.0 mm
placeholder older code wrote with no source.
"""
import json

import numpy as np

from cranio import evaluation, linear_uncertainty, uncertainty
from cranio.catalog import LEGACY_TABLE2_SOURCE
from cranio.io_csv import (LEGACY_SKIP_REASON, PLACEHOLDER_SKIP_REASON, MarkerTarget,
                           gate_unentered_depths, unentered_depth_reasons)
from cranio.validation import sha256_file
from test_legacy_depths_offline import _legacy_csv  # P0..P3 legacy depths, P4 0.0 mm placeholder

GATED = ['P0', 'P1', 'P2', 'P3', 'P4']


def _records(**rows):
    return {'marker_records': {label: dict(zip(('tissue_source', 'tissue_depth_mm'), row)) if len(row) == 2
                               else {'tissue_source': row[0]} for label, row in rows.items()}}


def test_reasons_tell_legacy_values_from_placeholders():
    meta = _records(A=('legacy-unvalidated', 5.), B=(LEGACY_TABLE2_SOURCE, 6.), C=('', 4.),
                    D=('unspecified', 0.), G=(' Unspecified ', 0.), E=('',), F=('CT manual', 0.),
                    H=('CT manual', 5.))
    assert unentered_depth_reasons(meta) == {
        'A': LEGACY_SKIP_REASON, 'B': LEGACY_SKIP_REASON, 'C': LEGACY_SKIP_REASON,
        'D': PLACEHOLDER_SKIP_REASON, 'G': PLACEHOLDER_SKIP_REASON}


def _targets(*labels):
    return [MarkerTarget(label, index, np.zeros(3), 1.) for index, label in enumerate(labels)]


def test_gate_keeps_confirmed_replaced_and_accepted_rows():
    meta = _records(A=('legacy-unvalidated', 5.), B=(LEGACY_TABLE2_SOURCE, 6.), C=('', 4.),
                    D=('unspecified', 0.), E=('CT manual', 5.))
    meta['confirmed_legacy_depths'] = ['A']
    reasons = unentered_depth_reasons(meta)
    kept, skipped, warnings = gate_unentered_depths(_targets('A', 'B', 'C', 'D', 'E'), meta, reasons,
                                                    replaced={'C'})
    assert [t.label for t in kept] == ['A', 'C', 'E']
    assert skipped == [('B', LEGACY_SKIP_REASON), ('D', PLACEHOLDER_SKIP_REASON)]
    assert len(warnings) == 2 and all('--accept-legacy-depths' in w for w in warnings)
    kept, skipped, warnings = gate_unentered_depths(_targets('A', 'B', 'D', 'E'), meta, reasons, accept=True)
    assert [t.label for t in kept] == ['A', 'B', 'D', 'E'] and skipped == []
    assert any('B' in w and '--accept-legacy-depths' in w for w in warnings)


def test_gate_leaves_documented_rows_alone():
    meta = _records(A=('CT manual', 5.), B=('',))
    kept, skipped, warnings = gate_unentered_depths(_targets('A', 'B'), meta, unentered_depth_reasons(meta))
    assert [t.label for t in kept] == ['A', 'B'] and skipped == [] and warnings == []


def test_evaluation_skips_unentered_depths(tmp_path, model_file, marker_file):
    csv_path = _legacy_csv(marker_file)
    out = tmp_path/'holdout.json'
    sigma = ['--sigma-n-mm', '1', '--sigma-t-mm', '1']
    assert evaluation.main(['--input', str(csv_path), '--npz', str(model_file), '--output', str(out)] + sigma) == 0
    result = json.loads(out.read_text(encoding='utf-8'))
    assert not set(GATED) & set(result['labels'])
    assert [label for label, _ in result['skipped']] == GATED
    assert dict(result['skipped'])['P4'] == PLACEHOLDER_SKIP_REASON
    out.unlink()
    assert evaluation.main(['--input', str(csv_path), '--npz', str(model_file), '--output', str(out),
                            '--accept-legacy-depths'] + sigma) == 0
    assert set(GATED) <= set(json.loads(out.read_text(encoding='utf-8'))['labels'])


def test_uncertainty_skips_unentered_depths(tmp_path, model_file, marker_file, monkeypatch):
    seen = []

    def fake(model, targets, metadata, **kwargs):
        seen.append([t.label for t in targets])
        return {'warnings': []}

    monkeypatch.setattr(uncertainty, 'monte_carlo_identity', fake)
    csv_path = _legacy_csv(marker_file)
    out = tmp_path/'mc.json'
    assert uncertainty.main(['--input', str(csv_path), '--npz', str(model_file), '--output', str(out)]) == 0
    assert not set(GATED) & set(seen[-1])
    result = json.loads(out.read_text(encoding='utf-8'))
    assert [label for label, _ in result['skipped']] == GATED
    assert any('--accept-legacy-depths' in w for w in result['warnings'])
    out.unlink()
    assert uncertainty.main(['--input', str(csv_path), '--npz', str(model_file), '--output', str(out),
                             '--accept-legacy-depths']) == 0
    assert set(GATED) <= set(seen[-1])


def test_linear_uncertainty_names_the_option_when_rows_were_skipped(tmp_path, model_file, marker_file, capsys):
    csv_path = _legacy_csv(marker_file)
    labels = [f'P{i}' for i in range(12)]
    assumptions = dict(schema_version=1, model_sha256=sha256_file(model_file), units='mm', coordinate_space='world',
                       source='synthetic software fixture', labels=labels, pose={}, observation_covariance={},
                       prior_mean=[], prior_covariance={})
    path = tmp_path/'assumptions.json'
    path.write_text(json.dumps(assumptions), encoding='utf-8')
    args = ['--input', str(csv_path), '--npz', str(model_file), '--assumptions', str(path),
            '--output', str(tmp_path/'linear.json')]
    assert linear_uncertainty.main(args) != 0
    message = capsys.readouterr().out
    assert 'Assumption labels must match' in message and '--accept-legacy-depths' in message
    linear_uncertainty.main(args + ['--accept-legacy-depths'])
    assert 'Assumption labels must match' not in capsys.readouterr().out
