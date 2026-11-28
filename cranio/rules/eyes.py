"""Eye-rule entry point; no orbital offsets or coordinate convention inferred."""
from collections.abc import Mapping

from .contracts import NotConfigured, Prediction, RuleResult

PUBLISHED_SEE_NOTE = 'published SEE (reference only): SI 1.4, ML 1.3, AP 2.3 mm'
ADULT_NOTE = 'the rule is validated for adults only (18-95 years)'


def predict(observations: Mapping[str, object] | None, *, rule_id: str) -> RuleResult:
    """Refuse prediction until the source formula and reference tests are supplied.

    Observations are deliberately not read, validated or modified by this stub.
    """
    raise NotConfigured(rule_id, (
        'TODO(verify-source): exact eye/orbit rule and landmark definitions',
        'TODO(verify-source): coordinate convention, coefficients and units',
        'Source-confirmed implementation and hand-computed reference tests'))


def predict_guyomarch_2012(observations: Mapping[str, object] | None, *, rule_id: str) -> RuleResult:
    """Guyomarc'h 2012 eyeball apex for one side, with the adult-age gate.

    ``observations`` = {'points': craniometry codes, 'side': 'L' | 'R',
    'age_range_years': (lo, hi) | None}. Missing points are judged per side.
    """
    if observations is None:
        return RuleResult(None, None, None, ('no case inputs',))
    # Imported here: the registry/readiness path must load without NumPy.
    from ..constructions.eyes import FH_CODES, guyomarch_2012
    side = observations['side']
    if side not in ('L', 'R'):
        raise ValueError("side must be 'L' or 'R'")
    age = observations['age_range_years']
    if age is None:
        return RuleResult(None, None, None, ('age not declared', ADULT_NOTE))
    if age[0] < 18:
        return RuleResult(None, None, False, ('declared age below 18 years', ADULT_NOTE))
    points = observations['points']
    needed = FH_CODES + tuple(f'{code}_{side}' for code in ('d', 'ec', 'sk', 'dlom'))
    missing = sorted(code for code in needed if code not in points)
    if missing:
        return RuleResult(None, None, None, (f"missing: {', '.join(missing)}",))
    construction = guyomarch_2012(points)
    apex = construction.predicted.get(f'oa_{side}')
    if apex is None:
        return RuleResult(None, None, None, construction.notes or ('prediction unavailable',))
    return RuleResult(Prediction(tuple(float(v) for v in apex), 'mm', 'world'), None, True,
                      construction.notes + (PUBLISHED_SEE_NOTE,))
