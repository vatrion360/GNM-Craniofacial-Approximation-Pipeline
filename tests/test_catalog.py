import csv
import json
import re
from pathlib import Path

import pytest

from cranio import catalog as C

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'models' / 'gnm_head.npz'
TSV = ROOT / 'docs' / 'superpowers' / 'specs' / '2026-11-23-author-landmark-table.tsv'


def _raw():
    return json.loads(C.CATALOG_PATH.read_text(encoding='utf-8'))


def _write(tmp_path, data):
    path = tmp_path / 'landmarks.json'
    path.write_text(json.dumps(data), encoding='utf-8')
    return path


def test_catalog_has_80_markers_and_condylion():
    assert len(C.CATALOG) == 82 and len(C.MARKERS) == 80
    assert C.REVISION == 'landmark-catalog-v1'
    assert C.BY_ID['Condylion_Right'].role == 'bone_reference' and C.BY_ID['Condylion_Right'].gnm_vertex is None


def test_canonical_order():
    ids = [lm.id for lm in C.MARKERS]
    assert ids[:5] == ['Nasion', 'Rhinion', 'Glabella', 'Pogonion', 'Gnathion']
    assert ids[48] == 'Asterion_Right' and ids[-1] == 'Zygoorbitale_Left'
    assert [lm.id for lm in C.CATALOG[-2:]] == ['Condylion_Right', 'Condylion_Left']


def test_annex_a_vertices():
    v = {lm.id: lm.gnm_vertex for lm in C.MARKERS}
    assert (v['Ectoconchion_Right'], v['Pogonion'], v['Basion'], v['Coronale_Left'],
            v['Frontotemporale_Right'], v['Subspinale'], v['Porion_Left']) == (7426, 12261, 12432, 3677, 8400, 12283, 5026)
    assert len(set(v.values())) == 80


def test_aliases_resolve():
    assert [C.canonical_label(x) for x in ('Orbita_Dr_Ext', 'Suborbitale_St', 'Vertex_VarfCap', 'SupraM2_Dr',
            'Piriform_St', 'Infradentale_BuzaInf', 'Supraorbitale_Dr', 'Nasion', 'case:custom')] == [
            'Ectoconchion_Right', 'Orbitale_Left', 'Vertex', 'Ectomolare_Right', 'PiriformAperture_Left',
            'Infradentale', 'MidSupraorbital_Right', 'Nasion', 'case:custom']


def test_canonicalize_keys_rejects_old_and_new_together():
    with pytest.raises(ValueError):
        C.canonicalize_keys({'Orbita_Dr_Ext': 1, 'Ectoconchion_Right': 2})
    assert C.canonicalize_keys({'Orbita_Dr_Ext': 1, 'case:custom': 2}) == {'Ectoconchion_Right': 1, 'case:custom': 2}


def test_legacy_depth_sources():
    assert C.LEGACY_TABLE2_SOURCE.startswith('Rangel-de Lazaro et al. 2026, Table 2 p.30;')
    assert C.LEGACY_AUTO_DEPTH_SOURCES == frozenset({'legacy-unvalidated', C.LEGACY_TABLE2_SOURCE})


def test_depth_needs_confirmation():
    """B1 with final-review C1: no source is never a confirmation; 0.0 mm without a source is a placeholder."""
    for source in ('legacy-unvalidated', ' legacy-unvalidated ', C.LEGACY_TABLE2_SOURCE):
        assert C.auto_depth_source(source) and not C.placeholder_source(source)
        assert C.depth_needs_confirmation(source, 0.) and C.depth_needs_confirmation(source, None)
    for source in (None, '', '  ', 'unspecified', ' Unspecified ', 'UNSPECIFIED'):
        assert C.placeholder_source(source) and not C.auto_depth_source(source)
        assert C.depth_needs_confirmation(source, 3.5)
        assert not C.depth_needs_confirmation(source, 0.) and not C.depth_needs_confirmation(source, None)
    assert not C.placeholder_source('CT manual') and not C.depth_needs_confirmation('CT manual', 5.)


def test_mirror_and_sides():
    for lm in C.CATALOG:
        if lm.side == 'midline':
            assert lm.mirror is None
        else:
            other = C.BY_ID[lm.mirror]
            assert other.mirror == lm.id and {lm.side, other.side} == {'right', 'left'}


def test_craniometry_codes_and_equivalents():
    codes = {lm.craniometry_code for lm in C.CATALOG if lm.craniometry_code}
    assert len(codes) == 38 and 'co_R' in codes and C.BY_ID['Coronale_Right'].craniometry_code is None
    assert {lm.craniometry_code for lm in C.CATALOG if lm.bone_equivalent} == {
        'n','g','ns','d_R','d_L','eu_R','eu_L','zy_R','zy_L','sm','id','me','or_R','or_L','pr','pg','go_R','go_L',
        # Step 2 points whose step 4 marker is the same landmark (placing one copies it to the other).
        'ba','b','l','o','op','fmt_R','fmt_L','ft_R','ft_L','po_R','po_L','ss','zm_R','zm_L'}


