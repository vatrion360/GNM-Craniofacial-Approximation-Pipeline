"""Population depths continue the depth field where the case has no marker (opt-in)."""
import hashlib
from types import SimpleNamespace

import numpy as np
import pytest

from cranio.catalog import BY_ID
from cranio.skull_follow import settings
from cranio.skull_follow.background import (BACKGROUND_RADIUS_FACTOR, LABEL_PREFIX, background_block,
                                            background_markers, rows_from_table)
from cranio.skull_follow.depth_field import CASE_BLEND_WEIGHT, DepthField, FieldMarker
from cranio.skull_follow.run import SkullFollowSettings

SHA = 'a' * 64


def _table(**rows):
    return {'id': 'synthetic_table', 'landmarks': rows}


def test_rows_need_a_catalog_marker_a_depth_and_a_positive_sd():
    rows, skipped = rows_from_table(_table(
        Nasion={'central_mm': 6.0, 'sd_mm': 1.2}, Glabella={'central_mm': 5.5, 'sd_mm': None},
        Pogonion={'central_mm': -1., 'sd_mm': 1.}, NotAMarker={'central_mm': 4., 'sd_mm': 1.}))
    assert rows == {'Nasion': {'depth_mm': 6.0, 'sd_mm': 1.2}}
    assert skipped == ['Glabella', 'NotAMarker', 'Pogonion']


def test_the_block_carries_the_table_id_its_hash_and_rows():
    raw = b'table bytes'
    block = background_block(_table(Nasion={'central_mm': 6.0, 'sd_mm': 1.2}), raw)
    assert block == {'table_id': 'synthetic_table', 'table_sha256': hashlib.sha256(raw).hexdigest(),
                     'rows': {'Nasion': {'depth_mm': 6.0, 'sd_mm': 1.2}}}
    settings.validate_block({'enabled': True, 'radius_mm': 20.0, 'background': block})
    with pytest.raises(ValueError, match='no marker row'):
        background_block(_table(Glabella={'central_mm': 5.5, 'sd_mm': None}), raw)


@pytest.mark.parametrize('background', [
    {'table_id': 't', 'table_sha256': 'nothex', 'rows': {'Nasion': {'depth_mm': 6., 'sd_mm': 1.}}},
    {'table_id': 't', 'table_sha256': SHA, 'rows': {}},
    {'table_id': 't', 'table_sha256': SHA, 'rows': {'Nasion': {'depth_mm': 6., 'sd_mm': 0.}}},
    {'table_id': 't', 'table_sha256': SHA, 'rows': {'Nasion': {'depth_mm': 6.}}},
    {'table_id': 't', 'table_sha256': SHA},
])
def test_an_invalid_background_is_refused(background):
    with pytest.raises(ValueError):
        settings.validate_block({'enabled': True, 'radius_mm': 20.0, 'background': background})


def test_flags_and_document_agree_on_the_background():
    background = {'table_id': 't', 'table_sha256': SHA, 'rows': {'Nasion': {'depth_mm': 6., 'sd_mm': 1.}}}
    assert settings.resolve({}, True, 20.0, background)['background'] == background
    with pytest.raises(ValueError, match='needs --skull-follow'):
        settings.resolve({}, False, None, background)
    document = settings.with_block({}, True, 20.0, background)
    assert settings.resolve(document) == {'enabled': True, 'radius_mm': 20.0, 'background': background}
    other = dict(background, table_sha256='b' * 64)
    with pytest.raises(ValueError, match='disagree'):
        settings.resolve(document, True, 20.0, other)
    # A document without a background keeps exactly its old block.
    assert settings.with_block({}, True, 20.0) == {'skull_follow': {'enabled': True, 'radius_mm': 20.0}}
    assert SkullFollowSettings.from_block(settings.resolve(document)).background == background
    assert SkullFollowSettings.from_block({'radius_mm': 20.}, live=True).live


def _blend_field():
    zones = {'face_region': np.ones(3, dtype=bool)}
    neighbours = {'face_region': frozenset({'face_region'})}
    case = FieldMarker('Case', 0, (0., 0., 0.), 8.0, 1.0, 'FULL')
    table = FieldMarker(LABEL_PREFIX + 'T', 1, (30., 0., 0.), 4.0, 1.5, 'NORMAL', background=True,
                        radius_mm=BACKGROUND_RADIUS_FACTOR * 20.)
    return DepthField([case, table], zones, neighbours, 20.0)


