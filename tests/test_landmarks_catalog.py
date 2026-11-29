from cranio import landmarks as L


def test_order_and_sides():
    assert len(L.LANDMARK_ORDER) == 80 and L.LANDMARK_ORDER[:5] == ['Nasion', 'Rhinion', 'Glabella', 'Pogonion', 'Gnathion']
    assert (L.side_of('Gonion_Right'), L.side_of('Gonion_Left'), L.side_of('Orbita_Dr_Ext'), L.side_of('Basion')) == (-1, 1, -1, 0)
    assert L.pair_label('Zygoorbitale_Right') == 'Zygoorbitale_Left'


def test_no_default_depths():
    assert not hasattr(L, 'LANDMARK_INFO') and not hasattr(L, 'marker_labels')


def test_weights():
    assert L.CONFIDENCE_WEIGHTS['MidSupraorbital_Right'] == 0.5 and L.CONFIDENCE_WEIGHTS['Nasion'] == 1.0
    assert L.CONFIDENCE_WEIGHTS['Asterion_Left'] == 0.5


def test_extension_existing_markers_renamed():
    assert L.REFERENCE_EXTENSIONS['or_R']['existing_marker'] == 'Orbitale_Right'
    assert L.REFERENCE_EXTENSIONS['ss']['existing_marker'] == 'Subspinale'
    assert L.REFERENCE_EXTENSIONS['po_R']['existing_marker'] == 'Porion_Right'
    assert L.REFERENCE_EXTENSIONS['zm_L']['existing_marker'] == 'Zygomaxillare_Left'
    assert L.REFERENCE_EXTENSIONS['co_R']['existing_marker'] is None and L.REFERENCE_EXTENSIONS['co_R']['name'] == 'Condylion right'


def test_legacy_table2_source_literal():
    from cranio import paper_reference as P
    assert P.LEGACY_TABLE2_SOURCE.startswith('Rangel-de Lazaro et al. 2026, Table 2 p.30; DOI:10.4995/var.2024.24796; normal female')


def test_consistency_pairs_and_pairs():
    pairs = L.bilateral_pairs()
    assert all(L.side_of(r) == -1 and L.side_of(l) == 1 for r, l in pairs)
    assert L.CONSISTENCY_PAIRS[:len(pairs)] == pairs
    assert L.CONSISTENCY_PAIRS[len(pairs):][:2] == [('Nasion', 'Rhinion'), ('Rhinion', 'Nasospinale')]
    assert L.CONSISTENCY_PAIRS[-1] == ('Prosthion', 'Infradentale')
    assert ('Dacryon_Left', 'Infraorbitale_Left') in L.CONSISTENCY_PAIRS
    assert 'Menton' in L.MANDIBULAR_LANDMARKS and 'Gonion_Right' in L.MANDIBULAR_LANDMARKS
