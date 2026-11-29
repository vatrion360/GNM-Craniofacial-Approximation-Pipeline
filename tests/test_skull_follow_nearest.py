import numpy as np
import pytest

from cranio.export import export_obj
from cranio.skull_follow.mesh import BoneMesh, canonical_bone_mesh, read_bone_obj
from cranio.skull_follow.nearest import ClosestPointIndex, closest_point_on_triangles


def _cube(s=10.0):
    v = np.array([[x, y, z] for x in (0, s) for y in (0, s) for z in (0, s)], float)
    # vertex index = 4x + 2y + z ; outward normals by construction
    quads = [
        (0, 2, 3, 1),  # x=0 -> -x
        (4, 5, 7, 6),  # x=s -> +x
        (0, 1, 5, 4),  # y=0 -> -y
        (2, 6, 7, 3),  # y=s -> +y
        (0, 4, 6, 2),  # z=0 -> -z
        (1, 3, 7, 5),  # z=s -> +z
    ]
    tris = []
    for a, b, c, d in quads:
        tris += [[a, c, b], [a, d, c]]
    return BoneMesh(v, np.array(tris))


def _brute(mesh, pts):
    t, v = mesh.triangles, mesh.vertices
    out = []
    for p in pts:
        P = np.repeat(p[None], len(t), 0)
        q, _ = closest_point_on_triangles(P, v[t[:, 0]], v[t[:, 1]], v[t[:, 2]])
        d2 = ((P - q) ** 2).sum(1)
        out.append(q[int(np.argmin(d2))])
    return np.array(out)


def test_cube_hand_computed():
    idx = ClosestPointIndex(_cube())
    r = idx.query(np.array([[5.0, 5.0, 15.0], [5.0, 5.0, 9.0]]))
    assert r.closest[0] == pytest.approx([5, 5, 10], abs=1e-12)
    assert r.signed_mm[0] == pytest.approx(5.0, abs=1e-12)
    assert r.closest[1] == pytest.approx([5, 5, 10], abs=1e-12)
    assert r.signed_mm[1] == pytest.approx(-1.0, abs=1e-12)
    assert not r.on_open_boundary.any()


def test_matches_brute_force_on_random_mesh():
    rng = np.random.default_rng(12345)
    v = rng.uniform(0, 30, (40, 3))
    t = np.array([rng.choice(40, 3, replace=False) for _ in range(80)])
    mesh = BoneMesh(v, t)
    idx = ClosestPointIndex(mesh)
    pts = rng.uniform(-20, 50, (200, 3))
    got = idx.query(pts).closest
    assert got == pytest.approx(_brute(mesh, pts), abs=1e-12)


def test_boundary_closest_points_are_flagged():
    mesh = BoneMesh(np.array([[0, 0, 0], [10, 0, 0], [0, 10, 0.0]]), np.array([[0, 1, 2]]))
    idx = ClosestPointIndex(mesh)
    r = idx.query(np.array([[5.0, -1.0, 0.5], [2.0, 2.0, 1.0]]))
    assert r.on_open_boundary[0]
    assert r.closest[0] == pytest.approx([5, 0, 0], abs=1e-12)
    assert not r.on_open_boundary[1]


def test_canonical_mesh_round_trips_obj(tmp_path):
    rng = np.random.default_rng(7)
    v = rng.normal(0, 40, (50, 3))
    t = np.array([rng.choice(50, 3, replace=False) for _ in range(30)])
    p = tmp_path / "bone.obj"
    export_obj(str(p), v, t)
    a = canonical_bone_mesh(v, t)
    b = read_bone_obj(str(p))
    assert np.array_equal(a.vertices, b.vertices)
    assert np.array_equal(a.triangles, b.triangles)


def test_query_is_bitwise_deterministic():
    rng = np.random.default_rng(3)
    idx = ClosestPointIndex(_cube())
    pts = rng.uniform(-5, 15, (300, 3))
    a, b = idx.query(pts), ClosestPointIndex(_cube()).query(pts[::-1])
    assert np.array_equal(a.closest, b.closest[::-1])
    assert np.array_equal(a.signed_mm, b.signed_mm[::-1])
    assert np.array_equal(a.on_open_boundary, b.on_open_boundary[::-1])


