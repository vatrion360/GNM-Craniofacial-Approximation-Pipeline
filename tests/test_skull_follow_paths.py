"""Skin follows skull in the live preview, Blender finalize, the guided fit and the exchange (C6)."""
import copy
import time

import numpy as np
import pytest

from cranio import guided_solver, workflow
from cranio.backend import GNMBackend
from cranio.export import export_obj
from cranio.finalize import finalize_snapshot
from cranio.io_csv import write_marker_csv_v4
from cranio.preview import fit_preview, fit_snapshot
from cranio.skull_follow import run as sf_run
from cranio.skull_follow.mesh import canonical_bone_mesh
from cranio.skull_follow.run import SkullFollowSettings, skull_follow_fit
from cranio.skull_follow.settings import with_block
from cranio.solver import Prior
from cranio.validation import sha256_file
from tests.skull_follow_synthetic import bone_mesh, setup
from tests.test_guided_solver import FRAME, chord_case, exported_rows

SETTINGS = dict(identity_subspace='all', prior_strength=1.0, prior_weight=1.0)


def _snapshot(radius=500.0):
    model, bone, _, field, obs = setup()
    records = {m.label: {'use_for_fit': True, 'bone_status': 'observed', 'tissue_depth_mm': m.depth_mm,
                         'bone_xyz_mm': list(m.bone_xyz)} for m in field.markers}
    snap = dict(labels=[o.label for o in obs], verts=np.array([o.vertex for o in obs]),
                targets=[list(o.target) for o in obs], weights=[1.0] * len(obs),
                sigma_n=[o.sigma_n for o in obs], sigma_t=[o.sigma_t for o in obs],
                constraints=[o.constraint for o in obs], normals=[list(o.normal) for o in obs],
                skull_follow=dict(bone=bone, radius_mm=radius, records=records, bone_positions={}))
    return model, bone, obs, records, snap


def test_preview_step1_only():
    model, bone, obs, records, snap = _snapshot()
    solution, skipped = fit_preview(model, snap, SETTINGS)
    live = skull_follow_fit(model, obs, (), Prior(), bone, records, {}, SkullFollowSettings.for_preview(500.0))
    assert skipped == [] and np.array_equal(solution.vertices, live.statistical.vertices)
    plain, _ = fit_preview(model, {k: v for k, v in snap.items() if k != 'skull_follow'}, SETTINGS)
    assert not np.array_equal(solution.vertices, plain.vertices)


def test_preview_reuses_the_bone_index():
    model, bone, _, _, snap = _snapshot()
    fit_preview(model, snap, SETTINGS)
    index = sf_run.index_for(bone)
    fit_preview(model, snap, SETTINGS)
    assert sf_run.index_for(bone) is index


def test_finalize_runs_all_steps():
    model, bone, obs, records, snap = _snapshot()
    stored, diagnostics = finalize_snapshot(model, snap, SETTINGS)
    full = skull_follow_fit(model, obs, (), Prior(), bone, records, {}, SkullFollowSettings(500.0))
    assert np.array_equal(stored, full.final_vertices.astype(np.float32))
    assert diagnostics['skull_follow']['step3']['c2_after'] == 0
    assert diagnostics['skull_follow']['passes'] == 3


def test_finalize_blocks_marker_flagged_after_correction(monkeypatch):
    model, _, obs, _, snap = _snapshot()
    monkeypatch.setattr(sf_run, 'flagged_after', lambda report: [obs[0].label])
    with pytest.raises(ValueError, match=f'Markers exceed their fit limit: {obs[0].label}'):
        finalize_snapshot(model, snap, SETTINGS)


def test_live_preview_time_on_the_synthetic_case():
    model, bone, _, _, snap = _snapshot()
    fit_preview(model, snap, SETTINGS)                     # builds and caches the bone index
    t0 = time.perf_counter()
    fit_preview(model, snap, SETTINGS)
    assert time.perf_counter() - t0 < .1


# --- Guided workflow and exchange (C6) ------------------------------------------------------

