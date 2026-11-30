"""Unified solver in the add-on: explicit weight, declared sigma, CSV v4, live skips, chord sigma.

Run with blender -b --factory-startup --python tools/blender_solver_checks.py
(optionally followed by `-- <addon zip>`). GNM_MODEL_PATH selects the model; the default is
models/gnm_head.npz. Exits with code 1 at the first failed check.
Synthetic geometry; this is a software check, not anatomy.
"""
import importlib
import os
from pathlib import Path
import sys
import tempfile
import traceback
from zipfile import ZipFile

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path(os.environ.get('GNM_MODEL_PATH') or ROOT/'models'/'gnm_head.npz')


def _new_scene(name):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
    scene.gnm_settings.mandible_aligned = True
    scene.gnm_live.npz_path = str(MODEL)
    return scene


def _remove_scene(scene, previous):
    bpy.context.window.scene = previous
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.scenes.remove(scene)


def _labels(addon, count):
    return sorted(addon._label_to_vertex_map())[:count]


def _place(addon, scene, label, skin, normal=(0., 0., 1.), depth=5.):
    """Bone point, entered depth and skin target along `normal`: the marker enters the fit."""
    item = addon._marker_item(scene, label) or addon._add_marker(scene, label)
    addon._core_module('blender_workflow').set_entered_depth(item, depth)
    skin, normal = np.asarray(skin, float), np.asarray(normal, float)
    for attr, xyz in (('bone_empty', skin - depth*normal), ('target_empty', skin)):
        obj = bpy.data.objects.new(label + attr, None)
        scene.collection.objects.link(obj)
        obj.location = xyz.tolist()
        setattr(item, attr, obj)
    item.bone_empty['gnm_normal'] = normal.tolist()
    item.mapping_reviewed = True
    item.tissue_source = 'Synthetic software fixture; not anatomical evidence'
    return item


def check_weight_of_defaults_to_one(addon):
    """w is the marker's own fit_weight, or 1; the catalog confidence never reaches it."""
    weights = addon._MARKER_DATA.CONFIDENCE_WEIGHTS
    label = next(label for label in sorted(addon._label_to_vertex_map()) if weights.get(label, 1.) != 1.)
    previous = bpy.context.window.scene
    scene = _new_scene('Solver weight checks')
    try:
        item = addon._add_marker(scene, label)
        assert addon._weight_of(label) == 1.
        assert addon._weight_of(label, item) == 1.
        assert addon._marker_terms(scene, item)[1] == 1.
        item.fit_weight = .5
        assert addon._weight_of(label, item) == .5 and addon._marker_terms(scene, item)[1] == .5
        print(f'BLENDER_SOLVER_WEIGHT_PASS: {label} catalog {weights[label]:g} -> w 1; fit_weight .5 -> w .5')
    finally:
        _remove_scene(scene, previous)


