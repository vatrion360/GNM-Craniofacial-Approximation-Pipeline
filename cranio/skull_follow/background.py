"""Population tissue depths as the background of the depth field (opt-in).

Where the case has no marker in range, skin should still follow the skull at a plausible distance.
A tissue table chosen by the operator (sex and BMI class) supplies, for each catalog marker it
holds, a depth and its SD. Each becomes a table marker at the bone point nearest to that marker's
GNM vertex on the marker-only fit, with radius BACKGROUND_RADIUS_FACTOR x R: together they form a
population depth surface. depth_field.DepthField blends it with the case markers so that near a
case marker the case alone sets the depth, and between and beyond them the table does.

The table rows travel in the case document (skull_follow.background), so the CLI and Blender build
the same field (C6). NumPy only.
"""
import hashlib
import math

import numpy as np

from ..catalog import BY_ID, canonical_label
from .depth_field import FieldMarker
from .eligible import COVERAGE_MARGIN_MM

# Engineering choice, reported with every run; not an anatomical value.
BACKGROUND_RADIUS_FACTOR = 2.0    # a table depth reaches twice as far as a case marker (2 R)
LABEL_PREFIX = 'Table:'


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def rows_from_table(document):
    """{catalog id: {'depth_mm', 'sd_mm'}} from a validated tissue table (cranio.tissue): the marker
    rows with a central depth >= 0 and an SD > 0. Returns (rows, skipped labels)."""
    rows, skipped = {}, []
    for label, row in sorted((document.get('landmarks') or {}).items()):
        key = canonical_label(label)
        lm = BY_ID.get(key)
        depth, sd = row.get('central_mm'), row.get('sd_mm')
        if lm is None or lm.role != 'marker' or not _finite(depth) or depth < 0 or not _finite(sd) or sd <= 0:
            skipped.append(label)
            continue
        rows[key] = {'depth_mm': float(depth), 'sd_mm': float(sd)}
    return rows, skipped


def background_block(document, raw):
    """The skull_follow.background block for a table document and its file bytes."""
    rows, _ = rows_from_table(document)
    if not rows:
        raise ValueError('The tissue table has no marker row with a depth and a positive SD')
    return {'table_id': str(document.get('id', '')), 'table_sha256': hashlib.sha256(raw).hexdigest(),
            'rows': rows}


def background_markers(vertices, index, rows, radius_mm):
    """Table markers, one per table row, forming the population depth surface.

    ``vertices`` is the marker-only fit; each row sits at the bone point nearest to its marker's
    catalog GNM vertex (within its depth + COVERAGE_MARGIN_MM, never on an open boundary). Rows the
    case also measures stay: the blend gives the case alone near its own markers.
    Returns (markers sorted by (vertex, label), skipped [{'label', 'reason'}]).
    """
    skipped, candidates = [], []
    for label in sorted(rows or {}):
        key = canonical_label(label)
        lm = BY_ID.get(key)
        if lm is None or lm.gnm_vertex is None:
            skipped.append({'label': key, 'reason': 'no catalog GNM vertex'})
        else:
            candidates.append((key, int(lm.gnm_vertex), rows[label]['depth_mm'], rows[label]['sd_mm']))
    markers = []
    if candidates:
        x = np.asarray(vertices, dtype=np.float64)
        cap = max(d for _, _, d, _ in candidates) + COVERAGE_MARGIN_MM
        near = index.query(np.array([x[v] for _, v, _, _ in candidates]), max_distance_mm=cap)
        for (key, vertex, depth, sd), found, boundary, closest in zip(candidates, near.found,
                                                                      near.on_open_boundary, near.closest):
            if not found:
                skipped.append({'label': key, 'reason': 'no bone within reach'})
            elif boundary:
                skipped.append({'label': key, 'reason': 'open bone boundary'})
            else:
                markers.append(FieldMarker(label=LABEL_PREFIX + key, vertex=vertex,
                                           bone_xyz=tuple(float(c) for c in closest), depth_mm=float(depth),
                                           sigma_n_mm=float(sd), constraint='NORMAL', background=True,
                                           radius_mm=BACKGROUND_RADIUS_FACTOR * float(radius_mm)))
    markers.sort(key=lambda m: (m.vertex, m.label))
    return markers, skipped
