"""Step 2: sigma-smoothed displacement spline outside the model (spec 5.5).

The spline uses the repository's K(r) = -r kernel with an affine tail (as ``tps.py``),
but it is smoothing, not interpolating:

    (K + c diag(sigma^2)) alpha + P beta = values,   P^T alpha = 0.

The smoothing strength c is picked per case by generalized cross-validation (GCV) on a
fixed grid; the smallest score wins and a tie goes to the larger c. One eigen
decomposition gives every score. NumPy only; no fallback when the system is singular.
"""
from dataclasses import dataclass

import numpy as np

from .eligible import candidate_vertices

GCV_SCALES = tuple(10.0 ** (k / 4) for k in range(-12, 13))
TRANSITION_RINGS = 3          # linear fall-off of the correction over 3 mesh rings
_GCV_TIE = 1e-12


def _kernel(a, b):
    return -np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)


class _Basis:
    """The scale-independent part: whitened kernel projected off the affine tail, eigen-decomposed."""

    def __init__(self, centers, values, sigma):
        c = np.asarray(centers, dtype=np.float64).reshape(-1, 3)
        v = np.asarray(values, dtype=np.float64).reshape(len(c), -1)
        s = np.asarray(sigma, dtype=np.float64).reshape(-1)
        if len(s) != len(c) or not np.all(np.isfinite(s)) or np.any(s <= 0):
            raise ValueError('Every spline point needs a finite positive sigma')
        if not np.all(np.isfinite(c)) or not np.all(np.isfinite(v)):
            raise ValueError('Spline centres and values must be finite')
        if len(c) < 5:
            raise ValueError('The smoothed spline needs at least 5 points')
        self.origin = c.mean(axis=0)
        self.centers = c
        self.sigma = s
        x = c - self.origin
        inv = 1.0 / s
        p = np.column_stack([np.ones(len(c)), x]) * inv[:, None]
        q, r = np.linalg.qr(p, mode='complete')
        diag = np.abs(np.diag(r))
        if diag.min() <= len(c) * np.finfo(float).eps * diag.max():
            raise ValueError('Smoothed spline system is singular: the points do not span 3-D')
        self.q1, self.q2, self.r = q[:, :4], q[:, 4:], r[:4]
        k = _kernel(c, c) * inv[:, None] * inv[None, :]
        self.kw = k
        b = self.q2.T @ k @ self.q2
        b = (b + b.T) / 2
        self.eig, self.u = np.linalg.eigh(b)
        self.vw = v * inv[:, None]
        self.z = self.u.T @ (self.q2.T @ self.vw)        # (M-4, D)

    def gcv(self, scale):
        den = self.eig + scale
        if np.any(den <= 0):
            raise ValueError('Smoothed spline system is singular at this scale')
        f = scale / den
        rss = float(np.sum((f[:, None] * self.z) ** 2))
        trace = float(np.sum(f))
        return len(self.centers) * rss / trace ** 2

    def coefficients(self, scale):
        den = self.eig + scale
        if np.any(den <= 0):
            raise ValueError('Smoothed spline system is singular at this scale')
        alpha_w = self.q2 @ (self.u @ (self.z / den[:, None]))
        rest = self.vw - self.kw @ alpha_w - scale * alpha_w
        beta = np.linalg.solve(self.r, self.q1.T @ rest)
        return alpha_w / self.sigma[:, None], beta


class SmoothedSpline:
    """f(x) = sum_i alpha_i K(x, c_i) + beta . [1, x - origin], fitted at one smoothing scale."""

    def __init__(self, centers, values, sigma, scale, _basis=None):
        if not (isinstance(scale, (int, float)) and np.isfinite(scale) and scale > 0):
            raise ValueError('The smoothing scale must be finite and positive')
        basis = _basis or _Basis(centers, values, sigma)
        self.scale = float(scale)
        self.centers, self.origin = basis.centers, basis.origin
        self.alpha, self.beta = basis.coefficients(self.scale)

    def __call__(self, points):
        x = np.asarray(points, dtype=np.float64).reshape(-1, 3)
        poly = np.column_stack([np.ones(len(x)), x - self.origin])
        out = np.zeros((len(x), self.alpha.shape[1]))
        for s in range(0, len(x), 2048):         # bounded memory
            out[s:s + 2048] = _kernel(x[s:s + 2048], self.centers) @ self.alpha + poly[s:s + 2048] @ self.beta
        return out


def select_scale(centers, values, sigma):
    """(scale, spline, scores) with the smallest GCV score on GCV_SCALES; ties to the larger."""
    basis = _Basis(centers, values, sigma)
    scores = np.array([basis.gcv(c) for c in GCV_SCALES])
    best = scores.min()
    # Ties are judged against the size of the whitened data, so rounding noise on an
    # exactly fitted (e.g. affine) field still counts as a tie.
    zero = len(basis.centers) * float(np.sum(basis.vw ** 2)) / len(basis.eig) ** 2
    pick = max(i for i, g in enumerate(scores) if g <= best + _GCV_TIE * max(best, zero))
    scale = GCV_SCALES[pick]
    return scale, SmoothedSpline(None, None, None, scale, _basis=basis), scores


