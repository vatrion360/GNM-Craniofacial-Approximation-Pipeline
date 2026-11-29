"""Exact closest point on a triangle mesh (uniform grid, NumPy only)."""
from dataclasses import dataclass

import numpy as np

from .mesh import BoneMesh

_REL_TIE = 1e-12   # squared-distance ties: relative ...
_ABS_TIE = 1e-24   # ... plus absolute tolerance
_MAX_CELLS = 20_000_000
_PAIR_BUDGET = 2_000_000
_CELL_FACTOR = 4.0      # grid cell = factor x mean edge (fastest on the 445k-triangle test skull)
_SKIP_LIMIT_MM = 60.0   # empty-cell skipping is computed this far from the bone


@dataclass(frozen=True, eq=False)
class NearestResult:
    closest: np.ndarray           # (Q,3)
    signed_mm: np.ndarray         # (Q,)
    normal: np.ndarray            # (Q,3) unit face or pseudo-normal at the closest point
    on_open_boundary: np.ndarray  # (Q,) bool
    found: np.ndarray             # (Q,) bool; False only beyond max_distance_mm (rows are NaN)
    triangle: np.ndarray = None   # (Q,) owning triangle index, -1 where not found


def closest_point_on_triangles(p, a, b, c):
    """Closest point of triangle (a,b,c) to p, row-wise (Ericson).

    Returns (closest (N,3), region (N,) int8): 0 interior, 1/2/3 vertex a/b/c,
    4 edge ab, 5 edge ca, 6 edge bc.
    """
    ab, ac, ap = b - a, c - a, p - a
    d1 = np.einsum("ij,ij->i", ab, ap)
    d2 = np.einsum("ij,ij->i", ac, ap)
    bp = p - b
    d3 = np.einsum("ij,ij->i", ab, bp)
    d4 = np.einsum("ij,ij->i", ac, bp)
    cp = p - c
    d5 = np.einsum("ij,ij->i", ab, cp)
    d6 = np.einsum("ij,ij->i", ac, cp)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4

    with np.errstate(divide="ignore", invalid="ignore"):
        den = va + vb + vc
        q_int = a + ab * (vb / den)[:, None] + ac * (vc / den)[:, None]
        q_bc = b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None]
        q_ca = a + ac * (d2 / (d2 - d6))[:, None]
        q_ab = a + ab * (d1 / (d1 - d3))[:, None]

    q, reg = q_int, np.zeros(len(p), np.int8)
    # Lowest priority first; the first test of Ericson's cascade wins last.
    for cond, val, code in (
        ((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), q_bc, 6),
        ((vb <= 0) & (d2 >= 0) & (d6 <= 0), q_ca, 5),
        ((d6 >= 0) & (d5 <= d6), c, 3),
        ((vc <= 0) & (d1 >= 0) & (d3 <= 0), q_ab, 4),
        ((d3 >= 0) & (d4 <= d3), b, 2),
        ((d1 <= 0) & (d2 <= 0), a, 1),
    ):
        q = np.where(cond[:, None], val, q)
        reg = np.where(cond, np.int8(code), reg)
    return q, reg


def _unit(x):
    norm = np.linalg.norm(x, axis=1)
    out = np.zeros_like(x)
    ok = norm > 0
    out[ok] = x[ok] / norm[ok, None]
    return out


