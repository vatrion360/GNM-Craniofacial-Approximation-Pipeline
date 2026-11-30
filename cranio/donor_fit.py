"""Manual donor deformation in world mm. Also runs offline from workflow CSV v3."""
import argparse
from pathlib import Path

import numpy as np

from .geometry import build_protected_mask
from . import donor_distances
from .donor_pose import fit_pose
from .landmarks import pair_label
from .optimize import weighted_umeyama
from .validation import validate_points
from .workflow import DONOR_REVISION, DISTANCE_DONOR_REVISION, EXACT_DONOR_REVISION, value_errors


def _gaussian(points, centres, radius):
    delta = points[:, None] - centres
    return np.exp(-np.einsum('ijk,ijk->ij', delta, delta) / (2 * radius**2))


def deform(model, state, *, diagnostic=False):
    settings = state['settings']
    labels = [label for label, row in state['markers'].items()
              if row['placed'] and row['included'] and not list(value_errors(row))
              and row['target_consistent'] and row['vertex'] is not None]
    # Sorting gives identical ordering after serialization with sort_keys=True.
    labels.sort()
    if len(labels) < 4:
        raise ValueError('Enter values for four placed markers to preview')
    rows = [state['markers'][k] for k in labels]
    ids = np.asarray([r['vertex'] for r in rows])
    if np.any(ids < 0) or np.any(ids >= model.vertex_count) or len(set(ids)) != len(ids):
        raise ValueError('Invalid or duplicate donor vertex')
    centres = validate_points(model.mu[ids], 'donor centres', minimum=4, rank=3)
    targets = np.array([r['target'] for r in rows])
    normals = np.array([r['normal'] for r in rows])
    if not np.allclose(np.linalg.norm(normals, axis=1), 1., atol=1e-5):
        raise ValueError('Each included marker needs a surface normal')
    revision = settings.get('donor_revision', 1)
    exact = revision == EXACT_DONOR_REVISION
    if revision not in (1, DONOR_REVISION, DISTANCE_DONOR_REVISION, EXACT_DONOR_REVISION):
        raise ValueError(f'Unsupported manual donor solver revision: {revision}')
    distances = state['skull'].get('donor_distances', [])
    if not exact and bool(distances) != (revision == DISTANCE_DONOR_REVISION):
        raise ValueError('Donor distances and solver revision disagree')
    weights = np.array([r['weight'] for r in rows])
    sigma_n = np.array([r['sigma_n'] for r in rows])
    sigma_t = np.array([r['sigma_t'] for r in rows])
    # Only bilateral full-position observations determine pose. A one-sided
    # minimum thickness must never pull the rigid donor towards the boundary.
    anchors = np.array([r['constraint'] == 'FULL' for r in rows])
    if np.count_nonzero(anchors) < 3:
        raise ValueError('Pose needs three non-collinear full-position constraints')
    if revision == 1:
        # Historical CSVs must reproduce the pose used for their signed-off mesh.
        scale, rot, trans = weighted_umeyama(centres[anchors], targets[anchors], weights[anchors] / sigma_n[anchors]**2)
    else:
        scale, rot, trans = fit_pose(centres[anchors], targets[anchors], normals[anchors],
                                     weights[anchors], sigma_n[anchors], sigma_t[anchors])
    neutral = scale * (np.asarray(model.mu, dtype=float) @ rot.T) + trans
    centres = neutral[ids]
    kernel = _gaussian(centres, centres, settings['radius_mm'])
    protected = build_protected_mask(model.vertex_groups, model.vertex_group_names)
    envelope = np.ones(len(neutral))
    if settings['protect']:
        envelope[protected] = 0
    kernel *= envelope[ids, None] * envelope[ids]
    owners, axes, variances, unilateral = [], [], [], []
    for i, (row, normal) in enumerate(zip(rows, normals)):
        directions = [normal]
        if row['constraint'] == 'FULL':
            tangent = np.cross(normal, np.eye(3)[np.argmin(abs(normal))])
            tangent /= np.linalg.norm(tangent)
            directions.extend((tangent, np.cross(normal, tangent)))
        for j, axis in enumerate(directions):
            owners.append(i)
            axes.append(axis)
            variances.append((row['sigma_t'] if j else row['sigma_n'])**2 / row['weight'])
            unilateral.append(row['constraint'] == 'MINIMUM')
    owners, axes = np.array(owners), np.array(axes)
    gram = kernel[np.ix_(owners, owners)] * (axes @ axes.T)
    penalty = np.array(variances) / settings['field_sigma_mm']**2
    if exact:
        penalty[envelope[ids[owners]] > 0] = 0
    system = gram + np.diag(penalty)
    rhs = np.einsum('ij,ij->i', (targets - centres)[owners], axes)
    # Active-set solve for soft one-sided lower bounds (nonnegative duals).
    one_sided = np.array(unilateral)
    active = ~one_sided
    dual = np.zeros(len(rhs))
    for _ in range(4 * len(rhs)):
        dual[:] = 0
        sub = system[np.ix_(active, active)]
        if exact:
            inverse = np.linalg.pinv(sub, hermitian=True, rcond=1e-12)
            dual[active] = inverse @ rhs[active]
        else:
            dual[active] = np.linalg.solve(sub, rhs[active])
        negative = np.flatnonzero(active & one_sided & (dual < -1e-9))
        if len(negative):
            active[negative[np.argmin(dual[negative])]] = False
            continue
        violation = rhs - system @ dual
        missing = np.flatnonzero(~active & (violation > 1e-9))
        if not len(missing):
            break
        active[missing[np.argmax(violation[missing])]] = True
    else:
        raise ValueError('Unilateral constraint solve did not converge')
    coeff = np.zeros((len(rows), 3))
    np.add.at(coeff, owners, dual[:, None] * axes)
    coeff *= envelope[ids, None]
    if distances:
        for row in distances:
            problem = donor_distances.issue(row, len(neutral))
            if problem:
                raise ValueError(f"{row['name']}: {problem}")
        sites, extra, coeff = donor_distances.condition(
            distances, neutral, centres, envelope, coeff, settings, _gaussian)
    field = np.empty_like(neutral)
    exceedances = 0
    max_displacement_sigma = 0.
    for start in range(0, len(neutral), 2048):
        block = slice(start, start + 2048)
        proximity = _gaussian(neutral[block], centres, settings['radius_mm'])
        field[block] = envelope[block, None] * (proximity @ coeff)
        if distances:
            field[block] += envelope[block, None] * (_gaussian(neutral[block], sites, settings['radius_mm']) @ extra)
        if diagnostic:
            # Local engineering screen using the nearest observed site's axes
            # and sigmas. This is not a propagated vertex uncertainty.
            nearest = proximity.argmax(axis=1)
            n = normals[nearest]
            dn = np.einsum('ij,ij->i', field[block], n)
            dt = np.linalg.norm(field[block] - dn[:, None] * n, axis=1)
            units = np.hypot(dn / np.asarray([r['sigma_n'] for r in rows])[nearest],
                             dt / np.asarray([r['sigma_t'] for r in rows])[nearest])
            exceedances += int(np.count_nonzero(units > settings['k_sigma']))
            max_displacement_sigma = max(max_displacement_sigma, float(units.max()))
    result = neutral + field
    if exact:
        gaps = np.einsum('ij,ij->i', (result[ids] - targets)[owners], axes)
        gaps[one_sided] = np.minimum(gaps[one_sided], 0.)
        failed = np.flatnonzero((envelope[ids[owners]] > 0) & (np.abs(gaps) > 1e-4))
        if len(failed):
            raise ValueError(f'{labels[owners[failed[0]]]}: incompatible marker tips; check coincident donor sites or reduce the RBF radius')
    report = {'method': 'similarity + anisotropic Gaussian RBF', 'donor_revision': revision,
              'markers': {}, 'pairs': {}, 'protected_markers': {}, 'findings': []}
    if distances:
        report['donor_distances'] = []
        for row in distances:
            a, b = row['vertices']
            fitted = float(np.linalg.norm(result[b] - result[a]))
            target = row['bone_mm'] + row['offset_mm']
            residual = fitted - target
            report['donor_distances'].append(dict(name=row['name'], bone_mm=row['bone_mm'],
                target_mm=target, fitted_mm=fitted, residual_mm=residual, sigma_mm=row['sigma_mm']))
            if abs(residual) > settings['k_sigma'] * row['sigma_mm']:
                report['findings'].append(dict(message=f"{row['name']}: donor distance residual {residual:+.2f} mm exceeds k × sigma"))
    if revision >= DONOR_REVISION:
        for i in np.flatnonzero(envelope[ids] == 0):
            error = centres[i] - targets[i]
            normal_error = error @ normals[i]
            tangent_error = np.linalg.norm(error - normal_error * normals[i])
            constraint = rows[i]['constraint']
            if constraint == 'MINIMUM':
                normal_error = min(0., normal_error)
            z = float(np.hypot(normal_error / sigma_n[i], tangent_error / sigma_t[i] if constraint == 'FULL' else 0.))
            report['protected_markers'][labels[i]] = dict(vertex=int(ids[i]), sigma_units=z)
            protected_gap = np.linalg.norm(error) if constraint == 'FULL' else abs(normal_error)
            if exact:
                report['protected_markers'][labels[i]]['gap_mm'] = float(protected_gap)
            if z > settings['k_sigma'] or (exact and protected_gap > 1e-4):
                report['findings'].append(dict(label=labels[i], blocking=True,
                    message=('Protected vertex cannot reach the marker tip; review mapping, protection or exclusion'
                             if exact else 'Protected vertex exceeds target tolerance; review mapping, protection or exclusion')))
    for i, label in enumerate(labels):
        partner = pair_label(label)
        if partner not in labels or partner < label:
            continue
        j = labels.index(partner)
        donor_width = centres[j] - centres[i]
        target_width = targets[j] - targets[i]
        reversed_pair = float(target_width @ donor_width) <= 0
        report['pairs'][label] = dict(partner=partner, reversed=reversed_pair,
            target_width_mm=float(np.linalg.norm(target_width)), donor_width_mm=float(np.linalg.norm(donor_width)))
        if reversed_pair:
            report['findings'].append(dict(label=label, message='Pair direction opposes aligned donor'))
    if diagnostic:
        report.update(displacement_exceedance_vertices=exceedances, max_displacement_sigma=max_displacement_sigma)
        if exceedances:
            report['findings'].append(dict(message=f'{exceedances} vertices exceed the nearest-site displacement limit'))
        residual = result[ids] - targets
        normal_error = np.einsum('ij,ij->i', residual, normals)
        tangent_error = np.linalg.norm(residual - normal_error[:, None] * normals, axis=1)
        leverage = np.zeros(len(rhs))
        active_gram = gram[np.ix_(active, active)]
        leverage[active] = np.diag(inverse @ active_gram if exact else np.linalg.solve(sub, active_gram))
        for i, (label, row) in enumerate(zip(labels, rows)):
            normal = normal_error[i]
            if row['constraint'] == 'MINIMUM':
                normal = min(0., normal)
            z = np.hypot(normal / row['sigma_n'],
                         tangent_error[i] / row['sigma_t'] if row['constraint'] == 'FULL' else 0.)
            report['markers'][label] = dict(residual_mm=float(np.linalg.norm(residual[i])),
                sigma_units=float(z), influence=float(leverage[owners == i].mean()))
            if z > settings['k_sigma'] and label not in report['protected_markers']:
                report['findings'].append(dict(label=label, message='Residual exceeds k × sigma'))
        def area_normals(points):
            tri = points[model.triangles]
            return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        before, after = area_normals(neutral), area_normals(result)
        folds = np.sum((np.linalg.norm(before, axis=1) > 1e-9) & (np.einsum('ij,ij->i', before, after) <= 0))
        report['reversed_or_collapsed_faces'] = int(folds)
        if folds:
            report['findings'].append(dict(message=f'{folds} reversed or collapsed triangles'))
        # Orthogonal distance to the linear GNM identity span at fixed pose.
        basis = model.basis.reshape(model.identity_dim, -1).astype(float)
        local = (field @ rot / scale).ravel()
        coefficients = np.linalg.lstsq(basis @ basis.T, basis @ local, rcond=None)[0]
        outside = (local - coefficients @ basis).reshape(-1, 3)
        report['identity_span_rms_mm'] = float(scale * np.sqrt(np.mean(np.sum(outside**2, axis=1))))
        if settings.get('diagnostic_revision', 0) >= 3:
            from .quality import donor_surface_contacts
            contacts = donor_surface_contacts(neutral, result, model.triangles, model.group_mask('skin_exterior'))
            report['self_contacts'] = contacts
            if contacts['status'] != 'assessed':
                report['findings'].append(dict(message='Exterior triangle contact check incomplete'))
            if contacts['new_face_pairs']:
                report['findings'].append(dict(message='New exterior triangle contacts after deformation'))
    return result, np.linalg.norm(field, axis=1), report


