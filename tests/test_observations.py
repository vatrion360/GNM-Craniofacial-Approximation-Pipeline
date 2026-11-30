import numpy as np
import pytest

from cranio import workflow
from cranio.io_csv import MarkerTarget, read_marker_csv, write_marker_csv_v4
from cranio.observations import NORMAL_SKIP_REASON, SIGMA_SKIP_REASON, derive_normal, from_csv
from cranio.solver import validate_observations


def row(i, **change):
    base = dict(label=f'P{i}', vertex=i, placed=1, x=float(i), y=0., z=0., weight=1,
                tissue_source='synthetic', sigma_n_mm=0.5, sigma_t_mm=1.0, constraint='FULL',
                normal_x=0., normal_y=0., normal_z=1.)
    base.update(change)
    return base


def load(path):
    targets, _, metadata = read_marker_csv(path, {}, {})
    return targets, metadata


def test_v4_empty_sigma_is_not_entered(tmp_path):
    path = tmp_path / 'm.csv'
    write_marker_csv_v4(path, [
        row(0), row(1, sigma_n_mm=''), row(2, sigma_t_mm=''),
        row(3, constraint='NORMAL', sigma_t_mm=''), row(4, constraint='MINIMUM', sigma_t_mm='')])
    targets, metadata = load(path)
    observations, skipped, provenance = from_csv(targets, metadata)
    assert [o.label for o in observations] == ['P0', 'P3', 'P4']
    assert skipped == [('P1', SIGMA_SKIP_REASON), ('P2', SIGMA_SKIP_REASON)]
    assert [o.sigma_t for o in observations] == [1.0, None, None]
    assert provenance == {'sigma_source': 'per_marker_csv', 'declared': None,
                          'weight_source': 'explicit_column', 'ignored_csv_weights': False}
    validate_observations(observations)


def test_normal_derived_from_bone_to_target(tmp_path):
    path = tmp_path / 'm.csv'
    no_normal = dict(normal_x='', normal_y='', normal_z='')
    write_marker_csv_v4(path, [
        row(0, constraint='NORMAL', x=0., y=0., z=3., bone_x=0., bone_y=0., bone_z=0.,
            tissue_depth_mm=3., **no_normal),
        row(1, constraint='NORMAL', **no_normal),
        row(2, sigma_t_mm=0.5, **no_normal)])
    targets, metadata = load(path)
    observations, skipped, _ = from_csv(targets, metadata)
    assert skipped == [('P1', NORMAL_SKIP_REASON)]
    assert observations[0].normal == (0., 0., 1.)
    assert observations[1].label == 'P2' and observations[1].normal is None


def test_derive_normal_is_the_one_rule_for_cli_and_blender():
    bone, target = (1., 2., 3.), (1., 6., 6.)
    # A surface normal of length 0.5 or more is kept exactly as given.
    assert derive_normal((0., 0., .5), bone, target, 5.) == (0., 0., .5)
    # Missing or too short: the unit vector from the bone point to the target.
    for normal in (None, (0., 0., 0.), (0., .3, .3)):
        assert derive_normal(normal, bone, target, 5.) == (0., .8, .6)
    # Without both points, or without a depth above 0, there is no normal.
    for args in ((None, target, 5.), (bone, None, 5.), (bone, target, 0.), (bone, target, None),
                 (bone, bone, 5.)):
        assert derive_normal(None, *args) is None


def v3_file(tmp_path, raw_v3_writer, metadata=None, **change):
    path = tmp_path / 'v3.csv'
    raw_v3_writer(path, [dict(dict(label=f'P{i}', vertex=i, placed=1, x=float(i), y=0., z=0., weight=1,
                               tissue_source='synthetic'), **change) for i in range(3)], metadata)
    return load(path)


def test_v3_requires_case_declaration(tmp_path, raw_v3_writer):
    targets, metadata = v3_file(tmp_path, raw_v3_writer)
    with pytest.raises(ValueError) as error:
        from_csv(targets, metadata)
    assert '--sigma-n-mm' in str(error.value) and 'v4' in str(error.value)
    _, skipped, _ = from_csv(targets, metadata, sigma_n_mm=0.4, sigma_t_mm=0.8)
    assert [reason for _, reason in skipped] == [NORMAL_SKIP_REASON] * 3   # anisotropic sigma needs a normal
    observations, skipped, provenance = from_csv(targets, metadata, sigma_n_mm=0.4, sigma_t_mm=0.4)
    assert skipped == [] and {o.constraint for o in observations} == {'FULL'}
    assert [(o.sigma_n, o.sigma_t) for o in observations] == [(0.4, 0.4)] * 3
    assert provenance['sigma_source'] == 'case_declaration'
    assert provenance['declared'] == {'sigma_n_mm': 0.4, 'sigma_t_mm': 0.4}
    assert provenance['weight_source'] == 'origin_factor_only'


