"""The zonal check of the musculature against the bone and the final face (spec 5.3). Diagnostic only.

a) per marker: the first continuous muscle layer on the bone->skin ray against the entered depth
   and the skin on that ray; b) per muscle and zone: how much of the muscle lies outside the skin;
   c) per muscle: how much lies inside the bone; and a map of the skin-to-muscle gap.
Nothing here changes a face or blocks a fit.
"""
import numpy as np

from ..skull_follow.depth_field import face_zones
from ..skull_follow.mesh import BoneMesh
from ..skull_follow.nearest import ClosestPointIndex
from .manifest import LABEL, set_status, summary
from .rays import G_MM, G_SENSITIVITY_MM, RAY_MARGIN_MM, TriangleSoup, first_hit, first_layer

OUTSIDE_TOLERANCE_MM = 0.05     # as C2: a muscle vertex counts as outside beyond this
IN_BONE_MM = 0.5                # as the transfer's collision diagnostics
GAP_MAP_DISTANCE_MM = 30.0      # the gap map covers muscles within this distance of the skin
WARN_OUTSIDE_FRACTION = 0.10    # warning only; the full numbers are always reported
MUSCLE_VERTEX_SAMPLE = 4000     # per muscle, equal steps over its vertices (engineering, reported)
IN_BONE_SEARCH_MM = 10.0        # the inside-bone test looks this far; deeper is reported as not found
STATUSES = ('no_muscle', 'consistent', 'muscle_exceeds_depth', 'muscle_outside_skin')
SKIN_GROUP = 'skin_exterior'


def skin_mesh(model, vertices):
    """The skin_exterior triangles of the face ``vertices`` as a BoneMesh (all model vertices kept)."""
    skin = model.group_mask(SKIN_GROUP)
    tri = np.asarray(model.triangles, dtype=np.int64)
    return BoneMesh(np.asarray(vertices, dtype=np.float64), tri[skin[tri].all(axis=1)])


def vertex_normals(vertices, triangles):
    """Area-weighted unit vertex normals (zero where a vertex has no triangle)."""
    v = np.asarray(vertices, dtype=np.float64)
    t = np.asarray(triangles, dtype=np.int64)
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, t[:, k], face)
    length = np.linalg.norm(n, axis=1)
    ok = length > 0
    n[ok] /= length[ok, None]
    return n


def _marker_rows(records, labels):
    """Markers in the fit with an observed bone point, an entered depth above 0 and a skin target."""
    rows = []
    for label in sorted(labels):
        r = records.get(label) or {}
        if r.get('use_for_fit', True) is False or r.get('bone_status') != 'observed':
            continue
        depth, bone, target = r.get('tissue_depth_mm'), r.get('bone_xyz_mm'), r.get('target_xyz_mm')
        if bone is None or target is None or not isinstance(depth, (int, float)) or not depth > 0:
            continue
        b, t = np.asarray(bone, dtype=np.float64), np.asarray(target, dtype=np.float64)
        length = float(np.linalg.norm(t - b))
        if not length > 0:
            continue
        rows.append((label, float(depth), b, (t - b) / length))
    return rows


def marker_rows(records, labels, soup, skin_soup, names, layers):
    out = []
    for label, depth, bone, direction in _marker_rows(records, labels):
        reach = depth + RAY_MARGIN_MM
        t, owner = soup.hits(bone, direction, reach)
        thickness, owners = first_layer(t, owner, G_MM)
        sensitivity = {f'{g:g}': first_layer(t, owner, g)[0] for g in G_SENSITIVITY_MM}
        skin = first_hit(skin_soup.hits(bone, direction, reach + 30.0)[0])
        if not owners:
            status = 'no_muscle'
        elif np.isfinite(skin) and thickness > skin:
            status = 'muscle_outside_skin'
        elif thickness > depth:
            status = 'muscle_exceeds_depth'
        else:
            status = 'consistent'
        on_ray = sorted({names[k] for k in owner})
        out.append({'label': label, 'depth_mm': depth, 'muscle_mm': thickness,
                    'muscle_mm_sensitivity': sensitivity, 'skin_mm': skin if np.isfinite(skin) else None,
                    'status': status, 'muscles': [names[k] for k in owners],
                    'layers': sorted({layers[k] for k in owners}), 'muscles_on_ray': on_ray})
    return out