def main(argv=None):
    """Replay a manual donor case outside Blender: `python -m cranio.donor_fit --input <markers.csv>`.

    The only path to the frozen donor face; gnm_reconstruct.py fits every CSV, workflow ones
    included, with the unified solver. Reads the reviewed manual donor state of a v3 (or v4)
    workflow CSV and refuses a gnm_statistical one.
    """
    from .backend import GNMBackend, default_npz_path
    from .backend.gnm_backend import OFFICIAL_V3_SHA256
    from .io_csv import read_marker_csv
    from .export import export_obj
    from .validation import sha256_file
    from .workflow import DONOR_METHOD, require_ready
    parser = argparse.ArgumentParser(description='Replay a manual donor case from its reviewed workflow CSV.')
    parser.add_argument('--input', required=True)
    parser.add_argument('--npz', default=default_npz_path())
    parser.add_argument('--output')
    args = parser.parse_args(argv)
    if not args.output:
        args.output = str(Path(args.input).with_suffix('')) + '_donor.obj'
    _, _, meta = read_marker_csv(args.input, {}, {})
    state = meta.get('workflow')
    if not state or state.get('method') != DONOR_METHOD:
        parser.error('Donor replay needs a manual donor workflow CSV; fit other marker CSVs, '
                     'gnm_statistical workflows included, with gnm_reconstruct.py')
    require_ready(state)
    if sha256_file(args.npz) != OFFICIAL_V3_SHA256 or meta['model_sha256'] != OFFICIAL_V3_SHA256:
        parser.error('GNM asset hash mismatch')
    if Path(args.output).exists():
        parser.error('Choose a new output file')
    model = GNMBackend(args.npz).load(dtype=np.float32)
    vertices, _, report = deform(model, state)
    for finding in report['findings']:
        if finding.get('blocking'):
            raise ValueError(f"{finding['label']}: {finding['message']}")
    export_obj(args.output, vertices, model.triangles)
    return 0


if __name__ == '__main__':
    main()
