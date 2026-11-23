"""Exploratory selection of GNM skin-vertex candidates for the 20 new landmark types.

All rules work on the neutral GNM v3 template (mm) in a Frankfurt-horizontal frame
built from soft-tissue porion (deepest concha top) and soft-tissue orbitale.
Right side = negative x. Left candidates are the mirror_indices partners.
Every result is a CANDIDATE for expert review, not a validated correspondence.
"""
import sys
import numpy as np

sys.path.insert(0, '.')
from cranio.backend.gnm_backend import GNMBackend, LABEL_TO_VERTEX as L

d = GNMBackend().load()
mu, names, mi, tri = d.mu, d.vertex_group_names, d.mirror_indices, d.triangles
G = d.vertex_groups > 0.5
g = lambda n: G[names.index(n)]
N = len(mu)
ext = g('skin_exterior')
ear = g('ears')
eye = g('eyes') | g('eye_sockets') | g('eye_interiors') | g('eye_exteriors')
mouth = g('mouth_sock') | g('teeth') | g('gums') | g('tongue')
idx = np.arange(N)
mid = ext & (mi == idx)
head = ext & ~ear & ~eye & ~mouth
right_head = head & (mu[:, 0] < -0.5)
lm = np.loadtxt('GNM-main/gnm/shape/data/landmarks/head_sparse_68.txt')
I68 = np.einsum('kj,kjd->kd', lm[:, 1::2], mu[lm[:, ::2].astype(int)])

# --- soft-tissue porion: top of the deepest concha cluster (meatus entrance) ---
concha = ear & (mu[:, 0] < 0) & (mu[:, 1] > 260) & (mu[:, 1] < 300) & (mu[:, 2] > 10)
cv = np.where(concha)[0]
deep = cv[mu[cv, 0] > mu[cv, 0].max() - 1.5]          # within 1.5 mm of the most medial
meatus_R = mu[deep].mean(0)
po_R = int(deep[np.argmax(mu[deep, 1])])
po_L = int(mi[po_R])
or_R, or_L = L['Suborbitale_Dr'], L['Suborbitale_St']

# --- Frankfurt frame ---
o = 0.5 * (mu[po_R] + mu[po_L])
ex = mu[po_L] - mu[po_R]; ex /= np.linalg.norm(ex)                 # toward left
fwd = 0.5 * (mu[or_R] + mu[or_L]) - o
up = np.cross(fwd, ex); up /= np.linalg.norm(up)
if up[1] < 0: up = -up
ez = np.cross(ex, up); ez /= np.linalg.norm(ez)                    # forward
Rm = np.stack([ex, up, ez])
F = (mu - o) @ Rm.T                                                # (lat, up, fwd); right lat < 0
tilt = np.degrees(np.arctan2(up[2], up[1]))


def to_world(p):
    return o + np.asarray(p) @ Rm


USED = set(int(v) for v in L.values())


def nearest(point_F, mask, w=(1, 1, 1)):
    cand = np.array([c for c in np.where(mask)[0] if int(c) not in USED and int(mi[c]) not in USED])
    dd = (((F[cand] - point_F) * np.asarray(w)) ** 2).sum(1)
    return int(cand[np.argmin(dd)])


def ray_hit(start_F, direction_F, mask, radius=3.0):
    """Exterior vertex closest to the ray, first hit along the direction."""
    dvec = np.asarray(direction_F, float); dvec /= np.linalg.norm(dvec)
    cand = np.where(mask)[0]
    rel = F[cand] - start_F
    t = rel @ dvec
    perp = np.linalg.norm(rel - np.outer(t, dvec), axis=1)
    ok = (t > 0) & (perp < radius)
    if not ok.any():
        ok = t > 0
        return int(cand[ok][np.argmin(perp[ok])])
    return int(cand[ok][np.argmax(t[ok])])          # outermost surface along the ray


class Out(dict):
    def __setitem__(self, k, v):
        USED.add(int(v)); USED.add(int(mi[v])); super().__setitem__(k, v)


out = Out()
mF = (meatus_R - o) @ Rm.T
# Auriculare: zygomatic root vertically above meatus centre (~10 mm)
attach = np.zeros(N, bool)
for t in tri:
    if ear[t].any() and (~ear[t]).any():
        attach[t[~ear[t]]] = True
