import numpy as np
import pytest
from pytest import approx

from cranio.constructions.eyes import guyomarch_2012
from cranio.rules import RuleRegistry, load_registry
from cranio.rules import engine
from cranio.rules.contracts import NotAuthorized, NotConfigured
from test_constructions_eyes import P as EYE_POINTS
from test_constructions_nose import GERASIMOV, RYNN, TEDESCHI

NEW_IDS = ('eyes_guyomarch_2012', 'nose_rynn_2010', 'nose_tedeschi_oliveira_2016',
           'nose_gerasimov_ullrich_stephan_2011')


def altered_registry(change):
    registry = load_registry()
    document = registry.document
    change(document)
    return RuleRegistry(document, registry.warnings, registry.sha256, registry.schema_sha256)


def _unverify_guyomarch(document):
    for row in document['rules']:
        if row['id'] == 'eyes_guyomarch_2012':
            row['verification']['source']['status'] = 'not_verified'


def _eye_inputs(age=(25, 40), side='L', points=None):
    return {'points': EYE_POINTS if points is None else points, 'side': side,
            'age_range_years': age}


def test_fit_use_refuses_unverified_source():
    registry = altered_registry(_unverify_guyomarch)
    with pytest.raises(NotAuthorized) as error:
        engine.predict('eyes_guyomarch_2012', _eye_inputs(), registry=registry, use='fit')
    assert error.value.rule_id == 'eyes_guyomarch_2012'
    assert 'source not verified' in error.value.reasons


def test_fit_use_refuses_nose_rules():
    with pytest.raises(NotAuthorized) as error:
        engine.predict('nose_rynn_2010', {'points': RYNN}, use='fit')
    assert 'nose rules are diagnostic only' in error.value.reasons
    assert error.value.reasons[0] == 'source not verified'
    assert error.value.reasons[1] == 'implementation not tested'
    assert error.value.reasons[-1] == 'nose rules are diagnostic only'


def test_diagnostic_use_labels_unverified_source():
    result = engine.predict('nose_rynn_2010', {'points': RYNN})
    assert result.prediction.value == approx((0, 120.53, -1.3))
    assert result.prediction.units == 'mm' and result.prediction.coordinate_space == 'world'
    assert result.applicable is True
    assert 'source not verified' in result.notes


def test_tedeschi_and_gerasimov_routes():
    result = engine.predict('nose_tedeschi_oliveira_2016', {'points': TEDESCHI})
    assert result.prediction.value == approx((0, 120, -20))
    observations = {'points_aligned': GERASIMOV, 'skull_points_aligned': None,
                    'rotation': np.eye(3), 'translation': np.zeros(3)}
    result = engine.predict('nose_gerasimov_ullrich_stephan_2011', observations)
    assert result.applicable is True and len(result.prediction.value) == 3
    assert 'source not verified' in result.notes


def test_nose_missing_points_are_reported():
    points = {k: v for k, v in RYNN.items() if k != 'Inion'}
    result = engine.predict('nose_rynn_2010', {'points': points})
    assert result.prediction is None and result.applicable is None
    assert any(n.startswith('missing:') and 'Inion' in n for n in result.notes)


def test_guyomarch_age_gate():
    result = engine.predict('eyes_guyomarch_2012', _eye_inputs(age=None))
    assert result.prediction is None and result.applicable is None
    assert result.notes[0] == 'age not declared'
    result = engine.predict('eyes_guyomarch_2012', _eye_inputs(age=(16, 20)))
    assert result.prediction is None and result.applicable is False
    assert result.notes[0] == 'declared age below 18 years'
    result = engine.predict('eyes_guyomarch_2012', _eye_inputs(age=(25, 40)))
    assert result.applicable is True and result.sd is None
    assert np.array_equal(result.prediction.value, guyomarch_2012(EYE_POINTS).predicted['oa_L'])
    assert 'published SEE (reference only): SI 1.4, ML 1.3, AP 2.3 mm' in result.notes
    right = engine.predict('eyes_guyomarch_2012', _eye_inputs(side='R'))
    assert np.array_equal(right.prediction.value, guyomarch_2012(EYE_POINTS).predicted['oa_R'])


def test_guyomarch_missing_points_are_judged_per_side():
    points = {k: v for k, v in EYE_POINTS.items() if k != 'sk_R'}
    assert engine.predict('eyes_guyomarch_2012', _eye_inputs(points=points)).applicable is True
    result = engine.predict('eyes_guyomarch_2012', _eye_inputs(side='R', points=points))
    assert result.prediction is None and result.applicable is None
    assert result.notes == ('missing: sk_R',)
    points = {k: v for k, v in EYE_POINTS.items() if k != 'po_L'}
    result = engine.predict('eyes_guyomarch_2012', _eye_inputs(points=points))
    assert result.notes == ('missing: po_L',)