def sample_ids(count, limit=MUSCLE_VERTEX_SAMPLE):
    """Deterministic equal-step sample of range(count); all of it when count <= limit."""
    if count <= limit:
        return np.arange(count)
    return (np.arange(limit, dtype=np.int64) * count) // limit


def _zone_of_points(model, skin, triangles, points):
    """The face zone names of the skin-triangle vertex nearest each closest point."""
    zones = face_zones(model)
    names = list(zones)
    member = np.stack([zones[n] for n in names], axis=1) if names else np.zeros((model.vertex_count, 0), bool)
    corners = skin.triangles[triangles]                                  # (P, 3)
    d2 = ((skin.vertices[corners] - points[:, None, :]) ** 2).sum(axis=2)
    nearest = corners[np.arange(len(points)), np.argmin(d2, axis=1)]
    return [tuple(names[j] for j in np.flatnonzero(member[v])) for v in nearest]


def muscle_rows(model, skin, skin_index, bone_index, muscle_set):
    rows, zone_table = [], {}
    for m in muscle_set.muscles:
        v = m.mesh.vertices[sample_ids(len(m.mesh.vertices))]
        s = skin_index.query(v, max_distance_mm=GAP_MAP_DISTANCE_MM)
        usable = ~(s.found & s.on_open_boundary)
        outside = s.found & ~s.on_open_boundary & (s.signed_mm > OUTSIDE_TOLERANCE_MM)
        protrusion = s.signed_mm[outside]
        b = bone_index.query(v, max_distance_mm=IN_BONE_SEARCH_MM)
        bone_ok = ~(b.found & b.on_open_boundary)
        in_bone = b.found & ~b.on_open_boundary & (b.signed_mm < -IN_BONE_MM)
        rows.append({'name': m.name, 'fma': m.fma, 'layer': m.layer, 'side': m.side, 'reviewed': m.reviewed,
                     'vertex_count': int(len(m.mesh.vertices)), 'sampled_vertices': int(len(v)),
                     'outside_fraction': float(outside.sum() / max(int(usable.sum()), 1)),
                     'outside_max_mm': float(protrusion.max()) if len(protrusion) else 0.0,
                     'outside_p95_mm': float(np.percentile(protrusion, 95)) if len(protrusion) else 0.0,
                     'outside_open_boundary_skipped': int((~usable).sum()),
                     'in_bone_fraction': float(in_bone.sum() / max(int(bone_ok.sum()), 1))})
        if outside.any():
            for zones, depth in zip(_zone_of_points(model, skin, s.triangle[outside], s.closest[outside]), protrusion):
                key = ', '.join(zones) if zones else f'unzoned skin over {m.name}'
                row = zone_table.setdefault(key, {'outside_vertices': 0, 'max_mm': 0.0, 'muscles': set()})
                row['outside_vertices'] += 1
                row['max_mm'] = max(row['max_mm'], float(depth))
                row['muscles'].add(m.name)
    zones = {k: {'outside_vertices': r['outside_vertices'], 'max_mm': r['max_mm'], 'muscles': sorted(r['muscles'])}
             for k, r in sorted(zone_table.items())}
    return rows, zones


def gap_map(model, face_vertices, muscle_index):
    """Per vertex: distance skin -> nearest muscle surface, negative when that muscle point lies
    outside the skin (along the skin normal); NaN off the skin or with no muscle within 30 mm."""
    v = np.asarray(face_vertices, dtype=np.float64)
    skin = model.group_mask(SKIN_GROUP)
    ids = np.flatnonzero(skin)
    tri = np.asarray(model.triangles, dtype=np.int64)
    normals = vertex_normals(v, tri[skin[tri].all(axis=1)])
    out = np.full(len(v), np.nan)
    near = muscle_index.query(v[ids], max_distance_mm=GAP_MAP_DISTANCE_MM)
    found = near.found
    diff = near.closest[found] - v[ids[found]]
    dist = np.linalg.norm(diff, axis=1)
    outward = np.einsum('ij,ij->i', diff, normals[ids[found]]) > 0
    out[ids[found]] = np.where(outward, -dist, dist)
    return out