out['Auriculare'] = nearest(mF + [0, 10, 0], right_head & attach, w=(0.3, 1, 1))
# Porion: top of meatus entrance (ear surface)
out['Porion'] = po_R
# Asterion: ~42 mm posterior, ~12 mm superior to meatus centre (approximate; review)
out['Asterion'] = nearest(mF + [0, 12, -42], right_head, w=(0.3, 1, 1))
# Mastoidale: mastoid tip ~25 mm below, ~12 mm behind meatus centre
out['Mastoidale'] = nearest(mF + [0, -25, -12], right_head, w=(0.3, 1, 1))

ex36 = (I68[36] - o) @ Rm.T
dac = F[L['Orbita_Dr_Int']]
nas = F[L['Nasion']]
orb = F[or_R]
# Frontozygomatic suture ~10 mm above the lateral canthus
out['FrontomalareOrbitale'] = nearest(ex36 + [-3, 10, 0], right_head)
out['FrontomalareAnterior'] = nearest(ex36 + [-6, 10, 1], right_head)
out['FrontomalareTemporale'] = nearest(ex36 + [-10, 10, -8], right_head)
# Maxillofrontale: nasal-root side, ~30% from dacryon skin toward nasion
out['Maxillofrontale'] = nearest(dac + 0.3 * (nas - dac), right_head)
# Zygoorbitale: inferior orbital rim ~4 mm medial to orbitale
out['Zygoorbitale'] = nearest(orb + [4, 1, 0], right_head)
# Zygomaxillare: ~25 mm below and ~10 mm lateral to orbitale
out['Zygomaxillare'] = nearest(orb + [-10, -25, 0], right_head, w=(1, 1, 0.3))

# Frontotemporale: most medial forehead/temple boundary vertex above the brow
fore, temp = g('forehead_region'), g('right_temple_region')
adj = np.zeros(N, bool)
for t in tri:
    if fore[t].any() and temp[t].any():
        adj[t[temp[t]]] = True
brow_up = (I68[19] - o) @ Rm.T
band = adj & ext & (F[:, 1] > brow_up[1] + 5) & (F[:, 1] < brow_up[1] + 40)
bv = np.where(band)[0]
print('ft boundary verts total', int(adj.sum()), 'in band', len(bv), 'brow FH up', round(float(brow_up[1]), 1),
      'boundary up range', np.round(F[adj, 1].min(), 1) if adj.any() else None, np.round(F[adj, 1].max(), 1) if adj.any() else None)
# The GNM forehead/temple border stops near brow level; its upper end is the
# start of the temporal line. Frontotemporale: ~15 mm above that end, same lateral/forward position.
# Frontotemporale: ~18 mm above fmt; skin minimum frontal breadth ~103 mm (bone ~95 + soft tissue)
fmt_up = F[out['FrontomalareTemporale'], 1]
out['Frontotemporale'] = ray_hit(np.array([-51.5, fmt_up + 18, 0.0]), [0, 0, 1], right_head & ~np.isin(idx, list(USED)))

