"""Tissue depth field over the bone, from the case markers only (spec 5.2).

The depth and its sigma at a bone point s come from the markers whose GNM face
zone neighbours the zone of the skin vertex, and whose bone point lies within
the user's radius R of s. The weight of marker i is the Wendland-like kernel

    w_i = (1 - (r_i / R)^2)^2  for r_i = |s - b_i| < R, else 0,

so R is the only scale. No marker in range means no field value: nothing is
ever extrapolated, and no depth, sigma or radius is assumed.

With a background table (opt-in, see background.py) the population depths form a second
field, d_t(s), from table markers with their own radius. The two blend by the case's own kernel
weight W_c(s): alpha = min(1, W_c / CASE_BLEND_WEIGHT), d = alpha d_c + (1 - alpha) d_t, and the
variance is the mixture's, alpha s_c^2 + (1 - alpha) s_t^2 + alpha (1 - alpha) (d_c - d_t)^2. Near
a case marker (W_c >= CASE_BLEND_WEIGHT) the value is the case's alone, so an entered depth is never
mixed with the table; between and beyond the case markers it passes smoothly to the table.
"""
from dataclasses import dataclass
import math

import numpy as np

REGION_SUFFIX = '_region'
GROUP_THRESHOLD = 0.5
FIELD_CONSTRAINTS = ('FULL', 'NORMAL')
# The case alone sets the depth where its kernel weight reaches this (within about 0.54 R of one
# marker); an engineering choice, reported with every run.
CASE_BLEND_WEIGHT = 0.5


@dataclass(frozen=True)
class FieldMarker:
    label: str
    vertex: int
    bone_xyz: tuple
    depth_mm: float
    sigma_n_mm: float
    constraint: str
    radius_mm: float | None = None    # None: the field radius R
    background: bool = False          # a population depth from the table, not a case marker


@dataclass(frozen=True, eq=False)
class FieldValue:
    depth_mm: np.ndarray      # (Q,) NaN where not valid
    sigma_mm: np.ndarray      # (Q,) NaN where not valid
    valid: np.ndarray         # (Q,) bool
    contributors: np.ndarray  # (Q,) number of markers with a positive weight
    dominant: np.ndarray      # (Q,) index into DepthField.markers of the largest weight, -1 if none


def face_zones(model) -> dict:
    """The GNM face zones (``*_region`` groups, weight > 0.5), in model order."""
    return {name: model.vertex_groups[i] > GROUP_THRESHOLD
            for i, name in enumerate(model.vertex_group_names) if name.endswith(REGION_SUFFIX)}


def zone_neighbours(model, zones) -> dict:
    """Zone adjacency: two zones are neighbours when a triangle has vertices in both.

    Every zone is its own neighbour.
    """
    names = list(zones)
    if not names:
        return {}
    member = np.stack([zones[n] for n in names], axis=1)              # (N, Z)
    tri = np.asarray(model.triangles, dtype=np.int64)
    touched = member[tri[:, 0]] | member[tri[:, 1]] | member[tri[:, 2]]  # (F, Z)
    t = touched.astype(np.float64)               # BLAS; counts are exact integers in float64
    adjacent = (t.T @ t) > 0
    np.fill_diagonal(adjacent, True)
    return {a: frozenset(names[j] for j in np.flatnonzero(adjacent[i])) for i, a in enumerate(names)}


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def field_markers(observations, records, bone_positions) -> list:
    """The markers that feed the field (spec 5.2).

    Only markers in the fit (they have an observation and ``use_for_fit`` is not false), with
    a FULL or NORMAL constraint, an entered depth and sigma_n, and an observed bone point.
    MINIMUM rows only give a lower bound, so they never enter the mean depth. Sorted by
    (vertex, label) so the result does not depend on the input order.
    """
    records = records or {}
    bone_positions = bone_positions or {}
    out = []
    for obs in observations:
        if obs.constraint not in FIELD_CONSTRAINTS:
            continue
        record = records.get(obs.label)
        if record is None or record.get('use_for_fit', True) is False:
            continue
        if record.get('bone_status') != 'observed':
            continue
        depth = record.get('tissue_depth_mm')
        if not _finite(depth) or depth < 0:
            continue
        if not _finite(obs.sigma_n) or obs.sigma_n <= 0:
            continue
        bone = bone_positions.get(obs.label, record.get('bone_xyz_mm'))
        if bone is None:
            continue
        bone = tuple(float(c) for c in bone)
        if len(bone) != 3 or not all(math.isfinite(c) for c in bone):
            continue
        out.append(FieldMarker(label=obs.label, vertex=int(obs.vertex), bone_xyz=bone,
                               depth_mm=float(depth), sigma_n_mm=float(obs.sigma_n),
                               constraint=obs.constraint))
    out.sort(key=lambda m: (m.vertex, m.label))
    return out