def muscle_check(model, face_vertices, bone, muscle_set, records, labels, bone_fp):
    """The musculature report (and the gap map) for the face ``face_vertices``.

    ``bone`` is the canonical bone mesh, ``bone_fp`` its fingerprint; a stale set (other bone) is
    reported with its reasons and not measured. ``records``/``labels``: marker records and the
    labels of the markers in the fit.
    """
    status = set_status(muscle_set, bone_fp)
    report = {'label': LABEL, 'set': summary(muscle_set), 'status': status,
              'constants': {'G_mm': G_MM, 'G_sensitivity_mm': list(G_SENSITIVITY_MM),
                            'ray_margin_mm': RAY_MARGIN_MM, 'outside_tolerance_mm': OUTSIDE_TOLERANCE_MM,
                            'in_bone_mm': IN_BONE_MM, 'gap_map_distance_mm': GAP_MAP_DISTANCE_MM,
                            'warn_outside_fraction': WARN_OUTSIDE_FRACTION,
                            'muscle_vertex_sample': MUSCLE_VERTEX_SAMPLE, 'in_bone_search_mm': IN_BONE_SEARCH_MM},
              'markers': [], 'marker_counts': {}, 'muscles': [], 'zones': {}, 'warnings': list(status['warnings'])}
    if status['state'] != 'current':
        report['warnings'].append('Muscle set not measured: ' + '; '.join(status['reasons']))
        return report, None
    face = np.asarray(face_vertices, dtype=np.float64)
    names = [m.name for m in muscle_set.muscles]
    layers = [m.layer for m in muscle_set.muscles]
    soup = TriangleSoup([m.mesh for m in muscle_set.muscles])
    skin = skin_mesh(model, face)
    skin_soup = TriangleSoup([skin])
    report['markers'] = marker_rows(records, labels, soup, skin_soup, names, layers)
    report['marker_counts'] = {s: sum(r['status'] == s for r in report['markers']) for s in STATUSES}
    report['muscles'], report['zones'] = muscle_rows(model, skin, ClosestPointIndex(skin),
                                                     ClosestPointIndex(bone), muscle_set)
    all_v = np.concatenate([m.mesh.vertices for m in muscle_set.muscles])
    offsets = np.cumsum([0] + [len(m.mesh.vertices) for m in muscle_set.muscles])
    all_t = np.concatenate([m.mesh.triangles + offsets[k] for k, m in enumerate(muscle_set.muscles)])
    gap = gap_map(model, face, ClosestPointIndex(BoneMesh(all_v, all_t)))
    for r in report['markers']:
        if r['status'] in ('muscle_exceeds_depth', 'muscle_outside_skin'):
            report['warnings'].append(
                f"{r['label']}: {r['status'].replace('_', ' ')} (muscle {r['muscle_mm']:.1f} mm, entered depth "
                f"{r['depth_mm']:.1f} mm, skin {'n/a' if r['skin_mm'] is None else format(r['skin_mm'], '.1f')} mm)")
    for r in report['muscles']:
        if r['outside_fraction'] > WARN_OUTSIDE_FRACTION:
            report['warnings'].append(f"{r['name']}: {100 * r['outside_fraction']:.0f}% of the muscle lies outside "
                                      f"the skin (max {r['outside_max_mm']:.1f} mm)")
    finite = gap[np.isfinite(gap)]
    report['gap_map'] = {'skin_vertices_with_muscle': int(len(finite)),
                         'muscle_outside_skin_vertices': int(np.sum(finite < -OUTSIDE_TOLERANCE_MM)),
                         'min_mm': float(finite.min()) if len(finite) else None}
    return report, gap