def check_declare_sigma_fills_only_empty_fields(addon):
    """The case declaration fills only sigma still at 0, on placed included markers, and is recorded."""
    previous = bpy.context.window.scene
    scene = _new_scene('Solver sigma declaration checks')
    try:
        a, b, c, d, e = _labels(addon, 5)
        for i, label in enumerate((a, b, c, d)):
            _place(addon, scene, label, (10.*i, 0., 0.))
        addon._add_marker(scene, e)  # not placed
        items = {label: addon._marker_item(scene, label) for label in (a, b, c, d, e)}
        items[b].wf_sigma_n = 3.
        items[c].wf_sigma_n, items[c].wf_sigma_t = 2., 2.
        items[d].use_for_fit = False
        bpy.context.view_layer.update()
        for sigma_n, sigma_t in ((0., 1.), (1., 0.)):
            try:
                result = bpy.ops.gnm.declare_sigma(sigma_n_mm=sigma_n, sigma_t_mm=sigma_t)
            except RuntimeError as exc:
                assert 'above 0' in str(exc), exc
            else:
                assert result == {'CANCELLED'}, result
        assert 'gnm_sigma_declaration' not in scene
        assert all(items[label].wf_sigma_t == 0. for label in (a, b, d, e))
        assert bpy.ops.gnm.declare_sigma(sigma_n_mm=1.5, sigma_t_mm=1.) == {'FINISHED'}
        sigma = {label: (item.wf_sigma_n, item.wf_sigma_t) for label, item in items.items()}
        assert sigma == {a: (1.5, 1.), b: (3., 1.), c: (2., 2.), d: (0., 0.), e: (0., 0.)}, sigma
        first = dict(sigma_n_mm=1.5, sigma_t_mm=1., labels=[a, b])
        assert [entry.to_dict() for entry in scene['gnm_sigma_declaration']] == [first]
        # A second declaration is appended; it fills only what is still empty.
        items[d].use_for_fit = True
        assert bpy.ops.gnm.declare_sigma(sigma_n_mm=2.5, sigma_t_mm=.5) == {'FINISHED'}
        sigma = {label: (item.wf_sigma_n, item.wf_sigma_t) for label, item in items.items()}
        assert sigma == {a: (1.5, 1.), b: (3., 1.), c: (2., 2.), d: (2.5, .5), e: (0., 0.)}, sigma
        assert ([entry.to_dict() for entry in scene['gnm_sigma_declaration']]
                == [first, dict(sigma_n_mm=2.5, sigma_t_mm=.5, labels=[d])])
        print('BLENDER_SOLVER_DECLARE_SIGMA_PASS: only empty sigma on placed, included markers; '
              'two declarations recorded in order')
    finally:
        _remove_scene(scene, previous)


def check_export_markers_writes_v4_sigma_constraint_normal(addon, directory):
    """Each row carries its sigma, constraint and surface normal; the reader gets the snapshot's observations."""
    io_csv = addon._core_module('io_csv')
    observations = addon._core_module('observations')
    preview = addon._core_module('preview')
    previous = bpy.context.window.scene
    scene = _new_scene('Solver CSV v4 checks')
    try:
        labels = _labels(addon, 5)
        normals = [(0., 0., 1.), (0., 1., 0.), (1., 0., 0.), (0., 0., 1.), (0., -1., 0.)]
        for i, (label, normal) in enumerate(zip(labels, normals)):
            _place(addon, scene, label, (25.*i, 5.*i, 3.*(i % 2)), normal)
        # Adding to a collection can move its items: look them up again.
        items = [addon._marker_item(scene, label) for label in labels]
        full, normal_only, unentered, without_normal, minimum = items
        full.wf_sigma_n, full.wf_sigma_t = 2., 1.
        normal_only.wf_sigma_n, normal_only.wf_constraint = 1.5, 'NORMAL'
        unentered.wf_constraint = 'MINIMUM'
        without_normal.wf_sigma_n = without_normal.wf_sigma_t = 1.
        del without_normal.bone_empty['gnm_normal']
        minimum.wf_sigma_n, minimum.wf_constraint = .5, 'MINIMUM'
        bpy.context.view_layer.update()
        path = Path(directory)/'solver-v4.csv'
        addon._export_markers(scene, str(path))
        assert path.read_text(encoding='utf-8').splitlines()[0] == io_csv.V4_MAGIC
        targets, _, meta = io_csv.read_marker_csv(path, {}, {})
        assert meta['version'] == 4 and 'sigma_declaration' not in meta
        assert meta['fit_settings'] == dict(prior_strength=1., prior_weight=None, identity_subspace='all',
                                            prior_sha256=None, craniometry_sha256=None), meta['fit_settings']
        assert [t.weight for t in targets] == [1.]*5
        records = meta['marker_records']
        expected = [(2., 1., 'FULL'), (1.5, None, 'NORMAL'), (None, None, 'MINIMUM'), (1., 1., 'FULL'),
                    (.5, None, 'MINIMUM')]
        for label, values, normal in zip(labels, expected, normals):
            record = records[label]
            assert (record['sigma_n_mm'], record['sigma_t_mm'], record['constraint']) == values, (label, record)
            if label == without_normal.label:
                assert record['normal'] is None
            else:
                np.testing.assert_allclose(record['normal'], normal, atol=1e-7)
        # The CLI reader builds exactly the observations of the live snapshot.
        from_csv, csv_skipped, provenance = observations.from_csv(targets, meta)
        live, live_skipped = preview.observations_from_snapshot(addon._build_snapshot(scene))
        assert provenance['sigma_source'] == 'per_marker_csv' and csv_skipped == live_skipped
        assert live_skipped == [(unentered.label, observations.SIGMA_SKIP_REASON)]
        assert from_csv == live
        assert bpy.ops.gnm.declare_sigma(sigma_n_mm=1., sigma_t_mm=1.) == {'FINISHED'}
        addon._export_markers(scene, str(path))
        _, _, meta = io_csv.read_marker_csv(path, {}, {})
        assert meta['sigma_declaration'] == [dict(sigma_n_mm=1., sigma_t_mm=1.,
                                                  labels=[normal_only.label, unentered.label, minimum.label])]
        assert meta['marker_records'][unentered.label]['sigma_n_mm'] == 1.
        print('BLENDER_SOLVER_CSV_V4_PASS: sigma, constraint and surface normal per row; '
              'fit_settings and declaration in metadata; reader observations equal the snapshot')
    finally:
        _remove_scene(scene, previous)


