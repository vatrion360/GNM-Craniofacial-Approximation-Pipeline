"""Skin follows skull in the real add-on: default document, live budget, finalize and C6.

Synthetic geometry on the official model (GNM_MODEL_PATH): every catalogue marker 5 mm above its
bone point, and a closed ellipsoid registered as the preserved bone, small enough that the mean
face clears it in places and sinks into it elsewhere. Engineering checks, not anatomical validation.
"""
import json
import os
from pathlib import Path
import subprocess
import time

import bpy
import numpy as np

# With skin follows skull on, the live tick runs two solves (markers, then step 1): about 170 ms in
# Blender 5.0 (NumPy 1.26) on the official model, against 100 ms for the plain preview. The author
# accepted this on 29.11.2026; this bound only guards against a regression.
ACCEPTED_LIVE_MS = 250.
# A shared GitHub-hosted runner cannot hold an interactive budget (Blender 4.5 there: the plain preview at 109-164 ms
# against well under 100 ms here). On it the bound is widened to catch only gross regressions.
SHARED_RUNNER_FACTOR = 3. if os.environ.get('GITHUB_ACTIONS') == 'true' else 1.
RUNTIME_TOLERANCE_MM = .001
RADIUS_MM = 30.


def _icosphere(subdivisions):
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
    return np.array(v), f


def check_default_document_unchanged(addon):
    """Off, or on without R, writes no block: an old case keeps its document and SHA-256."""
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Skull follow document')
    bpy.context.window.scene = scene
    cm, core = addon._core_module('blender_craniometry'), addon._core_module('craniometry')
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        before = core.document_sha256(cm.document(scene))
        settings = scene.gnm_skull_follow
        settings.enabled = True
        assert 'skull_follow' not in cm.document(scene) and core.document_sha256(cm.document(scene)) == before
        settings.radius_mm = RADIUS_MM
        doc = cm.document(scene)
        assert doc['skull_follow'] == {'enabled': True, 'radius_mm': RADIUS_MM}, doc.get('skull_follow')
        assert core.document_sha256(doc) != before
        settings.enabled = False
        assert core.document_sha256(cm.document(scene)) == before
        print('BLENDER_SKULL_FOLLOW_DOCUMENT_PASS: off or R unset leaves the document and SHA-256 unchanged')
    finally:
        bpy.context.window.scene = previous
        bpy.data.scenes.remove(scene)


def _skull_case(addon, scene, path):
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
    scene.gnm_settings.case_id = 'skull-follow-check'
    scene.gnm_settings.mandible_aligned = True
    scene.gnm_live.npz_path = path
    assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
    model = addon._LIVE.model
    mu = model.mu.astype(float)
    adapter = addon._core_module('blender_workflow')
    rng = np.random.default_rng(29)
    for label, vertex in addon._label_to_vertex_map().items():
        row = scene.gnm_markers.add()
        row.label, row.gnm_vertex_override, row.mapping_reviewed = label, vertex, True
        row.bone_status, row.tissue_source = 'observed', 'Synthetic software test'
        adapter.set_entered_depth(row, 5.)
        row.wf_sigma_n = row.wf_sigma_t = 2.
        target = mu[vertex] + rng.normal(size=3)
        for attr, point in (('target_empty', target), ('bone_empty', target - [0., 0., row.tissue_depth_mm])):
            obj = bpy.data.objects.new(f'{label} skull-follow {attr}', None)
            scene.collection.objects.link(obj)
            obj.location = point.tolist()
            setattr(row, attr, obj)
    unit, faces = _icosphere(5)
    centre = (mu.max(axis=0) + mu.min(axis=0)) / 2
    radii = .42 * (mu.max(axis=0) - mu.min(axis=0))
    mesh = bpy.data.meshes.new('Skull follow ellipsoid')
    mesh.from_pydata((centre + unit * radii).tolist(), [], faces)
    bone = bpy.data.objects.new('Skull follow ellipsoid', mesh)
    scene.collection.objects.link(bone)
    row = addon._register_bone_source(scene, bone)
    row.anatomy, row.normals_reviewed = 'CRANIUM', True
    bpy.context.view_layer.update()
    scene.gnm_skull_follow.enabled = True
    scene.gnm_skull_follow.radius_mm = RADIUS_MM
    return model


