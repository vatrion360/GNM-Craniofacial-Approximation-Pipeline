"""Fit a proper similarity using per-anchor world-space measurement axes."""
import numpy as np

from .optimize import weighted_umeyama


def _cross_matrix(vectors):
    """Matrices representing v cross x, for each row v."""
    x, y, z = np.asarray(vectors).T
    zero = np.zeros_like(x)
    return np.stack([zero, -z, y, z, zero, -x, -y, x, zero], axis=-1).reshape(-1, 3, 3)


def fit_pose(points, targets, normals, weights, sigma_n, sigma_t):
    if np.array_equal(sigma_n, sigma_t):
        return weighted_umeyama(points, targets, weights / sigma_n**2)

    # Start from the least certain axis, so an imprecise direction cannot
    # dominate the initialization. Refine all seven similarity parameters.
    scale, rotation, translation = weighted_umeyama(points, targets, weights / np.maximum(sigma_n, sigma_t)**2)
    origin = points.mean(axis=0)
    centre = scale * (rotation @ origin) + translation
    local = points - origin
    unit = normals / np.linalg.norm(normals, axis=1, keepdims=True)
    tangent = np.cross(unit, np.eye(3)[np.argmin(abs(unit), axis=1)])
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    axes = np.stack([unit, tangent, np.cross(unit, tangent)], axis=1)
    precisions = np.sqrt(weights[:, None]) / np.column_stack([sigma_n, sigma_t, sigma_t])
    whiten = axes * (precisions / precisions.max())[:, :, None]
    identity = np.broadcast_to(np.eye(3), whiten.shape)

    for _ in range(64):
        rotated = scale * (local @ rotation.T)
        residual = (whiten @ (rotated + centre - targets)[:, :, None]).ravel()
        # Derivatives in world axes: centre, infinitesimal rotation, log scale.
        jacobian = whiten @ np.concatenate([identity, -_cross_matrix(rotated), rotated[:, :, None]], axis=2)
        delta, _, rank, _ = np.linalg.lstsq(jacobian.reshape(-1, 7), -residual, rcond=None)
        if rank < 7:
            raise ValueError('Directional pose is underdetermined by the full-position anchors')
        cost = residual @ residual
        projected = jacobian.reshape(-1, 7) @ delta
        if np.linalg.norm(projected) <= 1e-10 * max(1., np.linalg.norm(residual)):
            break
        for step in .5 ** np.arange(32):
            shift, angle, log_scale = step * delta[:3], step * delta[3:6], step * delta[6]
            if abs(log_scale) > 50:
                continue
            theta = np.linalg.norm(angle)
            skew = _cross_matrix(angle)[0]
            update = np.eye(3) + np.sinc(theta / np.pi) * skew + .5 * np.sinc(theta / (2*np.pi))**2 * (skew @ skew)
            multiplier = np.exp(log_scale)
            trial = multiplier * (rotated @ update.T) + (centre + shift) - targets
            errors = (whiten @ trial[:, :, None]).ravel()
            next_cost = errors @ errors
            if next_cost <= cost:
                scale *= multiplier
                rotation = update @ rotation
                centre += shift
                break
        else:
            if np.linalg.norm(projected)**2 <= 1e-12 * max(cost, 1e-20):
                break
            raise ValueError('Directional pose refinement could not decrease the residual')
        if cost - next_cost <= 1e-13 * max(cost, 1e-20):
            break
    else:
        raise ValueError('Directional pose refinement did not converge')
    return scale, rotation, centre - scale * (rotation @ origin)