def check_export_records_prior_weight(addon, directory):
    """With a demographic prior, preview and finalize use prior_strength x prior_weight: the CSV records both."""
    io_csv = addon._core_module('io_csv')
    previous = bpy.context.window.scene
    scene = _new_scene('Solver prior weight checks')
    try:
        for i, label in enumerate(_labels(addon, 4)):
            _place(addon, scene, label, (10.*i, 0., 0.))
        prior_file = Path(directory)/'prior_MALE_WHITE.npz'
        np.savez(prior_file, mean=np.zeros(253), scale=np.ones(253), n_samples=1)  # synthetic; only hashed here
        st = scene.gnm_live
        st.prior_dir, st.prior_weight, st.prior_strength = str(directory), .5, 2.
        st.prior_sex, st.prior_ethnicity = 'MALE', 'WHITE'
        bpy.context.view_layer.update()
        path = Path(directory)/'solver-prior.csv'
        addon._export_markers(scene, str(path))
        _, _, meta = io_csv.read_marker_csv(path, {}, {})
        expected = dict(prior_strength=2., prior_weight=.5, identity_subspace='all', craniometry_sha256=None,
                        prior_sha256=addon._core_module('validation').sha256_file(prior_file))
        assert meta['fit_settings'] == expected, meta['fit_settings']
        print('BLENDER_SOLVER_PRIOR_WEIGHT_PASS: fit_settings records the prior weight with a demographic prior')
    finally:
        addon._LIVE.prior = None
        _remove_scene(scene, previous)


def check_snapshot_derives_missing_normal(addon, directory):
    """Without a surface normal the snapshot uses observations.derive_normal, as the CLI reader does."""
    io_csv = addon._core_module('io_csv')
    observations = addon._core_module('observations')
    preview = addon._core_module('preview')
    previous = bpy.context.window.scene
    scene = _new_scene('Solver derived normal checks')
    try:
        labels = _labels(addon, 4)
        for i, label in enumerate(labels):
            # The last marker has a 0 mm depth: bone and target coincide, so no normal can be derived.
            _place(addon, scene, label, (10.*i, 20., 30.), (0., 1., 0.), depth=0. if i == 3 else 5.)
        items = [addon._marker_item(scene, label) for label in labels]
        for item in items:
            item.wf_sigma_n, item.wf_sigma_t = 2., 1.  # anisotropic: a normal is required
        for item in items[2:]:
            del item.bone_empty['gnm_normal']
        bpy.context.view_layer.update()
        snap = addon._build_snapshot(scene)
        assert snap['normals'] == [(0., 1., 0.)]*3 + [None], snap['normals']
        live, live_skipped = preview.observations_from_snapshot(snap)
        assert live_skipped == [(labels[3], observations.NORMAL_SKIP_REASON)]
        path = Path(directory)/'derived-normal.csv'
        addon._export_markers(scene, str(path))
        targets, _, meta = io_csv.read_marker_csv(path, {}, {})
        # The CSV keeps the surface normal column empty; the reader derives the same normal.
        assert [meta['marker_records'][label]['normal'] for label in labels[2:]] == [None, None]
        from_csv, csv_skipped, _ = observations.from_csv(targets, meta)
        assert from_csv == live and csv_skipped == live_skipped
        print('BLENDER_SOLVER_DERIVED_NORMAL_PASS: missing surface normal -> bone-to-target direction, '
              'as the CLI reader; no depth -> skipped')
    finally:
        _remove_scene(scene, previous)


