import pytest

from cranio import craniometry as cm
from cranio.config import PipelineConfig
from cranio.pipeline import _fit_settings_warnings
from cranio.skull_follow import settings as sf
from tests.test_craniometry import case


@pytest.mark.parametrize('block', [
    {'enabled': True, 'radius_mm': 20.0}, {'enabled': False, 'radius_mm': 5}])
def test_block_validation_accepts(block):
    assert sf.validate_block(block) == block
    doc, _, _ = case()
    cm.validate_document(dict(doc, skull_follow=block))


@pytest.mark.parametrize('block', [
    {'enabled': True}, {'enabled': True, 'radius_mm': 20.0, 'sigma': 1.0},
    {'enabled': 1, 'radius_mm': 20.0}, {'enabled': True, 'radius_mm': 0.0},
    {'enabled': True, 'radius_mm': float('nan')}, {'enabled': True, 'radius_mm': True},
    {'enabled': True, 'radius_mm': '20'}, [True, 20.0]])
def test_block_validation_rejects(block):
    with pytest.raises(ValueError):
        sf.validate_block(block)
    doc, _, _ = case()
    with pytest.raises(ValueError):
        cm.validate_document(dict(doc, skull_follow=block))


def test_document_hash_unchanged_when_off():
    doc, _, _ = case()
    before = cm.document_sha256(doc)
    on = sf.with_block(doc, True, 20.0)
    assert on['skull_follow'] == {'enabled': True, 'radius_mm': 20.0}
    assert cm.document_sha256(on) != before
    assert cm.document_sha256(sf.with_block(on, False)) == before
    assert 'skull_follow' not in sf.with_block(on, False)


def test_resolution_rules():
    doc, _, _ = case()
    assert sf.resolve(doc) is None
    assert sf.resolve(None, True, 15.0) == {'enabled': True, 'radius_mm': 15.0}
    on = sf.with_block(doc, True, 20.0)
    assert sf.resolve(on) == {'enabled': True, 'radius_mm': 20.0}
    assert sf.resolve(on, True, 20.0) == {'enabled': True, 'radius_mm': 20.0}
    off = dict(doc, skull_follow={'enabled': False, 'radius_mm': 20.0})
    assert sf.resolve(off) is None


def test_cli_flags_conflict_with_document_block():
    doc, _, _ = case()
    on = sf.with_block(doc, True, 20.0)
    with pytest.raises(ValueError, match='authoritative'):
        sf.resolve(on, True, 25.0)
    off = dict(doc, skull_follow={'enabled': False, 'radius_mm': 20.0})
    with pytest.raises(ValueError, match='authoritative'):
        sf.resolve(off, True, 20.0)


def test_radius_required():
    with pytest.raises(ValueError, match='no default'):
        sf.resolve(None, True, None)
    with pytest.raises(ValueError, match='needs --skull-follow'):
        sf.resolve(None, False, 20.0)
    for bad in (0.0, -3.0, float('inf')):
        with pytest.raises(ValueError):
            sf.resolve(None, True, bad)


def _cfg(tmp_path, **kw):
    for name in ('m.csv', 'model.npz', 'skull.stl'):
        (tmp_path / name).write_text('x')
    base = dict(input=str(tmp_path / 'm.csv'), npz=str(tmp_path / 'model.npz'),
                output=str(tmp_path / 'out' / 'face.obj'))
    base.update(kw)
    return PipelineConfig(**base)


def test_skull_follow_requires_reviewed_normals(tmp_path):
    skull = str(tmp_path / 'skull.stl')
    with pytest.raises(ValueError, match='skull-normals-reviewed'):
        _cfg(tmp_path, skull=skull, skull_follow=True, depth_radius_mm=20.0).validate()
    with pytest.raises(ValueError, match='requires --skull'):
        _cfg(tmp_path, skull_follow=True, depth_radius_mm=20.0).validate()
    with pytest.raises(ValueError, match='no default'):
        _cfg(tmp_path, skull=skull, skull_normals_reviewed=True, skull_follow=True).validate()
    (tmp_path / 'out').mkdir()
    _cfg(tmp_path, skull=skull, skull_normals_reviewed=True, skull_follow=True, depth_radius_mm=20.0).validate()


def test_fit_settings_records_skull_follow():
    recorded = {'skull_follow': {'enabled': True, 'radius_mm': 20.0}}
    assert _fit_settings_warnings(recorded, {'skull_follow': {'enabled': True, 'radius_mm': 20.0}}) == []
    assert _fit_settings_warnings(recorded, {'skull_follow': None})
    assert _fit_settings_warnings({}, {'skull_follow': None}) == []     # older CSVs: nothing to compare
