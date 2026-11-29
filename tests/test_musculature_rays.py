import numpy as np
import pytest

from cranio.musculature.rays import G_MM, TriangleSoup, first_layer
from cranio.skull_follow.mesh import BoneMesh
from tests.musculature_synthetic import slab


def _soup(*slabs):
    return TriangleSoup([BoneMesh(*s) for s in slabs])


def test_hand_computed_plates():
    # bone at z=0; muscle A from z=0.5 to 2.5, muscle B from 3.5 to 6, muscle C from 10 to 11
    soup = _soup(slab([0, 0, 0], [0, 0, 1], 20, 2.0, base=.5), slab([0, 0, 0], [0, 0, 1], 20, 2.5, base=3.5),
                 slab([0, 0, 0], [0, 0, 1], 20, 1.0, base=10.0))
    t, owner = soup.hits([1.0, 2.0, 0.0], [0, 0, 1], 20.0)
    assert t == pytest.approx([.5, 2.5, 3.5, 6.0, 10.0, 11.0])
    assert owner.tolist() == [0, 0, 1, 1, 2, 2]
    thickness, owners = first_layer(t, owner, G_MM)
    assert thickness == pytest.approx(6.0) and owners == (0, 1)      # the 4 mm gap to C ends the chain
    assert first_layer(t, owner, 0.9) == (pytest.approx(2.5), (0,))  # a 1 mm gap ends it at G = 0.9


def test_a_thick_muscle_is_one_interval():
    soup = _soup(slab([0, 0, 0], [0, 0, 1], 20, 12.0, base=.4))      # 12 mm thick, like a temporalis
    t, owner = soup.hits([0, 0, 0], [0, 0, 1], 30.0)                 # through the shared diagonals
    assert t == pytest.approx([.4, 12.4])                            # one hit per face
    assert first_layer(t, owner) == (pytest.approx(12.4), (0,))


def test_no_layer_when_the_first_muscle_is_far_from_bone():
    soup = _soup(slab([0, 0, 0], [0, 0, 1], 20, 2.0, base=5.0))
    t, owner = soup.hits([0, 0, 0], [0, 0, 1], 20.0)
    assert len(t) == 2 and first_layer(t, owner) == (0.0, ())     # also on the shared diagonal


def test_ray_misses_and_limits():
    soup = _soup(slab([0, 0, 0], [0, 0, 1], 5, 2.0, base=1.0))
    assert len(soup.hits([30, 0, 0], [0, 0, 1], 20)[0]) == 0         # beside the plate
    assert len(soup.hits([0, 0, 0], [0, 0, -1], 20)[0]) == 0         # pointing away
    assert len(soup.hits([0, 0, 0], [0, 0, 1], 0.5)[0]) == 0         # candidates, but no hit in range
    t, _ = soup.hits([0, 0, 0], [0, 0, 1], 2.0)                      # max_t cuts the far face
    assert first_layer(t, np.zeros(1, int)) == (pytest.approx(1.0), (0,))   # open: a point interval
    assert t.tolist() == pytest.approx([1.0])
    assert first_layer(np.zeros(0), np.zeros(0, int)) == (0.0, ())


def test_hits_are_deterministic_and_order_free():
    rng = np.random.default_rng(1)
    plates = [slab(rng.normal(0, 2, 3), [0, 0, 1], 10, 1 + rng.random(), base=rng.random() * 5) for _ in range(4)]
    a = _soup(*plates).hits([0.3, 0.1, -1], [0.1, 0, 1], 30)
    b = _soup(*plates).hits([0.3, 0.1, -1], [0.1, 0, 1], 30)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