def test_declaration_refused_on_v4(tmp_path):
    path = tmp_path / 'm.csv'
    write_marker_csv_v4(path, [row(0)])
    targets, metadata = load(path)
    with pytest.raises(ValueError, match='v4'):
        from_csv(targets, metadata, sigma_n_mm=0.5, sigma_t_mm=0.5)


def test_v3_workflow_metadata_supplies_sigma(tmp_path, raw_v3_writer, monkeypatch):
    monkeypatch.setattr(workflow, 'validate_exchange', lambda *args: None)
    markers = {
        'P0': dict(sigma_n=0.5, sigma_t=1.0, constraint='FULL', normal=[0., 0., 2.], weight=0.3),
        'P1': dict(sigma_n=None, sigma_t=None, constraint='FULL', normal=None, weight=0.3),
        'P2': dict(sigma_n=0.7, sigma_t=None, constraint='NORMAL', normal=[0., 1., 0.], weight=0.3)}
    targets, metadata = v3_file(tmp_path, raw_v3_writer, {'workflow': {'markers': markers}}, weight=0.3)
    observations, skipped, provenance = from_csv(targets, metadata)
    assert skipped == [('P1', SIGMA_SKIP_REASON)]
    assert [(o.label, o.sigma_n, o.sigma_t, o.constraint, o.weight) for o in observations] == [
        ('P0', 0.5, 1.0, 'FULL', 1.0), ('P2', 0.7, None, 'NORMAL', 1.0)]
    assert observations[0].normal == (0., 0., 2.)
    assert provenance['sigma_source'] == 'workflow_metadata' and provenance['ignored_csv_weights']
    with pytest.raises(ValueError, match='workflow'):
        from_csv(targets, metadata, sigma_n_mm=0.5, sigma_t_mm=0.5)


def test_workflow_legacy_marker_keys_are_canonicalised():
    from cranio import catalog
    legacy = next(old for old, new in catalog._ALIASES.items() if old != new)
    label = catalog.canonical_label(legacy)
    metadata = {'version': 3, 'marker_records': {},
                'workflow': {'markers': {legacy: dict(sigma_n=0.5, sigma_t=0.5, constraint='FULL',
                                                      normal=None)}}}
    observations, skipped, _ = from_csv([MarkerTarget(label, 0, np.zeros(3), 1.)], metadata)
    assert skipped == [] and observations[0].label == label


def test_catalog_weights_never_reach_observations(tmp_path, raw_v3_writer):
    targets, metadata = v3_file(tmp_path, raw_v3_writer, weight=0.5)
    observations, _, provenance = from_csv(targets, metadata, sigma_n_mm=0.5, sigma_t_mm=0.5)
    assert [o.weight for o in observations] == [1.0] * 3
    assert provenance['ignored_csv_weights'] is True
    metadata['marker_records']['P1']['origin_weight_factor'] = 0.6
    targets = [t._replace(weight=0.3) if t.label == 'P1' else t for t in targets]
    observations, _, _ = from_csv(targets, metadata, sigma_n_mm=0.5, sigma_t_mm=0.5)
    assert [o.weight for o in observations] == [1.0, 0.6, 1.0]


def test_v4_column_weight_is_used_as_is(tmp_path):
    path = tmp_path / 'm.csv'
    write_marker_csv_v4(path, [row(0, weight=0.4), row(1)])
    targets, metadata = load(path)
    observations, _, provenance = from_csv(targets, metadata)
    assert [o.weight for o in observations] == [0.4, 1.0]
    assert provenance['ignored_csv_weights'] is False


@pytest.mark.parametrize('declaration', [
    dict(sigma_n_mm=0.5), dict(sigma_t_mm=0.5),
    dict(sigma_n_mm=0., sigma_t_mm=0.5), dict(sigma_n_mm=0.5, sigma_t_mm=-1.),
    dict(sigma_n_mm=float('inf'), sigma_t_mm=0.5), dict(sigma_n_mm=0.5, sigma_t_mm=float('nan'))])
def test_incomplete_or_invalid_declaration_raises(tmp_path, raw_v3_writer, declaration):
    targets, metadata = v3_file(tmp_path, raw_v3_writer)
    with pytest.raises(ValueError, match='--sigma'):
        from_csv(targets, metadata, **declaration)


def test_lone_sigma_declaration_names_both_options(tmp_path, raw_v3_writer):
    targets, metadata = v3_file(tmp_path, raw_v3_writer)
    for lone in (dict(sigma_n_mm=0.5), dict(sigma_t_mm=0.5)):
        with pytest.raises(ValueError, match='both --sigma-n-mm and --sigma-t-mm'):
            from_csv(targets, metadata, **lone)