class ClosestPointIndex:
    """Exact closest-point queries on a :class:`BoneMesh`.

    A uniform grid (cell = 4 x mean edge length) only accelerates the search:
    the shell of cells is widened until the best distance found is provably
    smaller than the distance to any unvisited cell, so results are exact.

    Sign and normal: where the closest point is inside a triangle,
    ``normal`` is that triangle's unit normal (right hand rule of the vertex
    order) and ``signed_mm = (p - closest) . normal``. Where it lies on an edge
    or a vertex, ``normal`` is the angle-weighted pseudo-normal of that edge
    or vertex (Baerentzen & Aanaes 2005) and ``signed_mm = +-|p - closest|``
    with the sign of ``(p - closest) . normal``; this sign is correct on a
    closed, consistently oriented mesh even at sharp creases, where a single
    face normal can give the wrong side. Among triangles at the minimum
    distance (squared-distance tolerance 1e-12 relative) the lowest index
    owns the point; results are deterministic. Zero-area triangles are ignored. ``on_open_boundary`` is true when the
    closest point lies on an edge used by exactly one triangle, or on a vertex
    of such an edge.
    """

    def __init__(self, mesh: BoneMesh):
        v, t = mesh.vertices, mesh.triangles
        self._v = v
        self._t = t
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        cross = np.cross(b - a, c - a)
        norm = np.linalg.norm(cross, axis=1)
        valid = norm > 0
        if not valid.any():
            raise ValueError("mesh has no non-degenerate triangle")
        self._normals = np.zeros_like(cross)
        self._normals[valid] = cross[valid] / norm[valid, None]
        self._valid_ids = np.flatnonzero(valid)

        # open edges: used by exactly one triangle
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        e.sort(axis=1)
        _, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
        inv = np.asarray(inv).reshape(-1)
        open_e = (cnt[inv] == 1).reshape(3, len(t)).T          # (F,3): ab, bc, ca
        self._edge_open = open_e
        vopen = np.zeros(len(v), bool)
        for k, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
            m = open_e[:, k]
            vopen[t[m, i]] = True
            vopen[t[m, j]] = True
        self._vertex_open = vopen

        # angle-weighted pseudo-normals of edges and vertices
        uid = inv.reshape(3, len(t)).T                          # (F,3): ab, bc, ca
        self._edge_id = uid
        en = np.zeros((len(cnt), 3))
        for k in range(3):
            np.add.at(en, uid[:, k], self._normals)
        self._edge_normals = _unit(en)
        vn = np.zeros((len(v), 3))
        for k in range(3):
            e1 = v[t[:, (k + 1) % 3]] - v[t[:, k]]
            e2 = v[t[:, (k + 2) % 3]] - v[t[:, k]]
            l1 = np.linalg.norm(e1, axis=1)
            l2 = np.linalg.norm(e2, axis=1)
            with np.errstate(divide="ignore", invalid="ignore"):
                cos = np.einsum("ij,ij->i", e1, e2) / (l1 * l2)
            ang = np.where(valid, np.arccos(np.clip(np.nan_to_num(cos), -1.0, 1.0)), 0.0)
            np.add.at(vn, t[:, k], self._normals * ang[:, None])
        self._vertex_normals = _unit(vn)

        # grid
        ta, tb, tc = a[valid], b[valid], c[valid]
        mean_edge = np.mean(np.concatenate([
            np.linalg.norm(tb - ta, axis=1), np.linalg.norm(tc - tb, axis=1),
            np.linalg.norm(ta - tc, axis=1)]))
        cell = max(_CELL_FACTOR * mean_edge, 1e-9)
        lo = np.minimum(np.minimum(ta, tb), tc)
        hi = np.maximum(np.maximum(ta, tb), tc)
        origin = lo.min(axis=0)
        span = hi.max(axis=0) - origin
        while np.prod(np.floor(span / cell) + 1) > _MAX_CELLS:
            cell *= 1.5
        dims = np.floor(span / cell).astype(np.int64) + 1
        self._cell, self._origin, self._dims = cell, origin, dims

        clo = self._cell_of(lo)
        chi = self._cell_of(hi)
        ext = chi - clo + 1
        per = ext[:, 0] * ext[:, 1] * ext[:, 2]
        tri_of = np.repeat(np.arange(len(per)), per)
        local = np.arange(per.sum()) - np.repeat(np.cumsum(per) - per, per)
        ex, ey = ext[tri_of, 0], ext[tri_of, 1]
        cx = clo[tri_of, 0] + local % ex
        cy = clo[tri_of, 1] + (local // ex) % ey
        cz = clo[tri_of, 2] + local // (ex * ey)
        cid = (cx * dims[1] + cy) * dims[2] + cz
        order = np.argsort(cid, kind="stable")      # triangle order kept in a cell
        self._cell_tris = self._valid_ids[tri_of[order]]
        counts = np.bincount(cid, minlength=int(dims.prod())).astype(np.int64)
        self._cell_count = counts
        self._cell_start = np.cumsum(counts) - counts
        self._ring_cache = {}

        # bounding sphere of each triangle (centroid, farthest vertex): cheap pair pruning
        cen = (a + b + c) / 3.0
        self._centroid = cen
        self._radius = np.sqrt(np.max(np.stack([
            np.einsum("ij,ij->i", a - cen, a - cen), np.einsum("ij,ij->i", b - cen, b - cen),
            np.einsum("ij,ij->i", c - cen, c - cen)]), axis=0))

        # Chebyshev distance (in cells) to the nearest non-empty cell, capped: the rings
        # inside it are empty, so a query may start there and stay exact.
        occ = (counts > 0).reshape(tuple(dims))
        limit = int(np.ceil(_SKIP_LIMIT_MM / cell)) + 1
        skip = np.full(occ.shape, limit, dtype=np.int64)
        skip[occ] = 0
        cur = occ.copy()
        for k in range(1, limit):
            nxt = cur
            for ax in range(3):
                grown = nxt.copy()
                fwd = [slice(None)] * 3
                back = [slice(None)] * 3
                fwd[ax] = slice(1, None)
                back[ax] = slice(None, -1)
                grown[tuple(fwd)] |= nxt[tuple(back)]
                grown[tuple(back)] |= nxt[tuple(fwd)]
                nxt = grown
            skip[nxt & ~cur] = k
            cur = nxt
            if cur.all():
                break
        self._skip = skip.reshape(-1)

    def _cell_of(self, pts):
        idx = np.floor((pts - self._origin) / self._cell).astype(np.int64)
        return np.clip(idx, 0, self._dims - 1)

    def _ring(self, r):
        offs = self._ring_cache.get(r)
        if offs is None:
            g = np.arange(-r, r + 1)
            o = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
            offs = o[np.abs(o).max(axis=1) == r]
            self._ring_cache[r] = offs
        return offs

    def query(self, points, max_distance_mm=None) -> NearestResult:
        """Exact closest points. With ``max_distance_mm``, a point with no bone within that
        distance gets ``found=False`` and NaN rows instead of a search across empty space."""
        pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
        if not np.all(np.isfinite(pts)):
            raise ValueError("query points must be finite")
        if max_distance_mm is not None and not (max_distance_mm > 0):
            raise ValueError("max_distance_mm must be positive")
        cap = np.inf if max_distance_mm is None else float(max_distance_mm)
        Q = len(pts)
        best_d2 = np.full(Q, np.inf)
        best_tri = np.full(Q, -1, np.int64)
        best_pt = np.zeros((Q, 3))
        best_reg = np.zeros(Q, np.int8)
        cidx = self._cell_of(pts)
        flat = (cidx[:, 0] * self._dims[1] + cidx[:, 1]) * self._dims[2] + cidx[:, 2]
        start = self._skip[flat]
        # A non-empty cell k rings away is at least (k - 1) cells from the point.
        lost = (start - 1) * self._cell > cap
        active = np.flatnonzero(~lost)
        r = int(start[active].min()) if len(active) else 0
        max_r = int(self._dims.max())
        while len(active) and r <= max_r:
            offs = self._ring(r)
            go = active[start[active] <= r]
            step = max(1, _PAIR_BUDGET // len(offs))
            for s in range(0, len(go), step):
                self._ring_batch(pts, cidx, go[s:s + step], offs,
                                 best_d2, best_tri, best_pt, best_reg)
            # distance to the nearest face of the visited block (inf at grid edges)
            c = cidx[active]
            lo_i, hi_i = c - r, c + r
            p = pts[active]
            blo = self._origin + lo_i * self._cell
            bhi = self._origin + (hi_i + 1) * self._cell
            dlo = np.where(lo_i <= 0, np.inf, p - blo)
            dhi = np.where(hi_i >= self._dims - 1, np.inf, bhi - p)
            bound = np.minimum(dlo, dhi).min(axis=1)
            finite = np.isfinite(bound)
            safe = np.maximum(bound - 1e-9 * self._cell, 0.0)
            done = ~finite | (best_d2[active] < np.where(finite, safe, 0.0) ** 2) | (safe > cap)
            active = active[~done]
            r += 1

        found = (best_tri >= 0) & (best_d2 <= cap * cap)
        tri = np.where(found, best_tri, 0)
        reg = np.where(found, best_reg, 0)
        n = self._normals[tri].copy()
        tv = self._t[tri]
        for code, k in ((1, 0), (2, 1), (3, 2)):
            m = reg == code
            n[m] = self._vertex_normals[tv[m, k]]
        for code, k in ((4, 0), (6, 1), (5, 2)):
            m = reg == code
            n[m] = self._edge_normals[self._edge_id[tri[m], k]]
        diff = pts - best_pt
        signed = np.einsum("ij,ij->i", diff, n)
        off = reg != 0
        dist = np.sqrt(np.einsum("ij,ij->i", diff[off], diff[off]))
        signed[off] = np.where(signed[off] < 0, -dist, dist)
        eo = self._edge_open[tri]
        vo = self._vertex_open[tv]
        flag = ((reg == 1) & vo[:, 0]) | ((reg == 2) & vo[:, 1]) | ((reg == 3) & vo[:, 2])
        flag |= ((reg == 4) & eo[:, 0]) | ((reg == 6) & eo[:, 1]) | ((reg == 5) & eo[:, 2])
        closest = best_pt.copy()
        closest[~found] = np.nan
        n[~found] = np.nan
        signed[~found] = np.nan
        flag &= found
        return NearestResult(closest, signed, n, flag, found, np.where(found, best_tri, -1))

    def _ring_batch(self, pts, cidx, qs, offs, best_d2, best_tri, best_pt, best_reg):
        cells = cidx[qs][:, None, :] + offs[None, :, :]
        ok = np.all((cells >= 0) & (cells < self._dims), axis=2)
        cid = (cells[..., 0] * self._dims[1] + cells[..., 1]) * self._dims[2] + cells[..., 2]
        cid = np.where(ok, cid, 0)
        cnt = np.where(ok, self._cell_count[cid], 0)
        qloc, oloc = np.nonzero(cnt)                     # query-major order
        if len(qloc) == 0:
            return
        # prune cells that cannot hold anything closer than the best so far
        P = pts[qs[qloc]]
        lo = self._origin + cells[qloc, oloc] * self._cell
        gap = np.maximum(np.maximum(lo - P, P - (lo + self._cell)), 0.0)
        lb_cell = np.einsum("ij,ij->i", gap, gap)
        keep = lb_cell <= best_d2[qs[qloc]] * (1 + _REL_TIE) + _ABS_TIE
        qloc, oloc = qloc[keep], oloc[keep]
        if len(qloc) == 0:
            return
        ccnt = cnt[qloc, oloc]
        cst = self._cell_start[cid[qloc, oloc]]
        total = int(ccnt.sum())
        pair_cell = np.repeat(np.arange(len(ccnt)), ccnt)
        within = np.arange(total) - np.repeat(np.cumsum(ccnt) - ccnt, ccnt)
        tri = self._cell_tris[cst[pair_cell] + within]
        pq = qloc[pair_cell]                             # local query per pair (sorted)
        P = pts[qs[pq]]

        # Bounding-sphere bounds: a triangle whose lower bound exceeds the smallest upper
        # bound of its query (this ring, or the best of earlier rings) cannot win, nor tie.
        rel = P - self._centroid[tri]
        dc = np.sqrt(np.einsum("ij,ij->i", rel, rel))
        rad = self._radius[tri]
        lb = np.maximum(dc - rad, 0.0)
        starts = np.flatnonzero(np.r_[True, pq[1:] != pq[:-1]])
        seg = np.repeat(np.arange(len(starts)), np.diff(np.r_[starts, len(pq)]))
        limit = np.minimum(np.minimum.reduceat(dc + rad, starts),
                           np.sqrt(best_d2[qs[pq[starts]]]))
        keep = lb <= limit[seg] * (1 + 1e-9) + 1e-9
        tri, pq, P = tri[keep], pq[keep], P[keep]
        if len(tri) == 0:          # every pair is beyond the best of earlier rings
            return

        t = self._t[tri]
        q, reg = closest_point_on_triangles(P, self._v[t[:, 0]], self._v[t[:, 1]], self._v[t[:, 2]])
        d = P - q
        d2 = np.einsum("ij,ij->i", d, d)

        starts = np.flatnonzero(np.r_[True, pq[1:] != pq[:-1]])
        seg = np.repeat(np.arange(len(starts)), np.diff(np.r_[starts, len(pq)]))
        mn = np.minimum.reduceat(d2, starts)
        thr = mn * (1 + _REL_TIE) + _ABS_TIE
        mask = d2 <= thr[seg]
        big = np.iinfo(np.int64).max
        chosen = np.minimum.reduceat(np.where(mask, tri, big), starts)
        pick = np.flatnonzero(mask & (tri == chosen[seg]))
        _, first = np.unique(seg[pick], return_index=True)
        pick = pick[first]                               # one pair per segment

        gq = qs[pq[pick]]
        cd2, ctri = d2[pick], tri[pick]
        bd2, btri = best_d2[gq], best_tri[gq]
        better = cd2 < bd2 * (1 - _REL_TIE) - _ABS_TIE
        tie = ~better & (cd2 <= bd2 * (1 + _REL_TIE) + _ABS_TIE) & (ctri < btri)
        upd = better | tie
        gu = gq[upd]
        best_d2[gu] = cd2[upd]
        best_tri[gu] = ctri[upd]
        best_pt[gu] = q[pick][upd]
        best_reg[gu] = reg[pick][upd]