def check_live_result_reports_sigma_skips(addon):
    """The live result names each skipped marker with its reason and replaces lambda with solver fields."""
    reason = addon._core_module('observations').SIGMA_SKIP_REASON
    previous = bpy.context.window.scene
    scene = _new_scene('Solver live skip checks')
    try:
        assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
        model, mapping = addon._LIVE.model, addon._label_to_vertex_map()
        labels = _labels(addon, 8)
        for label in labels:
            _place(addon, scene, label, model.mu[mapping[label]])
        items = [addon._marker_item(scene, label) for label in labels]
        for item in items[:6]:
            item.wf_sigma_n = item.wf_sigma_t = 1.
        bpy.context.view_layer.update()
        result = addon._compute_fit(addon._build_snapshot(scene))
        assert result['status'] == 'ok', result.get('error')
        assert sorted(result['skipped']) == sorted((label, reason) for label in labels[6:]), result['skipped']
        assert result['n'] == 6 and result['converged'] and result['iterations'] >= 1
        assert result['flagged'] == [] and result['rms'] < .1
        assert not {'lam', 'lam_src', 'n_clip', 'scale'} & set(result)
        addon._apply_result(scene, result)
        st = scene.gnm_live
        assert 'converged' in st.status_text and 'lambda' not in st.status_text, st.status_text
        assert reason in st.fit_notes and all(label in st.fit_notes for label in labels[6:]), st.fit_notes
        # Fewer than three FULL markers with sigma: the solver's own message reaches the panel.
        for item in items[2:6]:
            item.wf_sigma_n = item.wf_sigma_t = 0.
        result = addon._compute_fit(addon._build_snapshot(scene))
        assert result['status'] == 'error' and 'three non-collinear FULL markers' in result['error'], result
        assert len(result['skipped']) == 6
        addon._apply_result(scene, result)
        assert 'three non-collinear FULL markers' in st.status_text and reason in st.fit_notes, st.status_text
        print('BLENDER_SOLVER_LIVE_SKIPS_PASS: skipped markers and reasons, converged/iterations/flagged, solver error shown')
    finally:
        addon._gnm_live_on_load_post(None)
        _remove_scene(scene, previous)


