"""Synthetic engineering checks only; these SD values are not anatomical data."""
import numpy as np
import pytest
from numpy.testing import assert_array_equal
from cranio.depth_weighting import marker_weights, multiply_weights, region_factors
from cranio.tissue import empty_table, load_table, write_table


@pytest.fixture
def sd_table(tmp_path):
    doc = empty_table('synthetic_sd')
    doc['landmarks'] = {'P0': dict(central_mm=None, sd_mm=.5), 'P1': dict(central_mm=None, sd_mm=2.),
                        'P2': dict(central_mm=None, sd_mm=None)}
    doc['regions'] = {'scalp': dict(central_mm=None, sd_mm=2.)}
    path = tmp_path/'sd.json'
    write_table(path, doc)
    return path


def test_formula_fallback_and_source_audit(sd_table):
    table = load_table(sd_table)
    base = np.array([.5, .8, .7, .6])
    effective, record, warnings = marker_weights(table, ['P0', 'P1', 'P2', 'absent'], base)
    assert_array_equal(effective, [2., .2, .7, .6])
    assert_array_equal(base, [.5, .8, .7, .6])
    assert len(warnings) == 2 and record['table']['sha256'] == table.sha256
    assert record['landmarks']['P1']['effective_weight'] == .2
    assert record['landmarks']['P2']['fallback'] == 'missing SD'
    assert record['landmarks']['absent']['fallback'] == 'missing table row'


@pytest.mark.parametrize('sd', [0., 1e-300, 1e300])
def test_unrepresentable_precision_rejected_only_when_used(sd_table, sd):
    doc = load_table(sd_table).document
    doc['landmarks']['P0']['sd_mm'] = sd
    write_table(sd_table, doc)
    table = load_table(sd_table)
    with pytest.raises(ValueError, match='SD'):
        marker_weights(table, ['P0'], [1.])
    assert marker_weights(table, ['P1'], [1.])[0][0] == .25


@pytest.mark.parametrize('base,factor', [([1e300], [1e300]), ([1e-300], [1e-300]), ([0.], [1.]), ([1.], [-1.])])
def test_bad_effective_weight_is_not_silently_dropped(base, factor):
    with pytest.raises(ValueError, match='positive'):
        multiply_weights(base, factor)


def test_zero_strength_nose_needs_no_sd(sd_table):
    doc = load_table(sd_table).document
    doc['regions']['punte_nazala'] = dict(central_mm=None, sd_mm=0.)
    write_table(sd_table, doc)
    factors, records, warnings = region_factors(load_table(sd_table), ['scalp', 'punte_nazala'], 0.)
    assert_array_equal(factors, [.25, 1.])
    assert set(records) == {'scalp'} and not warnings
    with pytest.raises(ValueError, match='SD'):
        region_factors(load_table(sd_table), ['scalp', 'punte_nazala'], .7)


def test_larger_sd_reduces_identity_ridge_pull_with_hand_solution(sd_table):
    # One coefficient drives x on two synthetic vertices: targets 0 and 4.
    # beta = sum(w*x) / (sum(w) + lambda): 1/2.25 versus 4/3.
    design = np.array([[1.], [0.], [0.], [1.], [0.], [0.]])
    offset = np.array([0., 0., 0., 4., 0., 0.])
    weighted, _, _ = marker_weights(load_table(sd_table), ['absent', 'P1'], [1., 1.])
    def ridge(weights):
        return np.linalg.solve(design.T @ (weights[:, None]*design) + np.eye(1), design.T @ (weights*offset))
    a = ridge(np.repeat(weighted, 3))
    b = ridge(np.ones(6))
    assert a[0] == pytest.approx(1/2.25) and b[0] == pytest.approx(4/3)