def check_live_step1_budget(addon, scene, repeats=7):
    addon._compute_fit(addon._build_snapshot(scene, cached=True))      # builds the bone mesh and index
    spans = []
    for _ in range(repeats):
        snap = addon._build_snapshot(scene, cached=True)
        assert 'skull_follow' in snap
        start = time.perf_counter()
        res = addon._compute_fit(snap)
        addon._apply_result(scene, res)
        spans.append(1000 * (time.perf_counter() - start))
        assert res['status'] == 'ok', res.get('error')
    median = float(np.median(spans))
    assert scene.gnm_skull_follow.status.startswith('Live step 1'), scene.gnm_skull_follow.status
    bound = ACCEPTED_LIVE_MS * SHARED_RUNNER_FACTOR
    assert median <= bound, (bound, spans)
    print(f'BLENDER_SKULL_FOLLOW_LIVE_PASS: step 1 live, fit + apply median {median:.1f} ms '
          f'(min {min(spans):.1f}); accepted bound {bound:g} ms (plain preview budget 100 ms)')


def _exclude_flagged(addon, scene, model):
    """Finalize refuses markers past their C1 limit, also after the correction (spec 5.5); exclude them
    with a reason, as the user would, until none is left. Returns the excluded labels."""
    preview, run = addon._core_module('preview'), addon._core_module('skull_follow.run')
    excluded = []
    for _ in range(6):
        solution, follow, _ = preview.fit_snapshot(model, addon._build_snapshot(scene),
                                                   addon._fit_settings(scene.gnm_live), live=False)
        flagged = sorted(set(solution.flagged) | set(run.flagged_after(follow.report)))
        if not flagged:
            return excluded
        for label in flagged:
            item = addon._marker_item(scene, label)
            item.use_for_fit, item.wf_exclusion = False, 'Synthetic check: flagged against the ellipsoid bone'
        excluded += flagged
    raise AssertionError(f'markers still flagged after excluding {excluded}')


def check_finalize_removes_skin_in_bone(addon, scene, model):
    preview, run = addon._core_module('preview'), addon._core_module('skull_follow.run')
    projection = addon._core_module('skull_follow.projection')
    try:
        result = bpy.ops.gnm.finalize_local()
    except RuntimeError as exc:
        assert 'Markers exceed their fit limit' in str(exc), exc
    else:
        assert result == {'CANCELLED'}, result
    excluded = _exclude_flagged(addon, scene, model)
    assert excluded, 'the synthetic case flags markers before exclusion'
    snap = addon._build_snapshot(scene)
    _, follow, _ = preview.fit_snapshot(model, snap, addon._fit_settings(scene.gnm_live), live=False)
    report = follow.report
    index = run.index_for(snap['skull_follow']['bone'])
    plain = addon._core_module('solver').solve(
        model, preview.observations_from_snapshot(snap)[0], snap.get('chords', ()))
    assert projection.c2_count(model, plain.vertices, index) > 0, 'the synthetic face must sink into the bone'
    before = set(scene.objects)
    assert bpy.ops.gnm.finalize_local() == {'FINISHED'}, scene.gnm_live.status_text
    finalized, = [o for o in scene.objects if o not in before]
    stored = addon._core_module('blender_postfit').coordinates(finalized.data.vertices)
    assert np.array_equal(stored, follow.final_vertices.astype(np.float32))
    step3 = report['step3']
    assert step3['c2_after'] <= len(step3['conflicts']), step3
    assert 'C2' in scene.gnm_skull_follow.report, scene.gnm_skull_follow.report
    print(f"BLENDER_SKULL_FOLLOW_FINALIZE_PASS: plain fit C2 {projection.c2_count(model, plain.vertices, index)}, "
          f"finalized C2 {step3['c2_after']} ({len(step3['conflicts'])} fixed markers); stored face = steps 1-3; "
          f"finalize refused {len(excluded)} flagged markers until excluded with a reason")
    return finalized, follow.final_vertices