DEPTH_MISMATCH_SIGMAS = 2.0    # in units of the marker's own entered sigma_n


def depth_mismatches(markers, targets, index):
    """Field markers whose entered depth disagrees with the distance from their skin target to the
    nearest bone by more than DEPTH_MISMATCH_SIGMAS x sigma_n.

    The field puts skin at d(s) above the nearest bone point s; a depth measured along a direction
    far from that (an intraoral point such as Ectomolare, whose skin lies over the mandible) does
    not describe it, and as correction data it pulls the skin into a fold. ``targets`` maps a label
    to the skin target. Returns [{'label', 'vertex', 'depth_mm', 'closest_mm', 'sigma_n_mm'}].
    """
    rows = [m for m in markers if m.label in targets]
    if not rows:
        return []
    near = index.query(np.array([targets[m.label] for m in rows], dtype=np.float64))
    out = []
    for m, found, signed in zip(rows, near.found, near.signed_mm):
        if not found or abs(m.depth_mm - signed) > DEPTH_MISMATCH_SIGMAS * m.sigma_n_mm:
            out.append({'label': m.label, 'vertex': m.vertex, 'depth_mm': m.depth_mm,
                        'closest_mm': float(signed) if found else None, 'sigma_n_mm': m.sigma_n_mm})
    return out


def check_radius(radius_mm) -> float:
    """R is entered by the user; there is no default."""
    if not _finite(radius_mm) or radius_mm <= 0:
        raise ValueError('The skull-follow radius R (mm) must be entered as a finite number above 0')
    return float(radius_mm)


