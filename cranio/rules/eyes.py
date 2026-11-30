"""Eye-rule entry points: the Guyomarc'h 2012 eyeball apex, and stubs for unconfigured sources.

``predict_guyomarch_2012`` runs the construction of cranio.constructions.eyes with the
adult-age gate; the older eye leads (``predict``) still infer no orbital offsets or
coordinate convention and raise NotConfigured.
"""
from collections.abc import Mapping

from .contracts import NotConfigured, Prediction, RuleResult

PUBLISHED_SEE_NOTE = 'published SEE (reference only): SI 1.4, ML 1.3, AP 2.3 mm'
ADULT_NOTE = 'the rule is validated for adults only (18-95 years)'
SAMPLE_MAX_AGE_YEARS = 95
AGE_NOT_REVIEWED_NOTE = 'declared age not reviewed: the adult-age gate rests on an unreviewed estimate'


def age_notes(age_range_years, reviewed=None) -> tuple[str, ...]:
    """Notes, never refusals, on a declared age that passed the adult gate.

    ``reviewed`` is the estimate's own flag; None (unknown to the caller) adds no note.
    The article sample is 18-95 years, so an upper bound past 95 is outside it.
    """
    notes = []
    if reviewed is False:
        notes.append(AGE_NOT_REVIEWED_NOTE)
    if age_range_years is not None and age_range_years[1] > SAMPLE_MAX_AGE_YEARS:
        notes.append(f'declared age upper bound {age_range_years[1]:g} years exceeds the article '
                     f'sample (18-{SAMPLE_MAX_AGE_YEARS} years)')
    return tuple(notes)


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
    'age_range_years': (lo, hi) | None, optional 'age_reviewed': bool}. Missing points are
    judged per side. An unreviewed estimate or an upper bound past 95 years is noted
    (``age_notes``), not refused.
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
                      construction.notes + age_notes(age, observations.get('age_reviewed'))
                      + (PUBLISHED_SEE_NOTE,))
