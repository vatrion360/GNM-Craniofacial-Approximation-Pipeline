"""One authoritative chord set from the craniometry document."""
import copy
import pytest
from cranio import craniometry as cm
from cranio.solver import Chord
from tests.test_craniometry import case


def resolve(doc, records, bones):
    return cm.resolve_chords(doc, ['right', 'left'], [0, 1], [[65., 0, 0], [-65., 0, 0]],
                             records, bones, 'a' * 64)


def reviewed_case(sigma=1.5, **extra):
    doc, records, bones = case()
    doc['bindings'][0].update(target_mode='reviewed_prediction', target_mm=130., sigma_mm=sigma, influence=0.5, **extra)
    return doc, records, bones


def donor_row(**changes):
    row = dict(name='A - B', vertices=[10, 20], bone_mm=100., offset_mm=4., sigma_mm=1.5, endpoints=[])
    row.update(changes)
    return row


def test_enabled_donor_distance_becomes_chord():
    doc, records, bones = case()
    doc['bindings'] = []
    doc['donor_distances'] = [donor_row()]
    chords, skipped = resolve(doc, records, bones)
    assert chords == [Chord('A - B', (10, 20), 104., 1.5)]
    assert skipped == []


def test_donor_row_with_issue_or_no_bone_is_skipped():
    doc, records, bones = case()
    doc['bindings'] = []
    doc['donor_distances'] = [donor_row(name='bad', issue='Choose two distinct GNM vertices'),
                              donor_row(name='nobone', bone_mm=None)]
    chords, skipped = resolve(doc, records, bones)
    assert chords == []
    assert dict(skipped)['bad'] == 'Choose two distinct GNM vertices'
    assert 'nobone' in dict(skipped)


def test_statistical_flag_is_ignored():
    doc, records, bones = case()
    doc['bindings'] = []
    doc['statistical_distances'] = [dict(codes=['eu_R', 'eu_L'], vertices=[3, 4], offset_mm=0., sigma_mm=1.5)]
    assert resolve(doc, records, bones) == ([], [])
    cm.validate_document(doc)


def test_binding_skin_markers_mode_is_refused():
    doc, records, bones = case()
    with pytest.raises(ValueError, match='depends on the markers'):
        resolve(doc, records, bones)
    doc['bindings'][0]['enabled'] = False
    assert resolve(doc, records, bones) == ([], [])


def test_reviewed_binding_becomes_chord():
    doc, records, bones = reviewed_case()
    chords, skipped = resolve(doc, records, bones)
    assert chords == [Chord('eu-eu', (0, 1), 130., 1.5, 0.5)]
    assert skipped == []
    assert doc == reviewed_case()[0]


@pytest.mark.parametrize('sigma', [0, None])
def test_missing_sigma_is_skipped(sigma):
    doc, records, bones = reviewed_case(sigma=sigma)
    doc['donor_distances'] = [donor_row(sigma_mm=sigma)]
    chords, skipped = resolve(doc, records, bones)
    assert chords == []
    assert sorted(skipped) == [('A - B', cm.CHORD_SIGMA_SKIP), ('eu-eu', cm.CHORD_SIGMA_SKIP)]
    del doc['bindings'][0]['sigma_mm'], doc['donor_distances'][0]['sigma_mm']
    assert resolve(doc, records, bones)[0] == []


def test_legacy_two_mm_needs_confirmation():
    doc, records, bones = reviewed_case(sigma=2.)
    doc['donor_distances'] = [donor_row(sigma_mm=2.)]
    chords, skipped = resolve(doc, records, bones)
    assert chords == []
    assert sorted(skipped) == [('A - B', cm.CHORD_SIGMA_UNCONFIRMED), ('eu-eu', cm.CHORD_SIGMA_UNCONFIRMED)]
    doc['bindings'][0]['sigma_confirmed'] = True
    doc['donor_distances'][0]['sigma_confirmed'] = True
    chords, skipped = resolve(doc, records, bones)
    assert sorted(c.name for c in chords) == ['A - B', 'eu-eu'] and skipped == []


def test_sigma_confirmed_must_be_boolean():
    doc, records, bones = reviewed_case(sigma_confirmed='yes')
    with pytest.raises(ValueError, match='sigma_confirmed'):
        cm.validate_document(doc)
    doc, _, _ = reviewed_case(sigma_confirmed=True)
    doc['donor_distances'] = [donor_row(sigma_confirmed=1)]
    with pytest.raises(ValueError, match='sigma_confirmed'):
        cm.validate_document(doc)


def test_excluded_marker_binding_is_reported_as_skipped():
    doc, records, bones = reviewed_case()
    chords, skipped = cm.resolve_chords(doc, ['right'], [0], [[65., 0, 0]], records, bones, 'a' * 64)
    assert chords == []
    assert skipped == [('eu-eu', 'skin endpoint not included in fit')]


def test_duplicate_enabled_binding_is_refused():
    doc, records, bones = reviewed_case()
    doc['bindings'].append(dict(doc['bindings'][0]))
    with pytest.raises(ValueError, match='duplicate'):
        resolve(doc, records, bones)


def test_non_dict_binding_row_raises_value_error():
    doc, records, bones = reviewed_case()
    doc['bindings'].append('x')
    with pytest.raises(ValueError):
        resolve(doc, records, bones)


def test_donor_donor_duplicate_pair_is_refused():
    doc, records, bones = case()
    doc['bindings'] = []
    doc['donor_distances'] = [donor_row(name='one'), donor_row(name='two', vertices=[20, 10])]
    with pytest.raises(ValueError, match='duplicate skin vertex pair'):
        resolve(doc, records, bones)


def test_binding_donor_duplicate_pair_is_refused():
    doc, records, bones = reviewed_case()
    doc['donor_distances'] = [donor_row(vertices=[1, 0])]
    with pytest.raises(ValueError, match='duplicate skin vertex pair'):
        resolve(doc, records, bones)


@pytest.mark.parametrize('sigma', [0, 0., None, 'missing'])
def test_validate_document_accepts_sigma_not_entered(sigma):
    doc, records, bones = reviewed_case(sigma=sigma)
    doc['donor_distances'] = [donor_row(sigma_mm=sigma)]
    if sigma == 'missing':
        del doc['bindings'][0]['sigma_mm'], doc['donor_distances'][0]['sigma_mm']
    cm.validate_document(doc)
    cm.control_protocol(doc)
    chords, skipped = resolve(doc, records, bones)
    assert chords == []
    assert sorted(skipped) == [('A - B', cm.CHORD_SIGMA_SKIP), ('eu-eu', cm.CHORD_SIGMA_SKIP)]


@pytest.mark.parametrize('sigma', [-1., float('nan'), float('inf'), True])
@pytest.mark.parametrize('where', ['binding', 'donor'])
def test_invalid_sigma_still_raises(sigma, where):
    doc, records, bones = reviewed_case()
    doc['donor_distances'] = [donor_row()]
    row = doc['bindings'][0] if where == 'binding' else doc['donor_distances'][0]
    row['sigma_mm'] = sigma
    with pytest.raises(ValueError, match='sigma_mm'):
        cm.validate_document(doc)
    with pytest.raises(ValueError, match='sigma_mm'):
        resolve(doc, records, bones)