def ring_weights(triangles, vertex_count, core_ids, rings=TRANSITION_RINGS) -> np.ndarray:
    """1 on the core vertices, 1 - k/(rings+1) on mesh ring k, 0 beyond."""
    tri = np.asarray(triangles, dtype=np.int64)
    edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    edges = np.concatenate([edges, edges[:, ::-1]])
    w = np.zeros(vertex_count)
    reached = np.zeros(vertex_count, dtype=bool)
    front = np.zeros(vertex_count, dtype=bool)
    front[np.asarray(core_ids, dtype=np.int64)] = True
    reached |= front
    w[front] = 1.0
    for k in range(1, rings + 1):
        nxt = np.zeros(vertex_count, dtype=bool)
        nxt[edges[front[edges[:, 0]], 1]] = True
        nxt &= ~reached
        w[nxt] = 1.0 - k / (rings + 1)
        reached |= nxt
        front = nxt
    return w


@dataclass(frozen=True, eq=False)
class Step2Result:
    displacement: np.ndarray    # (N,3)
    applied: bool
    reason: str
    scale: float | None
    rms_z: float
    point_count: int
    markers_without_normal: tuple = ()


def _marker_residuals(vertices, marker_observations):
    """Per marker row: the normal part of (target - x) along the marker normal, sigma_n, 1 dof.

    Every constraint enters along its normal only (MINIMUM only when violated), as the field rows
    do: the correction shapes the surface and never drags a marker vertex along it. Tangential
    misfit (the model's vertex cannot reach the target) stays in the C1 report. A FULL marker
    without a normal (isotropic sigma) has no direction to split and is left out.
    Returns (ids, residual vectors, sigma, dof, labels left out for want of a normal).
    """
    ids, res, sig, dof, without = [], [], [], [], []
    for o in sorted(marker_observations, key=lambda o: (int(o.vertex), o.label)):
        if o.normal is None:
            without.append(o.label)
            continue
        e = np.asarray(o.target, float) - vertices[o.vertex]
        n = np.asarray(o.normal, float)
        n = n / np.linalg.norm(n)
        along = float(e @ n)
        if o.constraint == 'MINIMUM':
            along = max(along, 0.0)       # only a violated lower bound pulls
        ids.append(o.vertex), res.append(along * n), sig.append(float(o.sigma_n)), dof.append(1)
    return (np.array(ids, dtype=np.int64), np.array(res).reshape(-1, 3),
            np.array(sig, dtype=np.float64), np.array(dof, dtype=np.float64), without)


def step2_correction(model, vertices, field_points, marker_observations, eligible_ids) -> Step2Result:
    """The out-of-model correction on the step-1 face ``vertices``.

    ``field_points`` = (ids, targets, normals, sigma) of the NORMAL field rows: their residual
    is the normal part (target - x).n. Markers on the face zones (the vertices that may receive
    the field) enter with the normal part of their residual and sigma_n (MINIMUM only when
    violated) and move with the correction along it; markers on unzoned skin
    (vault, nape) neither enter nor move, as they do not feed the field either. Applied only
    when RMS(z) > 1 (z per degree of freedom); the weight is 1 on the eligible and face-zone
    marker vertices and falls to 0 over TRANSITION_RINGS mesh rings.
    """
    x = np.asarray(vertices, dtype=np.float64)
    zero = np.zeros_like(x)
    zoned = set(candidate_vertices(model, set()).tolist())
    marker_observations = [o for o in marker_observations if int(o.vertex) in zoned]
    fid, ftarget, fnormal, fsigma = (np.asarray(a) for a in field_points)
    fid = fid.astype(np.int64)
    along = np.einsum('ij,ij->i', ftarget.reshape(-1, 3) - x[fid], fnormal.reshape(-1, 3))
    fvec = along[:, None] * fnormal.reshape(-1, 3)
    mid, mvec, msig, mdof, without_normal = _marker_residuals(x, marker_observations)
    z2 = np.concatenate([(along / fsigma) ** 2,
                         np.einsum('ij,ij->i', mvec, mvec) / msig ** 2 / mdof])
    count = len(z2)
    rms = float(np.sqrt(z2.mean())) if count else 0.0
    if count == 0 or not len(fid):
        return Step2Result(zero, False, 'no field points', None, rms, count, tuple(without_normal))
    if rms <= 1.0:
        return Step2Result(zero, False, 'residuals within noise', None, rms, count, tuple(without_normal))
    ids = np.concatenate([fid, mid])
    if len(np.unique(ids)) != len(ids):
        raise ValueError('A field point shares a vertex with a marker')
    centers = x[ids]
    values = np.concatenate([fvec, mvec])
    sigma = np.concatenate([fsigma.astype(np.float64), msig])
    scale, spline, _ = select_scale(centers, values, sigma)
    weight = ring_weights(model.triangles, len(x), np.concatenate([np.asarray(eligible_ids, np.int64), mid]))
    moving = np.flatnonzero(weight > 0)
    displacement = zero.copy()
    displacement[moving] = weight[moving, None] * spline(x[moving])
    return Step2Result(displacement, True, 'applied', scale, rms, count, tuple(without_normal))
