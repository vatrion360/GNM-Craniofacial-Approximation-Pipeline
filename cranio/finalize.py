"""Compute an independent neutral Blender result from current world-mm fit inputs."""
import numpy as np

from .acceptance import evaluate
from .eye_observations import EYE_FLAGGED_MESSAGE, EYE_LABELS
from .marker_audit import require_unique_landmarks
from .preview import fit_snapshot, observations_from_snapshot
from .quality import geometry_quality
from .solver import SOLVER_REVISION, posed_mean
from .validation import finite_array, validate_points

MINIMUM_MARKERS = 4


def finalize_snapshot(model, snap, settings, *, prior=None):
    """Fresh statistical fit; the stored face is the solver face, with no correction.

    Never uses a displayed mesh, cached coefficients or a previously stored surface.
    Needs at least four included markers after skips and refuses C1-flagged markers.
    QC evaluates the actual float32 coordinates that will be stored by Blender.
    """
    labels, ids = list(snap['labels']), np.asarray(snap['verts'])
    n = len(labels)
    if ids.shape != (n,) or ids.dtype.kind not in 'iu' or np.any(ids < 0) or np.any(ids >= model.vertex_count):
        raise ValueError('Finalization: invalid marker vertex indices')
    targets = validate_points(snap['targets'], 'marker targets', minimum=1)
    if targets.shape != (n, 3):
        raise ValueError('Marker targets and labels must have matching lengths')
    weights = finite_array(snap['weights'], 'marker weight', (n,))
    if np.any(weights <= 0) or np.any(weights > 1):
        raise ValueError('Marker weight must be in (0, 1]')
    require_unique_landmarks(labels, ids, targets)
    observations, skipped = observations_from_snapshot(snap)
    if len(observations) < MINIMUM_MARKERS:
        raise ValueError(f'Finalization needs at least {MINIMUM_MARKERS} included markers with sigma; '
                         f'{len(observations)} remain after skipping {len(skipped)}')
    solution, follow, _ = fit_snapshot(model, snap, settings, prior, live=False)
    blocked = [label for label in solution.flagged if label not in EYE_LABELS]
    if follow is not None:
        # Spec 5.5: a marker past its C1 limit after the out-of-model correction blocks too.
        from .skull_follow.run import flagged_after
        blocked += [label for label in flagged_after(follow.report)
                    if label not in EYE_LABELS and label not in blocked]
    eyes = [label for label in solution.flagged if label in EYE_LABELS]
    problems = []
    if blocked:
        problems.append('Markers exceed their fit limit: ' + ', '.join(blocked)
                        + '; reposition or exclude with a reason')
    if eyes:
        problems.append(', '.join(eyes) + ': ' + EYE_FLAGGED_MESSAGE)
    if problems:
        raise ValueError('. '.join(problems))
    acceptance = evaluate(model, solution, observations + list(snap.get('feature_observations', ())))
    world = solution.vertices if follow is None else follow.final_vertices
    stored = np.ascontiguousarray(world, dtype=np.float32)
    rounding = np.linalg.norm(stored.astype(float) - world, axis=1)
    if not np.all(np.isfinite(rounding)) or rounding.max() > .01:
        raise ValueError('Blender float32 storage would lose more than the 0.01 mm software parity tolerance')
    qc = geometry_quality(posed_mean(model, solution), world, stored, model.triangles)
    if acceptance['flags']:
        qc['status'] = 'needs_review'
    qc['solver_converged'] = solution.converged
    matrix = np.eye(4)
    matrix[:3, :3], matrix[:3, 3] = solution.rotation, solution.translation
    included = [i for i, label in enumerate(labels) if label in {o.label for o in observations}]
    diagnostics = dict(schema_version=2, method=SOLVER_REVISION, units='world mm',
        settings=dict(settings), labels=labels, targets_mm=targets.tolist(),
        identity_coefficients=solution.coefficients.tolist(), model_to_world=matrix.tolist(),
        solver=solution.to_dict(), acceptance=acceptance, skipped=[list(item) for item in skipped],
        final_marker_residuals_mm=np.linalg.norm(stored[ids[included]] - targets[included], axis=1).tolist(),
        max_storage_rounding_mm=float(rounding.max()), geometry_quality=qc,
        scope='Basic geometry checks and training residuals only. Bone clearance, self-contact and anatomical accuracy not assessed.')
    if follow is not None:
        from .skull_follow.run import json_safe
        diagnostics['skull_follow'] = json_safe(follow.report)
        diagnostics['scope'] = ('Basic geometry checks, training residuals and the skin-follows-skull report '
                                '(C2 against the registered bone). Self-contact and anatomical accuracy not assessed.')
    return stored, diagnostics