def check_c6_skull_follow(addon, scene, directory, path, face):
    """The exported package (markers.csv with the document block, observed_bones.obj): read as the
    CLI reads it, in Blender's runtime, it gives the finalize face bit for bit; the CLI itself in its
    own environment (GNM_EXTERNAL_PYTHON) within 0.001 mm."""
    package = Path(directory) / 'skull-follow-package'
    package.mkdir()
    csv, bones = package / 'markers.csv', package / 'observed_bones.obj'
    addon._export_markers(scene, str(csv))
    addon._core_module('blender_skull_follow').export_bones(scene, str(bones), bpy.context.evaluated_depsgraph_get())
    io_csv, observations = addon._core_module('io_csv'), addon._core_module('observations')
    targets, _, meta = io_csv.read_marker_csv(csv, {}, {})
    block = {'enabled': True, 'radius_mm': RADIUS_MM}
    assert meta['craniometry']['skull_follow'] == block and meta['fit_settings']['skull_follow'] == block
    obs, _, _ = observations.from_csv(targets, meta)
    model = addon._LIVE.model
    settings = addon._fit_settings(scene.gnm_live)
    solver, identity = addon._core_module('solver'), addon._core_module('identity')
    prior = solver.build_prior(None, identity.active_components(model, settings['identity_subspace']),
                               settings['prior_strength'], settings['prior_weight'])
    run, mesh = addon._core_module('skull_follow.run'), addon._core_module('skull_follow.mesh')
    result = run.skull_follow_fit(model, obs, (), prior, mesh.read_bone_obj(str(bones)), meta['marker_records'],
                                  meta['bone_positions_mm'], run.SkullFollowSettings(RADIUS_MM))
    assert np.array_equal(result.final_vertices, face)
    runtimes = 'external CLI NOT TESTED: set GNM_EXTERNAL_PYTHON'
    python = os.environ.get('GNM_EXTERNAL_PYTHON')
    if python:
        out = Path(directory) / 'skull-follow-cli'
        process = subprocess.run(
            [python, str(Path(addon.__file__).with_name('gnm_reconstruct.py')), '--input', str(csv), '--npz', path,
             '--output', str(out / 'face.obj'), '--skull', str(bones), '--skull-normals-reviewed'],
            capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600,
            **addon._core_module('external_python').process_options())
        assert process.returncode == 0, process.stdout + process.stderr
        report = json.loads((out / 'face_report.json').read_text(encoding='utf-8'))
        assert report['skull_follow']['radius_mm'] == RADIUS_MM
        assert not any('Fit settings differ' in w for w in report['warnings']), report['warnings']
        vertices = np.array([line.split()[1:] for line in (out / 'face.obj').read_text().splitlines()
                             if line.startswith('v ')], dtype=float)
        gap = float(np.linalg.norm(vertices - face, axis=1).max())
        assert gap <= RUNTIME_TOLERANCE_MM, gap
        runtimes = (f"external CLI (NumPy {report['software']['numpy']} vs Blender's {np.__version__}): "
                    f"max vertex {gap:.3g} mm (OBJ 6 decimals) <= {RUNTIME_TOLERANCE_MM} mm")
    print(f'BLENDER_C6_SKULL_FOLLOW_PASS: package read as the CLI reads it gives the finalize face bit for bit '
          f'in Blender\'s runtime; {runtimes}')