def test_guyomarch_rejects_bad_side():
    with pytest.raises(ValueError):
        engine.predict('eyes_guyomarch_2012', _eye_inputs(side='X'))


def test_old_stub_ids_still_not_configured():
    with pytest.raises(NotConfigured):
        engine.predict('eyes_stephan_davidson_2008')
    with pytest.raises(NotConfigured):
        engine.predict('nose_projection_guidelines', {'points': RYNN})


def test_unknown_use_is_rejected():
    with pytest.raises(ValueError):
        engine.predict('nose_rynn_2010', {'points': RYNN}, use='other')


def test_no_inputs_give_unknown_result():
    for rule_id in NEW_IDS:
        result = engine.predict(rule_id)
        assert tuple(result) == (None, None, None, ('no case inputs',))


def test_readiness_reports_available_for_new_rules():
    report = engine.readiness()
    status = {row['id']: row['execution_status'] for row in report['rules']}
    for rule_id in NEW_IDS:
        assert status[rule_id] == 'available'
    assert status['eyes_stephan_davidson_2008'] == 'not_configured'
    assert engine.IMPLEMENTED == frozenset(NEW_IDS)
    assert engine.FIT_FORBIDDEN == frozenset(
        {'nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010', 'nose_tedeschi_oliveira_2016'})


def test_bundled_registry_authorizes_guyomarch_for_fit():
    result = engine.predict('eyes_guyomarch_2012', _eye_inputs(), use='fit')
    assert result.applicable is True
    assert 'source not verified' not in result.notes


def test_guyomarch_age_notes_never_refuse():
    """An unreviewed estimate, or an upper bound past the article sample, is noted, not refused."""
    from cranio.rules.eyes import AGE_NOT_REVIEWED_NOTE, age_notes
    above = 'declared age upper bound 100 years exceeds the article sample (18-95 years)'
    reviewed = engine.predict('eyes_guyomarch_2012', dict(_eye_inputs(age=(30, 50)), age_reviewed=True))
    assert reviewed.applicable is True
    assert AGE_NOT_REVIEWED_NOTE not in reviewed.notes
    assert not any(note.startswith('declared age upper bound') for note in reviewed.notes)
    result = engine.predict('eyes_guyomarch_2012', dict(_eye_inputs(age=(60, 100)), age_reviewed=False))
    assert result.applicable is True
    assert np.array_equal(result.prediction.value, reviewed.prediction.value)
    assert AGE_NOT_REVIEWED_NOTE in result.notes and above in result.notes
    assert age_notes((60, 100), False) == (AGE_NOT_REVIEWED_NOTE, above)
    assert age_notes((30, 95), True) == ()
    # Without the reviewed flag (a caller that does not know it) only the bounds are judged.
    assert age_notes((30, 95), None) == ()
    assert engine.predict('eyes_guyomarch_2012', _eye_inputs(age=(30, 50))).applicable is True


NOSE_FUNCTIONS = {'nose_gerasimov_ullrich_stephan_2011': 'predict_gerasimov',
                  'nose_rynn_2010': 'predict_rynn_2010',
                  'nose_tedeschi_oliveira_2016': 'predict_tedeschi_oliveira_2016'}


@pytest.mark.parametrize('rule_id', sorted(NOSE_FUNCTIONS))
def test_nose_rule_refused_for_fit_even_when_verified_and_tested(rule_id):
    """FIT_FORBIDDEN is code-owned: no registry review can put a nose rule in the fit."""
    def certify(document):
        review = dict(reviewer='Synthetic reviewer', evidence='Synthetic evidence', scope='Synthetic scope')
        for row in document['rules']:
            if row['id'] == rule_id:
                row['reference']['citation'] = 'Synthetic full citation for a gate test'
                row['implementation_id'] = f'cranio.rules.nose.{NOSE_FUNCTIONS[rule_id]}'
                row['verification']['source'] = dict(review, status='verified')
                row['verification']['implementation'] = dict(review, status='tested')
    with pytest.raises(NotAuthorized) as error:
        engine.predict(rule_id, {'points': RYNN}, registry=altered_registry(certify), use='fit')
    assert list(error.value.reasons) == ['nose rules are diagnostic only']
