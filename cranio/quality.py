"""Deterministic geometry diagnostics, distinct from anatomical validation.

Full mode checks nonadjacent exterior triangles for contacts, including coplanar
contacts. Shared-vertex pairs are excluded. Bone clearance is sampled and local;
it is not a watertight containment certificate for open skull fragments.
"""
import numpy as np
from .validation import finite_array, residual_metrics


def deformation_metrics(reference, deformed, triangles):
    a, b = reference[triangles], deformed[triangles]
    na = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0])
    nb = np.cross(b[:, 1]-b[:, 0], b[:, 2]-b[:, 0])
    aa, ab = np.linalg.norm(na, axis=1), np.linalg.norm(nb, axis=1)
    valid = aa > 1e-10
    collapsed = valid & (ab <= 1e-10)
    reversed_faces = valid & ~collapsed & (np.einsum('ij,ij->i', na, nb) <= 0)
    ratios = ab[valid]/aa[valid]
    ea, eb = np.linalg.norm(a-np.roll(a, 1, axis=1), axis=2), np.linalg.norm(b-np.roll(b, 1, axis=1), axis=2)
    edges = eb[ea > 1e-10]/ea[ea > 1e-10]
    return dict(reference_degenerate_faces=np.flatnonzero(~valid).tolist(),
        new_degenerate_faces=np.flatnonzero(collapsed).tolist(), normal_reversed_faces=np.flatnonzero(reversed_faces).tolist(),
        area_ratio_range=[float(ratios.min()), float(ratios.max())] if len(ratios) else None,
        edge_ratio_range=[float(edges.min()), float(edges.max())] if len(edges) else None,
        interpretation='Normal reversal is relative to the pose-aligned reference, not a volumetric Jacobian')


def triangles_contact(a, b, tolerance=1e-8):
    """Vectorized triangle separating-axis test, including coplanar overlaps."""
    origin = a[:, :1].copy()
    a, b = a-origin, b-origin
    ea, eb = np.roll(a, -1, axis=1)-a, np.roll(b, -1, axis=1)-b
    na, nb = np.cross(ea[:, 0], ea[:, 1]), np.cross(eb[:, 0], eb[:, 1])
    axes = np.concatenate([na[:, None], nb[:, None], np.cross(ea[:, :, None], eb[:, None, :]).reshape(-1, 9, 3),
        np.cross(na[:, None], ea), np.cross(nb[:, None], eb)], axis=1)
    lengths = np.linalg.norm(axes, axis=2)
    active = lengths > 1e-14
    axes /= np.maximum(lengths[..., None], 1e-300)
    pa, pb = np.einsum('nai,npi->nap', axes, a), np.einsum('nai,npi->nap', axes, b)
    separated = ((pa.max(axis=2) < pb.min(axis=2)-tolerance) | (pb.max(axis=2) < pa.min(axis=2)-tolerance)) & active
    return ~np.any(separated, axis=1)


def _overlapping_boxes(tri, triangles, tolerance):
    """Sweep triangle boxes in bounded blocks. Return original face indices."""
    lower, upper = tri.min(axis=1), tri.max(axis=1) + tolerance
    axis = np.argmax(np.ptp(lower, axis=0))
    order = np.argsort(lower[:, axis], kind='stable')
    lower, upper = lower[order], upper[order]
    for start in range(0, len(order), 32):
        rows = np.arange(start, min(start + 32, len(order)))
        stop = np.searchsorted(lower[:, axis], upper[rows, axis].max(), side='right')
        for first in range(start + 1, stop, 512):
            cols = np.arange(first, min(first + 512, stop))
            overlap = rows[:, None] < cols
            for dim in range(3):
                overlap &= lower[rows, dim, None] <= upper[cols, dim]
                overlap &= upper[rows, dim, None] >= lower[cols, dim]
            a, b = np.nonzero(overlap)
            left, right = order[rows[a]], order[cols[b]]
            adjacent = (triangles[left, :, None] == triangles[right, None, :]).any(axis=(1, 2))
            if np.any(~adjacent):
                yield left[~adjacent], right[~adjacent]


def self_contacts(vertices, triangles, candidate_limit=2_000_000):
    """Test nonadjacent candidates within the budget, also in Blender's NumPy runtime."""
    tri = np.asarray(vertices, dtype=float)[triangles]
    pairs, tested = [], 0
    if len(tri):
        for left, right in _overlapping_boxes(tri, triangles, 1e-8):
            count = min(len(left), candidate_limit - tested)
            for start in range(0, count, 1024):
                part = slice(start, min(start + 1024, count))
                a, b = left[part], right[part]
                hit = triangles_contact(tri[a], tri[b])
                pairs.extend(np.sort(np.column_stack((a[hit], b[hit])), axis=1).tolist())
            tested += count
            if count < len(left):
                return dict(complete=False, pairs=sorted(pairs), candidate_pairs_tested=tested,
                            reason='candidate budget exceeded')
    return dict(complete=True, pairs=sorted(pairs), candidate_pairs_tested=tested)


