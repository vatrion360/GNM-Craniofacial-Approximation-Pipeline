"""Step 1: field and anti-penetration observations for the unchanged solver (spec 5.4).

Every eligible vertex in the sample gets a NORMAL row toward s + d(s) n(s); every other
eligible vertex gets a MINIMUM row at s + max(0, d - 2 sigma) n(s). Both carry the field
sigma. The field comes from a few markers, so its rows are not independent: the rows
whose dominant marker is k share one observation's worth of weight,
weight = min(1, 1 / |S_k|), and the field never outweighs the markers it comes from.
"""
from dataclasses import dataclass, replace

import numpy as np

from ..solver import Observation, solve
from .eligible import Eligible, candidate_vertices, eligible_field_vertices, sample_vertices

FIELD_LABEL = 'SkullFollow_{vertex}'
CORRESPONDENCE_PASSES = 3
MINIMUM_SIGMAS = 2.0      # delta_min = max(0, d - 2 sigma), audit I.2 rule C2


@dataclass(frozen=True, eq=False)
class Step1Result:
    solution: object                 # Solution whose markers are the case markers only
    marker_only: object              # the Solution of the markers alone, before any pass
    field_observations: tuple        # the rows of the last pass
    field_results: tuple             # MarkerResult of those rows (reported, never blocking)
    eligible: Eligible               # the eligible set of the last pass
    sample_ids: np.ndarray
    passes: int


def delta_min(depth_mm, sigma_mm):
    return np.maximum(0.0, np.asarray(depth_mm) - MINIMUM_SIGMAS * np.asarray(sigma_mm))


def field_weights(dominant) -> np.ndarray:
    """min(1, 1 / |S_k|) per row, S_k the rows sharing dominant marker k."""
    dominant = np.asarray(dominant, dtype=np.int64)
    if not len(dominant):
        return np.zeros(0)
    if np.any(dominant < 0):
        raise ValueError('Every field row needs a dominant marker')
    counts = np.bincount(dominant)
    return np.minimum(1.0, 1.0 / counts[dominant])


def step1_observations(eligible: Eligible, sample_ids) -> list:
    """The field rows on the eligible set; NORMAL on the sample, MINIMUM elsewhere."""
    fv = eligible.field_value
    normal = np.asarray(eligible.normal, dtype=np.float64)
    length = np.linalg.norm(normal, axis=1)
    ok = np.isfinite(length) & (length >= .5) & fv.valid
    ids = eligible.vertex_ids[ok]
    s, n = eligible.bone[ok], normal[ok] / length[ok, None]
    d, sigma = fv.depth_mm[ok], fv.sigma_mm[ok]
    weight = field_weights(fv.dominant[ok])
    sampled = np.isin(ids, np.asarray(sample_ids, dtype=np.int64))
    lift = np.where(sampled, d, delta_min(d, sigma))
    targets = s + lift[:, None] * n
    rows = []
    for i, v in enumerate(ids):
        rows.append(Observation(
            label=FIELD_LABEL.format(vertex=int(v)), vertex=int(v),
            target=tuple(float(c) for c in targets[i]), sigma_n=float(sigma[i]), sigma_t=None,
            constraint='NORMAL' if sampled[i] else 'MINIMUM',
            normal=tuple(float(c) for c in n[i]), weight=float(weight[i])))
    return rows


def _split(solution, field_labels):
    markers = tuple(m for m in solution.markers if m.label not in field_labels)
    field = tuple(m for m in solution.markers if m.label in field_labels)
    active = tuple(label for label in solution.minimum_active if label not in field_labels)
    return replace(solution, markers=markers, minimum_active=active), field


def fit_step1(model, marker_observations, chords, prior, index, field, taken_vertices,
              sample_size, passes=CORRESPONDENCE_PASSES, live=False, first=None) -> Step1Result:
    """Markers-only solve, then ``passes`` rounds of skin-bone correspondence and re-solve.

    Each pass recomputes the closest bone points on the current face. Live: only the sample
    of the candidate vertices is searched, and it gets NORMAL rows only (no MINIMUM rows).
    ``first`` is the markers-only solve when the caller already has it.
    """
    marker_observations = list(marker_observations)
    taken = {int(o.vertex) for o in marker_observations} | {int(v) for v in taken_vertices}
    first = first if first is not None else solve(model, marker_observations, chords, prior)
    solution = first
    rows, eligible, sample, done = [], None, np.zeros(0, np.int64), 0
    restrict = None
    if live:
        restrict = sample_vertices(candidate_vertices(model, taken), sample_size) \
            if len(candidate_vertices(model, taken)) else np.zeros(0, np.int64)
    for _ in range(passes):
        eligible = eligible_field_vertices(model, solution.vertices, index, field, taken,
                                           restrict_to=restrict)
        if live:
            sample = eligible.vertex_ids
        else:
            sample = sample_vertices(eligible.vertex_ids, sample_size) \
                if len(eligible.vertex_ids) else np.zeros(0, np.int64)
        rows = step1_observations(eligible, sample)
        if not rows:
            break
        solution = solve(model, marker_observations + rows, chords, prior)
        done += 1
    labels = {o.label for o in rows}
    clean, field_results = _split(solution, labels)
    if eligible is None:
        eligible = eligible_field_vertices(model, solution.vertices, index, field, taken,
                                           restrict_to=restrict)
    return Step1Result(solution=clean, marker_only=first, field_observations=tuple(rows),
                       field_results=field_results, eligible=eligible,
                       sample_ids=np.asarray(sample, dtype=np.int64), passes=done)