def test_near_a_case_marker_the_case_alone_sets_the_depth():
    field = _blend_field()
    value = field.evaluate([2, 2], np.array([[0., 0., 0.], [5., 0., 0.]]))
    np.testing.assert_allclose(value.depth_mm, [8.0, 8.0])        # kernel weight >= CASE_BLEND_WEIGHT
    np.testing.assert_allclose(value.sigma_mm, [1.0, 1.0])
    assert list(field.case_markers) == [field.markers[0]] and list(field.table_markers) == [field.markers[1]]


def test_between_and_beyond_the_case_markers_the_table_takes_over():
    field = _blend_field()
    points = np.array([[15., 0., 0.], [30., 0., 0.], [75., 0., 0.]])
    value = field.evaluate([2, 2, 2], points)
    w_case = (1 - (15 / 20) ** 2) ** 2
    alpha = min(1., w_case / CASE_BLEND_WEIGHT)
    assert value.depth_mm[0] == pytest.approx(alpha * 8 + (1 - alpha) * 4)
    assert value.sigma_mm[0] == pytest.approx(np.sqrt(alpha * 1 + (1 - alpha) * 1.5 ** 2 + alpha * (1 - alpha) * 16))
    assert value.depth_mm[1] == pytest.approx(4.0)                  # beyond R: the table alone
    assert not value.valid[2]                                       # beyond 2 R of the table: nothing
    assert field.max_radius_mm == pytest.approx(40.)


def test_without_a_table_the_field_is_the_case_mean_as_before():
    zones = {'face_region': np.ones(3, dtype=bool)}
    neighbours = {'face_region': frozenset({'face_region'})}
    markers = [FieldMarker('A', 0, (0., 0., 0.), 8.0, 1.0, 'FULL'), FieldMarker('B', 1, (10., 0., 0.), 4.0, 2.0, 'FULL')]
    value = DepthField(markers, zones, neighbours, 20.0).evaluate([2], np.array([[5., 0., 0.]]))
    assert value.depth_mm[0] == pytest.approx(6.0) and value.sigma_mm[0] == pytest.approx(np.sqrt(2.5 + 4.0))


class _Index:
    """Closest point = the query point lowered by 5 mm on z; the vertex 'far' finds no bone."""
    def __init__(self, far=()):
        self.far = set(far)

    def query(self, points, max_distance_mm=None):
        p = np.asarray(points, dtype=float)
        found = np.array([i not in self.far for i in range(len(p))])
        return SimpleNamespace(closest=p - [0, 0, 5.], found=found, on_open_boundary=np.zeros(len(p), bool),
                               signed_mm=np.full(len(p), 5.), normal=np.tile([0, 0, 1.], (len(p), 1)))


def test_table_markers_sit_on_the_bone_under_the_unused_catalog_vertices():
    vertices = np.zeros((17821, 3))
    for k, label in enumerate(('Nasion', 'Glabella', 'Pogonion')):
        vertices[BY_ID[label].gnm_vertex] = [10. * k, 0., 50.]
    rows = {label: {'depth_mm': 5. + k, 'sd_mm': 1.} for k, label in enumerate(('Nasion', 'Glabella', 'Pogonion'))}
    markers, skipped = background_markers(vertices, _Index(), rows, 20.0)
    # Every row stays, the ones the case measures too: the blend gives the case alone near them.
    assert sorted(m.label for m in markers) == [LABEL_PREFIX + 'Glabella', LABEL_PREFIX + 'Nasion',
                                                LABEL_PREFIX + 'Pogonion']
    nasion = next(m for m in markers if m.label == LABEL_PREFIX + 'Nasion')
    assert nasion.bone_xyz == (0., 0., 45.) and nasion.vertex == BY_ID['Nasion'].gnm_vertex
    assert nasion.background and nasion.radius_mm == BACKGROUND_RADIUS_FACTOR * 20.0
    assert skipped == []
    _, skipped = background_markers(vertices, _Index(far={0}), rows, 20.0)
    assert {'label': 'Glabella', 'reason': 'no bone within reach'} in skipped