def donor_surface_contacts(reference, final, triangles, skin_mask, candidate_limit=2_000_000):
    """Compare comparable nondegenerate exterior faces in aligned donor and result."""
    selected = np.flatnonzero(np.all(skin_mask[triangles], axis=1))
    valid = np.ones(len(selected), dtype=bool)
    for vertices in (reference, final):
        tri = vertices[triangles[selected]]
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        valid &= area > 1e-10
    faces = selected[valid]
    summary = dict(scope='skin_exterior', exterior_faces=len(selected), comparable_faces=len(faces),
                   candidate_limit=candidate_limit, status='not_assessed', new_face_pairs=None)
    if not len(faces):
        return summary
    base = self_contacts(reference, triangles[faces], candidate_limit)
    fit = self_contacts(final, triangles[faces], candidate_limit)
    for stage, result in [('donor', base), ('result', fit)]:
        summary[stage] = dict(complete=result['complete'], pairs_found=len(result['pairs']),
                              candidates_tested=result['candidate_pairs_tested'])
    summary['status'] = 'partial'
    if base['complete'] and fit['complete']:
        new = sorted(set(map(tuple, fit['pairs'])) - set(map(tuple, base['pairs'])))
        summary['new_face_pairs'] = [[int(faces[i]), int(faces[j])] for i, j in new]
        if len(faces) == len(selected):
            summary['status'] = 'assessed'
    return summary


def sampled_bone_clearance(vertices, triangles, points, normals, budget=5000):
    """Exact closest surface for deterministic samples; signed by bone normals."""
    from scipy.spatial import cKDTree
    from trimesh.triangles import closest_point
    ids = np.linspace(0, len(points)-1, min(budget, len(points))).round().astype(int)
    tri = vertices[triangles]
    centers = tri.mean(axis=1)
    radius = np.linalg.norm(tri-centers[:, None], axis=2).max()
    tree = cKDTree(centers)
    upper, _ = cKDTree(vertices[np.unique(triangles)]).query(points[ids])
    clearance, distances = [], []
    for index, bound in zip(ids, upper):
        point = points[index]
        candidates = tree.query_ball_point(point, bound+radius+1e-8)
        closest = closest_point(tri[candidates], np.repeat(point[None], len(candidates), axis=0))
        lengths = np.linalg.norm(closest-point, axis=1)
        nearest = int(lengths.argmin())
        clearance.append(float((closest[nearest]-point) @ normals[index]))
        distances.append(float(lengths[nearest]))
    return dict(status='assessed', sample_indices=ids.tolist(), outward_clearance_mm=clearance,
        minimum_outward_clearance_mm=min(clearance), negative_clearance_count=int(np.sum(np.asarray(clearance) < -.1)),
        tolerance_mm=.1, unsigned_distance=residual_metrics(distances),
        interpretation='Sampled local outward clearance; not a closed-volume containment certificate')


def geometry_quality(reference, statistical, final, triangles, mode='basic', skin_mask=None,
                     skull_points=None, skull_normals=None):
    reference = finite_array(reference, 'reference')
    statistical = finite_array(statistical, 'statistical vertices', reference.shape)
    final = finite_array(final, 'final vertices', reference.shape)
    result = dict(mode=mode, statistical=deformation_metrics(reference, statistical, triangles),
                  final=deformation_metrics(reference, final, triangles), status='passed_basic_checks',
                  anatomical_accuracy_established=False)
    failed = any(result[s]['new_degenerate_faces'] or result[s]['normal_reversed_faces'] for s in ('statistical', 'final'))
    if mode == 'full':
        selected = np.flatnonzero(np.all(skin_mask[triangles], axis=1)) if skin_mask is not None else np.arange(len(triangles))
        if not len(selected):
            raise ValueError('Full QC requires exterior-surface triangles')
        ts = triangles[selected]
        result['contact_scope'] = 'skin_exterior triangles' if skin_mask is not None else 'all triangles'
        result['contact_face_indices'] = selected.tolist()
        baseline = self_contacts(reference, ts)
        result['baseline_contacts'] = baseline
        failed |= not baseline['complete']
        baseline_pairs = set(map(tuple, baseline['pairs']))
        same = np.array_equal(statistical, final)
        for stage, vertices in [('statistical', statistical), ('final', final)]:
            contacts = result['statistical']['contacts'] if same and stage == 'final' else self_contacts(vertices, ts)
            new = sorted(set(map(tuple, contacts['pairs']))-baseline_pairs)
            result[stage]['contacts'] = contacts
            result[stage]['new_contact_face_pairs'] = [[int(selected[i]), int(selected[j])] for i, j in new]
            failed |= bool(new) or not contacts['complete']
            if skull_points is not None and len(skull_points):
                clearance = (result['statistical']['bone_clearance'] if same and stage == 'final'
                    else sampled_bone_clearance(vertices, ts, skull_points, skull_normals))
                result[stage]['bone_clearance'] = clearance
                failed |= clearance['negative_clearance_count'] > 0
            else:
                result[stage]['bone_clearance'] = dict(status='not_assessed', reason='no observed bone supplied')
        result['status'] = ('incomplete_checks' if result['final']['bone_clearance']['status'] == 'not_assessed'
                            else 'passed_full_checks')
        result['scope_note'] = 'New defects relative to baseline; existing contacts and excluded adjacent faces still require review'
    else:
        for stage in ('statistical', 'final'):
            result[stage]['bone_clearance'] = dict(status='not_assessed', reason='basic QC selected')
    if failed:
        result['status'] = 'needs_review'
    return result
