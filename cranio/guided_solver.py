"""The guided workflow on the unified statistical solver; signed donor cases replay through donor_fit.

The guided state becomes the same observations and chords the CLI builds from the exported CSV v4,
so the guided face and the CLI face are bit-identical in one runtime (C6). The guided fit uses the
CLI defaults for the identity prior: multiplier 1, every component, no demographic prior.
NumPy and the standard library only: this module runs in Blender.
"""
import math

import numpy as np

from . import craniometry, donor_fit, workflow
from .acceptance import evaluate
from .eye_observations import EYE_FLAGGED_MESSAGE, EYE_LABELS, eye_observations, eyes_in_fit
from .landmarks import pair_label
from .observations import NORMAL_SKIP_REASON, SIGMA_SKIP_REASON, derive_normal
from .solver import Observation, Prior, SOLVER_REVISION, posed_mean, solve

MINIMUM_MARKERS = 4
VERTEX_SKIP_REASON = 'no donor vertex'
FLAGGED_MESSAGE = 'Residual exceeds its z limit; reposition or exclude with a reason'
FLAGGED_AFTER_CORRECTION = ('Residual exceeds its z limit after the skin-follows-skull correction; '
                            'reposition or exclude with a reason')
# What the guided fit uses, as the CSV v4 metadata `fit_settings` records it (craniometry_sha256 apart).
# No demographic prior, so no prior weight applies (None, as the CLI records it without --prior).
FIT_SETTINGS = dict(prior_strength=1.0, prior_weight=None, identity_subspace='all', prior_sha256=None)


def observations_from_state(state):
    """One Observation per used marker row (placed, included, depth entered). Returns (observations, skipped).

    The rule of observations.from_csv on the exported CSV v4: a marker without sigma, or a NORMAL,
    MINIMUM or anisotropic marker without a normal, is skipped with the shared reason. A missing
    surface normal comes from observations.derive_normal. The weight is the explicit multiplier w.
    """
    observations, skipped = [], []
    for label, row in sorted(state['markers'].items()):
        if not workflow.is_used(row):
            continue
        if row.get('vertex') is None:
            skipped.append((label, VERTEX_SKIP_REASON))
            continue
        sigma_n, sigma_t, constraint = row.get('sigma_n'), row.get('sigma_t'), row.get('constraint', 'FULL')
        if sigma_n is None or (sigma_t is None and constraint == 'FULL'):
            skipped.append((label, SIGMA_SKIP_REASON))
            continue
        normal = derive_normal(row.get('normal'), row.get('bone'), row.get('target'), row.get('depth'))
        if normal is None and (constraint != 'FULL' or sigma_n != sigma_t):
            skipped.append((label, NORMAL_SKIP_REASON))
            continue
        observations.append(Observation(
            label=label, vertex=int(row['vertex']), target=tuple(float(c) for c in row['target']),
            sigma_n=float(sigma_n), sigma_t=None if sigma_t is None else float(sigma_t), constraint=constraint,
            normal=normal, weight=float(row['weight'])))
    return observations, skipped


def _records(state):
    """The marker records and bone points resolve_chords reads, as the exported CSV holds them."""
    records, bones = {}, {}
    for label, row in state['markers'].items():
        if not row.get('placed') or row.get('bone') is None:
            continue
        records[label] = dict(bone_status=row.get('bone_status', 'unspecified'),
                              mapping_reviewed=row.get('mapping_reviewed'),
                              tissue_source=row.get('source') or 'unspecified',
                              bone_source_id=row.get('bone_source_id', ''),
                              bone_source_geometry_sha256=row.get('placement_sha256', ''))
        bones[label] = row['bone']
    return records, bones


def chords_from_state(state, observations):
    """Chords from the state's craniometry document against the fitted markers. Returns (chords, skipped)."""
    document = state['skull'].get('craniometry')
    if document is None or not craniometry.has_chord_rows(document):
        return [], []
    records, bones = _records(state)
    return craniometry.resolve_chords(document, [o.label for o in observations], [o.vertex for o in observations],
                                      [o.target for o in observations], records, bones, state['case']['donor_hash'])


def eyes_from_state(state, vertex_count):
    """The Guyomarc'h eye observations of a solver state. Returns (observations, rows), or ([], None).

    Built by eye_observations, as the CLI builds them from the exported CSV v4: the state's
    craniometry document (the bone sources the reviewed workflow checked) and its declared age.
    A state whose document does not put the eyes in the fit gives no observation and no rows,
    so its fit and report stay as before.
    """
    document = state['skull'].get('craniometry')
    if not eyes_in_fit(document):
        return [], None
    age = state['skull'].get('eye_age_range_years')
    return eye_observations(document, None if age is None else tuple(age), vertex_count=vertex_count,
                            age_reviewed=state['skull'].get('eye_age_reviewed'))


def _number(value):
    return None if math.isnan(value) else value


def _area_normals(points, triangles):
    tri = points[triangles]
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])


def skull_follow_inputs(state):
    """(settings or None, records, bone points) for skin follows skull, from the state as the CLI reads
    them from the exported CSV v4: the case document block, the used rows' depth, bone and status."""
    from .skull_follow.settings import resolve
    settings = resolve(state['skull'].get('craniometry'))
    records, bones = {}, {}
    for label, row in state['markers'].items():
        if not workflow.is_used(row) or row.get('bone') is None:
            continue
        records[label] = dict(use_for_fit=True, bone_status=row.get('bone_status', 'unspecified'),
                              tissue_depth_mm=row.get('depth'), bone_xyz_mm=row['bone'])
        bones[label] = row['bone']
    return settings, records, bones


