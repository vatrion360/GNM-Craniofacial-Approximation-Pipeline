"""Solver observations from the Guyomarc'h 2012 eyeball prediction.

The prediction is the most anterior point of each eyeball in world mm, placed on the
corneal-apex vertex of the official GNM v3 topology. Sigmas come only from the craniometry
document (`feature_rules`); nothing is assumed when they are missing.
"""
from .constructions.eyes import FH_CODES, GUYOMARCH_CODES, guyomarch_2012
from .craniometry import FEATURE_RULES, accepted_points
from .observations import SIGMA_SKIP_REASON
from .rules import engine
from .rules.contracts import NotAuthorized
from .rules.eyes import age_notes
from .solver import Observation

RULE_ID = 'eyes_guyomarch_2012'
CORNEA_VERTEX = {'L': 17303, 'R': 17689}
EYE_LABEL = {'L': 'Guyomarch2012_OculusAnterius_Left',
             'R': 'Guyomarch2012_OculusAnterius_Right'}
EYE_LABELS = frozenset(EYE_LABEL.values())
GNM_V3_VERTEX_COUNT = 17821
# A C1-flagged eye has its own remedy: an eye observation cannot be repositioned or excluded.
EYE_FLAGGED_MESSAGE = ("Guyomarc'h eye observation exceeds its fit limit: check the 12 orbital points "
                       'and the eye sigmas, or turn the eyes off')


def eyes_in_fit(document):
    """True when a craniometry document's feature_rules put the Guyomarc'h eyes in the fit."""
    block = ((document or {}).get('feature_rules') or {}).get(RULE_ID)
    return isinstance(block, dict) and block.get('in_fit') is True


RESIDUAL_AXES = (('superoinferior', 'superior'), ('mediolateral', 'lateral'), ('anteroposterior', 'anterior'))


def residual_axes_mm(row, fitted_mm):
    """Fitted cornea minus the row's predicted oa, on the Guyomarc'h axes of the row (CLI and Blender)."""
    import numpy as np
    residual = np.asarray(fitted_mm, dtype=np.float64) - np.asarray(row['predicted_mm'], dtype=np.float64)
    return {name: float(residual @ np.asarray(row['axes'][axis], dtype=np.float64))
            for name, axis in RESIDUAL_AXES}


def _side_codes(side):
    return tuple(FH_CODES) + tuple(c for c in GUYOMARCH_CODES
                                   if c.endswith(f'_{side}') and c not in FH_CODES)


def _entered(value):
    return value is not None and value != 0


def _tuple(vector):
    return tuple(float(v) for v in vector)


def eye_observations(document, age_range_years, *, vertex_count, registry=None, age_reviewed=None):
    """Return (observations, report rows) for the left and right eyeball, in that order.

    The topology is checked only when the eyes are enabled for the fit, so a disabled rule
    never makes a run on a synthetic or custom model fail. ``age_reviewed`` is the declared
    estimate's own flag (None when the caller does not know it); an unreviewed estimate or an
    upper bound past the article sample adds a note to the eye rows, never a refusal.
    """
    block = ((document or {}).get('feature_rules') or {}).get(RULE_ID)
    enabled = bool(block) and block.get('in_fit') is True
    if enabled and vertex_count != GNM_V3_VERTEX_COUNT:
        raise ValueError("Guyomarc'h cornea vertices belong to the official GNM v3 topology")
    sigma_keys = FEATURE_RULES[RULE_ID][1:]
    sigmas = [block.get(k) if enabled else None for k in sigma_keys]
    accepted, refused = {}, {}
    if enabled and all(_entered(s) for s in sigmas):
        accepted, refused = accepted_points(document, GUYOMARCH_CODES)

    construction, construction_error = None, None
    if accepted:
        try:
            construction = guyomarch_2012(accepted)
        except ValueError as exc:
            construction_error = f'construction failed: {exc}'

    observations, rows = [], []
    for side in ('L', 'R'):
        row = dict(side=side, label=EYE_LABEL[side], status='not_in_fit', reason=None,
                   predicted_mm=None, measures={}, notes=[], axes={})
        rows.append(row)
        if construction is not None:
            row['measures'] = dict(construction.measures)
            row['notes'] = list(construction.notes)
            if construction.axes:
                ax = construction.axes
                lateral = ax['left'] if side == 'L' else tuple(-v for v in ax['left'])
                row['axes'] = {'superior': _tuple(ax['superior']),
                               'anterior': _tuple(ax['anterior']),
                               'lateral': _tuple(lateral)}
        if not enabled:
            row['reason'] = 'eyes not enabled for the fit'
            continue
        if not all(_entered(s) for s in sigmas):
            row['reason'] = SIGMA_SKIP_REASON
            continue
        bad = [c for c in _side_codes(side) if c in refused]
        if bad:
            row['reason'] = 'bone point refused: ' + ', '.join(
                f'{c} ({refused[c]})' for c in bad)
            continue
        if construction_error:
            row['reason'] = construction_error
            continue
        try:
            result = engine.predict(
                RULE_ID, {'points': {c: tuple(v) for c, v in accepted.items()}, 'side': side,
                          'age_range_years': age_range_years, 'age_reviewed': age_reviewed},
                registry=registry, use='fit')
        except NotAuthorized as exc:
            row['reason'] = 'rule not authorized for the fit: ' + '; '.join(exc.reasons)
            continue
        if result.prediction is None:
            row['reason'] = result.notes[0] if result.notes else 'no prediction'
            continue
        target = _tuple(result.prediction.value)
        observations.append(Observation(
            label=EYE_LABEL[side], vertex=CORNEA_VERTEX[side], target=target,
            sigma_n=float(sigmas[0]), sigma_t=float(sigmas[1]), constraint='FULL',
            normal=row['axes']['anterior'], weight=1.0))
        row['status'] = 'in_fit'
        row['predicted_mm'] = list(target)
        row['notes'].extend(age_notes(age_range_years, age_reviewed))
    return observations, rows
