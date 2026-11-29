"""Why a marker is past its C1 limit, and a reviewable vertex proposal. NumPy only; diagnostic.

For each flagged marker, the residual of the fitted (statistical) face splits along the marker
normal and in the tangent plane. A mostly tangential misfit means the model vertex mapped to the
label sits beside the target on the surface: a different correspondence may fit, so the nearest
free skin vertex to the target is proposed. A mostly normal misfit means depth or placement:
no vertex can fix it. Nothing here changes a correspondence; the operator decides.
"""
import math

import numpy as np

SKIN_GROUP = 'skin_exterior'
DOMINANCE = 2.0          # one component dominates when it exceeds this times the other
INTERPRETATION = ('Diagnostic of the fitted face, not accuracy. A proposed vertex is the nearest free skin '
                  'vertex to the target on this fit; after a remapping the fit changes. Review every proposal '
                  'before applying it; nothing is changed automatically.')


def _dominant(normal, tangent):
    if not math.isfinite(normal) or not math.isfinite(tangent):
        return 'unknown'
    if tangent > DOMINANCE * abs(normal):
        return 'tangential'
    if abs(normal) > DOMINANCE * tangent:
        return 'normal'
    return 'mixed'


def _hint(dominant, normal):
    if dominant == 'tangential':
        return 'the mapped vertex lies beside the target: review the correspondence (see the proposal)'
    if dominant == 'normal':
        side = 'outside' if normal < 0 else 'inside'
        return (f'the target lies {side} the fitted skin along its normal: review the placement, '
                'the entered depth and its direction')
    if dominant == 'mixed':
        return 'both the correspondence and the placement or depth may be off'
    return 'no surface normal: the residual cannot be split'


def diagnose(model, vertices, observations, results, labels=None):
    """Rows for the markers in ``labels`` (default: the flagged ``results``), on the face ``vertices``.

    ``observations`` are the solver Observations, ``results`` its MarkerResults (normal_mm,
    tangent_mm). A proposal is offered for tangential and mixed misfit only, when a free
    skin_exterior vertex brings the target closer by at least the marker's own tangential sigma
    (sigma_n without one): a smaller gain is within the marker's declared tolerance.
    """
    v = np.asarray(vertices, dtype=np.float64)
    by_label = {o.label: o for o in observations}
    if labels is None:
        labels = [r.label for r in results if r.flagged]
    wanted = set(labels)
    skin = np.flatnonzero(model.group_mask(SKIN_GROUP))
    taken = {int(o.vertex) for o in observations}
    names = model.vertex_group_names
    rows = []
    for r in sorted(results, key=lambda r: r.label):
        if r.label not in wanted or r.label not in by_label:
            continue
        o = by_label[r.label]
        target = np.asarray(o.target, dtype=np.float64)
        normal = r.normal_mm if r.normal_mm is not None else float('nan')
        tangent = r.tangent_mm if r.tangent_mm is not None else float('nan')
        dominant = _dominant(float(normal), float(tangent))
        row = {'label': r.label, 'vertex': int(o.vertex), 'constraint': r.constraint, 'z': float(r.z),
               'limit': float(r.limit), 'residual_mm': float(r.residual_mm),
               'normal_mm': None if not math.isfinite(normal) else float(normal),
               'tangent_mm': None if not math.isfinite(tangent) else float(tangent),
               'dominant': dominant, 'hint': _hint(dominant, float(normal)), 'proposal': None}
        if dominant in ('tangential', 'mixed') and len(skin):
            free = skin[[int(k) not in taken or int(k) == int(o.vertex) for k in skin]]
            d = np.linalg.norm(v[free] - target, axis=1)
            k = int(free[np.argmin(d)])                     # first minimum: lowest vertex index
            now = float(np.linalg.norm(v[o.vertex] - target))
            best = float(d.min())
            gain = float(o.sigma_t if o.sigma_t is not None else o.sigma_n)
            row['proposal_min_gain_mm'] = gain
            if k != int(o.vertex) and now - best >= gain:
                row['proposal'] = {'vertex': k, 'target_distance_mm': best, 'current_target_distance_mm': now,
                                   'shift_mm': float(np.linalg.norm(v[k] - v[o.vertex])),
                                   'groups': [names[i] for i in np.flatnonzero(model.vertex_groups[:, k] > .5)
                                              if names[i] != SKIN_GROUP]}
        rows.append(row)
    counts = {key: sum(r['dominant'] == key for r in rows) for key in ('tangential', 'mixed', 'normal', 'unknown')}
    return {'rows': rows, 'counts': counts, 'proposals': sum(r['proposal'] is not None for r in rows),
            'dominance_ratio': DOMINANCE, 'interpretation': INTERPRETATION}


def text_lines(report):
    lines = ['', 'Marker diagnosis (flagged markers; review aid, nothing changed):',
             f"  {report['counts']['tangential']} mostly tangential (correspondence), {report['counts']['normal']} "
             f"mostly normal (placement or depth), {report['counts']['mixed']} mixed; "
             f"{report['proposals']} vertex proposals"]
    for r in report['rows']:
        normal = 'n/a' if r['normal_mm'] is None else f"{r['normal_mm']:+.1f}"
        tangent = 'n/a' if r['tangent_mm'] is None else f"{r['tangent_mm']:.1f}"
        line = f"  {r['label']:26s} z {r['z']:5.1f} | normal {normal} mm, tangential {tangent} mm | {r['dominant']}"
        if r['proposal'] is not None:
            p = r['proposal']
            line += (f" | proposal vertex {p['vertex']} ({p['current_target_distance_mm']:.1f} -> "
                     f"{p['target_distance_mm']:.1f} mm to the target)")
        lines.append(line)
    lines.append('  ' + report['interpretation'])
    return lines