def check_legacy_chord_sigma_is_unconfirmed(addon):
    """An old 2 mm chord sigma is kept but skipped until the user enters it again; new ones start at 0."""
    core = addon._core_module('craniometry')
    module = addon._core_module('blender_craniometry')
    previous = bpy.context.window.scene
    scene = _new_scene('Solver chord sigma checks')
    try:
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        binding = scene.gnm_cranial_bindings['eu-eu']
        assert binding.sigma_mm == 0. and binding.is_property_set('sigma_mm') and not binding.sigma_confirmed
        mesh = bpy.data.meshes.new('Synthetic preserved vault')
        mesh.from_pydata([(-80, -20, 0), (80, -20, 0), (80, 20, 0), (-80, 20, 0)], [], [(0, 1, 2), (0, 2, 3)])
        vault = bpy.data.objects.new('Preserved vault', mesh)
        scene.collection.objects.link(vault)
        addon._register_bone_source(scene, vault).anatomy = 'CRANIUM'
        bpy.context.view_layer.update()
        for code, x in (('eu_R', 60.), ('eu_L', -60.)):
            module.place_point(bpy.context, scene.gnm_cranial_points[code], Vector((x, 0, 0)), vault)
            scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find(code)
            assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
        # A distance saved by an earlier version never stored its 2 mm default.
        old = scene.gnm_donor_distances.add()
        old.point_a, old.point_b, old.vertex_a, old.vertex_b = 'eu_R', 'eu_L', 2, 3
        assert not old.is_property_set('sigma_mm')
        binding.property_unset('sigma_mm')
        addon._migrate_scenes()
        assert old.sigma_mm == 2. and not old.sigma_confirmed
        assert binding.sigma_mm == 2. and not binding.sigma_confirmed
        name = 'eu_R – eu_L'
        snap = addon._build_snapshot(scene)
        assert snap['chords'] == [] and (name, core.CHORD_SIGMA_UNCONFIRMED) in snap['chords_skipped'], snap
        document = module.document(scene)
        assert document['donor_distances'][0]['sigma_confirmed'] is False
        assert 'statistical_distances' not in document
        assert all(row['sigma_confirmed'] is False for row in document['bindings'])
        # Entering the same 2 mm again confirms it; the chord enters the fit.
        old.sigma_mm = 2.
        assert old.sigma_confirmed
        chord, = addon._build_snapshot(scene)['chords']
        assert (chord.name, chord.vertices, chord.target_mm, chord.sigma_mm) == (name, (2, 3), 120., 2.), chord
        assert module.document(scene)['donor_distances'][0]['sigma_confirmed'] is True
        old.sigma_mm = 0.
        assert (name, core.CHORD_SIGMA_SKIP) in addon._build_snapshot(scene)['chords_skipped']
        # A distance added now starts at 0 mm (not entered); reopening never turns it into 2 mm.
        scene.gnm_craniometry.active_measurement = scene.gnm_cranial_bindings.find('ba-b')
        assert bpy.ops.gnm.craniometry(action='ADD_DISTANCE') == {'FINISHED'}
        new = scene.gnm_donor_distances[-1]
        addon._migrate_scenes()
        assert new.sigma_mm == 0. and new.is_property_set('sigma_mm') and not new.sigma_confirmed
        print('BLENDER_SOLVER_CHORD_SIGMA_PASS: legacy 2 mm kept unconfirmed and skipped; '
              'confirmed on entry; new chords start not entered')
    finally:
        _remove_scene(scene, previous)


def check_chord_sigma_migration_survives_a_bad_scene(addon):
    """A scene whose chord sigma migration fails does not stop the migration of the other scenes."""
    module = addon._core_module('blender_craniometry')
    previous = bpy.context.window.scene
    # Scenes migrate in name order: the failing one comes first.
    bad, good = _new_scene('Solver migration 1 failing'), _new_scene('Solver migration 2 intact')
    original = module.keep_legacy_sigma

    def failing(scene):
        if scene == bad:
            raise RuntimeError('Synthetic chord sigma migration failure')
        return original(scene)

    try:
        rows = [scene.gnm_donor_distances.add() for scene in (bad, good)]
        assert not any(row.is_property_set('sigma_mm') for row in rows)
        module.keep_legacy_sigma = failing
        addon._migrate_scenes()
        assert not bad.gnm_donor_distances[0].is_property_set('sigma_mm')
        assert good.gnm_donor_distances[0].sigma_mm == 2. and not good.gnm_donor_distances[0].sigma_confirmed
        print('BLENDER_SOLVER_MIGRATION_GUARD_PASS: one failing scene, the next one still migrated')
    finally:
        module.keep_legacy_sigma = original
        _remove_scene(good, previous)
        _remove_scene(bad, previous)


