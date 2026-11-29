"""Tissue depth field over the bone, from the case markers only (spec 5.2).

The depth and its sigma at a bone point s come from the markers whose GNM face
zone neighbours the zone of the skin vertex, and whose bone point lies within
the user's radius R of s. The weight of marker i is the Wendland-like kernel

    w_i = (1 - (r_i / R)^2)^2  for r_i = |s - b_i| < R, else 0,

so R is the only scale. No marker in range means no field value: nothing is
ever extrapolated, and no depth, sigma or radius is assumed.
"""
from dataclasses import dataclass
import math

import numpy as np

REGION_SUFFIX = '_region'
GROUP_THRESHOLD = 0.5
FIELD_CONSTRAINTS = ('FULL', 'NORMAL')


@dataclass(frozen=True)
class FieldMarker:
    label: str
    vertex: int
    bone_xyz: tuple
    depth_mm: float
    sigma_n_mm: float
    constraint: str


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
        if k:
            self._marker_zones = self._member[[m.vertex for m in kept]].astype(np.int64)  # (K, Z)
        else:
            self._marker_zones = np.zeros((0, z), dtype=np.int64)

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
        u = 1.0 - r2 / (self.radius_mm * self.radius_mm)
        w = np.where((u > 0) & self.admissible(ids), u * u, 0.0)
        return w

    def evaluate(self, vertex_ids, bone_points) -> FieldValue:
        w = self.weights(vertex_ids, bone_points)
        q = len(w)
        total = w.sum(axis=1)
        valid = total > 0
        depth = np.full(q, np.nan)
        sigma = np.full(q, np.nan)
        dominant = np.full(q, -1, dtype=np.int64)
        if valid.any():
            wv, tv = w[valid], total[valid]
            d = (wv * self._depth[None, :]).sum(axis=1) / tv
            spread = (wv * (self._depth[None, :] - d[:, None]) ** 2).sum(axis=1) / tv
            noise = (wv * self._var_n[None, :]).sum(axis=1) / tv
            depth[valid] = d
            sigma[valid] = np.sqrt(noise + spread)
            dominant[valid] = np.argmax(wv, axis=1)    # first maximum: lowest marker index
        return FieldValue(depth_mm=depth, sigma_mm=sigma, valid=valid,
                          contributors=(w > 0).sum(axis=1), dominant=dominant)