@pytest.fixture
def zoned_model(tmp_path):
    """mm_model of test_guided_solver plus one face zone over every vertex, so the field is fed."""
    rng = np.random.default_rng(71)
    points = rng.normal(size=(40, 3)) * .04
    groups = ['skin', 'skin_exterior', 'hockey_mask', 'forehead_region']
    path = tmp_path / 'zoned_model.npz'
    np.savez(path, template_vertex_positions=points.astype(np.float32),
             vertex_identity_basis=(rng.normal(size=(3, 40, 3)) * .002).astype(np.float32),
             triangles=np.array([[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11], [12, 13, 14]], dtype=np.int32),
             mirror_indices=np.arange(40, dtype=np.int32),
             vertex_groups=np.ones((len(groups), 40), dtype=np.float32), vertex_group_names=np.asarray(groups))
    return path


def _guided_case(tmp_path, model_path, radius=60.0):
    model = GNMBackend(str(model_path)).load()
    state = chord_case(model, sha256_file(model_path))
    state['skull']['craniometry'] = with_block(state['skull']['craniometry'], True, radius)
    state['diagnostic']['inputs'] = workflow.input_digest(state)
    # The bone: a closed 8 x 8 x 6 mm box under each marker's bone point, its top through that point,
    # so every entered depth (2 mm along +z) is the distance of the target to the nearest bone.
    verts, tris = [], []
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    for row in state['markers'].values():
        b = np.asarray(row['bone'], float)
        base = len(verts)
        verts += [b + [x, y, z] for x in (-4., 4.) for y in (-4., 4.) for z in (-6., 0.)]
        for a, c, d, e in quads:
            tris += [[base + a, base + d, base + c], [base + a, base + e, base + d]]
    bone = canonical_bone_mesh(np.array(verts), np.array(tris))
    skull = tmp_path / 'bone.obj'
    export_obj(str(skull), bone.vertices, bone.triangles)
    return model, state, bone, skull


def test_guided_face_equals_cli_face_bitwise(tmp_path, zoned_model, monkeypatch):
    import gnm_reconstruct
    from cranio import pipeline
    model, state, bone, skull = _guided_case(tmp_path, zoned_model)
    guided, _, report = guided_solver.deform(model, state, bone=bone)
    assert report['skull_follow']['field_marker_count'] > 0
    step3 = report['skull_follow']['step3']
    assert step3['c2_after'] <= len(step3['conflicts'])       # only fixed marker vertices may stay inside
    rows, meta = exported_rows(state, FRAME)
    csv = tmp_path / 'markers.csv'
    write_marker_csv_v4(csv, rows, meta)
    faces = []
    real = pipeline.export_obj

    def capture(path, vertices, triangles, **kwargs):
        faces.append((str(path), np.array(vertices, copy=True)))
        return real(path, vertices, triangles, **kwargs)
    monkeypatch.setattr(pipeline, 'export_obj', capture)
    output = tmp_path / 'cli' / 'face.obj'
    code = gnm_reconstruct.main(['--input', str(csv), '--npz', str(zoned_model), '--output', str(output),
                                 '--skull', str(skull), '--skull-normals-reviewed'])
    assert code == 0
    face = [v for path, v in faces if path.endswith('face.obj')]
    assert len(face) == 1 and np.array_equal(face[0], guided)


def test_guided_needs_the_bone_when_on(tmp_path, zoned_model):
    model, state, _, _ = _guided_case(tmp_path, zoned_model)
    with pytest.raises(ValueError, match='bone mesh'):
        guided_solver.deform(model, state)


def test_export_refuses_changed_skull_follow_settings(tmp_path, zoned_model):
    model, state, _, _ = _guided_case(tmp_path, zoned_model)
    rows, meta = exported_rows(state)
    write_marker_csv_v4(tmp_path / 'same.csv', rows, meta)
    changed = copy.deepcopy(meta)
    changed['craniometry'] = with_block(changed['craniometry'], True, 25.0)
    with pytest.raises(ValueError, match='Craniometry document differs'):
        write_marker_csv_v4(tmp_path / 'radius.csv', rows, changed)
    # A state fitted without the feature: the CSV document must not switch it on.
    plain = chord_case(model, sha256_file(zoned_model))
    del plain['skull']['craniometry']
    plain['skull']['donor_distances'] = []
    plain['diagnostic']['inputs'] = workflow.input_digest(plain)
    rows, meta = exported_rows(plain)
    meta['craniometry'] = dict(with_block(state['skull']['craniometry'], True, 60.0), bindings=[],
                               donor_distances=[])
    with pytest.raises(ValueError, match='Skin follows skull was not part'):
        write_marker_csv_v4(tmp_path / 'switched.csv', rows, meta)
