"""Scalar chord observations on a donor surface, independent of tissue markers."""
import math

import numpy as np


def issue(row, vertex_count):
    if row.get('issue'):
        return row['issue']
    a, b = row['vertices']
    if any(type(v) is not int or not 0 <= v < vertex_count for v in (a, b)) or a == b:
        return 'Choose two distinct GNM vertices'
    for key in ('bone_mm', 'offset_mm', 'sigma_mm'):
        value = row[key]
        if type(value) not in (float, int) or not math.isfinite(value):
            return 'Enter finite distances in mm'
    if min(row['bone_mm'], row['sigma_mm'], row['bone_mm'] + row['offset_mm']) <= 0:
        return 'Measured distance, donor target and tolerance must be positive'
    return ''


def condition(rows, neutral, centres, envelope, coeff, settings, gaussian):
    """Fit lengths while preserving the marker-only solution at all marker sites."""
    endpoints, inverse = np.unique([row['vertices'] for row in rows], return_inverse=True)
    pairs = inverse.reshape(-1, 2)
    u = neutral[endpoints]
    radius = settings['radius_mm']
    cross = gaussian(centres, u, radius)
    projection = np.linalg.pinv(gaussian(centres, centres, radius), hermitian=True, rcond=1e-12) @ cross
    kernel = gaussian(u, u, radius) - cross.T @ projection
    # Each row takes a difference of endpoint displacements, including protection.
    difference = np.zeros((len(rows), len(u)))
    indices = np.arange(len(rows))
    difference[indices, pairs[:, 0]] = -envelope[endpoints[pairs[:, 0]]]
    difference[indices, pairs[:, 1]] = envelope[endpoints[pairs[:, 1]]]
    gram = difference @ kernel @ difference.T
    eig, vectors = np.linalg.eigh((gram + gram.T) / 2)
    keep = eig > 1e-11 * max(1., eig[-1])
    root = np.sqrt(eig[keep])
    basis = vectors[:, keep] * root
    positions = u + envelope[endpoints, None] * (cross.T @ coeff)
    base = positions[pairs[:, 1]] - positions[pairs[:, 0]]
    target = np.array([row['bone_mm'] + row['offset_mm'] for row in rows])
    sigma = np.array([row['sigma_mm'] for row in rows])
    prior = settings['field_sigma_mm']
    y = np.zeros((len(root), 3))

    def cost(parameters):
        errors = (np.linalg.norm(base + basis @ parameters, axis=1) - target) / sigma
        return np.sum(errors**2) + np.sum((parameters / prior)**2)

    for _ in range(80):
        chords = base + basis @ y
        lengths = np.linalg.norm(chords, axis=1)
        if np.any(lengths < 1e-10):
            raise ValueError('A donor distance has coincident surface positions')
        jac = (basis[:, :, None] * (chords / lengths[:, None])[:, None, :]).reshape(len(rows), y.size)
        rhs = jac @ y.ravel() + target - lengths
        solution = jac.T @ np.linalg.solve(jac @ jac.T + np.diag((sigma / prior)**2), rhs)
        step = solution.reshape(y.shape) - y
        if np.linalg.norm(step) < 1e-8 * (1 + np.linalg.norm(y)):
            break
        old = cost(y)
        for _ in range(24):
            if cost(y + step) < old:
                y += step
                break
            step *= .5
        else:
            break
    else:
        raise ValueError('Donor distance fit did not converge')
    extra = difference.T @ ((vectors[:, keep] / root) @ y)
    return u, extra, coeff - projection @ extra