def check_background_table(addon, scene, directory, path):
    """A background tissue table travels in the case document; the face Finalize would store equals the
    CLI's on the exported package (C6), and the report names the table depths."""
    tissue = addon._core_module('tissue')

    def row(central, sd):
        return dict(central_mm=central, estimator='mean', sd_mm=sd, p10_mm=None, p90_mm=None, n=20,
                    measurement_direction='bone_normal', direction_notes=None, notes='Synthetic software test',
                    provenance='user_supplied')

    document = tissue.empty_table('blender_background_check')
    document['landmarks'] = {'Nasion': row(6., 1.), 'Glabella': row(5.5, 1.), 'Pogonion': row(11., 1.5),
                             'Zygion_Left': row(7., 2.), 'Zygion_Right': row(7., 2.)}
    table = Path(directory) / 'background_table.json'
    table.write_text(json.dumps(tissue.validate_table(document)[0], indent=2) + chr(10), encoding='utf-8')
    scene.gnm_skull_follow.background_path = str(table)
    try:
        snap = addon._build_snapshot(scene)
        background = snap['skull_follow']['background']
        assert sorted(background['rows']) == sorted(document['landmarks']), background
        _, follow, _ = addon._core_module('preview').fit_snapshot(
            addon._LIVE.model, snap, addon._fit_settings(scene.gnm_live), None, live=False)
        assert sorted(follow.report['background']['markers']) == sorted(document['landmarks'])
        face = follow.final_vertices
        package = Path(directory) / 'skull-follow-background'
        package.mkdir()
        csv, bones = package / 'markers.csv', package / 'observed_bones.obj'
        addon._export_markers(scene, str(csv))
        addon._core_module('blender_skull_follow').export_bones(scene, str(bones), bpy.context.evaluated_depsgraph_get())
        meta = addon._core_module('io_csv').read_marker_csv(csv, {}, {})[2]
        assert meta['craniometry']['skull_follow']['background'] == background
        runtimes = 'external CLI NOT TESTED: set GNM_EXTERNAL_PYTHON'
        python = os.environ.get('GNM_EXTERNAL_PYTHON')
        if python:
            out = package / 'cli'
            process = subprocess.run(
                [python, str(Path(addon.__file__).with_name('gnm_reconstruct.py')), '--input', str(csv), '--npz',
                 path, '--output', str(out / 'face.obj'), '--skull', str(bones), '--skull-normals-reviewed'],
                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600,
                **addon._core_module('external_python').process_options())
            assert process.returncode == 0, process.stdout + process.stderr
            report = json.loads((out / 'face_report.json').read_text(encoding='utf-8'))
            assert report['skull_follow']['background']['markers'] == follow.report['background']['markers']
            vertices = np.array([line.split()[1:] for line in (out / 'face.obj').read_text().splitlines()
                                 if line.startswith('v ')], dtype=float)
            gap = float(np.linalg.norm(vertices - face, axis=1).max())
            assert gap <= RUNTIME_TOLERANCE_MM, gap
            runtimes = f'external CLI: max vertex {gap:.3g} mm <= {RUNTIME_TOLERANCE_MM} mm'
    finally:
        scene.gnm_skull_follow.background_path = ''
    print(f"BLENDER_SKULL_FOLLOW_BACKGROUND_PASS: {len(follow.report['background']['markers'])} table depths in the "
          f"document and the field; {runtimes}")


def run_skull_follow_checks(addon, directory):
    check_default_document_unchanged(addon)
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        print('SKULL FOLLOW LIVE/FINALIZE/C6 NOT TESTED: set GNM_MODEL_PATH')
        return
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Skull follow checks')
    bpy.context.window.scene = scene
    meshes = []
    try:
        model = _skull_case(addon, scene, path)
        finalized, face = check_finalize_removes_skin_in_bone(addon, scene, model)
        meshes.append(finalized.data)
        check_c6_skull_follow(addon, scene, directory, path, face)
        check_background_table(addon, scene, directory, path)
        check_live_step1_budget(addon, scene)
    finally:
        bpy.context.window.scene = previous
        addon._stop_live()
        addon._LIVE.__init__()
        owned = {o.data for o in scene.objects if o.type == 'MESH'}
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in owned | set(meshes):
            if mesh.name in bpy.data.meshes and not mesh.users:
                bpy.data.meshes.remove(mesh)