def deform(model, state, *, diagnostic=False, bone=None):
    """Fit a guided state with the unified solver. Returns (vertices, displacement magnitudes, report).

    The magnitudes are the per-vertex distances to the mean face under the fitted pose. The report
    keeps the keys the workflow and its UI read (markers with residual_mm and sigma_units = z,
    pairs, protected_markers = {}, findings) and adds method, solver_revision, acceptance and chords.
    A marker over its z limit is a blocking finding; acceptance flags are findings to accept.
    With the eyes in the fit (eyes_from_state), their observations join the solve and the
    acceptance as in the CLI, the report gains `eyes` (one row per eye) and an eye kept out of
    the fit is a finding to accept; the marker minimum and the pair rule count markers only.
    With skin follows skull on in the case document, `bone` (the BoneMesh of the current bone
    sources) is required; steps 1-3 run as in the CLI, the face is the one after step 3, the report
    gains `skull_follow`, and a marker past its C1 limit after the correction is blocking.
    """
    observations, skipped = observations_from_state(state)
    if len(observations) < MINIMUM_MARKERS:
        raise ValueError('Enter values for four placed markers to preview')
    chords, chords_skipped = chords_from_state(state, observations)
    eyes, eye_rows = eyes_from_state(state, model.vertex_count)
    follow_settings, follow_records, follow_bones = skull_follow_inputs(state)
    follow = None
    if follow_settings is None:
        solution = solve(model, observations + eyes, chords, Prior())
        vertices = solution.vertices
    else:
        if bone is None:
            raise ValueError('Skin follows skull is on for this case: the bone mesh of the current bone '
                             'sources is needed')
        from .skull_follow.run import SkullFollowSettings, skull_follow_fit
        follow = skull_follow_fit(model, observations + eyes, chords, Prior(), bone, follow_records,
                                  follow_bones, SkullFollowSettings(follow_settings['radius_mm']))
        solution, vertices = follow.statistical, follow.final_vertices
    acceptance = evaluate(model, solution, observations + eyes)
    posed = posed_mean(model, solution)
    findings = []
    report = dict(method=workflow.SOLVER_METHOD, solver_revision=SOLVER_REVISION,
                  converged=bool(solution.converged), iterations=int(solution.iterations),
                  markers={}, pairs={}, protected_markers={}, findings=findings, acceptance=acceptance,
                  chords=solution.to_dict()['chords'], chords_skipped=[list(row) for row in chords_skipped],
                  skipped=[list(row) for row in skipped])
    for marker in solution.markers:
        report['markers'][marker.label] = dict(
            residual_mm=marker.residual_mm, sigma_units=marker.z, limit=marker.limit, flagged=marker.flagged,
            constraint=marker.constraint, normal_mm=_number(marker.normal_mm), tangent_mm=_number(marker.tangent_mm))
        if marker.flagged:
            findings.append(dict(label=marker.label, blocking=True, message=(
                EYE_FLAGGED_MESSAGE if marker.label in EYE_LABELS else FLAGGED_MESSAGE)))
    findings.extend(dict(message=flag) for flag in acceptance['flags'])
    findings.extend(dict(label=label, message=f'Not fitted: {reason}') for label, reason in skipped)
    findings.extend(dict(message=f'{name}: chord skipped ({reason})') for name, reason in chords_skipped)
    if follow is not None:
        from .skull_follow.run import flagged_after, json_safe
        report['skull_follow'] = json_safe(follow.report)
        late = [label for label in flagged_after(follow.report) if label not in solution.flagged]
        findings.extend(dict(label=label, blocking=True, message=FLAGGED_AFTER_CORRECTION) for label in late)
    if eye_rows is not None:
        report['eyes'] = eye_rows
        findings.extend(dict(label=row['label'], message=f"Eye not fitted: {row['reason']}")
                        for row in eye_rows if row['status'] != 'in_fit')
    # The donor's pair rule, on the mean face under the fitted pose.
    by_label = {obs.label: obs for obs in observations}
    labels = sorted(by_label)
    for label in labels:
        partner = pair_label(label)
        if partner not in by_label or partner < label:
            continue
        model_width = posed[by_label[partner].vertex] - posed[by_label[label].vertex]
        target_width = np.subtract(by_label[partner].target, by_label[label].target)
        reversed_pair = float(target_width @ model_width) <= 0
        report['pairs'][label] = dict(partner=partner, reversed=reversed_pair,
                                      target_width_mm=float(np.linalg.norm(target_width)),
                                      donor_width_mm=float(np.linalg.norm(model_width)))
        if reversed_pair:
            findings.append(dict(label=label, message='Pair direction opposes the posed mean face'))
    if diagnostic:
        before, after = _area_normals(posed, model.triangles), _area_normals(vertices, model.triangles)
        folds = int(np.sum((np.linalg.norm(before, axis=1) > 1e-9) & (np.einsum('ij,ij->i', before, after) <= 0)))
        report['reversed_or_collapsed_faces'] = folds
        if folds:
            findings.append(dict(message=f'{folds} reversed or collapsed triangles'))
        from .quality import donor_surface_contacts
        contacts = donor_surface_contacts(posed, vertices, model.triangles, model.group_mask('skin_exterior'))
        report['self_contacts'] = contacts
        if contacts['status'] != 'assessed':
            findings.append(dict(message='Exterior triangle contact check incomplete'))
        if contacts['new_face_pairs']:
            findings.append(dict(message='New exterior triangle contacts after deformation'))
    return vertices, np.linalg.norm(vertices - posed, axis=1), report


def deform_case(model, state, *, diagnostic=False):
    """donor_fit.deform for a signed manual donor case (frozen replay); the unified solver otherwise."""
    if workflow.is_signed_donor_case(state):
        return donor_fit.deform(model, state, diagnostic=diagnostic)
    return deform(model, state, diagnostic=diagnostic)
