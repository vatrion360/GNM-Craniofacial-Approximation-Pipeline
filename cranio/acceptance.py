"""Acceptance criteria C1 and C3-C6 for a `cranio.solver.Solution`.

C1 global fit against the declared sigmas, C3 plausibility of the identity coefficients, C4 scale and
chord checks, C5 template asymmetry, C6 convergence. Every criterion reports a status of `pass`,
`flag` or `not_assessed`, the measured values and the limit used. NumPy and the standard library only:
this module also runs in Blender.
"""
from __future__ import annotations

import math

import numpy as np

from .optimize import weighted_umeyama
from .solver import validate_observations

C1_GLOBAL_LIMIT = 1.0
C3_PROBABILITY = 0.99
C3_COMPONENT_LIMIT = 3.0
C4_SCALE_LIMIT = 0.07
C4_CHORD_SIGMAS = 2.0
C5_ASYMMETRY_LIMIT_MM = 0.29

_QUANTILE_TOLERANCE = 1e-10


def _lower_gamma_regularized(a: float, x: float) -> float:
    """P(a, x): the series for x < a + 1, the continued fraction (modified Lentz) otherwise."""
    if x <= 0.:
        return 0.
    log_prefactor = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1.:
        term = total = 1. / a
        denominator = a
        while abs(term) > abs(total) * 1e-16:
            denominator += 1.
            term *= x / denominator
            total += term
        return total * math.exp(log_prefactor)
    tiny = 1e-300
    b = x + 1. - a
    c = 1. / tiny
    d = 1. / b
    fraction = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2.
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1. / d
        delta = d * c
        fraction *= delta
        if abs(delta - 1.) < 1e-16:
            break
    return 1. - math.exp(log_prefactor) * fraction


def chi2_quantile(p: float, dof: int) -> float:
    """The p quantile of the chi-square distribution with `dof` degrees of freedom, by bisection."""
    if not 0. < p < 1.:
        raise ValueError('p must be strictly between 0 and 1')
    if dof < 1:
        raise ValueError('dof must be a positive integer')
    a = dof / 2.
    low, high = 0., float(dof)
    while _lower_gamma_regularized(a, high / 2.) < p:
        low, high = high, high * 2.
    while high - low > _QUANTILE_TOLERANCE:
        middle = .5 * (low + high)
        if _lower_gamma_regularized(a, middle / 2.) < p:
            low = middle
        else:
            high = middle
    return .5 * (low + high)


def _displaced(model, coefficients, vertices=None):
    """mu + sum_k beta_k B_k in the model frame, float64; optionally only the given vertices."""
    mu = np.asarray(model.mu, dtype=np.float64)
    basis = np.asarray(model.basis)
    beta = np.asarray(coefficients, dtype=np.float64)
    if vertices is not None:
        mu, basis = mu[vertices], basis[:, vertices]
    return mu + np.tensordot(beta.astype(basis.dtype), basis, axes=1).astype(np.float64)


def asymmetry_mm(model, coefficients) -> float | None:
    """Bilateral asymmetry A of Y = mu + B beta on skin_exterior and hockey_mask, in mm.

    The mirrored shape Y_m = Y[mirror_indices] * (-1, 1, 1) is aligned to Y rigidly (Kabsch, s = 1) on
    the mask, then A = sqrt(mean(1/4 |Y - Y_m|^2)). None when the model has no `mirror_indices` or
    `group_mask`, when it lacks either group, or when the mask holds fewer than 3 vertices.
    """
    mirror = getattr(model, 'mirror_indices', None)
    group_mask = getattr(model, 'group_mask', None)
    if mirror is None or group_mask is None:
        return None
    try:
        mask = np.asarray(group_mask('skin_exterior'), dtype=bool) & np.asarray(group_mask('hockey_mask'), dtype=bool)
    except KeyError:    # FaceModelData.group_mask raises for a group the model does not have
        return None
    if mask.sum() < 3:
        return None
    shape = _displaced(model, coefficients)
    mirrored = shape[np.asarray(mirror)] * np.array([-1., 1., 1.])
    a, b = mirrored[mask], shape[mask]
    centre_a, centre_b = a.mean(axis=0), b.mean(axis=0)
    u, _, vt = np.linalg.svd((b - centre_b).T @ (a - centre_a))
    signs = np.array([1., 1., 1. if np.linalg.det(u @ vt) >= 0 else -1.])
    rotation = (u * signs) @ vt
    aligned = (a - centre_a) @ rotation.T + centre_b
    return float(math.sqrt(np.mean(.25 * np.sum((b - aligned)**2, axis=1))))


def _status(flagged: bool) -> str:
    return 'flag' if flagged else 'pass'


def _c1(solution):
    z2 = sum(m.z**2 for m in solution.markers)
    dof = sum(m.dof for m in solution.markers)
    flagged = list(solution.flagged)
    if not dof:
        return dict(status='not_assessed', value=None, limit=C1_GLOBAL_LIMIT, dof=0, flagged_markers=flagged)
    value = math.sqrt(z2 / dof)
    return dict(status=_status(value > C1_GLOBAL_LIMIT or bool(flagged)), value=value,
                limit=C1_GLOBAL_LIMIT, dof=dof, flagged_markers=flagged)


