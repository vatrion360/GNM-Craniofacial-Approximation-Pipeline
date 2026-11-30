"""Skin follows skull: steps 1-3 for the CLI, finalize and the guided fit (spec 5.7).

Live preview runs step 1 only, on the small sample with one correspondence pass.
"""
from dataclasses import dataclass, field as dc_field
import math
import time

import numpy as np

from ..solver import Z_LIMIT, _marker_rows, solve, validate_observations
from .background import BACKGROUND_RADIUS_FACTOR, LABEL_PREFIX as TABLE_PREFIX, background_markers
from .correction import step2_correction
from .depth_field import (CASE_BLEND_WEIGHT, DEPTH_MISMATCH_SIGMAS, DepthField, check_radius, depth_mismatches, face_zones,
                          field_markers, zone_neighbours)
from .eligible import FIELD_SAMPLE, LIVE_FIELD_SAMPLE, SKIN_GROUP
from .nearest import ClosestPointIndex
from .observations import CORRESPONDENCE_PASSES, fit_step1
from .projection import C2_TOLERANCE_MM, step3_projection

LIVE_PASSES = 1
_INDEX_CACHE = {}


def _zones_for(model):
    """Face zones and their adjacency, kept for the last model object (they depend on it only)."""
    entry = _INDEX_CACHE.get('zones')
    if entry is not None and entry[0] is model:
        return entry[1], entry[2]
    zones = face_zones(model)
    neighbours = zone_neighbours(model, zones)
    _INDEX_CACHE['zones'] = (model, zones, neighbours)
    return zones, neighbours


def index_for(bone):
    """The ClosestPointIndex of ``bone``, kept for the last bone object (live preview reuse).

    Keyed by identity: the caller keeps one BoneMesh per bone-source state, so a new state
    builds a new index and an unchanged one costs nothing.
    """
    entry = _INDEX_CACHE.get('last')
    if entry is not None and entry[0] is bone:
        return entry[1]
    index = ClosestPointIndex(bone)
    _INDEX_CACHE['last'] = (bone, index)
    return index


@dataclass(frozen=True)
class SkullFollowSettings:
    radius_mm: float
    field_sample: int = FIELD_SAMPLE
    live: bool = False
    background: dict | None = None     # skull_follow.background of the case document (a tissue table)

    def __post_init__(self):
        check_radius(self.radius_mm)
        n = self.field_sample
        if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            raise ValueError('The field sample size must be a positive integer')

    @classmethod
    def for_preview(cls, radius_mm, background=None):
        return cls(radius_mm=radius_mm, field_sample=LIVE_FIELD_SAMPLE, live=True, background=background)

    @classmethod
    def from_block(cls, block, live=False):
        """Settings from the resolved document block {'radius_mm'[, 'background']}."""
        background = block.get('background')
        if live:
            return cls.for_preview(block['radius_mm'], background)
        return cls(radius_mm=block['radius_mm'], background=background)


@dataclass(frozen=True, eq=False)
class SkullFollowResult:
    statistical: object              # Solution after step 1, case markers only
    final_vertices: np.ndarray       # after step 3 (live: after step 1)
    correction: np.ndarray           # final - statistical, (N,3): the out-of-model map
    report: dict = dc_field(default_factory=dict)


def marker_z(vertices, observations):
    """C1 on a face that the solver did not produce: z per marker, with the solver's rows."""
    obs = validate_observations(observations)
    if not obs:
        return []
    owner, directions, scales, one_sided = _marker_rows(obs)
    targets = np.array([o.target for o in obs])
    error = np.asarray(vertices, dtype=np.float64)[[o.vertex for o in obs]] - targets
    along = np.einsum('rd,rd->r', error[owner], directions)
    along = np.where(one_sided, np.minimum(along, 0.0), along)
    z = np.sqrt(np.bincount(owner, weights=(scales * along) ** 2, minlength=len(obs)))
    return [{'label': o.label, 'vertex': o.vertex, 'constraint': o.constraint,
             'residual_mm': float(np.linalg.norm(e)), 'z': float(v),
             'limit': Z_LIMIT[o.constraint], 'flagged': bool(v > Z_LIMIT[o.constraint])}
            for o, e, v in zip(obs, error, z)]


def _out_of_model(model, correction, eligible):
    size = np.linalg.norm(correction, axis=1)
    skin = model.group_mask(SKIN_GROUP)
    moved = skin & (size > C2_TOLERANCE_MM)
    over = 0.0
    if len(eligible.vertex_ids):
        over = 100.0 * float(np.mean(size[eligible.vertex_ids] > eligible.field_value.sigma_mm))
    zones = {}
    for name, mask in face_zones(model).items():
        sel = mask & skin
        if sel.any():
            zones[name] = {'max_mm': float(size[sel].max()), 'mean_mm': float(size[sel].mean())}
    return {'max_mm': float(size.max()) if len(size) else 0.0,
            'mean_mm': float(size[moved].mean()) if moved.any() else 0.0,
            'percent_skin_moved': 100.0 * float(moved.sum()) / max(int(skin.sum()), 1),
            'percent_vertices_over_sigma': over,
            'per_zone': zones}