class DepthField:
    """d(s) and sigma(s) from the zone-admissible markers within R of s."""

    def __init__(self, markers, zones, neighbours, radius_mm):
        self.radius_mm = check_radius(radius_mm)
        self._names = list(zones)
        if self._names:
            self._member = np.stack([zones[n] for n in self._names], axis=1)   # (N, Z)
        else:
            self._member = None
        index = {n: i for i, n in enumerate(self._names)}
        z = len(self._names)
        adj = np.zeros((z, z), dtype=np.int64)
        for a, near in neighbours.items():
            for b in near:
                adj[index[a], index[b]] = 1
        self._adjacent = adj
        kept = []
        for m in markers:
            if self._member is not None and 0 <= m.vertex < len(self._member) \
                    and self._member[m.vertex].any():
                kept.append(m)
        # A marker on unzoned skin (Eurion, Opisthion) does not feed the field.
        self.markers = tuple(kept)
        k = len(kept)
        self._bone = np.array([m.bone_xyz for m in kept], dtype=np.float64).reshape(k, 3)
        self._depth = np.array([m.depth_mm for m in kept], dtype=np.float64)
        self._var_n = np.array([m.sigma_n_mm for m in kept], dtype=np.float64) ** 2
        self._background = np.array([m.background for m in kept], dtype=bool)
        self._radius2 = np.array([(m.radius_mm or self.radius_mm) ** 2 for m in kept], dtype=np.float64)
        if k:
            self._marker_zones = self._member[[m.vertex for m in kept]].astype(np.int64)  # (K, Z)
        else:
            self._marker_zones = np.zeros((0, z), dtype=np.int64)

    @property
    def max_radius_mm(self) -> float:
        """The largest marker radius (R, or a table depth's own radius)."""
        return float(np.sqrt(self._radius2.max())) if len(self._radius2) else self.radius_mm

    @property
    def max_depth_mm(self) -> float:
        """The largest contributing depth; d(s) never exceeds it. NaN without markers."""
        return float(self._depth.max()) if len(self._depth) else float('nan')

    def admissible(self, vertex_ids) -> np.ndarray:
        """(Q, K) bool: marker k shares or neighbours a zone of skin vertex q."""
        ids = np.asarray(vertex_ids, dtype=np.int64).reshape(-1)
        if self._member is None or not len(self.markers):
            return np.zeros((len(ids), len(self.markers)), dtype=bool)
        near = (self._member[ids].astype(np.int64) @ self._adjacent) > 0       # (Q, Z)
        return (near.astype(np.int64) @ self._marker_zones.T) > 0

    def weights(self, vertex_ids, bone_points) -> np.ndarray:
        """(Q, K) kernel weights, zero outside R or outside the admissible zones."""
        s = np.asarray(bone_points, dtype=np.float64).reshape(-1, 3)
        ids = np.asarray(vertex_ids, dtype=np.int64).reshape(-1)
        if len(ids) != len(s):
            raise ValueError('vertex_ids and bone_points must have the same length')
        diff = s[:, None, :] - self._bone[None, :, :]
        r2 = np.einsum('qkj,qkj->qk', diff, diff)
        u = 1.0 - r2 / self._radius2[None, :]
        w = np.where((u > 0) & self.admissible(ids), u * u, 0.0)
        return w

    def _mean(self, w):
        """Weighted mean depth and variance (noise + spread) over the markers of ``w``; NaN where empty."""
        total = w.sum(axis=1)
        some = total > 0
        d = np.full(len(w), np.nan)
        var = np.full(len(w), np.nan)
        if some.any():
            ws, ts = w[some], total[some]
            mean = (ws * self._depth[None, :]).sum(axis=1) / ts
            spread = (ws * (self._depth[None, :] - mean[:, None]) ** 2).sum(axis=1) / ts
            noise = (ws * self._var_n[None, :]).sum(axis=1) / ts
            d[some], var[some] = mean, noise + spread
        return d, var, total

    def evaluate(self, vertex_ids, bone_points) -> FieldValue:
        w = self.weights(vertex_ids, bone_points)
        q = len(w)
        case_w = np.where(self._background[None, :], 0.0, w)
        table_w = np.where(self._background[None, :], w, 0.0)
        dc, vc, wc = self._mean(case_w)
        dt, vt, wt = self._mean(table_w)
        valid = (wc > 0) | (wt > 0)
        # alpha: the case's share; 1 without a table value, 0 without a case value.
        alpha = np.where(wt > 0, np.clip(wc / CASE_BLEND_WEIGHT, 0.0, 1.0), 1.0)
        alpha = np.where(wc > 0, alpha, 0.0)
        depth = np.full(q, np.nan)
        sigma = np.full(q, np.nan)
        dominant = np.full(q, -1, dtype=np.int64)
        if valid.any():
            a = alpha[valid]
            d_c, d_t = np.nan_to_num(dc[valid]), np.nan_to_num(dt[valid])
            v_c, v_t = np.nan_to_num(vc[valid]), np.nan_to_num(vt[valid])
            depth[valid] = a * d_c + (1 - a) * d_t
            sigma[valid] = np.sqrt(a * v_c + (1 - a) * v_t + a * (1 - a) * (d_c - d_t) ** 2)
            # The marker with the largest share of the blended value (first maximum).
            with np.errstate(invalid='ignore', divide='ignore'):
                share = (a[:, None] * np.nan_to_num(case_w[valid] / wc[valid, None])
                         + (1 - a)[:, None] * np.nan_to_num(table_w[valid] / wt[valid, None]))
            dominant[valid] = np.argmax(share, axis=1)
        return FieldValue(depth_mm=depth, sigma_mm=sigma, valid=valid,
                          contributors=(w > 0).sum(axis=1), dominant=dominant)

    @property
    def case_markers(self):
        return tuple(m for m in self.markers if not m.background)

    @property
    def table_markers(self):
        return tuple(m for m in self.markers if m.background)