def test_mesh_validation():
    with pytest.raises(ValueError):
        BoneMesh(np.array([[0, 0, np.nan]]), np.zeros((0, 3), int))
    with pytest.raises(ValueError):
        BoneMesh(np.zeros((3, 3)), np.array([[0, 1, 3]]))


def _notched_prism():
    """Prism (z 0..10) over a polygon with a sharp V notch whose tip is (5, 1)."""
    poly = [(0, 0), (10, 0), (10, 10), (5.5, 10), (5, 1), (4.5, 10), (0, 10)]
    n = len(poly)
    v = [(x, y, 0.0) for x, y in poly] + [(x, y, 10.0) for x, y in poly]
    cap = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (0, 4, 6), (4, 5, 6)]
    tris = [(a + n, b + n, c + n) for a, b, c in cap] + [(a, c, b) for a, b, c in cap]
    for i in range(n):
        j = (i + 1) % n
        tris += [(i, j, j + n), (i, j + n, i + n)]
    return BoneMesh(np.array(v, float), np.array(tris))


def test_sign_is_correct_at_a_sharp_crease():
    # Inside the solid, just below the notch tip: the closest point is the tip edge,
    # and p - closest points almost along one wall normal. A single face normal
    # would report "outside" for one of the two points; the pseudo-normal does not.
    mesh = _notched_prism()
    idx = ClosestPointIndex(mesh)
    assert not idx.query(np.array([[5.0, 5.0, 5.0]])).on_open_boundary.any()
    pts = np.array([[5.29, 0.98, 5.0], [4.71, 0.98, 5.0], [5.0, 12.0, 5.0], [5.0, 5.0, 5.0]])
    r = idx.query(pts)
    assert r.closest[0] == pytest.approx([5, 1, 5], abs=1e-12)
    assert r.closest[1] == pytest.approx([5, 1, 5], abs=1e-12)
    assert r.signed_mm[0] < 0 and r.signed_mm[1] < 0          # inside the solid
    assert r.signed_mm[0] == pytest.approx(-np.hypot(0.29, 0.02), abs=1e-12)
    assert r.signed_mm[2] > 0                                 # outside, above the cap edge
    assert r.signed_mm[3] > 0                                 # inside the notch = outside


def _icosphere(radius, subdivisions):
    t = (1 + 5 ** .5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
         (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
         (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
         (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(subdivisions):
        cache, nf = {}, []
        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                m = v[a] + v[b]
                v.append(m / np.linalg.norm(m))
                cache[key] = len(v) - 1
            return cache[key]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return BoneMesh(np.array(v) * radius, np.array(f))


def test_pruned_search_matches_brute_force_at_skin_distances():
    rng = np.random.default_rng(11)
    mesh = _icosphere(40.0, 3)
    jitter = rng.normal(0, 1.5, mesh.vertices.shape)
    mesh = BoneMesh(mesh.vertices + jitter, mesh.triangles)       # bumpy, closed
    d = rng.normal(size=(300, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    pts = d * rng.uniform(5, 80, (300, 1))                        # inside and outside, 0-40 mm off
    got = ClosestPointIndex(mesh).query(pts)
    assert got.found.all()
    assert got.closest == pytest.approx(_brute(mesh, pts), abs=1e-12)


def test_max_distance_marks_far_points_not_found():
    idx = ClosestPointIndex(_icosphere(40.0, 2))
    pts = np.array([[0, 0, 55.0], [0, 0, 75.0], [0, 0, 39.0]])
    r = idx.query(pts, max_distance_mm=30.0)
    assert r.found.tolist() == [True, False, True]
    assert np.isnan(r.closest[1]).all() and np.isnan(r.signed_mm[1]) and not r.on_open_boundary[1]
    full = idx.query(pts)
    assert np.array_equal(r.closest[[0, 2]], full.closest[[0, 2]])
    assert full.found.all()
    with pytest.raises(ValueError):
        idx.query(pts, max_distance_mm=0.0)