OLD_48_VERTICES = {  # legacy label -> GNM vertex, frozen from base 653e180 (Pogonion at its 12261 override)
    'Nasion': 12319, 'Rhinion': 12310, 'Glabella': 12337,
    'Pogonion': 12261, 'Gnathion': 12258, 'Gonion_Dr': 8737,
    'Gonion_St': 2609, 'Orbita_Dr_Ext': 7426, 'Orbita_St_Ext': 1298,
    'Orbita_Dr_Int': 11027, 'Orbita_St_Int': 4899, 'Supraorbitale_Dr': 7566,
    'Supraorbitale_St': 1438, 'Infraorbitale_Dr': 9903, 'Infraorbitale_St': 3775,
    'Zygion_Dr': 10002, 'Zygion_St': 3874, 'Alare_Dr': 10105,
    'Alare_St': 3977, 'Eurion_Dr': 7765, 'Eurion_St': 1637,
    'Vertex_VarfCap': 12398, 'Nasospinale_BazaNas': 12298, 'Prosthion_BuzaSup': 12276,
    'Acanthion': 12297, 'Piriform_Dr': 10215, 'Piriform_St': 4087,
    'Supraglabella': 12335, 'Midphiltrum': 12274, 'Infradentale_BuzaInf': 12284,
    'Supramentale': 12266, 'Menton': 12346, 'FrontalEminence_Dr': 7073,
    'FrontalEminence_St': 945, 'Suborbitale_Dr': 10880, 'Suborbitale_St': 4752,
    'InferiorMalar_Dr': 7529, 'InferiorMalar_St': 1401, 'LateralOrbit_Dr': 7600,
    'LateralOrbit_St': 1472, 'Supraglenoid_Dr': 11114, 'Supraglenoid_St': 4986,
    'SupraM2_Dr': 7491, 'SupraM2_St': 1363, 'Midmasseter_Dr': 11258,
    'Midmasseter_St': 5130, 'SubM2_Dr': 10025, 'SubM2_St': 3897,
}


def test_weights_and_old_values_preserved():
    from cranio.backend import gnm_backend as G
    old_mandibular = {'Pogonion', 'Gnathion', 'Menton', 'Infradentale_BuzaInf', 'Supramentale', 'Gonion_Dr', 'Gonion_St',
                      'Midmasseter_Dr', 'Midmasseter_St', 'SubM2_Dr', 'SubM2_St'}
    assert C.BY_ID['Infraorbitale_Right'].weight == 0.7 and C.BY_ID['Asterion_Left'].weight == 0.5
    assert C.BY_ID['Condylion_Left'].weight is None
    assert len(G.LABEL_TO_VERTEX) == 80
    assert len(OLD_48_VERTICES) == 48
    assert len({C.canonical_label(old) for old in OLD_48_VERTICES}) == 48
    for old, vertex in OLD_48_VERTICES.items():
        assert C.BY_ID[C.canonical_label(old)].gnm_vertex == vertex, old
    for lm in C.MARKERS[:48]:
        assert lm.mandibular == (any(a in old_mandibular for a in lm.aliases) or lm.id in old_mandibular)
        assert lm.vertex_rule == 'inherited gnm-v3-candidates-15'
    assert {lm.vertex_status for lm in C.MARKERS[48:]} == {'candidate_needs_review'}


def _norm(name):
    name = re.sub(r'[\s-]', '', name).lower()
    return {'lamda': 'lambda', 'ophistion': 'opisthion'}.get(name, name)


def test_author_table_definitions_verbatim():
    with open(TSV, encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    assert len(rows) == 38
    by_name = {}
    for lm in C.MARKERS:
        by_name.setdefault(_norm(lm.name), []).append(lm)
    for row in rows:
        matches = by_name[_norm(row['landmark'])]
        assert matches
        for lm in matches:
            assert lm.definition == row['definition'] and lm.type == row['type']
            assert lm.definition_source == 'author landmark table' and lm.abbr == row['abbr']


def test_load_rejects_duplicate_id_and_asymmetric_mirror(tmp_path):
    data = _raw()
    assert len(C.load_catalog(_write(tmp_path, data))) == 82
    dup = json.loads(json.dumps(data))
    dup['landmarks'][1]['id'] = dup['landmarks'][0]['id']
    with pytest.raises(ValueError):
        C.load_catalog(_write(tmp_path, dup))
    asym = json.loads(json.dumps(data))
    next(r for r in asym['landmarks'] if r['id'] == 'Gonion_Right')['mirror'] = 'Zygion_Left'
    with pytest.raises(ValueError):
        C.load_catalog(_write(tmp_path, asym))


@pytest.mark.parametrize('edit', [
    lambda d: d.update(revision='other'),
    lambda d: d['landmarks'][0].update(gnm_vertex=d['landmarks'][1]['gnm_vertex']),
    lambda d: d['landmarks'][0].update(aliases=['Rhinion']),
    lambda d: d['landmarks'][0].update(side='up'),
    lambda d: d['landmarks'][0].update(type='IV'),
    lambda d: d['landmarks'][0].update(unknown_field=1),
])
def test_load_rejects_invalid_rows(tmp_path, edit):
    data = _raw()
    edit(data)
    with pytest.raises(ValueError):
        C.load_catalog(_write(tmp_path, data))


@pytest.mark.skipif(not MODEL.exists(), reason='GNM model not available')
def test_model_mirror_pairs():
    from cranio.backend.gnm_backend import GNMBackend
    mirror = GNMBackend(str(MODEL)).load().mirror_indices
    for lm in C.MARKERS:
        if lm.side == 'midline':
            assert mirror[lm.gnm_vertex] == lm.gnm_vertex, lm.id
        elif lm.side == 'right':
            assert mirror[lm.gnm_vertex] == C.BY_ID[lm.mirror].gnm_vertex, lm.id