# Midline: chords on the skin (bone chord + ~7 mm skin offset)
M = np.where(mid)[0]
vault = M[(F[M, 1] > 60)]
dn = np.linalg.norm(mu[vault] - mu[L['Nasion']], axis=1)
b = int(vault[np.argmin(np.abs(dn - 117))])
post_vault = vault[F[vault, 2] < F[b, 2]]
db = np.linalg.norm(mu[post_vault] - mu[b], axis=1)
lam = int(post_vault[np.argmin(np.abs(db - 117))])
cran = M[F[M, 1] > 0]
op = int(cran[np.argmax(np.linalg.norm(mu[cran] - mu[L['Glabella']], axis=1))])
out['Opisthocranion'] = op
# Inion: posterior midline at asterion height
astF = F[out['Asterion']]
postM = M[F[M, 2] < 0]
out['Inion'] = int(postM[np.argmin(np.abs(F[postM, 1] - astF[1]) + 0.2 * np.abs(F[postM, 2] - F[postM, 2].min()))])
# Basion (~15 mm below FH, at porion depth) / Opisthion (+5 up, -35 back): posterior ray to nape
ba_F = np.array([0.0, -15.0, 0.0]); op_F = ba_F + [0, 5, -35]
out['Basion'] = ray_hit(ba_F, [0, 0, -1], mid)
out['Opisthion'] = ray_hit(op_F, [0, 0, -1], mid)
mids = M[(F[M, 1] > -20)]
ang = np.mod(np.arctan2(F[mids, 1], F[mids, 2]), 2 * np.pi)
a_n = np.arctan2(F[L['Nasion'], 1], F[L['Nasion'], 2])
a_o = np.mod(np.arctan2(F[out['Opisthion'], 1], F[out['Opisthion'], 2]), 2 * np.pi)
sel = mids[(ang >= a_n - 1e-6) & (ang <= a_o + 1e-6)]
sel = sel[np.argsort(np.mod(np.arctan2(F[sel, 1], F[sel, 2]), 2 * np.pi))]
arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(F[sel][:, 1:], axis=0), axis=1))])
tot = arc[int(np.where(sel == out['Opisthion'])[0][0])]
out['Bregma'] = int(sel[np.argmin(np.abs(arc - 0.34 * tot))])
out['Lambda'] = int(sel[np.argmin(np.abs(arc - 0.68 * tot))])
b, lam = out['Bregma'], out['Lambda']
# Coronale: widest point of the coronal section through bregma, above the temporal region
sec = np.where(right_head & (np.abs(F[:, 2] - F[b, 2]) < 2.5) & (F[:, 1] > 40))[0]
sec = np.array([v for v in sec if int(v) not in USED])
out['Coronale'] = int(sec[np.argmin(F[sec, 0])])
# Incision -> stomion skin (midpoint of inner-lip landmarks 62/66)
st = (0.5 * (I68[62] + I68[66]) - o) @ Rm.T
out['Incision'] = nearest(st, mid)
# Subspinale -> deepest profile point between subnasale and labrale superius
sn, ls = F[L['Nasospinale_BazaNas']], F[L['Prosthion_BuzaSup']]
seg = M[(F[M, 1] < sn[1] - 1) & (F[M, 1] > ls[1] + 1) & (F[M, 2] > 50)]
seg = np.array([v for v in seg if int(v) not in USED])
out['Subspinale'] = int(seg[np.argmin(F[seg, 2])])

existing = {k: v for k, v in L.items()}
ex_pos = np.array([mu[v] for v in existing.values()]); ex_lab = list(existing)
print(f'Frankfurt tilt of template: {tilt:.1f} deg; porion_R={po_R}, meatus_R={np.round(meatus_R,1)}')
print(f"{'label':24s} {'v_R/mid':>7s} {'v_L':>6s}  {'world xyz (mm)':>24s}  {'FH lat,up,fwd':>22s}  nearest existing (mm)")
for k, v in out.items():
    side = mu[v, 0] < -0.5
    vl = int(mi[v]) if side else '-'
    dist = np.linalg.norm(ex_pos - mu[v], axis=1); j = int(np.argmin(dist))
    print(f'{k:24s} {v:7d} {str(vl):>6s}  {str(np.round(mu[v],1)):>24s}  {str(np.round(F[v],1)):>22s}  {ex_lab[j]} {dist[j]:.1f}')
print('chords (skin): n-b', np.linalg.norm(mu[b]-mu[L["Nasion"]]).round(1), 'b-l', np.linalg.norm(mu[lam]-mu[b]).round(1),
      'g-op', np.linalg.norm(mu[op]-mu[L["Glabella"]]).round(1), 'l-op', np.linalg.norm(mu[lam]-mu[op]).round(1),
      'ft-ft', np.linalg.norm(mu[out['Frontotemporale']]-mu[mi[out['Frontotemporale']]]).round(1), 'fmt-fmt', np.linalg.norm(mu[out['FrontomalareTemporale']]-mu[mi[out['FrontomalareTemporale']]]).round(1), 'eu-eu', np.linalg.norm(mu[L["Eurion_Dr"]]-mu[L["Eurion_St"]]).round(1), 'zy-zy', np.linalg.norm(mu[L["Zygion_Dr"]]-mu[L["Zygion_St"]]).round(1))
print('Gnathion', L['Gnathion'], np.round(mu[L['Gnathion']],1), 'pg-me midpoint', np.round(0.5*(mu[L['Pogonion']]+mu[L['Menton']]),1))

import json
rows = {}
for k, v in out.items():
    bil = mu[v, 0] < -0.5
    rows[k] = dict(right=int(v), left=int(mi[v])) if bil else dict(midline=int(v))
json.dump(dict(frankfurt_tilt_deg=round(float(tilt), 1), porion_rule='top of deepest concha cluster', candidates=rows),
          open('C:/Users/Admin/AppData/Local/Temp/claude/e94bcac76928560e/ba0c42b9-0349-41a4-bf91-542893aafe66/scratchpad/candidates.json', 'w'), indent=1)
