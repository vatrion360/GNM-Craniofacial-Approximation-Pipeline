import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from cranio.backend.gnm_backend import GNMBackend  # noqa: E402
from cranio.catalog import MARKERS  # noqa: E402

MODEL = ROOT / 'models' / 'gnm_head.npz'
SPARSE68 = ROOT / 'GNM-main' / 'gnm' / 'shape' / 'data' / 'landmarks' / 'head_sparse_68.txt'


@pytest.mark.skipif(not MODEL.exists() or not SPARSE68.exists(), reason='GNM model or landmarks not available')
def test_reproduces_catalog_candidates():
    from select_landmark_candidates import select_candidates
    existing = {lm.id: lm.gnm_vertex for lm in MARKERS if lm.vertex_status == 'inherited_needs_review'}
    assert len(existing) == 48
    result = select_candidates(GNMBackend(str(MODEL)).load(), SPARSE68, existing)
    checked = 0
    for lm in MARKERS:
        if lm.vertex_status == 'candidate_needs_review':
            assert result[lm.name][lm.side] == lm.gnm_vertex, lm.id
            checked += 1
    assert checked == 32
