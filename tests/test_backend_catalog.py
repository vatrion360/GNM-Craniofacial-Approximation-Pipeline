from cranio import catalog
from cranio.backend import gnm_backend as B


def test_label_to_vertex_is_catalog():
    assert len(B.LABEL_TO_VERTEX) == 80 and B.LABEL_TO_VERTEX['Pogonion'] == 12261 and B.LABEL_TO_VERTEX['Bregma'] == 12395
    assert B.LABEL_TO_VERTEX == {lm.id: lm.gnm_vertex for lm in catalog.MARKERS}
    assert B.MAPPING_REVISION == "gnm-v3-catalog-1"
    assert not hasattr(B, 'ADDED_VERTEX_CANDIDATES')


def test_legacy_indices_decode_to_new_ids():
    e = B.encode_index
    assert B.INDEX_TO_LABEL[e(12296, True)] == 'Rhinion'
    assert B.INDEX_TO_LABEL[e(7426, True)] == 'Ectoconchion_Right'
    assert B.INDEX_TO_LABEL[e(10215, True)] == 'PiriformAperture_Right'
    assert B.INDEX_TO_LABEL[e(33, False)] == 'Nasospinale'
