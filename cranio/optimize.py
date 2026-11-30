# -*- coding: utf-8 -*-
"""Weighted similarity alignment (Umeyama 1991).

The identity fit itself lives in solver.py. This module keeps only the
alignment used by the acceptance checks, the landmark proposals and the
frozen signed-case replay.

It knows nothing about Blender or the add-on.
"""

import numpy as np
from .validation import finite_array, validate_points, weighted_geometry


def weighted_umeyama(src, dst, weights):
    """Estimeaza (scala, R, t) cu src -> dst, ponderat, fara reflexie.

    Enforces a proper rotation. Degenerate/invalid input raises ValueError;
    reflected correspondences yield a proper best fit with residual error.
    """
    src = validate_points(src, "source landmarks")
    dst = validate_points(dst, "target landmarks")
    if src.shape != dst.shape:
        raise ValueError("Source and target landmark shapes differ")
    w = finite_array(weights, "weights", (len(src),))
    if np.any(w <= 0):
        raise ValueError("Alignment weights must be positive")
    weighted_geometry(src, w, "source landmarks")
    weighted_geometry(dst, w, "target landmarks")
    w = w / w.max()
    w = w / w.sum()
    ms = (w[:, None] * src).sum(axis=0)
    md = (w[:, None] * dst).sum(axis=0)
    xc = src - ms
    yc = dst - md
    cov = (yc * w[:, None]).T @ xc
    u, d, vt = np.linalg.svd(cov)
    # Proper rotation, including planar triples whose SVD null vector may
    # change sign. A negative determinant alone is not proof of swapped sides.
    signs = np.ones(3)
    signs[-1] = 1.0 if np.linalg.det(u @ vt) >= 0 else -1.0
    rot = (u * signs) @ vt
    var = (w[:, None] * xc ** 2).sum()
    scale = float((d * signs).sum() / var)
    if not np.isfinite(scale) or scale <= 1e-12:
        raise ValueError("Similarity fit has a degenerate scale")
    trans = md - scale * rot @ ms
    return scale, rot, trans
