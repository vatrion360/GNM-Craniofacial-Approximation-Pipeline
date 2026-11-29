"""Step 3: final anti-penetration projection (spec 5.6).

Every skin_exterior vertex whose signed distance to the bone is below delta_min moves
along the bone normal up to delta_min. delta_min = max(0, d - 2 sigma) on the vertices
that receive the field, 0 elsewhere (no tissue value is assumed: 0 only forbids bone).
The lift is spread over SMOOTHING_RINGS mesh rings with a linear taper so no step
appears; spreading never lowers a vertex's own lift. A final unsmoothed pass re-projects
whatever is still below. Marker vertices never move: a marker that would violate the
clearance is reported. A vertex whose closest bone point is on an open boundary has an
unreliable sign: it is not projected and is counted.
"""
from dataclasses import dataclass

import numpy as np

from .eligible import SKIN_GROUP, candidate_vertices
from .observations import delta_min as field_delta_min

C2_TOLERANCE_MM = 0.05
C2_SET_DISTANCE_MM = 30.0
SMOOTHING_RINGS = 2
FINAL_PASSES = 5              # unsmoothed re-projections, a fixed count for determinism
_REACHED_MM = 1e-6


@dataclass(frozen=True, eq=False)
class Step3Result:
    vertices: np.ndarray
    moved_count: int
    conflicts: tuple                 # ({'vertex', 'signed_mm', 'delta_min_mm'}, ...) markers only
    open_boundary_skipped: int
    c2_before: int
    c2_after: int
    max_lift_mm: float


def skin_ids(model) -> np.ndarray:
    return np.flatnonzero(model.group_mask(SKIN_GROUP))


def c2_count(model, vertices, index) -> int:
    """skin_exterior vertices within C2_SET_DISTANCE_MM of the bone and more than
    C2_TOLERANCE_MM inside it (the baseline set of spec 5.6)."""
    ids = skin_ids(model)
    near = index.query(np.asarray(vertices, dtype=np.float64)[ids], max_distance_mm=C2_SET_DISTANCE_MM)
    return int(np.sum(near.found & (near.signed_mm < -C2_TOLERANCE_MM)))


def _neighbours(triangles, count):
    tri = np.asarray(triangles, dtype=np.int64)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
    return e                                   # sorted directed edges (a, b)


def _clearance(model, ids, near, field):
    """delta_min per queried vertex: field value on field-eligible vertices, else 0."""
    out = np.zeros(len(ids))
    if field is None or not len(field.markers):
        return out
    zoned = np.isin(ids, candidate_vertices(model, set()))
    ok = zoned & near.found
    if ok.any():
        fv = field.evaluate(ids[ok], near.closest[ok])
        dm = np.where(fv.valid, field_delta_min(np.nan_to_num(fv.depth_mm), np.nan_to_num(fv.sigma_mm)), 0.0)
        out[np.flatnonzero(ok)] = dm
    return out


def step3_projection(model, vertices, index, field, marker_vertices) -> Step3Result:
    x = np.array(vertices, dtype=np.float64)
    ids = skin_ids(model)
    fixed = np.isin(ids, np.asarray(sorted(int(v) for v in marker_vertices), dtype=np.int64))
    near = index.query(x[ids], max_distance_mm=C2_SET_DISTANCE_MM)
    inside = near.found & (near.signed_mm < -C2_TOLERANCE_MM)     # the c2_count set, reused
    c2_before = int(inside.sum())
    dmin = _clearance(model, ids, near, field)
    open_b = near.found & near.on_open_boundary
    usable = near.found & ~open_b
    below = usable & (near.signed_mm < dmin)
    conflicts = tuple({'vertex': int(v), 'signed_mm': float(s), 'delta_min_mm': float(d)}
                      for v, s, d in zip(ids[below & fixed], near.signed_mm[below & fixed],
                                         dmin[below & fixed]))
    movable = usable & ~fixed
    lift = np.where(below & movable, dmin - near.signed_mm, 0.0)

    # Spread the lift over the skin with a linear taper: a neighbour moves only by what the
    # tapered shoulder exceeds its own surplus clearance; a vertex's own lift never drops.
    full = np.zeros(len(x))
    full[ids] = lift
    allowed = np.zeros(len(x), dtype=bool)
    allowed[ids[movable]] = True
    surplus = np.zeros(len(x))
    surplus[ids[movable]] = np.maximum(near.signed_mm[movable] - dmin[movable], 0.0)
    edges = _neighbours(model.triangles, len(x))
    spread = full.copy()
    for k in range(1, SMOOTHING_RINGS + 1):
        taper = 1.0 - k / (SMOOTHING_RINGS + 1)
        reach = np.zeros(len(x))
        np.maximum.at(reach, edges[:, 1], full[edges[:, 0]])
        spread = np.maximum(spread, np.where(allowed, taper * reach - surplus, 0.0))
        full = spread.copy()
    lift_all = spread[ids]
    direction = np.where(usable[:, None], near.normal, 0.0)
    x[ids] += lift_all[:, None] * direction
    moved = lift_all > 0

    # Final unsmoothed passes on the moved vertices (the others did not change): whatever is
    # still below its clearance goes to it.
    for _ in range(FINAL_PASSES):
        local = np.flatnonzero(moved & movable)
        if not len(local):
            break
        again = index.query(x[ids[local]], max_distance_mm=C2_SET_DISTANCE_MM)
        need = dmin[local] - again.signed_mm
        bad = again.found & ~again.on_open_boundary & (need > _REACHED_MM)
        if not bad.any():
            break
        x[ids[local[bad]]] += need[bad, None] * again.normal[bad]

    local = np.flatnonzero(moved)
    if len(local):
        last = index.query(x[ids[local]], max_distance_mm=C2_SET_DISTANCE_MM)
        inside[local] = last.found & (last.signed_mm < -C2_TOLERANCE_MM)
    return Step3Result(vertices=x, moved_count=int(moved.sum()), conflicts=conflicts,
                       open_boundary_skipped=int(np.sum(open_b & (near.signed_mm < dmin))),
                       c2_before=c2_before, c2_after=int(inside.sum()),
                       max_lift_mm=float(lift_all.max()) if len(lift_all) else 0.0)