def skull_follow_fit(model, marker_observations, chords, prior, bone, records, bone_positions,
                     settings: SkullFollowSettings, taken_vertices=(), index=None) -> SkullFollowResult:
    """Steps 1-3 (live: step 1). ``index`` may be a prebuilt ClosestPointIndex of ``bone``."""
    clock = {}
    t0 = time.perf_counter()
    index = index or index_for(bone)
    clock['bone_index_s'] = time.perf_counter() - t0
    marker_observations = list(marker_observations)
    zones, neighbours = _zones_for(model)
    candidates = field_markers(marker_observations, records, bone_positions)
    # A depth that does not describe the skin over the nearest bone feeds neither the field nor the
    # correction; the marker stays in the fit and is reported.
    mismatch = depth_mismatches(candidates, {o.label: o.target for o in marker_observations}, index)
    dropped = {row['label'] for row in mismatch}
    markers = [m for m in candidates if m.label not in dropped]
    t0 = time.perf_counter()
    first = solve(model, marker_observations, chords, prior)
    table_markers, table_skipped = [], []
    if settings.background is not None:
        # The table continues the field where the case has no marker: each table row sits at the
        # bone nearest to its catalog GNM vertex on the markers-only fit.
        table_markers, table_skipped = background_markers(
            first.vertices, index, settings.background['rows'], settings.radius_mm)
    field = DepthField(markers + table_markers, zones, neighbours, settings.radius_mm)

    passes = LIVE_PASSES if settings.live else CORRESPONDENCE_PASSES
    step1 = fit_step1(model, marker_observations, chords, prior, index, field, taken_vertices,
                      settings.field_sample, passes=passes, live=settings.live, first=first)
    clock['step1_s'] = time.perf_counter() - t0
    x1 = step1.solution.vertices
    field_flagged = [m.label for m in step1.field_results if m.flagged]
    report = {
        'radius_mm': settings.radius_mm,
        'live': settings.live,
        'field_marker_count': len(field.case_markers),
        'field_markers': [m.label for m in field.case_markers],
        'background': None if settings.background is None else {
            'table_id': settings.background['table_id'], 'table_sha256': settings.background['table_sha256'],
            'case_blend_weight': CASE_BLEND_WEIGHT, 'radius_mm': BACKGROUND_RADIUS_FACTOR * settings.radius_mm,
            'markers': [m.label[len(TABLE_PREFIX):] for m in field.table_markers],
            'skipped': table_skipped},
        'depth_mismatch': mismatch,
        'depth_mismatch_sigmas': DEPTH_MISMATCH_SIGMAS,
        'eligible_count': int(len(step1.eligible.vertex_ids)),
        'field_sample': settings.field_sample,
        'field_rows': {'normal': sum(o.constraint == 'NORMAL' for o in step1.field_observations),
                       'minimum': sum(o.constraint == 'MINIMUM' for o in step1.field_observations),
                       'flagged': len(field_flagged)},
        'passes': step1.passes,
        'step2': None,
        'step3': None,
    }
    if settings.live:
        # The live face is the solver's own: its marker results are C1 on that face.
        report['c1_after'] = [{'label': m.label, 'vertex': m.vertex, 'constraint': m.constraint,
                               'residual_mm': m.residual_mm, 'z': m.z, 'limit': m.limit, 'flagged': m.flagged}
                              for m in step1.solution.markers]
        report['timings_s'] = clock
        return SkullFollowResult(step1.solution, x1, np.zeros_like(x1), report)

    t0 = time.perf_counter()
    normal_rows = [o for o in step1.field_observations if o.constraint == 'NORMAL']
    field_points = (np.array([o.vertex for o in normal_rows], dtype=np.int64),
                    np.array([o.target for o in normal_rows], dtype=np.float64).reshape(-1, 3),
                    np.array([o.normal for o in normal_rows], dtype=np.float64).reshape(-1, 3),
                    np.array([o.sigma_n for o in normal_rows], dtype=np.float64))
    step2 = step2_correction(model, x1, field_points, [o for o in marker_observations if o.label not in dropped],
                             step1.eligible.vertex_ids)
    clock['step2_s'] = time.perf_counter() - t0

    t0 = time.perf_counter()
    marker_vertices = {int(o.vertex) for o in marker_observations}
    step3 = step3_projection(model, x1 + step2.displacement, index, field, marker_vertices)
    clock['step3_s'] = time.perf_counter() - t0
    final = step3.vertices
    labels = {int(o.vertex): o.label for o in marker_observations}
    correction = final - x1
    report.update({
        'step2': {'applied': step2.applied, 'reason': step2.reason, 'scale': step2.scale,
                  'rms_z': step2.rms_z, 'point_count': step2.point_count,
                  'marker_residuals': 'normal part only',
                  'markers_without_normal': list(step2.markers_without_normal)},
        'step3': {'moved_count': step3.moved_count,
                  'conflicts': [{**c, 'label': labels.get(c['vertex'], '')} for c in step3.conflicts],
                  'open_boundary_skipped': step3.open_boundary_skipped,
                  'c2_before': step3.c2_before, 'c2_after': step3.c2_after,
                  'max_lift_mm': step3.max_lift_mm},
        'c1_after': marker_z(final, marker_observations),
        'out_of_model': _out_of_model(model, correction, step1.eligible),
        'timings_s': clock,
    })
    return SkullFollowResult(step1.solution, final, correction, report)


def flagged_after(report) -> list:
    """Markers past the C1 limit on the final face (they block finalize, spec 5.5)."""
    return [row['label'] for row in report.get('c1_after') or [] if row['flagged']]


def json_safe(report):
    """The report with NaN/inf replaced by None, ready for json.dumps(allow_nan=False)."""
    if isinstance(report, dict):
        return {k: json_safe(v) for k, v in report.items()}
    if isinstance(report, (list, tuple)):
        return [json_safe(v) for v in report]
    if isinstance(report, float) and not math.isfinite(report):
        return None
    if isinstance(report, np.generic):
        return json_safe(report.item())
    return report
