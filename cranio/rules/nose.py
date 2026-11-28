"""Pronasale entry points: three diagnostic constructions and the unconfigured projection stub.

Gerasimov (Ullrich & Stephan 2011), Rynn 2010 and Tedeschi-Oliveira 2016 run their
constructions from source interpretations not yet verified on the primary sources; the
engine never lets them drive the fit. The projection-guidelines lead guesses no
regression coefficients and raises NotConfigured.
"""
from collections.abc import Mapping

from .contracts import NotConfigured, Prediction, RuleResult

NO_INPUTS = RuleResult(None, None, None, ('no case inputs',))


def predict(observations: Mapping[str, object] | None, *, rule_id: str) -> RuleResult:
    """Refuse prediction; no reading, validation or mutation of observations."""
    raise NotConfigured(rule_id, (
        'TODO(verify-source): complete nose reference and primary-source formula',
        'TODO(verify-source): coefficients, units and geometric conventions',
        'Source-confirmed implementation and hand-computed reference tests'))


def _result(construction) -> RuleResult:
    """Wrap a nose construction; pronasale is a world-mm point without SD."""
    tip = construction.predicted.get('pronasale')
    if tip is None:
        if construction.missing:
            return RuleResult(None, None, None, (f"missing: {', '.join(construction.missing)}",))
        return RuleResult(None, None, None, construction.notes or ('prediction unavailable',))
    notes = construction.notes + ('pronasale from a diagnostic construction; no SD supplied',)
    return RuleResult(Prediction(tuple(float(v) for v in tip), 'mm', 'world'), None, True, notes)


def predict_rynn_2010(observations: Mapping[str, object] | None, *, rule_id: str) -> RuleResult:
    """Rynn 2010 pronasale from ``observations['points']``."""
    if observations is None:
        return NO_INPUTS
    from ..constructions.nose import rynn_2010  # lazy: readiness must load without NumPy
    return _result(rynn_2010(observations['points']))


def predict_tedeschi_oliveira_2016(observations: Mapping[str, object] | None,
                                   *, rule_id: str) -> RuleResult:
    """Tedeschi-Oliveira 2016 pronasale from ``observations['points']``."""
    if observations is None:
        return NO_INPUTS
    from ..constructions.nose import tedeschi_oliveira_2016
    return _result(tedeschi_oliveira_2016(observations['points']))


def predict_gerasimov(observations: Mapping[str, object] | None, *, rule_id: str) -> RuleResult:
    """Gerasimov pronasale in world mm from the pose-aligned observations."""
    if observations is None:
        return NO_INPUTS
    from ..constructions.nose import gerasimov
    return _result(gerasimov(
        observations['points_aligned'], observations['skull_points_aligned'],
        observations['rotation'], observations['translation']))
