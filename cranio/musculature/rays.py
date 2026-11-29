"""Ray / triangle intersections and the first continuous muscle layer from the bone (spec 5.4)."""
import numpy as np

G_MM = 3.0                     # largest gap inside one continuous layer; geometric, not anatomical
G_SENSITIVITY_MM = (2.0, 5.0)  # reported beside G_MM
RAY_MARGIN_MM = 15.0           # the ray runs to the entered depth plus this margin


class TriangleSoup:
    """All muscle triangles with their owner index, for exact ray queries (NumPy only)."""

    def __init__(self, meshes):
        tris, owner = [], []
        for k, mesh in enumerate(meshes):
            t = np.asarray(mesh.vertices, dtype=np.float64)[np.asarray(mesh.triangles, dtype=np.int64)]
            tris.append(t)
            owner.append(np.full(len(t), k, dtype=np.int64))
        self.tri = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
        self.owner = np.concatenate(owner) if owner else np.zeros(0, np.int64)
        self.lo = self.tri.min(axis=1)
        self.hi = self.tri.max(axis=1)

    def hits(self, origin, direction, max_t):
        """(t, owner) of every intersection with 0 < t <= max_t, sorted by (t, owner)."""
        o = np.asarray(origin, dtype=np.float64)
        d = np.asarray(direction, dtype=np.float64)
        d = d / np.linalg.norm(d)
        end = o + d * max_t
        seg_lo, seg_hi = np.minimum(o, end), np.maximum(o, end)
        cand = np.flatnonzero(np.all((self.hi >= seg_lo - 1e-9) & (self.lo <= seg_hi + 1e-9), axis=1))
        if not len(cand):
            return np.zeros(0), np.zeros(0, np.int64)
        t3 = self.tri[cand]
        a, e1, e2 = t3[:, 0], t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]
        p = np.cross(d, e2)
        det = np.einsum('ij,ij->i', e1, p)
        ok = np.abs(det) > 1e-12
        inv = np.zeros_like(det)
        inv[ok] = 1.0 / det[ok]
        s = o - a
        u = np.einsum('ij,ij->i', s, p) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        t = np.einsum('ij,ij->i', e2, q) * inv
        good = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t <= max_t)
        t, owner = t[good], self.owner[cand[good]]
        if not len(t):
            return np.zeros(0), np.zeros(0, np.int64)
        order = np.lexsort((t, owner))
        t, owner = t[order], owner[order]
        # A ray through an edge or vertex shared by triangles of one muscle hits it once.
        keep = np.r_[True, (owner[1:] != owner[:-1]) | (np.diff(t) > 1e-9)]
        t, owner = t[keep], owner[keep]
        order = np.lexsort((owner, t))
        return t[order], owner[order]


def muscle_intervals(t, owner):
    """Per muscle, its hits paired in order (entry, exit), (entry, exit), ...; an unpaired last hit
    (an open mesh) is a point interval. Returns [(start, end, owner)] sorted by (start, owner)."""
    t = np.asarray(t, dtype=np.float64)
    owner = np.asarray(owner)
    out = []
    for k in sorted(set(int(o) for o in owner)):
        ts = np.sort(t[owner == k])
        for i in range(0, len(ts), 2):
            out.append((float(ts[i]), float(ts[min(i + 1, len(ts) - 1)]), k))
    out.sort(key=lambda r: (r[0], r[2]))
    return out


def first_layer(t, owner, gap_mm=G_MM):
    """(thickness_mm, owners) of the first continuous muscle layer from the bone (t = 0).

    The layer starts with a muscle interval beginning within gap_mm of the bone and grows while
    the next interval starts at most gap_mm after the farthest end so far; thickness is that end.
    The gap is measured between muscles, never inside one. (0, ()) without such a layer.
    """
    intervals = muscle_intervals(t, owner)
    if not intervals or intervals[0][0] > gap_mm:
        return 0.0, ()
    end, owners = intervals[0][1], {intervals[0][2]}
    for start, stop, k in intervals[1:]:
        if start - end > gap_mm:
            break
        end = max(end, stop)
        owners.add(k)
    return float(end), tuple(sorted(owners))


def first_hit(t):
    return float(t[0]) if len(t) else float('nan')
