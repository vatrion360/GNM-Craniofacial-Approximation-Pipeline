"""Solver observations from marker CSV rows, with declared sigma.

No sigma is ever invented: it comes from the v4 columns, from the reviewed guided-workflow
metadata, or from the user's explicit case declaration. The catalog confidence weights
stored in v1-v3 files never reach the fit; only a face-origin factor survives as a weight.
"""
import math

import numpy as np

from .catalog import canonical_label
from .solver import Observation

SIGMA_SKIP_REASON = 'sigma not entered'
NORMAL_SKIP_REASON = 'surface normal missing'


def _positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value) and value > 0


def _declaration(sigma_n_mm, sigma_t_mm):
    """The case declaration as a dict, or None. It is the pair of both sigmas, never one alone."""
    if sigma_n_mm is None and sigma_t_mm is None:
        return None
    if sigma_n_mm is None or sigma_t_mm is None:
        raise ValueError('The case declaration needs both --sigma-n-mm and --sigma-t-mm; '
                         'no sigma is assumed for the missing one')
    for name, value in (('--sigma-n-mm', sigma_n_mm), ('--sigma-t-mm', sigma_t_mm)):
        if not _positive(value):
            raise ValueError(f'{name} must be finite and positive')
    return {'sigma_n_mm': float(sigma_n_mm), 'sigma_t_mm': float(sigma_t_mm)}


def derive_normal(normal, bone, target, depth):
    """The marker normal of the CLI reader and of the Blender snapshot: one rule for both.

    The surface normal when it has length 0.5 or more; otherwise the unit vector from the bone
    point to the target, when both exist and the depth is above 0; otherwise None.
    """
    if normal is not None and float(np.linalg.norm(np.asarray(normal, float))) >= .5:
        return tuple(float(c) for c in normal)
    if bone is None or target is None or depth is None or not depth > 0:
        return None
    vector = np.asarray(target, float) - np.asarray(bone, float)
    length = float(np.linalg.norm(vector))
    if not length > 0:
        return None
    return tuple(float(c) for c in vector / length)


def from_csv(targets, metadata, *, sigma_n_mm=None, sigma_t_mm=None):
    """One observation per target. Returns (observations, skipped [(label, reason)], provenance)."""
    version = metadata.get('version', 1)
    records = metadata.get('marker_records', {})
    workflow = metadata.get('workflow')
    declared = _declaration(sigma_n_mm, sigma_t_mm)
    if version == 4:
        if declared is not None:
            raise ValueError('A v4 CSV carries its own sigma; remove --sigma-n-mm and --sigma-t-mm')
        source = 'per_marker_csv'
    elif workflow is not None:
        if declared is not None:
            raise ValueError('This CSV carries reviewed workflow sigma; remove --sigma-n-mm and --sigma-t-mm')
        source = 'workflow_metadata'
        rows = {canonical_label(label): row for label, row in workflow['markers'].items()}
    else:
        if declared is None:
            raise ValueError('This CSV has no per-marker sigma: declare one case-wide with '
                             '--sigma-n-mm (and --sigma-t-mm), or export a v4 CSV with sigma columns')
        source = 'case_declaration'

    observations, skipped, ignored = [], [], False
    for target in targets:
        record = records.get(target.label, {})
        if version == 4:
            sigma_n, sigma_t = record.get('sigma_n_mm'), record.get('sigma_t_mm')
            constraint, normal = record.get('constraint', 'FULL'), record.get('normal')
            weight = float(target.weight)
        else:
            if source == 'workflow_metadata':
                row = rows.get(target.label, {})
                sigma_n, sigma_t = row.get('sigma_n'), row.get('sigma_t')
                constraint, normal = row.get('constraint', 'FULL'), row.get('normal')
            else:
                sigma_n, sigma_t = declared['sigma_n_mm'], declared['sigma_t_mm']
                constraint, normal = 'FULL', None
            weight = float(record.get('origin_weight_factor', 1.0))
            ignored = ignored or not math.isclose(float(target.weight), weight)
        if sigma_n is None or (sigma_t is None and constraint == 'FULL'):
            skipped.append((target.label, SIGMA_SKIP_REASON))
            continue
        normal = derive_normal(normal, record.get('bone_xyz_mm'), record.get('target_xyz_mm'),
                               record.get('tissue_depth_mm'))
        if normal is None and (constraint != 'FULL' or sigma_n != sigma_t):
            skipped.append((target.label, NORMAL_SKIP_REASON))
            continue
        observations.append(Observation(
            label=target.label, vertex=int(target.vertex),
            target=tuple(float(c) for c in target.xyz), sigma_n=float(sigma_n),
            sigma_t=None if sigma_t is None else float(sigma_t), constraint=constraint,
            normal=None if normal is None else tuple(float(c) for c in normal), weight=weight))
    provenance = {'sigma_source': source, 'declared': declared,
                  'weight_source': 'explicit_column' if version == 4 else 'origin_factor_only',
                  'ignored_csv_weights': ignored}
    return observations, skipped, provenance
