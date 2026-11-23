"""Reproducible selection of GNM skin-vertex candidates for the new landmark markers.

All rules work on the neutral GNM v3 template (mm) in a Frankfurt-horizontal frame
built from soft-tissue porion (deepest concha top) and soft-tissue orbitale.
Right side = negative x. Left candidates are the mirror_indices partners.
Every result is a CANDIDATE for expert review, not a validated correspondence
(spec Annex B; Annex A of the catalog is the authority for the committed values).

Usage:
    python tools/select_landmark_candidates.py --model models/gnm_head.npz \
        --sparse68 GNM-main/gnm/shape/data/landmarks/head_sparse_68.txt --out candidates.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def select_candidates(model, sparse68_path, existing):
    """Return {name: {"right": v, "left": v} | {"midline": v}} for the new landmarks.

    `existing` maps catalog IDs to the vertices of the 48 inherited landmarks; those
    vertices (and their mirror partners) are excluded from every candidate search.
    """
    mu, names, mi, tri = model.mu, model.vertex_group_names, model.mirror_indices, model.triangles
    G = model.vertex_groups > 0.5

    def g(n):
        return G[names.index(n)]

    N = len(mu)
    ext = g('skin_exterior')
    ear = g('ears')
    eye = g('eyes') | g('eye_sockets') | g('eye_interiors') | g('eye_exteriors')
    mouth = g('mouth_sock') | g('teeth') | g('gums') | g('tongue')
    idx = np.arange(N)
    mid = ext & (mi == idx)
    head = ext & ~ear & ~eye & ~mouth
    right_head = head & (mu[:, 0] < -0.5)
    lm = np.loadtxt(str(sparse68_path))
    I68 = np.einsum('kj,kjd->kd', lm[:, 1::2], mu[lm[:, ::2].astype(int)])

    # --- soft-tissue porion: top of the deepest concha cluster (meatus entrance) ---
    concha = ear & (mu[:, 0] < 0) & (mu[:, 1] > 260) & (mu[:, 1] < 300) & (mu[:, 2] > 10)
    cv = np.where(concha)[0]
    deep = cv[mu[cv, 0] > mu[cv, 0].max() - 1.5]          # within 1.5 mm of the most medial
    meatus_R = mu[deep].mean(0)
    po_R = int(deep[np.argmax(mu[deep, 1])])
    po_L = int(mi[po_R])
    or_R, or_L = existing['Orbitale_Right'], existing['Orbitale_Left']
    nasion, glabella = existing['Nasion'], existing['Glabella']
    dacryon = existing['Dacryon_Right']
    subnasale, labrale = existing['Nasospinale'], existing['Prosthion']

    # --- Frankfurt frame ---
    o = 0.5 * (mu[po_R] + mu[po_L])
    ex = mu[po_L] - mu[po_R]
    ex /= np.linalg.norm(ex)                                          # toward left
    fwd = 0.5 * (mu[or_R] + mu[or_L]) - o
    up = np.cross(fwd, ex)
    up /= np.linalg.norm(up)
    if up[1] < 0:
        up = -up
    ez = np.cross(ex, up)
    ez /= np.linalg.norm(ez)                                          # forward
    Rm = np.stack([ex, up, ez])
    F = (mu - o) @ Rm.T                                               # (lat, up, fwd); right lat < 0

    used = set(int(v) for v in existing.values())
    out = {}

    def put(key, v):
        used.add(int(v))
        used.add(int(mi[v]))
        out[key] = int(v)

    def nearest(point_F, mask, w=(1, 1, 1)):
        cand = np.array([c for c in np.where(mask)[0] if int(c) not in used and int(mi[c]) not in used])
        dd = (((F[cand] - point_F) * np.asarray(w)) ** 2).sum(1)
        return int(cand[np.argmin(dd)])

    def ray_hit(start_F, direction_F, mask, radius=3.0):
        """Exterior vertex closest to the ray, first hit along the direction."""
        dvec = np.asarray(direction_F, float)
        dvec /= np.linalg.norm(dvec)
        cand = np.where(mask)[0]
        rel = F[cand] - start_F
        t = rel @ dvec
        perp = np.linalg.norm(rel - np.outer(t, dvec), axis=1)
        ok = (t > 0) & (perp < radius)
        if not ok.any():
            ok = t > 0
            return int(cand[ok][np.argmin(perp[ok])])
        return int(cand[ok][np.argmax(t[ok])])          # outermost surface along the ray

    mF = (meatus_R - o) @ Rm.T
    # Auriculare: zygomatic root vertically above meatus centre (~10 mm)
    attach = np.zeros(N, bool)
    for t in tri:
        if ear[t].any() and (~ear[t]).any():
            attach[t[~ear[t]]] = True
    put('Auriculare', nearest(mF + [0, 10, 0], right_head & attach, w=(0.3, 1, 1)))
    # Porion: top of meatus entrance (ear surface)
    put('Porion', po_R)
    # Asterion: ~42 mm posterior, ~12 mm superior to meatus centre (approximate; review)
    put('Asterion', nearest(mF + [0, 12, -42], right_head, w=(0.3, 1, 1)))
    # Mastoidale: mastoid tip ~25 mm below, ~12 mm behind meatus centre
    put('Mastoidale', nearest(mF + [0, -25, -12], right_head, w=(0.3, 1, 1)))

    ex36 = (I68[36] - o) @ Rm.T
    dac = F[dacryon]
    nas = F[nasion]
    orb = F[or_R]
    # Frontozygomatic suture ~10 mm above the lateral canthus
    put('FrontomalareOrbitale', nearest(ex36 + [-3, 10, 0], right_head))
    put('FrontomalareAnterior', nearest(ex36 + [-6, 10, 1], right_head))
    put('FrontomalareTemporale', nearest(ex36 + [-10, 10, -8], right_head))
    # Maxillofrontale: nasal-root side, ~30% from dacryon skin toward nasion
    put('Maxillofrontale', nearest(dac + 0.3 * (nas - dac), right_head))
    # Zygoorbitale: inferior orbital rim ~4 mm medial to orbitale
    put('Zygoorbitale', nearest(orb + [4, 1, 0], right_head))
    # Zygomaxillare: ~25 mm below and ~10 mm lateral to orbitale
    put('Zygomaxillare', nearest(orb + [-10, -25, 0], right_head, w=(1, 1, 0.3)))

    # Frontotemporale: ~18 mm above fmt on the skin, minimum frontal breadth ray
    # (skin ~103 mm = bone ~95 + soft tissue)
    fmt_up = F[out['FrontomalareTemporale'], 1]
    put('Frontotemporale', ray_hit(np.array([-51.5, fmt_up + 18, 0.0]), [0, 0, 1],
                                   right_head & ~np.isin(idx, list(used))))

    # Midline: chords on the skin (bone chord + ~7 mm skin offset)
    M = np.where(mid)[0]
    cran = M[F[M, 1] > 0]
    put('Opisthocranion', int(cran[np.argmax(np.linalg.norm(mu[cran] - mu[glabella], axis=1))]))
    # Inion: posterior midline at asterion height
    astF = F[out['Asterion']]
    postM = M[F[M, 2] < 0]
    put('Inion', int(postM[np.argmin(np.abs(F[postM, 1] - astF[1]) + 0.2 * np.abs(F[postM, 2] - F[postM, 2].min()))]))
    # Basion (~15 mm below FH, at porion depth) / Opisthion (+5 up, -35 back): posterior ray to nape
    ba_F = np.array([0.0, -15.0, 0.0])
    op_F = ba_F + [0, 5, -35]
    put('Basion', ray_hit(ba_F, [0, 0, -1], mid))
    put('Opisthion', ray_hit(op_F, [0, 0, -1], mid))
    mids = M[(F[M, 1] > -20)]
    ang = np.mod(np.arctan2(F[mids, 1], F[mids, 2]), 2 * np.pi)
    a_n = np.arctan2(F[nasion, 1], F[nasion, 2])
    a_o = np.mod(np.arctan2(F[out['Opisthion'], 1], F[out['Opisthion'], 2]), 2 * np.pi)
    sel = mids[(ang >= a_n - 1e-6) & (ang <= a_o + 1e-6)]
    sel = sel[np.argsort(np.mod(np.arctan2(F[sel, 1], F[sel, 2]), 2 * np.pi))]
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(F[sel][:, 1:], axis=0), axis=1))])
    tot = arc[int(np.where(sel == out['Opisthion'])[0][0])]
    put('Bregma', int(sel[np.argmin(np.abs(arc - 0.34 * tot))]))
    put('Lambda', int(sel[np.argmin(np.abs(arc - 0.68 * tot))]))
    b = out['Bregma']
    # Coronale: widest point of the coronal section through bregma, above the temporal region
    sec = np.where(right_head & (np.abs(F[:, 2] - F[b, 2]) < 2.5) & (F[:, 1] > 40))[0]
    sec = np.array([v for v in sec if int(v) not in used])
    put('Coronale', int(sec[np.argmin(F[sec, 0])]))
    # Incision -> stomion skin (midpoint of inner-lip landmarks 62/66)
    st = (0.5 * (I68[62] + I68[66]) - o) @ Rm.T
    put('Incision', nearest(st, mid))
    # Subspinale -> deepest profile point between subnasale and labrale superius
    sn, ls = F[subnasale], F[labrale]
    seg = M[(F[M, 1] < sn[1] - 1) & (F[M, 1] > ls[1] + 1) & (F[M, 2] > 50)]
    seg = np.array([v for v in seg if int(v) not in used])
    put('Subspinale', int(seg[np.argmin(F[seg, 2])]))

    rows = {}
    for k, v in out.items():
        if mu[v, 0] < -0.5:
            rows[k] = dict(right=int(v), left=int(mi[v]))
        else:
            rows[k] = dict(midline=int(v))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model', required=True, help='GNM model .npz')
    parser.add_argument('--sparse68', required=True, help='GNM head_sparse_68.txt')
    parser.add_argument('--out', required=True, help='output JSON path')
    args = parser.parse_args(argv)
    from cranio.backend.gnm_backend import GNMBackend
    from cranio.catalog import MARKERS
    existing = {lm.id: lm.gnm_vertex for lm in MARKERS if lm.vertex_status == 'inherited_needs_review'}
    rows = select_candidates(GNMBackend(args.model).load(), Path(args.sparse68), existing)
    Path(args.out).write_text(json.dumps(dict(porion_rule='top of deepest concha cluster', candidates=rows),
                                         indent=1) + '\n', encoding='utf-8')
    print(f'{len(rows)} candidate landmarks written to {args.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
