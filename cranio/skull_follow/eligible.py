"""Skin vertices that receive the depth field, and the deterministic sample (spec 5.3)."""
from dataclasses import dataclass

import numpy as np

from .depth_field import GROUP_THRESHOLD, REGION_SUFFIX, FieldValue

SKIN_GROUP = 'skin_exterior'
# Fine groups that do not follow the bone: vermilion, eye sockets, ears, mouth sock.
EXCLUDED_GROUPS = ('upper_lip', 'lower_lip', 'eye_sockets', 'ears', 'mouth_sock')
# Audit I.2 C2 coverage rule: a vertex whose bone is farther than d(s) + 12 mm does not
# follow the bone (nose tip, eyelids over the globe).
COVERAGE_MARGIN_MM = 12.0
# Engineering sample sizes, not anatomical values; both are reported with every run.
FIELD_SAMPLE = 2000        # finalize and CLI
# Live preview, 100 ms budget (fit + apply): 200 gave a 92 ms median fit on the 59-marker manual
# case with the official model, too close to the budget; 100 gives 78 ms.
LIVE_FIELD_SAMPLE = 100


@dataclass(frozen=True, eq=False)
class Eligible:
    vertex_ids: np.ndarray      # (E,) sorted model vertex indices
    bone: np.ndarray            # (E,3) closest bone point s
    normal: np.ndarray          # (E,3) bone normal at s
    signed_mm: np.ndarray       # (E,) signed skin-to-bone distance
    field_value: FieldValue     # depth and sigma at s, all valid


def _mask(model, name):
    if name not in model.vertex_group_names:
        return np.zeros(model.vertex_count, dtype=bool)
    return model.vertex_groups[model.vertex_group_names.index(name)] > GROUP_THRESHOLD


def candidate_vertices(model, taken_vertices) -> np.ndarray:
    """skin_exterior vertices in a face zone, outside the excluded groups and not taken."""
    if SKIN_GROUP not in model.vertex_group_names:
        raise ValueError(f'The face model has no {SKIN_GROUP!r} group')
    keep = _mask(model, SKIN_GROUP).copy()
    zoned = np.zeros(model.vertex_count, dtype=bool)
    for i, name in enumerate(model.vertex_group_names):
        if name.endswith(REGION_SUFFIX):
            zoned |= model.vertex_groups[i] > GROUP_THRESHOLD
    keep &= zoned
    for name in EXCLUDED_GROUPS:
        keep &= ~_mask(model, name)
    taken = np.array(sorted(int(v) for v in taken_vertices), dtype=np.int64)
    if len(taken):
        keep[taken[(taken >= 0) & (taken < len(keep))]] = False
    return np.flatnonzero(keep)


def eligible_field_vertices(model, vertices, index, field, taken_vertices,
                            restrict_to=None) -> Eligible:
    """Vertices that receive the field on the face ``vertices`` (spec 5.3).

    A vertex is eligible when it is a candidate (see :func:`candidate_vertices`), its closest
    bone point is not on an open mesh boundary, the field is valid there and its signed
    distance to the bone is at most d(s) + COVERAGE_MARGIN_MM. A vertex inside the bone is
    eligible: it is the one the MINIMUM rows must pull out. The bone search stops at the
    largest marker depth + COVERAGE_MARGIN_MM (d(s) never exceeds it); a vertex with no bone
    that close is not eligible. ``restrict_to`` limits the candidates (the live preview
    queries only its sample).
    """
    ids = candidate_vertices(model, taken_vertices)
    if restrict_to is not None:
        ids = np.intersect1d(ids, np.asarray(restrict_to, dtype=np.int64))
    if not len(field.markers):
        ids = ids[:0]
    pts = np.asarray(vertices, dtype=np.float64)[ids]
    cap = field.max_depth_mm + COVERAGE_MARGIN_MM if len(field.markers) else None
    near = index.query(pts, max_distance_mm=cap)
    closest = np.where(near.found[:, None], near.closest, 0.0)
    fv = field.evaluate(ids, closest)
    with np.errstate(invalid='ignore'):
        covered = near.signed_mm <= fv.depth_mm + COVERAGE_MARGIN_MM
    keep = near.found & ~near.on_open_boundary & fv.valid & covered
    sel = np.flatnonzero(keep)
    value = FieldValue(depth_mm=fv.depth_mm[sel], sigma_mm=fv.sigma_mm[sel], valid=fv.valid[sel],
                       contributors=fv.contributors[sel], dominant=fv.dominant[sel])
    return Eligible(vertex_ids=ids[sel], bone=near.closest[sel], normal=near.normal[sel],
                    signed_mm=near.signed_mm[sel], field_value=value)


def sample_vertices(vertex_ids, count) -> np.ndarray:
    """A deterministic sample: equal steps over the sorted ids; all of them when count >= len."""
    if isinstance(count, bool) or not isinstance(count, (int, np.integer)) or count <= 0:
        raise ValueError('The field sample size must be a positive integer')
    ids = np.unique(np.asarray(vertex_ids, dtype=np.int64))
    if count >= len(ids):
        return ids
    pick = (np.arange(count, dtype=np.int64) * len(ids)) // count
    return ids[pick]