def check_snapshot_chords_equal_cli_without_endpoint_sigma(addon, directory):
    """C6: a reviewed binding whose skin endpoint has no sigma is skipped by the snapshot, as by the CLI."""
    core = addon._core_module('craniometry')
    module = addon._core_module('blender_craniometry')
    io_csv = addon._core_module('io_csv')
    observations = addon._core_module('observations')
    previous = bpy.context.window.scene
    scene = _new_scene('Solver chord endpoint checks')
    try:
        scene.gnm_settings.normal_mode = 'FACE'
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        mesh = bpy.data.meshes.new('Synthetic preserved vault')
        mesh.from_pydata([(-80, -20, 0), (80, -20, 0), (80, 20, 0), (-80, 20, 0)], [], [(0, 1, 2), (0, 2, 3)])
        vault = bpy.data.objects.new('Preserved vault', mesh)
        scene.collection.objects.link(vault)
        addon._register_bone_source(scene, vault).anatomy = 'CRANIUM'
        bpy.context.view_layer.update()
        for code, x, vertex in (('eu_R', 60., 0), ('eu_L', -60., 1)):
            point = scene.gnm_cranial_points[code]
            module.place_point(bpy.context, point, Vector((x, 0, 0)), vault)
            scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find(code)
            assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
            point.skin_vertex, point.skin_depth_mm = vertex, 5.
            point.tissue_source = 'Synthetic software fixture; not anatomical evidence'
            assert bpy.ops.gnm.craniometry(action='SKIN') == {'FINISHED'}
            marker = scene.gnm_markers[-1]
            marker.mapping_reviewed = marker.use_for_fit = True
        binding = scene.gnm_cranial_bindings['eu-eu']
        binding.marker_a, binding.marker_b = 'Cranio_eu_R', 'Cranio_eu_L'
        binding.method = 'Synthetic documented skin-distance prediction'
        binding.target_mode, binding.target_mm, binding.sigma_mm = 'reviewed_prediction', 130., 2.
        binding.mapping_reviewed = binding.enabled = True
        right = addon._marker_item(scene, 'Cranio_eu_R')
        right.wf_sigma_n = right.wf_sigma_t = 1.   # the other endpoint has no sigma
        bpy.context.view_layer.update()
        path = Path(directory)/'chord-endpoints.csv'

        def cli_chords():
            """pipeline.chords_for on the exported CSV v4: the chords of the markers the reader fits."""
            addon._export_markers(scene, str(path))
            targets, _, meta = io_csv.read_marker_csv(path, {}, {})
            fitted, _, _ = observations.from_csv(targets, meta)
            document = dict(meta['craniometry'], bone_sources=meta.get('bone_sources', []))
            return core.resolve_chords(document, [o.label for o in fitted], [o.vertex for o in fitted],
                                       [o.target for o in fitted], meta['marker_records'],
                                       meta['bone_positions_mm'], meta['model_sha256'])

        snap = addon._build_snapshot(scene)
        assert snap['labels'] == ['Cranio_eu_R', 'Cranio_eu_L'], snap['labels']
        assert snap['chords'] == [] and snap['chords_skipped'] == [('eu-eu', 'skin endpoint not included in fit')], snap
        assert (snap['chords'], snap['chords_skipped']) == cli_chords()
        left = addon._marker_item(scene, 'Cranio_eu_L')
        left.wf_sigma_n = left.wf_sigma_t = 1.
        snap = addon._build_snapshot(scene)
        chord, = snap['chords']
        assert (chord.name, chord.vertices, chord.target_mm, chord.sigma_mm) == ('eu-eu', (0, 1), 130., 2.), chord
        assert (snap['chords'], snap['chords_skipped']) == cli_chords()
        print('BLENDER_SOLVER_CHORD_ENDPOINT_PASS: an endpoint without sigma skips its chord as in the CLI; '
              'the chord passes through once both endpoints are fitted')
    finally:
        _remove_scene(scene, previous)


def run_solver_checks(addon, directory):
    check_weight_of_defaults_to_one(addon)
    check_declare_sigma_fills_only_empty_fields(addon)
    check_export_markers_writes_v4_sigma_constraint_normal(addon, directory)
    check_export_records_prior_weight(addon, directory)
    check_snapshot_derives_missing_normal(addon, directory)
    check_live_result_reports_sigma_skips(addon)
    check_legacy_chord_sigma_is_unconfirmed(addon)
    check_chord_sigma_migration_survives_a_bad_scene(addon)
    check_snapshot_chords_equal_cli_without_endpoint_sigma(addon, directory)
    print('BLENDER_SOLVER_PASS')


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    extracted = None
    try:
        if '--' in sys.argv:
            archive = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
            extracted = tempfile.TemporaryDirectory()
            with ZipFile(archive) as bundle:
                bundle.extractall(extracted.name)
            sys.path.insert(0, extracted.name)
            addon = importlib.import_module('gnm_cranio')
        else:
            addon = importlib.import_module('addon_v13')
        addon.register()
        try:
            with tempfile.TemporaryDirectory() as directory:
                run_solver_checks(addon, directory)
        finally:
            addon.unregister()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    finally:
        if extracted is not None:
            extracted.cleanup()