def _c3(solution):
    """K counts the components that are not exactly 0 in `solution.coefficients`.

    `evaluate` has no prior argument, and the solver leaves a component outside `Prior(active=...)`
    at exactly 0.0, while an active one landing on exactly 0.0 is practically impossible.
    """
    beta = np.asarray(solution.coefficients, dtype=np.float64)
    active = int(np.count_nonzero(beta))
    if not active:
        return dict(status='not_assessed', components=0, norm_squared=None, norm_limit=None,
                    max_abs=None, max_limit=C3_COMPONENT_LIMIT)
    norm_squared = float(beta @ beta)
    norm_limit = chi2_quantile(C3_PROBABILITY, active)
    max_abs = float(np.max(np.abs(beta)))
    return dict(status=_status(norm_squared > norm_limit or max_abs >= C3_COMPONENT_LIMIT),
                components=active, norm_squared=norm_squared, norm_limit=norm_limit,
                max_abs=max_abs, max_limit=C3_COMPONENT_LIMIT)


def _c4(model, solution, observations):
    chords = [dict(name=c.name, residual_mm=c.residual_mm, limit_mm=C4_CHORD_SIGMAS * c.sigma_mm,
                   flagged=abs(c.residual_mm) > C4_CHORD_SIGMAS * c.sigma_mm) for c in solution.chords]
    full = [o for o in validate_observations(observations) if o.constraint == 'FULL']
    scale = None
    if len(full) >= 3:
        source = _displaced(model, solution.coefficients, [o.vertex for o in full])
        target = np.array([o.target for o in full])
        weights = np.array([o.weight / ((o.sigma_n**2 + 2 * o.sigma_t**2) / 3) for o in full])
        scale = float(weighted_umeyama(source, target, weights)[0])
    flagged = (scale is not None and abs(scale - 1.) > C4_SCALE_LIMIT) or any(c['flagged'] for c in chords)
    status = 'not_assessed' if scale is None and not chords else _status(flagged)
    return dict(status=status, scale=scale, scale_limit=C4_SCALE_LIMIT, chords=chords,
                chord_sigmas=C4_CHORD_SIGMAS)


def _c5(model, solution):
    value = asymmetry_mm(model, solution.coefficients)
    status = 'not_assessed' if value is None else _status(value > C5_ASYMMETRY_LIMIT_MM)
    return dict(status=status, value=value, limit=C5_ASYMMETRY_LIMIT_MM)


def _c6(solution):
    return dict(status=_status(not solution.converged), converged=bool(solution.converged),
                iterations=int(solution.iterations))


def evaluate(model, solution, observations) -> dict:
    """Check C1 and C3-C6 for a solution; `observations` are the ones given to `solve`.

    Returns {'c1', 'c3', 'c4', 'c5', 'c6', 'flags', 'blocking_markers'}. `blocking_markers` are the
    labels whose own z exceeds its limit; `flags` holds one short message per flagged criterion.
    """
    c1, c3, c4 = _c1(solution), _c3(solution), _c4(model, solution, observations)
    c5, c6 = _c5(model, solution), _c6(solution)
    flags = []
    if c1['status'] == 'flag':
        parts = []
        if c1['value'] is not None and c1['value'] > C1_GLOBAL_LIMIT:
            parts.append(f'global fit {c1["value"]:.2f} exceeds {C1_GLOBAL_LIMIT:g}')
        if c1['flagged_markers']:
            parts.append('markers over their limit: ' + ', '.join(c1['flagged_markers']))
        flags.append('C1 ' + '; '.join(parts))
    if c3['status'] == 'flag':
        parts = []
        if c3['norm_squared'] > c3['norm_limit']:
            parts.append(f'|beta|^2 {c3["norm_squared"]:.1f} exceeds {c3["norm_limit"]:.1f}')
        if c3['max_abs'] >= C3_COMPONENT_LIMIT:
            parts.append(f'max |beta_k| {c3["max_abs"]:.2f} reaches {C3_COMPONENT_LIMIT:g}')
        flags.append('C3 identity coefficients implausible: ' + '; '.join(parts))
    if c4['status'] == 'flag':
        parts = []
        if c4['scale'] is not None and abs(c4['scale'] - 1.) > C4_SCALE_LIMIT:
            parts.append(f'scale {c4["scale"]:.3f} is off 1 by more than {C4_SCALE_LIMIT:g}')
        names = [c['name'] for c in c4['chords'] if c['flagged']]
        if names:
            parts.append(f'chords over {C4_CHORD_SIGMAS:g} sigma: ' + ', '.join(names))
        flags.append('C4 ' + '; '.join(parts))
    if c5['status'] == 'flag':
        flags.append(f'C5 asymmetry {c5["value"]:.3f} mm exceeds {C5_ASYMMETRY_LIMIT_MM:g} mm')
    if c6['status'] == 'flag':
        flags.append(f'C6 solver did not converge in {c6["iterations"]} iterations')
    return dict(c1=c1, c3=c3, c4=c4, c5=c5, c6=c6, flags=flags, blocking_markers=list(solution.flagged))
