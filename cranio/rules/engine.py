"""Fail-closed dispatch of code-owned rule routes, not a dynamic formula catalogue.

Only fixed code-owned IDs are routed. Registry status/implementation_id cannot
load Python, evaluate expressions or activate predictions. Four routes execute a
construction (IMPLEMENTED): the Guyomarc'h 2012 eyes and the Gerasimov, Rynn 2010
and Tedeschi-Oliveira 2016 noses. The remaining A3.2 stubs raise NotConfigured or
return unused nulls. ``use='fit'`` passes only a rule whose registry row has a
verified source and a tested implementation and that is outside FIT_FORBIDDEN, so
the nose rules stay diagnostic whatever their registry rows say.
"""
from collections.abc import Mapping

from . import RuleRegistry, load_registry, validate_registry
from . import eyes, mouth, nose, ears
from .contracts import NotAuthorized, NotConfigured, RuleResult

# Deliberate code associations, not a plugin or dynamically imported namespace.
_ROUTES = {
    'eyes_stephan_davidson_2008': ('eyes', eyes.predict),
    'eyes_stephan_huang_davidson_2009': ('eyes', eyes.predict),
    'mouth_stephan_evaluation': ('mouth', mouth.predict),
    'mouth_stephan_murphy_2008': ('mouth', mouth.predict),
    'nose_projection_guidelines': ('nose', nose.predict),
    'ears_guyomarch_stephan_2012': ('ears', ears.predict),
    'eyes_guyomarch_2012': ('eyes', eyes.predict_guyomarch_2012),
    'nose_rynn_2010': ('nose', nose.predict_rynn_2010),
    'nose_tedeschi_oliveira_2016': ('nose', nose.predict_tedeschi_oliveira_2016),
    'nose_gerasimov_ullrich_stephan_2011': ('nose', nose.predict_gerasimov),
}
# Routes that execute a construction; every other route is a fail-closed stub.
IMPLEMENTED = frozenset({'eyes_guyomarch_2012', 'nose_rynn_2010',
                         'nose_tedeschi_oliveira_2016', 'nose_gerasimov_ullrich_stephan_2011'})
# Nose rules stay diagnostic: they may never drive the fit.
FIT_FORBIDDEN = frozenset({'nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010',
                           'nose_tedeschi_oliveira_2016'})
USES = ('diagnostic', 'fit')


def _rows(registry: RuleRegistry) -> list[dict]:
    # Recheck detached metadata; a review flag never bypasses the stub policy.
    return validate_registry(registry.document)[0]['rules']


def _predict(row: dict, observations: Mapping[str, object] | None) -> RuleResult:
    if row['status'] == 'unused':
        return RuleResult(None, None, None, (
            f"{row['id']}: registry marks rule unused; feature unspecified",
            'No case applicability assessment or observation validation performed'))
    route = _ROUTES.get(row['id'])
    if route is None:
        raise NotConfigured(row['id'], ('No code-owned implementation for this rule ID',))
    feature, function = route
    if feature != row['feature']:
        raise ValueError(f"{row['id']}: feature conflicts with the code-owned route")
    return function(observations, rule_id=row['id'])


def _gate(row: dict, use: str) -> None:
    """Raise NotAuthorized unless the rule may drive the fit."""
    reasons = []
    if row['verification']['source']['status'] != 'verified':
        reasons.append('source not verified')
    if row['verification']['implementation']['status'] != 'tested':
        reasons.append('implementation not tested')
    if row['id'] in FIT_FORBIDDEN:
        reasons.append('nose rules are diagnostic only')
    if reasons:
        raise NotAuthorized(row['id'], tuple(reasons))


def predict(rule_id: str, observations: Mapping[str, object] | None = None,
            *, registry: RuleRegistry | None = None, use: str = 'diagnostic') -> RuleResult:
    """Run a known rule. Stubs raise NotConfigured; unused rules return nulls.

    ``use='fit'`` requires a verified source, a tested implementation and a rule
    outside FIT_FORBIDDEN, else NotAuthorized. ``use='diagnostic'`` labels a
    result from an unverified source with the note 'source not verified'.
    """
    if use not in USES:
        raise ValueError(f'use must be one of {USES}')
    selected = load_registry() if registry is None else registry
    rows = _rows(selected)
    for row in rows:
        if row['id'] == rule_id:
            if use == 'fit':
                _gate(row, use)
            result = _predict(row, observations)
            if (use == 'diagnostic' and observations is not None and rule_id in IMPLEMENTED
                    and row['verification']['source']['status'] != 'verified'):
                result = RuleResult(result.prediction, result.sd, result.applicable,
                                    result.notes + ('source not verified',))
            return result
    raise ValueError(f'Unknown rule id in selected registry: {rule_id}')


def readiness(registry: RuleRegistry | None = None, rule_id: str | None = None) -> dict:
    """Case-free availability report, separate from A3.1's declared review status.

    This catches only expected NotConfigured errors. Malformed metadata and
    routing conflicts remain errors, rather than being disguised as missing data.
    """
    selected = load_registry() if registry is None else registry
    rows = _rows(selected)
    if rule_id is not None:
        rows = [row for row in rows if row['id'] == rule_id]
        if not rows:
            raise ValueError(f'Unknown rule id in selected registry: {rule_id}')
    reports = []
    for row in rows:
        try:
            result = _predict(row, None)
            if row['id'] in IMPLEMENTED and row['status'] != 'unused':
                status, missing = 'available', []
            elif result.prediction is not None or result.sd is not None or result.applicable is not None:
                raise ValueError('No numerical rule execution enabled in this release')
            else:
                status, missing = 'unused', []
        except NotConfigured as exc:
            status, missing = 'not_configured', list(exc.missing)
            result = RuleResult(None, None, None, (
                str(exc), 'No case applicability assessment or observation validation performed'))
        reports.append(dict(id=row['id'], feature=row['feature'], registry_status=row['status'],
            execution_status=status, reference=row['reference'], verification=row['verification'],
            missing=missing, result=result.as_dict()))
    return dict(schema_version=1, registry=selected.record(), rules=reports,
                interpretation='Availability only; no case, anatomical prediction or scientific validation assessed')
