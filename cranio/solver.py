"""Unified statistical solver: joint Gauss-Newton fit of pose and GNM identity.

Every path from markers to a GNM face goes through `solve`. The scale is fixed at 1.
Each marker brings its own sigma along the surface normal (sigma_n) and in the tangent
plane (sigma_t). The explicit multiplier w scales the precision, so the effective sigma
is sigma / sqrt(w). NumPy and the standard library only: this module also runs in Blender.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import math
from numbers import Integral, Real

import numpy as np

SOLVER_REVISION = 'gnm-joint-1'
CONSTRAINTS = ('FULL', 'NORMAL', 'MINIMUM')
# Square root of the chi-square 0.999 quantile: 3 constrained directions (FULL), 1 (NORMAL, MINIMUM).
Z_LIMIT = {'FULL': 4.03, 'NORMAL': 3.29, 'MINIMUM': 3.29}
MAX_ITERATIONS = 50

_POSE_ERROR = 'Pose needs three non-collinear FULL markers'
_BETA_TOLERANCE = 1e-9           # relative to 1 + |beta|
_ROTATION_TOLERANCE = 1e-10      # rad
_TRANSLATION_TOLERANCE = 1e-8    # mm
_COLLAPSED_CHORD_MM = 1e-6


@dataclass(frozen=True)
class Observation:
    """A marker target for one model vertex, in world mm."""
    label: str
    vertex: int
    target: tuple[float, float, float]
    sigma_n: float
    sigma_t: float | None           # None = free tangent (NORMAL and MINIMUM only)
    constraint: str = 'FULL'
    normal: tuple[float, float, float] | None = None
    weight: float = 1.0             # explicit multiplier, (0, 1]


@dataclass(frozen=True)
class Chord:
    """A target length between two model vertices, independent of the markers."""
    name: str
    vertices: tuple[int, int]
    target_mm: float
    sigma_mm: float
    influence: float = 1.0


@dataclass(frozen=True)
class Prior:
    """Rows sqrt(strength) * (beta - mean) / scale on the active identity components."""
    mean: np.ndarray | None = None
    scale: np.ndarray | None = None
    strength: float = 1.0
    active: np.ndarray | None = None    # component indices; None = all


def build_prior(prior, active, prior_strength=1.0, prior_weight=1.0) -> Prior:
    """The one Prior construction for CLI and Blender. `prior` is the load_prior dict or None;
    prior_weight multiplies the strength only when a prior is supplied."""
    mean, scale = (None, None) if prior is None else (prior['mean'], prior['scale'])
    return Prior(mean=mean, scale=scale, active=active,
                 strength=prior_strength * (prior_weight if prior is not None else 1.))


@dataclass(frozen=True)
class MarkerResult:
    label: str
    vertex: int
    constraint: str
    residual_mm: float      # |x - p|
    normal_mm: float        # signed (x - p).n; NaN without a normal
    tangent_mm: float       # tangent-plane part of x - p; NaN without a normal
    z: float
    dof: int
    limit: float
    flagged: bool


@dataclass(frozen=True)
class ChordResult:
    name: str
    vertices: tuple[int, int]
    target_mm: float
    fitted_mm: float
    residual_mm: float
    sigma_mm: float


@dataclass(frozen=True)
class Solution:
    vertices: np.ndarray
    coefficients: np.ndarray
    rotation: np.ndarray
    translation: np.ndarray
    converged: bool
    iterations: int
    markers: tuple[MarkerResult, ...]
    chords: tuple[ChordResult, ...]
    minimum_active: tuple[str, ...]
    prior_strength: float

    @property
    def flagged(self) -> tuple[str, ...]:
        return tuple(m.label for m in self.markers if m.flagged)

    def to_dict(self) -> dict:
        """JSON-safe summary without `vertices`; an undefined normal or tangent part becomes None."""
        def marker(result):
            row = asdict(result)
            for key in ('normal_mm', 'tangent_mm'):
                if math.isnan(row[key]):
                    row[key] = None
            return row
        return dict(converged=self.converged, iterations=self.iterations,
                    coefficients=self.coefficients.tolist(), rotation=self.rotation.tolist(),
                    translation=self.translation.tolist(), prior_strength=self.prior_strength,
                    markers=[marker(m) for m in self.markers],
                    chords=[{**asdict(c), 'vertices': list(c.vertices)} for c in self.chords],
                    minimum_active=list(self.minimum_active), flagged=list(self.flagged))


def _number(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def _positive(value):
    return _number(value) and value > 0


def _index(value):
    return isinstance(value, Integral) and not isinstance(value, bool) and value >= 0


def _vector(value, name):
    try:
        vector = np.asarray(value, dtype=np.float64)
    except (TypeError, ValueError):
        vector = None
    if vector is None or vector.shape != (3,) or not np.isfinite(vector).all():
        raise ValueError(f'{name} must be three finite numbers')
    return vector


def validate_observations(observations) -> tuple[Observation, ...]:
    """Check every observation, normalize its normal and sort by vertex. Errors name the label."""
    checked, owners = [], {}
    for obs in observations:
        if not isinstance(obs, Observation):
            raise TypeError(f'Expected an Observation, got {type(obs).__name__}')
        label = obs.label
        if not isinstance(label, str) or not label:
            raise ValueError('Each observation needs a non-empty label')
        if obs.constraint not in CONSTRAINTS:
            raise ValueError(f'{label}: unknown constraint {obs.constraint!r}; '
                             f'expected one of {", ".join(CONSTRAINTS)}')
        if not _index(obs.vertex):
            raise ValueError(f'{label}: vertex must be a non-negative integer')
        vertex = int(obs.vertex)
        if vertex in owners:
            raise ValueError(f'{label}: vertex {vertex} is already used by {owners[vertex]}')
        owners[vertex] = label
        target = _vector(obs.target, f'{label}: target')
        if not _positive(obs.sigma_n):
            raise ValueError(f'{label}: sigma_n must be finite and positive')
        if obs.sigma_t is None:
            if obs.constraint == 'FULL':
                raise ValueError(f'{label}: a FULL marker needs sigma_t')
        elif not _positive(obs.sigma_t):
            raise ValueError(f'{label}: sigma_t must be finite and positive')
        if not (_number(obs.weight) and 0 < obs.weight <= 1):
            raise ValueError(f'{label}: weight must be in (0, 1]')
        normal = None
        if obs.normal is not None:
            vector = _vector(obs.normal, f'{label}: normal')
            length = float(np.linalg.norm(vector))
            if length < .5:
                raise ValueError(f'{label}: normal length {length:.3g} is below 0.5')
            # Normalize only when needed, so validating twice keeps the same bits (a normalized
            # vector's computed length is within 1.5 eps of 1).
            if abs(length - 1.) > 4 * np.finfo(np.float64).eps:
                vector = vector / length
            normal = tuple(float(c) for c in vector)
        elif obs.constraint != 'FULL':
            raise ValueError(f'{label}: a {obs.constraint} marker needs a surface normal')
        elif obs.sigma_n != obs.sigma_t:
            raise ValueError(f'{label}: sigma_n differs from sigma_t, so a surface normal is needed')
        sigma_t = None if obs.sigma_t is None else float(obs.sigma_t)
        checked.append(replace(obs, vertex=vertex, target=tuple(float(c) for c in target),
                               sigma_n=float(obs.sigma_n), sigma_t=sigma_t, normal=normal,
                               weight=float(obs.weight)))
    return tuple(sorted(checked, key=lambda obs: obs.vertex))


def _validate_chords(chords):
    checked = []
    for chord in chords:
        if not isinstance(chord, Chord):
            raise TypeError(f'Expected a Chord, got {type(chord).__name__}')
        name = chord.name
        if not isinstance(name, str) or not name:
            raise ValueError('Each chord needs a non-empty name')
        try:
            ends = tuple(chord.vertices)
        except TypeError:
            ends = ()
        if len(ends) != 2 or not all(_index(v) for v in ends):
            raise ValueError(f'Chord {name}: vertices must be two non-negative integers')
        if ends[0] == ends[1]:
            raise ValueError(f'Chord {name}: both ends are vertex {ends[0]}')
        for field in ('target_mm', 'sigma_mm', 'influence'):
            if not _positive(getattr(chord, field)):
                raise ValueError(f'Chord {name}: {field} must be finite and positive')
        checked.append(replace(chord, vertices=(int(ends[0]), int(ends[1])), target_mm=float(chord.target_mm),
                               sigma_mm=float(chord.sigma_mm), influence=float(chord.influence)))
    return tuple(sorted(checked, key=lambda c: (sorted(c.vertices), c.name, c.target_mm, c.sigma_mm,
                                                c.influence)))


def _validate_prior(prior, count):
    """Return the active components with their prior mean and scale, and the strength."""
    if not isinstance(prior, Prior):
        raise TypeError(f'Expected a Prior, got {type(prior).__name__}')
    if not _positive(prior.strength):
        raise ValueError('Prior strength must be finite and positive')
    mean = np.zeros(count) if prior.mean is None else np.asarray(prior.mean, dtype=np.float64)
    scale = np.ones(count) if prior.scale is None else np.asarray(prior.scale, dtype=np.float64)
    if mean.shape != (count,) or not np.isfinite(mean).all():
        raise ValueError(f'Prior mean must hold {count} finite values')
    if scale.shape != (count,) or not np.isfinite(scale).all() or np.any(scale <= 0):
        raise ValueError(f'Prior scale must hold {count} finite positive values')
    if prior.active is None:
        active = np.arange(count)
    else:
        active = np.asarray(prior.active)
        if (active.ndim != 1 or active.dtype.kind not in 'iu' or np.any(active < 0) or np.any(active >= count)
                or len(np.unique(active)) != len(active)):
            raise ValueError(f'Prior active components must be distinct indices below {count}')
        active = np.sort(active)
    return active, mean[active], scale[active], float(prior.strength)


def _frame(normal):
    """Rows (n, t1, t2): t1 = normalized(n x e_k), e_k the axis least aligned with n; t2 = n x t1."""
    n = np.asarray(normal)
    t1 = np.cross(n, np.eye(3)[np.argmin(np.abs(n))])
    t1 /= np.linalg.norm(t1)
    return np.array([n, t1, np.cross(n, t1)])


def _marker_rows(observations):
    """Owner, direction and scale sqrt(w)/sigma of every marker row; MINIMUM rows are one-sided."""
    owner, directions, scales, one_sided = [], [], [], []
    for i, obs in enumerate(observations):
        if obs.normal is None:      # FULL with sigma_n == sigma_t: any orthonormal frame gives the same cost
            frame, sigmas = np.eye(3), (obs.sigma_n,) * 3
        elif obs.constraint == 'FULL':
            frame, sigmas = _frame(obs.normal), (obs.sigma_n, obs.sigma_t, obs.sigma_t)
        else:
            frame, sigmas = np.array([obs.normal]), (obs.sigma_n,)
        for direction, sigma in zip(frame, sigmas):
            owner.append(i)
            directions.append(direction)
            scales.append(math.sqrt(obs.weight) / sigma)
            one_sided.append(obs.constraint == 'MINIMUM')
    return np.array(owner, dtype=int), np.array(directions), np.array(scales), np.array(one_sided, dtype=bool)


def _initial_pose(full, mu):
    """Weighted Kabsch with s = 1 and a proper rotation, on the FULL markers at beta = 0."""
    if len(full) < 3:
        raise ValueError(_POSE_ERROR)
    source = mu[[obs.vertex for obs in full]]
    target = np.array([obs.target for obs in full])
    weights = np.array([obs.weight / ((obs.sigma_n**2 + 2 * obs.sigma_t**2) / 3) for obs in full])
    weights /= weights.sum()
    centres = []
    for points in (source, target):
        centre = weights @ points
        singular = np.linalg.svd(np.sqrt(weights)[:, None] * (points - centre), compute_uv=False)
        if singular[0] < 1e-10 or singular[1] <= 1e-7 * singular[0]:
            raise ValueError(_POSE_ERROR)
        centres.append(centre)
    covariance = (weights[:, None] * (target - centres[1])).T @ (source - centres[0])
    u, _, vt = np.linalg.svd(covariance)
    signs = np.array([1., 1., 1. if np.linalg.det(u @ vt) >= 0 else -1.])
    rotation = (u * signs) @ vt
    return rotation, centres[1] - rotation @ centres[0]


def _exp(omega):
    """Rodrigues formula for exp([omega]x)."""
    theta2 = float(omega @ omega)
    cross = np.array([[0., -omega[2], omega[1]], [omega[2], 0., -omega[0]], [-omega[1], omega[0], 0.]])
    if theta2 < 1e-16:
        a, b = 1. - theta2 / 6., .5 - theta2 / 24.
    else:
        theta = math.sqrt(theta2)
        a, b = math.sin(theta) / theta, (1. - math.cos(theta)) / theta2
    return np.eye(3) + a * cross + b * (cross @ cross)


def solve(model, observations, chords=(), prior=Prior()) -> Solution:
    """Fit R, t and beta (s = 1) by Gauss-Newton, with the left rotation update R <- exp([dw]x) R.

    Rows: markers sqrt(w) (e.d) / sigma_d with e = R (mu_v + B_v beta) + t - p; MINIMUM only while
    e.n < 0; prior sqrt(strength) (beta - mean) / scale; chords sqrt(influence) (|x_a - x_b| - L*) / sigma.
    Each step solves the normal equations (J^T J) step = -J^T r in float64. Inactive components have
    no column and stay exactly 0. Only the marker and chord rows of the basis are cast to float64.
    """
    observations = validate_observations(observations)
    chords = _validate_chords(chords)
    mu = np.asarray(model.mu, dtype=np.float64)
    basis = np.asarray(model.basis)
    if mu.ndim != 2 or mu.shape[1] != 3 or basis.ndim != 3 or basis.shape[1:] != mu.shape:
        raise ValueError('Model needs mu (V, 3) and basis (K, V, 3)')
    for obs in observations:
        if obs.vertex >= len(mu):
            raise ValueError(f'{obs.label}: vertex {obs.vertex} is outside the model ({len(mu)} vertices)')
    for chord in chords:
        if max(chord.vertices) >= len(mu):
            raise ValueError(f'Chord {chord.name}: a vertex is outside the model ({len(mu)} vertices)')
    active, mean, scale, strength = _validate_prior(prior, len(basis))
    rotation, translation = _initial_pose([obs for obs in observations if obs.constraint == 'FULL'], mu)

    labels = [obs.label for obs in observations]
    ids = np.array([obs.vertex for obs in observations])
    marker_mu = mu[ids]
    marker_basis = np.asarray(basis[:, ids], dtype=np.float64)[active]
    targets = np.array([obs.target for obs in observations])
    owner, directions, scales, one_sided = _marker_rows(observations)
    ends = np.array([chord.vertices for chord in chords], dtype=int).reshape(-1, 2)
    chord_mu = mu[ends[:, 0]] - mu[ends[:, 1]]
    chord_basis = (np.asarray(basis[:, ends[:, 0]], dtype=np.float64)
                   - np.asarray(basis[:, ends[:, 1]], dtype=np.float64))[active]
    chord_target = np.array([chord.target_mm for chord in chords])
    chord_scale = np.array([math.sqrt(chord.influence) / chord.sigma_mm for chord in chords])
    # The prior rows sqrt(strength) (beta - mean) / scale add this diagonal to J^T J on the beta block.
    prior_precision = strength / scale**2
    beta_block = np.arange(6, 6 + len(active))

    beta = np.zeros(len(active))
    previous, converged = None, False
    for iteration in range(1, MAX_ITERATIONS + 1):
        posed = (marker_mu + np.tensordot(beta, marker_basis, axes=1)) @ rotation.T
        along = np.einsum('rd,rd->r', (posed + translation - targets)[owner], directions)
        use = ~one_sided | (along < 0)
        minimum_active = tuple(labels[i] for i in owner[use & one_sided])
        rows, axes, row_scale = owner[use], directions[use], scales[use]
        # d(e.d)/d(dw) = (R x) x d, d(e.d)/dt = d, d(e.d)/dbeta_k = (R^T d).B_kv
        marker_jacobian = row_scale[:, None] * np.hstack([
            np.cross(posed[rows], axes), axes,
            np.einsum('rd,krd->rk', axes @ rotation, marker_basis[:, rows])])
        span = chord_mu + np.tensordot(beta, chord_basis, axes=1)
        length = np.linalg.norm(span, axis=1)
        for chord, value in zip(chords, length):
            if not value > _COLLAPSED_CHORD_MM:
                raise ValueError(f'Chord {chord.name}: its ends coincide in the model')
        chord_jacobian = np.hstack([np.zeros((len(chords), 6)), chord_scale[:, None]
                                    * np.einsum('cd,kcd->ck', span / length[:, None], chord_basis)])
        jacobian = np.vstack([marker_jacobian, chord_jacobian])
        residual = np.concatenate([row_scale * along[use], chord_scale * (length - chord_target)])
        hessian = jacobian.T @ jacobian
        hessian[beta_block, beta_block] += prior_precision
        gradient = jacobian.T @ residual
        gradient[6:] += prior_precision * (beta - mean)
        try:
            step = np.linalg.solve(hessian, -gradient)
        except np.linalg.LinAlgError:
            step = None
        if step is None or not np.isfinite(step).all():
            raise ValueError('Normal equations are singular: pose or identity is not determined')
        rotation = _exp(step[:3]) @ rotation
        translation = translation + step[3:6]
        beta = beta + step[6:]
        if (np.linalg.norm(step[6:]) <= _BETA_TOLERANCE * (1 + np.linalg.norm(beta))
                and np.linalg.norm(step[:3]) <= _ROTATION_TOLERANCE
                and np.linalg.norm(step[3:6]) <= _TRANSLATION_TOLERANCE and minimum_active == previous):
            converged = True
            break
        previous = minimum_active

    error = (marker_mu + np.tensordot(beta, marker_basis, axes=1)) @ rotation.T + translation - targets
    along = np.einsum('rd,rd->r', error[owner], directions)
    along = np.where(one_sided, np.minimum(along, 0.), along)
    z = np.sqrt(np.bincount(owner, weights=(scales * along)**2, minlength=len(observations)))
    markers = []
    for obs, e, value in zip(observations, error, z):
        if obs.normal is None:
            normal_mm = tangent_mm = math.nan
        else:
            n = np.asarray(obs.normal)
            normal_mm = float(e @ n)
            tangent_mm = float(np.linalg.norm(e - normal_mm * n))
        limit = Z_LIMIT[obs.constraint]
        markers.append(MarkerResult(obs.label, obs.vertex, obs.constraint, float(np.linalg.norm(e)),
                                    normal_mm, tangent_mm, float(value), 3 if obs.constraint == 'FULL' else 1,
                                    limit, bool(value > limit)))
    fitted = np.linalg.norm(chord_mu + np.tensordot(beta, chord_basis, axes=1), axis=1)
    chord_results = tuple(ChordResult(chord.name, chord.vertices, chord.target_mm, float(length),
                                      float(length - chord.target_mm), chord.sigma_mm)
                          for chord, length in zip(chords, fitted))
    coefficients = np.zeros(len(basis))
    coefficients[active] = beta
    # Displacement in the basis dtype: casting the whole basis to float64 would copy it on every call.
    displacement = np.tensordot(coefficients.astype(basis.dtype), basis, axes=1)
    vertices = (mu + displacement.astype(np.float64)) @ rotation.T + translation
    return Solution(vertices, coefficients, rotation, translation, converged, iteration, tuple(markers),
                    chord_results, minimum_active, strength)


def posed_mean(model, solution) -> np.ndarray:
    """The template under the fitted pose: R mu + t, (V, 3), float64."""
    return np.asarray(model.mu, dtype=np.float64) @ solution.rotation.T + solution.translation
