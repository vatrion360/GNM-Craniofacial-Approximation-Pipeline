import copy

import pytest
from pytest import approx

from cranio import craniometry as cm
from cranio import solver
from cranio.eye_observations import (CORNEA_VERTEX, EYE_LABEL, EYE_LABELS, RULE_ID,
                                     eye_observations)
from cranio.observations import SIGMA_SKIP_REASON
from test_constructions_eyes import P
from test_rule_gate import altered_registry

SHA = 'e' * 64
AGE = (30, 50)


def _doc(sigma_ap=2.3, sigma_frontal=1.4, in_fit=True, points=None):
    doc = cm.empty_document('eyes')
    doc['bone_sources'] = [dict(id='vault', geometry_sha256=SHA)]
    base = dict(source_id='vault', source_geometry_sha256=SHA, definition_reviewed=True,
                definition_text='Synthetic definition, not anatomical evidence',
                definition_source='Synthetic software test', status='observed')
    doc['points'] = [dict(base, code=code, xyz_mm=[float(v) for v in xyz])
                     for code, xyz in (P if points is None else points).items()]
    doc['feature_rules'] = {RULE_ID: {'in_fit': in_fit, 'sigma_ap_mm': sigma_ap,
                                      'sigma_frontal_mm': sigma_frontal}}
    return doc


def _run(doc, age=AGE, **kw):
    return eye_observations(doc, age, vertex_count=17821, **kw)


def test_constants():
    assert RULE_ID == 'eyes_guyomarch_2012'
    assert CORNEA_VERTEX == {'L': 17303, 'R': 17689}
    assert EYE_LABEL['L'] == 'Guyomarch2012_OculusAnterius_Left'
    assert EYE_LABELS == frozenset(EYE_LABEL.values())


def test_not_enabled():
    obs, rows = _run(_doc(in_fit=False))
    assert obs == []
    assert [r['side'] for r in rows] == ['L', 'R']
    assert all(r['status'] == 'not_in_fit' and r['reason'] == 'eyes not enabled for the fit'
               for r in rows)
    doc = _doc()
    del doc['feature_rules']
    obs, rows = _run(doc)
    assert obs == [] and rows[0]['reason'] == 'eyes not enabled for the fit'
    obs, rows = _run(None)
    assert obs == [] and rows[0]['reason'] == 'eyes not enabled for the fit'


def test_sigma_not_entered():
    obs, rows = _run(_doc(sigma_frontal=None))
    assert obs == []
    assert all(r['reason'] == SIGMA_SKIP_REASON == 'sigma not entered' for r in rows)


def test_complete_case_builds_two_observations():
    obs, rows = _run(_doc())
    assert len(obs) == 2
    assert obs[0].target == approx((35.616, 80.468, 20.124), abs=1e-6)
    assert obs[1].target == approx((-35.616, 80.468, 20.124), abs=1e-6)
    for o, s, v in zip(obs, 'LR', (17303, 17689)):
        assert o.label == EYE_LABEL[s] and o.vertex == v
        assert o.normal == approx((0, 1, 0), abs=1e-9)
        assert o.sigma_n == 2.3 and o.sigma_t == 1.4
        assert o.constraint == 'FULL' and o.weight == 1.0
    assert [r['status'] for r in rows] == ['in_fit', 'in_fit']
    assert rows[0]['reason'] is None
    assert rows[0]['predicted_mm'] == approx([35.616, 80.468, 20.124], abs=1e-6)
    assert 'OBH_L' in rows[0]['measures'] and rows[0]['notes']
    assert rows[0]['axes']['lateral'] == approx((1, 0, 0), abs=1e-9)
    assert rows[1]['axes']['lateral'] == approx((-1, 0, 0), abs=1e-9)
    assert rows[1]['axes']['anterior'] == approx((0, 1, 0), abs=1e-9)
    solver.validate_observations(obs)


def test_refused_point_names_reason():
    doc = _doc()
    for row in doc['points']:
        if row['code'] == 'dlom_R':
            row['status'] = 'reconstructed'
    obs, rows = _run(doc)
    assert [o.label for o in obs] == [EYE_LABEL['L']]
    assert rows[0]['status'] == 'in_fit'
    assert rows[1]['status'] == 'not_in_fit'
    assert 'dlom_R (status reconstructed is not observed bone)' in rows[1]['reason']
    assert rows[1]['reason'].startswith('bone point refused: ')


def test_age_not_declared():
    obs, rows = _run(_doc(), age=None)
    assert obs == []
    assert all(r['status'] == 'not_in_fit' and r['reason'] == 'age not declared' for r in rows)


def test_unauthorized_registry():
    def unverify(document):
        for row in document['rules']:
            if row['id'] == RULE_ID:
                row['verification']['source']['status'] = 'not_verified'
    obs, rows = _run(_doc(), registry=altered_registry(unverify))
    assert obs == []
    assert all(r['reason'].startswith('rule not authorized for the fit') for r in rows)


def test_wrong_topology_raises():
    with pytest.raises(ValueError, match="official GNM v3 topology"):
        eye_observations(_doc(), AGE, vertex_count=1000)
    with pytest.raises(ValueError, match="official GNM v3 topology"):
        eye_observations(_doc(sigma_frontal=None), AGE, vertex_count=1000)


def test_disabled_eyes_skip_topology_check():
    """A disabled eye rule must not make runs on synthetic or custom models fail."""
    no_rules = _doc()
    del no_rules['feature_rules']
    for doc in (_doc(in_fit=False), no_rules, None):
        obs, rows = eye_observations(doc, AGE, vertex_count=1000)
        assert obs == []
        assert [r['reason'] for r in rows] == ['eyes not enabled for the fit'] * 2


def test_construction_error_reported_not_raised():
    points = copy.deepcopy(P)
    points['ec_L'], points['ec_R'] = P['ec_R'], P['ec_L']
    obs, rows = _run(_doc(points=points))
    assert obs == []
    assert all(r['reason'].startswith('construction failed') for r in rows)


def test_inverted_orbit_is_a_construction_failure():
    obs, rows = _run(_doc(points=dict(P, sk_L=(32, 76, -10))))
    assert obs == []
    assert all(r['reason'] == 'construction failed: sk_L is not above or_L: left/right labels '
               'mirrored or sk/or misplaced' for r in rows)


def test_age_notes_reach_the_rows_without_refusing():
    from cranio.rules.eyes import AGE_NOT_REVIEWED_NOTE
    above = 'declared age upper bound 100 years exceeds the article sample (18-95 years)'
    obs, rows = _run(_doc(), age=(60, 100), age_reviewed=False)
    assert len(obs) == 2
    assert all(AGE_NOT_REVIEWED_NOTE in r['notes'] and above in r['notes'] for r in rows)
    obs, rows = _run(_doc(), age_reviewed=True)
    assert len(obs) == 2 and not any(AGE_NOT_REVIEWED_NOTE in r['notes'] for r in rows)
    # Notes only: the observations are the same with or without them.
    assert _run(_doc(), age_reviewed=False)[0] == obs
