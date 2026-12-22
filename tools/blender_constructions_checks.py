"""Blender checks of the nose and eye constructions: real RNA, export and live snapshot.

Synthetic geometry and values only; no anatomical evidence. Called by tools/blender_smoke.py.
"""
import contextlib
import copy
import dataclasses
import importlib
import io
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

from blender_performance_checks import HeadlessLayout

# The hand-computed Guyomarc'h 2012 fixture of tests/test_constructions_eyes.py:
# FH is the plane z = 0, x points left, y anterior, z up.
P = {'po_R': (-60, 0, 0), 'po_L': (60, 0, 0), 'or_R': (-35, 70, 0), 'or_L': (35, 70, 0),
     'd_L': (12, 78, 20), 'ec_L': (52, 69, 20), 'sk_L': (32, 76, 36), 'dlom_L': (48, 62, 18),
     'd_R': (-12, 78, 20), 'ec_R': (-52, 69, 20), 'sk_R': (-32, 76, 36), 'dlom_R': (-48, 62, 18)}
SIGMA_AP_MM, SIGMA_FRONTAL_MM = 2.3, 1.4
AGE = (30, 50)
SEE_TEXT = 'Published SEE (reference only): AP 2.3 mm, SI 1.4 mm, ML 1.3 mm'
RULE = 'eyes_guyomarch_2012'
# document_sha256 of default_document() built with the add-on before the eye settings existed
# (commit f4e54be): a case that never used the eyes keeps exactly its earlier document.
BASE_DEFAULT_DOCUMENT_SHA256 = '08066b1c5f3dd3ec1b3b191c9186e99c79542628919421252f96b90fc6346119'
# The construction layer: one collection per method and case, GNM_CONSTR_<method>_<case>.
METHODS = ('eyes_guyomarch_2012', 'nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010',
           'nose_tedeschi_oliveira_2016')
GERASIMOV = 'nose_gerasimov_ullrich_stephan_2011'
# Synthetic bone points (world mm; x lateral, y anterior, z up): the Rynn fixture of
# tests/test_constructions_nose.py plus the two piriform points of Gerasimov.
NOSE = {'Nasion': (0, 90, 30), 'Inion': (0, -90, 20), 'Bregma': (0, 0, 110),
        'Prosthion': (0, 90, -40), 'Acanthion': (0, 102, -5), 'Rhinion': (0, 105, 0),
        'Subspinale': (0, 96, -40), 'PiriformAperture_Right': (-12, 98, -8),
        'PiriformAperture_Left': (12, 98, -8)}
# A fitted pose for NOSE: the aligned frame (x lateral, y up, z anterior) is world @ POSE.
POSE = np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
PRONASALE_VID = 12296
LIVE_BUDGET_MS = 100.
# A shared GitHub-hosted runner cannot hold an interactive budget (Blender 4.5 there: 109-164 ms for
# what takes well under 100 ms here). On it the bound is widened to catch only gross regressions.
SHARED_RUNNER_FACTOR = 3. if os.environ.get('GITHUB_ACTIONS') == 'true' else 1.
# The fields the eye adapter writes; the CLI report adds post-fit fields (fitted_mm, z, ...).
EYE_ROW_FIELDS = ('side', 'label', 'status', 'reason', 'predicted_mm')
# C6 across runtimes (Blender's NumPy and the CLI environment), as in the solver design.
RUNTIME_TOLERANCE_MM = .001


def _same_observations(actual, expected):
    """Field-by-field equality of solver Observations (targets bit for bit)."""
    assert len(actual) == len(expected), (actual, expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want), (got, want)
        for field in dataclasses.fields(want):
            assert getattr(got, field.name) == getattr(want, field.name), (field.name, got, want)


def _draw_eye_panel(module):
    layout = HeadlessLayout()
    module.GNM_PT_eyes.draw(SimpleNamespace(layout=layout), bpy.context)
    return layout


def _panel_shows(module, text):
    """The eye panel shows `text`, which it wraps over several labels (also at a hyphen)."""
    return ''.join(text.split()) in ''.join(''.join(_draw_eye_panel(module).labels).split())


def _age_line(module, english, romanian):
    """The eye panel shows this line about the age, in both languages."""
    view = bpy.context.preferences.view
    language = view.language
    try:
        for view.language, text in (('en_US', english), ('ro_RO', romanian)):
            assert _panel_shows(module, text), (text, _draw_eye_panel(module).labels)
    finally:
        view.language = language


def _check_typed_age(addon, scene, cm):
    """Without an age file the years typed at the Case step open the eye rule; other text is never guessed.
    Editing the field asks for a refit only while the eyes are in the fit."""
    tissue, case = addon._core_module('blender_tissue'), scene.workflow
    _age_line(cm, 'Age for the eyes: enter the years at the Case step (30 or 30-35)',
              'Vârsta pentru ochi: scrie anii la pasul Caz (30 sau 30-35)')
    for text, years, reason in (('30', (30, 30), None), ('30-35 ani', (30, 35), None),
                                ('12-15', (12, 15), 'declared age below 18 years'),
                                ('adult', None, 'age not declared')):
        case.age_range = text
        assert tissue.declared_age_range(scene) == years, text
        assert tissue.declared_age_reviewed(scene) is (None if years is None else False), text
        snap = addon._build_snapshot(scene)
        assert [row['reason'] for row in snap['feature_rows']] == [reason] * 2, (text, snap['feature_rows'])
        assert len(snap['feature_observations']) == (2 if reason is None else 0), text
    calls, request = [], addon._request_refit
    addon._request_refit = calls.append
    try:
        case.age_range = '30'
        assert calls == [scene], calls
        _age_line(cm, 'Age for the eyes: 30 years (Case step)', 'Vârsta pentru ochi, în ani: 30 (pasul Caz)')
        scene.gnm_eyes.in_fit = False
        calls.clear()
        case.age_range = '31'
        assert calls == [], calls
        scene.gnm_eyes.in_fit = True
        case.age_range = '30'
    finally:
        addon._request_refit = request


def _check_manifest_cache(addon, scene, bone, expected):
    """Only the live timer's snapshot (cached=True) reuses a bone-source digest; it is dropped on a
    geometry or transform update and on a frame change. Every other snapshot hashes each source,
    so a digest the cache got wrong never reaches finalize or the offline fit."""
    sources = addon._core_module('blender_sources')
    real_geometry, hashed = sources.source_geometry, []

    def counted(obj, *args, **kwargs):
        hashed.append(obj.name)
        return real_geometry(obj, *args, **kwargs)

    def refused(snap):
        return (snap['feature_observations'] == []
                and all('missing or stale bone source' in row['reason'] for row in snap['feature_rows']))
    sources.source_geometry = counted
    try:
        addon._build_snapshot(scene, cached=True)
        addon._build_snapshot(scene, cached=True)
        assert hashed.count(bone.name) <= 1, hashed
        hashed.clear()
        addon._build_snapshot(scene)  # the snapshot of finalize and the offline fit
        addon._source_manifest(scene, bpy.context.evaluated_depsgraph_get())  # an export
        assert hashed == [bone.name] * 2, hashed
        hashed.clear()
        # A moved source is re-hashed by the next live tick, which refuses the stale points.
        bone.location.z += .5
        bpy.context.view_layer.update()
        assert refused(addon._build_snapshot(scene, cached=True)) and hashed == [bone.name], hashed
        bone.location.z -= .5
        bpy.context.view_layer.update()
        _same_observations(addon._build_snapshot(scene, cached=True)['feature_observations'], expected)
        assert hashed == [bone.name] * 2, hashed
        # A change no handler reports leaves a wrong digest (poisoned here): the live tick trusts it,
        # the snapshot of finalize uses the true current digest.
        for key, (_, transform) in list(addon._MANIFEST_CACHE.items()):
            addon._MANIFEST_CACHE[key] = ('0' * 64, transform)
        assert refused(addon._build_snapshot(scene, cached=True))
        _same_observations(addon._build_snapshot(scene)['feature_observations'], expected)
        addon._reset_manifest_cache()

        # A keyframed source moves on a frame change, which fires frame_change_post; the
        # depsgraph handler is taken out here so that only the frame-change handler can drop it.
        assert addon._reset_manifest_cache in bpy.app.handlers.frame_change_post
        frame, start = scene.frame_current, tuple(bone.location)
        bone.keyframe_insert('location', frame=1)
        bone.location.z += .5
        bone.keyframe_insert('location', frame=10)
        scene.frame_set(1)
        handlers = bpy.app.handlers.depsgraph_update_post
        handlers.remove(addon._manifest_cache_on_depsgraph)
        try:
            _same_observations(addon._build_snapshot(scene, cached=True)['feature_observations'], expected)
            hashed.clear()
            assert addon._build_snapshot(scene, cached=True)['feature_observations'] and hashed == [], hashed
            scene.frame_set(10)
            assert refused(addon._build_snapshot(scene, cached=True)) and hashed == [bone.name], hashed
            scene.frame_set(1)
            _same_observations(addon._build_snapshot(scene, cached=True)['feature_observations'], expected)
            assert hashed == [bone.name] * 2, hashed
        finally:
            handlers.append(addon._manifest_cache_on_depsgraph)
            bone.animation_data_clear()
            bone.location = start
            scene.frame_set(frame)
            bpy.context.view_layer.update()

        # A non-mesh object picked as a bone source is refused as before, cached or not.
        empty = bpy.data.objects.new('Synthetic empty bone source', None)
        scene.collection.objects.link(empty)
        row = scene.gnm_bone_sources.add()
        row.uid, row.source_object = 'synthetic-empty-source', empty
        try:
            for cached in (False, True):
                try:
                    addon._source_manifest(scene, bpy.context.evaluated_depsgraph_get(), cached=cached)
                except ValueError as exc:
                    assert str(exc) == 'Use preserved bone meshes in Object Mode', exc
                else:
                    raise AssertionError('An Empty bone source was accepted')
        finally:
            scene.gnm_bone_sources.remove(len(scene.gnm_bone_sources) - 1)
            bpy.data.objects.remove(empty)
            addon._reset_manifest_cache()
    finally:
        sources.source_geometry = real_geometry


def check_snapshot_eye_observations(addon, directory):
    """The live snapshot carries the eye observations of the exported craniometry document."""
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Eye observation checks')
    bpy.context.window.scene = scene
    cm = addon._core_module('blender_craniometry')
    eyes = addon._core_module('eye_observations')
    tissue = addon._core_module('blender_tissue')
    validation = addon._core_module('validation')
    original_snapshot, original_manifest = addon._build_snapshot, addon._source_manifest
    original_hash = validation.sha256_file
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        # Supraconchion and dlom are part of the extended bone references, with the article's definitions.
        assert bpy.ops.gnm.craniometry(action='INIT_EXTENDED') == {'FINISHED'}
        points = {p.code: p for p in scene.gnm_cranial_points}
        assert len(points) == 38 and set(P) <= set(points)
        assert points['sk_L'].definition_text == 'The highest point on the orbital rim'
        assert points['dlom_R'].definition_text == 'The deepest point on the lateral orbital rim'
        assert "Guyomarc'h et al. 2012" in points['sk_R'].definition_source

        # Eyes stay out of the fit by default; no sigma is assumed and the document has no block.
        settings = scene.gnm_eyes
        assert (settings.in_fit, settings.sigma_ap_mm, settings.sigma_frontal_mm) == (False, 0., 0.)
        assert 'feature_rules' not in cm.document(scene)
        # An entered sigma alone is recorded (eyes still out of the fit); 0 is null.
        settings.sigma_ap_mm = SIGMA_AP_MM
        assert cm.document(scene)['feature_rules'] == {
            RULE: dict(in_fit=False, sigma_ap_mm=settings.sigma_ap_mm, sigma_frontal_mm=None)}
        settings.sigma_ap_mm = 0.
        assert 'feature_rules' not in cm.document(scene)
        snap = addon._build_snapshot(scene)
        assert snap['feature_observations'] == []
        assert [row['reason'] for row in snap['feature_rows']] == ['eyes not enabled for the fit'] * 2

        mesh = bpy.data.meshes.new('Synthetic orbit bone')
        mesh.from_pydata([(-90, -10, -10), (90, -10, -10), (0, 90, 50)], [], [(0, 1, 2)])
        bone = bpy.data.objects.new('Synthetic preserved orbits', mesh)
        scene.collection.objects.link(bone)
        addon._register_bone_source(scene, bone).anatomy = 'CRANIUM'
        bpy.context.view_layer.update()
        for code, xyz in P.items():
            point = points[code]
            if not point.definition_text:
                point.definition_text = 'Synthetic location only, not anatomical evidence'
            if not point.definition_source:
                point.definition_source = 'Synthetic Blender integration check'
            cm.place_point(bpy.context, point, Vector(xyz), bone)
            scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find(code)
            assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
        settings.in_fit = True
        settings.sigma_ap_mm, settings.sigma_frontal_mm = SIGMA_AP_MM, SIGMA_FRONTAL_MM
        # The document records the stored RNA values (single precision), as for the chord sigmas.
        block = dict(in_fit=True, sigma_ap_mm=settings.sigma_ap_mm, sigma_frontal_mm=settings.sigma_frontal_mm)
        assert abs(block['sigma_ap_mm'] - SIGMA_AP_MM) < 1e-6 and abs(block['sigma_frontal_mm'] - SIGMA_FRONTAL_MM) < 1e-6
        assert cm.document(scene)['feature_rules'] == {RULE: block}

        _check_typed_age(addon, scene, cm)
        # A chosen age file decides alone, read or not. It is read by Apply, diagnostics and the marker
        # export only, never by the live snapshot.
        age_path = Path(directory) / 'eye-age.json'
        age = dict(addon._core_module('age_context').empty_estimate(), range_years=list(AGE),
                   method='Synthetic age method', source='Synthetic age source', reviewed=True)
        age_path.write_text(json.dumps({'age_at_death_estimate': age}), encoding='utf-8')
        scene.gnm_settings.age_context_path = str(age_path)
        snap = addon._build_snapshot(scene)
        assert snap['feature_observations'] == []
        assert [row['reason'] for row in snap['feature_rows']] == ['age not declared'] * 2
        unread = ('Age for the eyes: age file not read; run diagnostics',
                  'Vârsta pentru ochi: fișierul de vârstă nu e citit; rulează diagnosticul')
        _age_line(cm, *unread)
        assert tissue.scene_age_metadata(scene)['age_at_death_estimate'] == age
        assert tissue.declared_age_range(scene) == AGE and tissue.declared_age_reviewed(scene) is True
        _age_line(cm, 'Age for the eyes: 30\u201350 years (age file)',
                  'Vârsta pentru ochi, în ani: 30\u201350 (fișierul de vârstă)')
        # A file that was read but names no interval is not replaced by the typed years, and says so.
        empty_path = Path(directory) / 'eye-age-empty.json'
        empty_path.write_text(json.dumps({'age_at_death_estimate': None}), encoding='utf-8')
        scene.gnm_settings.age_context_path = str(empty_path)
        _age_line(cm, *unread)
        tissue.scene_age_metadata(scene)
        assert tissue.declared_age_range(scene) is None
        _age_line(cm, 'Age for the eyes: the age file has no range',
                  'Vârsta pentru ochi: fișierul de vârstă nu are interval')
        romanian = addon._core_module('workflow_ro')._ro
        assert scene.gnm_settings.bl_rna.properties['age_context_path'].description in romanian
        scene.gnm_settings.age_context_path = str(age_path)
        tissue.scene_age_metadata(scene)

        scene.gnm_craniometry.export_path = str(Path(directory) / 'eye-craniometry.json')
        assert bpy.ops.gnm.craniometry(action='EXPORT') == {'FINISHED'}
        exported = json.loads(Path(scene.gnm_craniometry.export_path).read_text(encoding='utf-8'))
        assert exported['feature_rules'] == {RULE: block}
        expected, rows = eyes.eye_observations(exported, AGE, vertex_count=eyes.GNM_V3_VERTEX_COUNT)
        assert [o.label for o in expected] == [eyes.EYE_LABEL['L'], eyes.EYE_LABEL['R']]
        assert [o.vertex for o in expected] == [eyes.CORNEA_VERTEX['L'], eyes.CORNEA_VERTEX['R']]
        assert [row['status'] for row in rows] == ['in_fit'] * 2
        snap = addon._build_snapshot(scene)
        _same_observations(snap['feature_observations'], expected)
        assert snap['feature_rows'] == rows

        # A moved point is a refit input while the eyes are in the fit.
        before = addon._fingerprint(scene)
        points['sk_L'].bone_empty.location.z += 1.
        bpy.context.view_layer.update()
        assert addon._fingerprint(scene) != before
        points['sk_L'].bone_empty.location.z -= 1.
        bpy.context.view_layer.update()
        _check_manifest_cache(addon, scene, bone, expected)

        # The panel: toggle, both sigmas, the fixed reference text, the rule state and each eye's
        # state from the last preview result, without geometry, snapshot or file reads.
        def forbidden(*args, **kwargs):
            raise AssertionError('The eye panel read geometry, a snapshot or a file')
        addon._build_snapshot = addon._source_manifest = validation.sha256_file = forbidden
        layout = _draw_eye_panel(cm)
        for name in ('in_fit', 'sigma_ap_mm', 'sigma_frontal_mm'):
            assert (settings, name) in layout.props, (name, layout.props)
        assert SEE_TEXT in layout.labels, layout.labels
        assert 'Rule: source verified, implementation tested' in layout.labels, layout.labels
        assert 'Eyes: no preview result yet' in layout.labels, layout.labels
        addon._apply_result(scene, dict(status='error', error='Synthetic solver refusal', feature_rows=rows))
        labels = _draw_eye_panel(cm).labels
        assert 'Left eye: observation ready; no fit result' in labels, labels
        assert 'Right eye: observation ready; no fit result' in labels, labels
        fitted = [dict(label=eyes.EYE_LABEL['L'], residual_mm=1.25, z=.5, flagged=False)]
        refused = [dict(rows[0]), dict(rows[1], status='not_in_fit', reason='sigma not entered')]
        assert cm.eye_status(refused, fitted).splitlines() == [
            'Left eye: in the fit, residual 1.25 mm, z 0.50', 'Right eye: not in the fit (sigma not entered)']
        # With a fit, each eye's residual is split on the Guyomarc'h axes (the CLI residual_axes_mm),
        # and the construction's anomaly notes follow once; the sagittal interpretation note does not.
        axes = dict(superoinferior=.2, mediolateral=-.1, anteroposterior=1.22)
        anomaly = 'OBH_L = 50.0 mm outside the article sample range [28.4, 45.6]'
        noted = [dict(rows[0], residual_axes_mm=axes, notes=list(rows[0]['notes']) + [anomaly]),
                 dict(rows[1], notes=list(rows[1]['notes']) + [anomaly])]
        assert cm.eye_status(noted, fitted).splitlines() == [
            'Left eye: in the fit, residual 1.25 mm (SI +0.20, ML -0.10, AP +1.22), z 0.50',
            'Right eye: observation ready; no fit result', f'Note: {anomaly}'], cm.eye_status(noted, fitted)
        # A C1-flagged eye gets its own remedy in the live notes, not the marker one.
        notes = addon._fit_notes(dict(flagged=['Nasion', eyes.EYE_LABEL['L']]))
        assert notes == ('Flagged (C1), reposition or exclude with a reason: Nasion | '
                         f"{eyes.EYE_LABEL['L']}: {eyes.EYE_FLAGGED_MESSAGE}"), notes
        print('BLENDER_EYE_SNAPSHOT_PASS: sk/dlom references, feature_rules, age read on Apply/export only, '
              'live eye observations = exported document, unchanged source hashed once, stale source '
              'refused, eye panel')
    finally:
        addon._build_snapshot, addon._source_manifest = original_snapshot, original_manifest
        validation.sha256_file = original_hash
        addon._stop_live()
        bpy.context.window.scene = previous
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)


def default_document(addon):
    """The craniometry document of a fixed scene that never used the eyes.

    Uses only actions older add-ons have, so the same scene can be built with the add-on before
    the eye settings existed (BASE_DEFAULT_DOCUMENT_SHA256).
    """
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Default craniometry document check')
    bpy.context.window.scene = scene
    cm = addon._core_module('blender_craniometry')
    mesh = bpy.data.meshes.new('Default document check bone')
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'default-document-check'
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        mesh.from_pydata([(-80, -20, 0), (80, -20, 0), (0, 90, 30)], [], [(0, 1, 2)])
        bone = bpy.data.objects.new('Default document check bone', mesh)
        scene.collection.objects.link(bone)
        addon._register_bone_source(scene, bone).uid = 'default-document-check-source'
        bpy.context.view_layer.update()
        for code, xyz in (('n', (0, 80, 20)), ('g', (0, 84, 30)), ('eu_R', (-70, 0, 40)), ('eu_L', (70, 0, 40))):
            scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find(code)
            cm.place_point(bpy.context, cm.selected_point(scene), Vector(xyz), bone)
            assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
        return cm.document(scene)
    finally:
        bpy.context.window.scene = previous
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        bpy.data.meshes.remove(mesh)


def check_default_document_unchanged(addon):
    """Default eye settings write no feature_rules: an old case keeps its document and SHA-256."""
    document = default_document(addon)
    assert 'feature_rules' not in document, sorted(document)
    digest = addon._core_module('craniometry').document_sha256(document)
    assert digest == BASE_DEFAULT_DOCUMENT_SHA256, digest
    print('BLENDER_DEFAULT_DOCUMENT_UNCHANGED_PASS: no feature_rules, SHA-256 of the add-on before the eyes')


def _place_eye_points(addon, scene, positions):
    """The twelve Guyomarc'h points on a registered synthetic bone, reviewed; returns the bone object."""
    cm = addon._core_module('blender_craniometry')
    assert bpy.ops.gnm.craniometry(action='INIT_EXTENDED') == {'FINISHED'}
    mesh = bpy.data.meshes.new('Synthetic guided orbit bone')
    mesh.from_pydata([(-90, -90, -90), (90, -90, -90), (0, 90, 90)], [], [(0, 1, 2)])
    bone = bpy.data.objects.new('Synthetic guided orbits', mesh)
    scene.collection.objects.link(bone)
    addon._register_bone_source(scene, bone).anatomy = 'CRANIUM'
    bpy.context.view_layer.update()
    for code, xyz in positions.items():
        scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find(code)
        point = cm.selected_point(scene)
        point.definition_text = point.definition_text or 'Synthetic location only, not anatomical evidence'
        point.definition_source = point.definition_source or 'Synthetic Blender integration check'
        cm.place_point(bpy.context, point, Vector(tuple(float(v) for v in xyz)), bone)
        assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
    return bone


def check_guided_eyes(addon, directory):
    """The guided fit has the two eyes among its solver markers with the eyes in the fit, none without."""
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        print('GUIDED EYES NOT TESTED: set GNM_MODEL_PATH')
        return
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Guided eye checks')
    bpy.context.window.scene = scene
    adapter = addon._core_module('blender_workflow')
    guided = addon._core_module('guided_solver')
    eyes = addon._core_module('eye_observations')
    meshes = []
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'guided-eye-check'
        model = addon._load_gnm_model(path)
        mu = model.mu.astype(float)
        # Seven non-mandibular markers on the template skin, bone 2 mm behind, sigma declared.
        assert bpy.ops.gnm.init_markers() == {'FINISHED'}
        labels = ('Nasion', 'Glabella', 'Rhinion', 'Zygion_Right', 'Zygion_Left', 'Eurion_Right', 'Eurion_Left')
        for label in labels:
            item = scene.gnm_markers[label]
            item.gnm_vertex_override = vertex = int(addon._label_to_vertex_map()[label])
            for attr, position in (('bone_empty', mu[vertex] - [0., 0., 2.]), ('target_empty', mu[vertex])):
                obj = bpy.data.objects.new(f'{label} guided {attr}', None)
                scene.collection.objects.link(obj)
                obj.location = position.tolist()
                setattr(item, attr, obj)
            item.mapping_reviewed, item.bone_status = True, 'observed'
            item.tissue_source = 'Synthetic software test'
            item.wf_sigma_n = item.wf_sigma_t = 1.
        bpy.context.view_layer.update()
        for label in labels:
            adapter.set_entered_depth(scene.gnm_markers[label], 2.)
        bpy.context.view_layer.update()
        # A similarity copy of P that puts each oa 3 mm anterior of the template cornea;
        # P is (left, anterior, superior), the model frame (left, up, anterior).
        to_model = np.array([[1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
        left, right = mu[eyes.CORNEA_VERTEX['L']], mu[eyes.CORNEA_VERTEX['R']]
        scale = np.linalg.norm(left - right) / 71.232
        origin = (left + right) / 2 + [0., 0., 3.] - scale * to_model @ np.array([0., 80.468, 20.124])
        bone = _place_eye_points(addon, scene, {code: origin + scale * to_model @ np.asarray(xyz, dtype=float)
                                                for code, xyz in P.items()})
        meshes.append(bone.data)
        settings = scene.gnm_eyes
        settings.in_fit = True
        settings.sigma_ap_mm, settings.sigma_frontal_mm = SIGMA_AP_MM, SIGMA_FRONTAL_MM
        age_path = Path(directory) / 'guided-eye-age.json'
        age_path.write_text(json.dumps({'age_at_death_estimate': dict(
            addon._core_module('age_context').empty_estimate(), range_years=list(AGE),
            method='Synthetic age method', source='Synthetic age source', reviewed=True)}), encoding='utf-8')
        scene.gnm_settings.age_context_path = str(age_path)
        addon._core_module('blender_tissue').scene_age_metadata(scene)  # what Apply and export call

        # The guided preview first refreshes the placement hashes, then builds the state.
        addon._core_module('blender_placement').source_hashes(scene, refresh=True)
        state = adapter.snapshot(scene)
        assert state['method'] == addon._core_module('workflow').SOLVER_METHOD
        assert guided.eyes_in_fit(state['skull']['craniometry'])
        assert state['skull']['eye_age_range_years'] == list(AGE)
        observations, rows = guided.eyes_from_state(state, model.vertex_count)
        assert [row['status'] for row in rows] == ['in_fit', 'in_fit'], rows
        # The same eye observations as the live preview and finalize (C6).
        _same_observations(observations, addon._build_snapshot(scene)['feature_observations'])
        _, _, report = guided.deform_case(model, state)
        assert eyes.EYE_LABELS <= set(report['markers']), sorted(report['markers'])
        assert [row['status'] for row in report['eyes']] == ['in_fit', 'in_fit']
        # Diagnostics and export force the placement hashes: the same state.
        assert adapter.snapshot(scene, verify_placements=True)['skull'] == state['skull']
        # Diagnostics reads the age file itself before it builds the state (never Applied here).
        tissue = addon._core_module('blender_tissue')
        scene.pop(tissue.AGE_RECORD)
        assert tissue.declared_age_range(scene) is None

        def ages_diagnostics_uses():
            seen, original_snapshot = [], adapter.snapshot

            def stop(*args, **kwargs):
                seen.append((tissue.declared_age_range(scene), tissue.declared_age_reviewed(scene)))
                raise ValueError('stop: the age check needs only the state build')
            adapter.snapshot = stop
            try:
                adapter.diagnose(scene)
            except ValueError as exc:
                assert str(exc).startswith('stop:'), exc
            finally:
                adapter.snapshot = original_snapshot
            return seen
        assert ages_diagnostics_uses() == [(AGE, True)]
        # Without an age file the guided fit uses the years typed at the Case step, as the live preview does.
        scene.gnm_settings.age_context_path = ''
        scene.workflow.age_range = '30'
        assert ages_diagnostics_uses() == [((30, 30), False)]
        state = adapter.snapshot(scene, verify_placements=True)
        assert state['skull']['eye_age_range_years'] == [30, 30] and state['skull']['eye_age_reviewed'] is False
        typed_observations, rows = guided.eyes_from_state(state, model.vertex_count)
        assert [row['status'] for row in rows] == ['in_fit', 'in_fit'], rows
        _same_observations(typed_observations, observations)      # the age moves no target
        _same_observations(typed_observations, addon._build_snapshot(scene)['feature_observations'])

        # Without the eyes the guided state and fit are as before: no document, no eye observation.
        settings.in_fit = False
        state = adapter.snapshot(scene, verify_placements=True)
        assert 'craniometry' not in state['skull'] and 'eye_age_range_years' not in state['skull']
        _, _, report = guided.deform_case(model, state)
        assert not eyes.EYE_LABELS & set(report['markers']) and 'eyes' not in report
        print('BLENDER_GUIDED_EYES_PASS: guided state carries the eye document and age; eyes in its solver '
              'markers, equal to the live observations; diagnostics reads the age first; none without the eyes')
    finally:
        bpy.context.window.scene = previous
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in meshes:
            if not mesh.users:
                bpy.data.meshes.remove(mesh)


def _construction_rows(addon, shift=(0., 0., 0.)):
    """Construction.as_dict() rows of the four methods on the synthetic points, moved by `shift` mm."""
    nose = addon._core_module('constructions.nose')
    eyes = addon._core_module('constructions.eyes')

    def move(points):
        return {code: tuple(np.add(xyz, shift)) for code, xyz in points.items()}
    aligned = {code: np.asarray(xyz, dtype=float) @ POSE for code, xyz in move(NOSE).items()}
    return [eyes.guyomarch_2012(move(P)).as_dict(),
            nose.gerasimov(aligned, None, POSE, np.zeros(3)).as_dict(),
            nose.rynn_2010(move(NOSE)).as_dict(),
            nose.tedeschi_oliveira_2016(move(NOSE)).as_dict()]


def _layer_names():
    """(collections, objects, meshes) of the construction layer in the whole file, by name."""
    return tuple(tuple(sorted(i.name for i in ids if i.name.startswith('GNM_CONSTR_')))
                 for ids in (bpy.data.collections, bpy.data.objects, bpy.data.meshes))


def _world_vertices(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])


def _constructions():
    """The add-on's construction layer module (the package name differs between the source tree and the ZIP)."""
    return next(m for k, m in sys.modules.items() if k.endswith('.blender_constructions'))


def _cname(scene, method):
    """GNM_CONSTR_<method>_<case>: the add-on's _case_name convention (the first 12 case ID characters),
    shortened by fit_name when it would not fit Blender's 63-byte ID names before 5.0."""
    return _constructions().collection_name(scene, method)


def _oname(scene, method, primitive):
    """GNM_CONSTR_<method>_<primitive>_<case>, the same convention."""
    name = _constructions().object_name(scene, method, primitive)
    assert len(name.encode('utf-8')) <= 63, name          # fits Blender 4.x ID names, case suffix kept
    return name


def _assert_layer(scene, rows):
    """Each row drawn in the scene's GNM_CONSTR_<method>_<case> collection as
    GNM_CONSTR_<method>_<primitive>_<case> objects, rendered by kind."""
    for row in rows:
        collection = bpy.data.collections[_cname(scene, row['method'])]
        assert scene.collection.children.get(collection.name) == collection, collection.name
        expected = {_oname(scene, row['method'], p['name']): p for p in row['primitives']}
        assert sorted(o.name for o in collection.objects) == sorted(expected), (
            row['method'], sorted(o.name for o in collection.objects))
        for name, primitive in expected.items():
            obj = collection.objects[name]
            coords = np.asarray(primitive['coordinates'], dtype=float)
            assert obj.hide_render and obj.get('gnm_generated'), name
            if primitive['kind'] == 'point':
                # A sphere empty of 1 mm (1 Blender unit in the metric .001 scene).
                assert obj.type == 'EMPTY' and obj.empty_display_type == 'SPHERE', name
                assert obj.empty_display_size == 1., name
                assert np.allclose(obj.matrix_world.translation, coords[0], atol=1e-4), name
            elif primitive['kind'] == 'segment':
                assert obj.type == 'MESH' and not obj.data.polygons, name
                assert [tuple(e.vertices) for e in obj.data.edges] == [(0, 1)], name
                assert np.allclose(_world_vertices(obj), coords, atol=1e-4), name
            else:
                # The 60 x 60 mm square centred at the origin, perpendicular to the normal; an
                # outline without a face.
                origin, normal = coords
                corners = _world_vertices(obj)
                assert obj.type == 'MESH' and len(corners) == 4 and not obj.data.polygons, name
                assert sorted(sorted(e.vertices) for e in obj.data.edges) == [[0, 1], [0, 3], [1, 2], [2, 3]], name
                sides = np.linalg.norm(corners - np.roll(corners, -1, axis=0), axis=1)
                assert np.allclose(sides, 60., atol=1e-4), (name, sides)
                assert np.isclose(np.linalg.norm(corners[2] - corners[0]), 60. * np.sqrt(2), atol=1e-4), name
                assert np.allclose(corners.mean(axis=0), origin, atol=1e-4), name
                assert np.allclose((corners - origin) @ normal, 0., atol=1e-4), name


def check_layer_created_toggled_cleared(addon):
    """One collection per method; a method switched off hides its collection; clear removes them all."""
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Construction layer checks')
    bpy.context.window.scene = scene
    layer = addon._core_module('blender_constructions')
    nose = addon._core_module('constructions.nose')
    eyes = addon._core_module('constructions.eyes')
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'layer-check-case'
        assert layer.METHODS == METHODS
        settings = scene.gnm_constructions
        assert all(getattr(settings, method) for method in METHODS)  # shown by default
        assert _layer_names() == ((), (), ()), _layer_names()
        rows = _construction_rows(addon)
        assert all(row['primitives'] for row in rows)
        layer.draw(scene, rows)
        _assert_layer(scene, rows)
        assert _layer_names()[0] == tuple(sorted(_cname(scene, method) for method in METHODS)), _layer_names()
        assert _cname(scene, 'nose_rynn_2010') == 'GNM_CONSTR_nose_rynn_2010_layer-check-'
        assert _cname(scene, 'nose_rynn_2010') == addon._case_name('GNM_CONSTR_nose_rynn_2010', scene)
        assert not any(bpy.data.collections[_cname(scene, method)].hide_viewport for method in METHODS)

        # The next preview result moves the same objects; nothing is created twice.
        def pointers():
            return {o.name: o.as_pointer() for o in bpy.data.objects if o.name.startswith('GNM_CONSTR_')}
        before = pointers()
        moved = _construction_rows(addon, shift=(2., -3., 5.))
        layer.draw(scene, moved)
        _assert_layer(scene, moved)
        assert pointers() == before

        # Switched off: hidden, objects kept and still redrawn; switched on: shown again.
        settings.nose_rynn_2010 = False
        rynn = bpy.data.collections[_cname(scene, 'nose_rynn_2010')]
        assert rynn.hide_viewport and len(rynn.objects) == len(moved[2]['primitives'])
        assert not any(bpy.data.collections[_cname(scene, method)].hide_viewport
                       for method in METHODS if method != 'nose_rynn_2010')
        layer.draw(scene, rows)
        _assert_layer(scene, rows)
        assert rynn.hide_viewport and pointers() == before
        settings.nose_rynn_2010 = True
        assert not rynn.hide_viewport

        # Fewer primitives remove the others with their meshes; a row without primitives clears
        # its method; methods without a row are left as they are.
        fh_only = eyes.guyomarch_2012({code: P[code] for code in eyes.FH_CODES}).as_dict()
        assert [p['name'] for p in fh_only['primitives']] == ['FH']
        rynn_missing = nose.rynn_2010({k: v for k, v in NOSE.items() if k != 'Inion'}).as_dict()
        assert not rynn_missing['primitives'] and rynn_missing['missing'] == ['Inion']
        layer.draw(scene, [fh_only, rynn_missing])
        _assert_layer(scene, [fh_only, rows[1], rows[3]])
        assert _cname(scene, 'nose_rynn_2010') not in bpy.data.collections
        assert [m for m in _layer_names()[2] if m.startswith('GNM_CONSTR_eyes')] == [
            _oname(scene, 'eyes_guyomarch_2012', 'FH')]
        assert not [m for m in _layer_names()[2] if m.startswith('GNM_CONSTR_nose_rynn')]

        # clear: one method, then every method with its objects, meshes and collections.
        layer.draw(scene, rows)
        layer.clear(scene, 'nose_tedeschi_oliveira_2016')
        assert _cname(scene, 'nose_tedeschi_oliveira_2016') not in bpy.data.collections
        assert not [o for o in _layer_names()[1] if o.startswith('GNM_CONSTR_nose_tedeschi')]
        _assert_layer(scene, rows[:3])
        # An object of the user's linked into a layer collection stays in the scene.
        user = bpy.data.objects.new('User empty in a construction collection', None)
        bpy.data.collections[_cname(scene, 'nose_rynn_2010')].objects.link(user)
        layer.clear(scene)
        assert _layer_names() == ((), (), ()), _layer_names()
        assert scene.objects.get(user.name) == user
        bpy.data.objects.remove(user)
        print('BLENDER_CONSTRUCTION_LAYER_PASS: one collection per method, point/segment/plane objects, '
              'redraw in place, toggle hides, clear removes objects, meshes and collections')
    finally:
        bpy.context.window.scene = previous
        layer.clear(scene)
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)


def _scene_layer(scene):
    """{collection name: (hidden, {object name: (pointer, world location)})} of a scene's own layer."""
    return {c.name: (c.hide_viewport, {o.name: (o.as_pointer(), tuple(o.matrix_world.translation))
                                       for o in c.objects})
            for c in scene.collection.children if c.name.startswith('GNM_CONSTR_')}


def check_layers_per_case(addon):
    """Two scenes in one file, first with two cases, then with the same case ID (a copied scene):
    drawing, toggling and clearing one scene's layer never touch the other's."""
    previous = bpy.context.window.scene
    layer = addon._core_module('blender_constructions')
    nose = addon._core_module('constructions.nose')
    a = bpy.data.scenes.new('Construction case A')
    b = bpy.data.scenes.new('Construction case B')
    try:
        for scene, case in ((a, 'case-a-constructions'), (b, 'case-b-constructions')):
            scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
            scene.gnm_settings.case_id = case
        bpy.context.window.scene = a
        rows = _construction_rows(addon)
        layer.draw(a, rows)
        layer.draw(b, rows)
        _assert_layer(a, rows)
        _assert_layer(b, rows)
        b_layer = _scene_layer(b)
        assert len(b_layer) == len(METHODS) and not set(_scene_layer(a)) & set(b_layer)
        assert all(name.endswith('_case-b-const') for name in b_layer)
        assert not ({p for _, objects in _scene_layer(a).values() for p, _ in objects.values()}
                    & {p for _, objects in b_layer.values() for p, _ in objects.values()})

        # Drawing a new result in A moves A's objects only.
        moved = _construction_rows(addon, shift=(2., -3., 5.))
        layer.draw(a, moved)
        _assert_layer(a, moved)
        assert _scene_layer(b) == b_layer
        # A's toggle hides A's collection only.
        a.gnm_constructions.nose_rynn_2010 = False
        assert layer.layer_collection(a, 'nose_rynn_2010').hide_viewport
        assert _scene_layer(b) == b_layer
        a.gnm_constructions.nose_rynn_2010 = True
        # B's toggle hides B's collection only.
        b.gnm_constructions.eyes_guyomarch_2012 = False
        assert not layer.layer_collection(a, 'eyes_guyomarch_2012').hide_viewport
        assert layer.layer_collection(b, 'eyes_guyomarch_2012').hide_viewport
        b.gnm_constructions.eyes_guyomarch_2012 = True
        assert _scene_layer(b) == b_layer
        # A row without primitives and clear(A, method) remove A's layer of that method only.
        layer.draw(a, [nose.rynn_2010({k: v for k, v in NOSE.items() if k != 'Inion'}).as_dict()])
        assert layer.layer_collection(a, 'nose_rynn_2010') is None
        layer.clear(a, 'nose_tedeschi_oliveira_2016')
        assert layer.layer_collection(a, 'nose_tedeschi_oliveira_2016') is None
        assert _scene_layer(b) == b_layer
        # clear(A) removes all of A's layer and none of B's.
        layer.clear(a)
        assert _scene_layer(a) == {} and _scene_layer(b) == b_layer
        assert not [o.name for o in bpy.data.objects if o.name.endswith('_case-a-const')]
        _assert_layer(b, rows)

        # A copied scene keeps the case ID: its layer is still its own, found by its collections.
        a.gnm_settings.case_id = b.gnm_settings.case_id
        layer.draw(a, rows)
        assert len(_scene_layer(a)) == len(METHODS) and not set(_scene_layer(a)) & set(b_layer)
        assert all(layer.layer_collection(a, m) != layer.layer_collection(b, m) for m in METHODS)
        assert _scene_layer(b) == b_layer
        layer.draw(a, moved)
        a.gnm_constructions.nose_gerasimov_ullrich_stephan_2011 = False
        assert _scene_layer(b) == b_layer
        layer.clear(a)
        assert _scene_layer(a) == {} and _scene_layer(b) == b_layer
        _assert_layer(b, rows)
        print('BLENDER_CONSTRUCTION_LAYERS_PER_CASE_PASS: two cases and a copied case in one file; '
              "draw, toggle and clear in one scene leave the other's layer intact")
    finally:
        bpy.context.window.scene = previous
        for scene in (a, b):
            layer.clear(scene)
            bpy.data.scenes.remove(scene)


def check_live_layer(addon):
    """The preview worker returns Construction.as_dict() rows and each result draws them; no cyan ghost."""
    for name in ('GNM_GERASIMOV_NAME', 'GNM_GERASIMOV_COLOR', '_GERASIMOV_LABELS',
                 '_update_gerasimov_ghost', '_gerasimov_worker'):
        assert not hasattr(addon, name), name
    nose = addon._core_module('constructions.nose')
    eyes = addon._core_module('constructions.eyes')
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Live construction layer checks')
    bpy.context.window.scene = scene
    skull = addon._LIVE.skull
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'live-layer-check'
        addon._LIVE.skull = None
        # The eye layer reads the accepted points of the snapshot's craniometry document.
        _place_eye_points(addon, scene, P)
        document = addon._core_module('blender_craniometry').document(scene)
        accepted, _ = addon._core_module('craniometry').accepted_points(document, eyes.GUYOMARCH_CODES)
        assert {code: tuple(xyz) for code, xyz in accepted.items()} == {k: tuple(map(float, v)) for k, v in P.items()}
        # Bregma is placed but not in the fit: Rynn reads the markers in the fit, Gerasimov the placed ones.
        labels = [code for code in NOSE if code != 'Bregma']
        snap = dict(labels=labels, bone=dict(NOSE), eye_document=document)
        v_model = np.zeros((17821, 3), dtype=np.float32)
        v_model[PRONASALE_VID] = (1., 2., 3.)
        rows, reasons, status = addon._constructions_worker(snap, POSE, np.zeros(3), v_model)
        fitted = {code: xyz for code, xyz in NOSE.items() if code in labels}
        aligned = {code: np.asarray(xyz, dtype=float) @ POSE for code, xyz in NOSE.items()}
        gerasimov = nose.gerasimov(aligned, None, POSE, np.zeros(3)).as_dict()
        assert rows == [eyes.guyomarch_2012(accepted).as_dict(), gerasimov, nose.rynn_2010(fitted).as_dict(),
                        nose.tedeschi_oliveira_2016(fitted).as_dict()], [row['method'] for row in rows]
        assert rows[0] == eyes.guyomarch_2012(P).as_dict()
        assert rows[2]['missing'] == ['Bregma'] and not rows[2]['primitives'] and reasons == {}
        # The status line comes from the construction: deviation from the fitted vertex 12296,
        # distance to Rhinion and angle; without skull samples the Nasion->Rhinion direction.
        tip = np.asarray(gerasimov['predicted']['pronasale'])
        delta = np.linalg.norm(tip - np.array([1., 2., 3.]) @ POSE.T)
        measures = gerasimov['measures']
        assert status == (f"Gerasimov: delta fit {delta:.1f} mm | Rhinion {measures['dist_rhinion_mm']:.1f} mm, "
                          f"{measures['angle_deg']:.0f} deg (no skull: N->R dir.)"), status
        # Prepared skull samples reach Gerasimov in the fitted pose frame, as before.
        profile = np.array([np.add(NOSE['Rhinion'], t * np.subtract(NOSE['Nasion'], NOSE['Rhinion']))
                            + (x, 0., 0.) for t in np.linspace(0., .2, 12) for x in (-1., 0., 1.)])
        addon._LIVE.skull = dict(points=profile)
        with_skull = addon._constructions_worker(snap, POSE, np.zeros(3), v_model)[0][1]
        assert with_skull == nose.gerasimov(aligned, profile @ POSE, POSE, np.zeros(3)).as_dict()
        addon._LIVE.skull = None
        # The eye layer only while the eyes are in the fit; Gerasimov needs the fitted pose.
        no_eyes, no_eye_reasons, _ = addon._constructions_worker(dict(snap, eye_document=None), POSE,
                                                                 np.zeros(3), v_model)
        assert [row['method'] for row in no_eyes] == list(METHODS[1:])
        assert no_eye_reasons == {'eyes_guyomarch_2012': 'eyes not enabled for the fit'}
        refused, refused_reasons, refused_status = addon._constructions_worker(snap, None, None, None)
        assert [row['method'] for row in refused] == ['eyes_guyomarch_2012', 'nose_rynn_2010',
                                                      'nose_tedeschi_oliveira_2016']
        assert refused_reasons == {GERASIMOV: 'no fitted pose'} and refused_status == ''
        assert addon._constructions_worker(dict(labels=[], bone={}, eye_document=None), POSE, np.zeros(3),
                                           v_model)[::2] == ([], '')
        # A degenerate construction or a malformed document is reported, never raised into the fit result.
        flat = dict(NOSE, Nasion=(0, 97.5, -20))  # on the Rhinion-Prosthion line
        failed, failed_reasons, _ = addon._constructions_worker(
            dict(snap, bone=flat, eye_document={'schema': 'synthetic malformed document'}),
            POSE, np.zeros(3), v_model)
        assert not {'eyes_guyomarch_2012', 'nose_tedeschi_oliveira_2016'} & {row['method'] for row in failed}
        assert all(failed_reasons[method].startswith('construction failed: ')
                   for method in ('eyes_guyomarch_2012', 'nose_tedeschi_oliveira_2016')), failed_reasons

        res = dict(status='ok', n=4, rms=.5, max_res=1., max_label='Nasion', beta_norm=0., converged=True,
                   iterations=3, constructions=rows, construction_reasons=reasons, gerasimov_status=status)
        addon._apply_result(scene, res)
        _assert_layer(scene, [row for row in rows if row['primitives']])
        assert _cname(scene, 'nose_rynn_2010') not in bpy.data.collections
        assert scene.gnm_live.gerasimov_status == status
        assert scene.gnm_constructions.status.splitlines() == [
            "Eyes: Guyomarc'h 2012: drawn", 'Nose: Gerasimov (Ullrich & Stephan 2011): drawn',
            'Nose: Rynn 2010: missing Bregma', 'Nose: Tedeschi-Oliveira 2016: drawn']
        # The source label of each method and, for each nose prediction, the fitted pronasale minus
        # it, total and on the construction's own axes (the CLI rows' deviation_mm).
        fitted_tip = np.array([1., 2., 3.]) @ POSE.T
        report = addon._construction_report(rows, fitted_tip)
        sources = addon._core_module('blender_craniometry').rule_sources()
        assert sources['eyes_guyomarch_2012'] == 'source verified', sources
        assert all(sources[method] == 'source not verified' for method in METHODS[1:]), sources
        deviation = addon._core_module('constructions.frames').deviation
        for row in rows:
            tip = row['predicted'].get('pronasale')
            assert report[row['method']] == dict(source=sources[row['method']], deviation_mm=(
                None if tip is None else deviation(fitted_tip, tip, row['axes']))), row['method']
        addon._apply_result(scene, dict(res, construction_report=report))
        lines = scene.gnm_constructions.status.splitlines()
        tedeschi = report['nose_tedeschi_oliveira_2016']['deviation_mm']
        assert lines[0] == "Eyes: Guyomarc'h 2012 [source verified]: drawn", lines
        assert 'Nose: Rynn 2010 [source not verified]: missing Bregma' in lines, lines
        assert lines[lines.index('Nose: Tedeschi-Oliveira 2016 [source not verified]: drawn') + 1] == (
            f"  fitted pronasale (vertex 12296) minus prediction: {tedeschi['norm']:.1f} mm ("
            + ', '.join(f'{name} {value:+.1f}' for name, value in tedeschi['axes'].items()) + ')'), lines
        assert set(tedeschi['axes']) == {'anterior', 'superior', 'lateral'}
        addon._apply_result(scene, res)
        # The layer belongs to the right viewport with the fitted face.
        drawn = {o.name for o in bpy.data.objects if o.name.startswith('GNM_CONSTR_')}
        assert drawn and drawn <= {o.name for o in addon._gnm_live_objects()}
        # The Anatomical information step: a toggle per method and the status lines, without geometry reads.
        layout = HeadlessLayout()
        addon._core_module('workflow_ui').anatomy(layout, bpy.context, None)
        assert all((scene.gnm_constructions, method) in layout.props for method in METHODS), layout.props
        assert status in layout.labels and 'Nose: Rynn 2010: missing Bregma' in layout.labels, layout.labels

        # Eyes out of the fit: the eye layer is cleared.
        addon._apply_result(scene, dict(res, constructions=no_eyes, construction_reasons=no_eye_reasons))
        assert _cname(scene, 'eyes_guyomarch_2012') not in bpy.data.collections
        assert ("Eyes: Guyomarc'h 2012: eyes not enabled for the fit"
                in scene.gnm_constructions.status.splitlines())
        # A refused fit has no pose: Gerasimov is cleared, the pose-free layers are drawn.
        addon._apply_result(scene, dict(status='error', error='Synthetic solver refusal', constructions=refused,
                                         construction_reasons=refused_reasons))
        assert _cname(scene, GERASIMOV) not in bpy.data.collections
        assert scene.gnm_live.gerasimov_status == ''
        _assert_layer(scene, [row for row in refused if row['primitives']])
        # A result without constructions (an exception in the fit) leaves no stale layer.
        addon._apply_result(scene, dict(status='error', error='Synthetic exception'))
        assert _layer_names() == ((), (), ()), _layer_names()
        # Stopping the preview clears the layer.
        addon._apply_result(scene, res)
        assert _layer_names()[0]
        addon._stop_live()
        assert _layer_names() == ((), (), ()) and scene.gnm_constructions.status == ''
        print('BLENDER_LIVE_CONSTRUCTION_LAYER_PASS: worker rows = Construction.as_dict(), Gerasimov status '
              'from its construction, eyes only in the fit, refused fit, stop clears; no cyan ghost')
    finally:
        addon._LIVE.skull = skull
        addon._stop_live()
        bpy.context.window.scene = previous
        meshes = {o.data for o in scene.objects if o.type == 'MESH'}
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in meshes:
            if not mesh.users:
                bpy.data.meshes.remove(mesh)


def _in_plane(direction):
    """Two unit vectors perpendicular to `direction` and to each other."""
    helper = np.eye(3)[int(np.argmin(np.abs(direction)))]
    u = np.cross(direction, helper)
    u /= np.linalg.norm(u)
    return u, np.cross(direction, u)


def _check_bone_picks(scene, objects, planes):
    """A ray through each construction object hits the bone behind it: constructions never occlude a pick."""
    for obj in objects:
        if obj.name in planes:
            centre, normal = planes[obj.name]
            direction = -np.asarray(normal, dtype=float)
        else:
            centre, direction = np.array(obj.matrix_world.translation), np.array([.6, 0., -.8])
        target = centre + 10. * direction
        u, w = _in_plane(direction)
        mesh = bpy.data.meshes.new('Synthetic pick bone')
        mesh.from_pydata([tuple(target - 200 * u - 200 * w), tuple(target + 400 * u - 200 * w),
                          tuple(target - 200 * u + 400 * w)], [], [(0, 1, 2)])
        bone = bpy.data.objects.new('Synthetic pick bone', mesh)
        scene.collection.objects.link(bone)
        try:
            bpy.context.view_layer.update()
            hit, location, _, _, hit_object, _ = scene.ray_cast(
                bpy.context.evaluated_depsgraph_get(), Vector(centre - 40. * direction), Vector(direction))
            assert hit and getattr(hit_object, 'original', hit_object) == bone, (obj.name, hit_object)
            assert np.allclose(location, target, atol=1e-3), (obj.name, location, target)
        finally:
            bpy.data.objects.remove(bone)
            bpy.data.meshes.remove(mesh)


def _local_view(scene, obj):
    """Enter local view with `obj` alone in the window's 3D view; returns (space, toggle)."""
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')

    def toggle():
        with bpy.context.temp_override(window=window, screen=window.screen, area=area, region=region):
            assert bpy.ops.view3d.localview(frame_selected=False) == {'FINISHED'}
    for other in scene.objects:
        other.select_set(other == obj)
    toggle()
    space = area.spaces.active
    if space.local_view and not obj.local_view_get(space):
        obj.local_view_set(space, True)
    if not space.local_view or not obj.local_view_get(space):
        # Blender 4.5 in background does not hold a working local view (no drawn region): the operator
        # finishes, but objects cannot be in it. 5.0 holds it. Nothing to check here: say so and go on.
        if space.local_view:
            toggle()
        print(f'LOCAL VIEW NOT TESTED: Blender {bpy.app.version_string} has no working local view in background')
        return None, None
    return space, toggle


def _live_eye_case(addon, scene, directory, path):
    """A live case on the official model: every catalogue marker with a declared sigma on the
    template face, the twelve Guyomarc'h points with the eyes in the fit, prepared skull samples."""
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
    scene.gnm_settings.case_id = 'live-construction-check'
    scene.gnm_settings.mandible_aligned = True
    scene.gnm_live.npz_path = path
    assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
    model = addon._LIVE.model
    mu = model.mu.astype(float)
    adapter = addon._core_module('blender_workflow')
    eyes = addon._core_module('eye_observations')
    rng = np.random.default_rng(94)
    for label, vertex in addon._label_to_vertex_map().items():
        row = scene.gnm_markers.add()
        row.label, row.gnm_vertex_override, row.mapping_reviewed = label, vertex, True
        row.bone_status, row.tissue_source = 'observed', 'Synthetic software test'
        adapter.set_entered_depth(row, 5.)  # synthetic entered depth
        row.wf_sigma_n = row.wf_sigma_t = 2.  # synthetic declared sigma; the noise is 1 mm per axis
        target = mu[vertex] + rng.normal(size=3)
        for attr, point in (('target_empty', target), ('bone_empty', target - [0., 0., row.tissue_depth_mm])):
            obj = bpy.data.objects.new(f'{label} live {attr}', None)
            scene.collection.objects.link(obj)
            obj.location = point.tolist()
            setattr(row, attr, obj)
    bpy.context.view_layer.update()
    # A similarity copy of P with each oa 3 mm anterior of the template cornea (check_guided_eyes).
    to_model = np.array([[1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
    left, right = mu[eyes.CORNEA_VERTEX['L']], mu[eyes.CORNEA_VERTEX['R']]
    scale = np.linalg.norm(left - right) / 71.232
    origin = (left + right) / 2 + [0., 0., 3.] - scale * to_model @ np.array([0., 80.468, 20.124])
    _place_eye_points(addon, scene, {code: origin + scale * to_model @ np.asarray(xyz, dtype=float)
                                     for code, xyz in P.items()})
    settings = scene.gnm_eyes
    settings.in_fit = True
    settings.sigma_ap_mm, settings.sigma_frontal_mm = SIGMA_AP_MM, SIGMA_FRONTAL_MM
    age_path = Path(directory) / 'live-construction-age.json'
    age_path.write_text(json.dumps({'age_at_death_estimate': dict(
        addon._core_module('age_context').empty_estimate(), range_years=list(AGE),
        method='Synthetic age method', source='Synthetic age source', reviewed=True)}), encoding='utf-8')
    scene.gnm_settings.age_context_path = str(age_path)
    addon._core_module('blender_tissue').scene_age_metadata(scene)  # what Apply and export call
    # Prepared bone samples for the Gerasimov profile: 60000 points 5 mm under the template face.
    sampled, normals = addon._core_module('blender_sources').sample_surface(
        mu - [0., 0., 5.], model.triangles, 60000, np.random.default_rng(42))
    addon._LIVE.skull = dict(points=sampled, normals=normals, tree=None, seed=42, sources=[])
    return model


def _check_live_budget(addon, scene, repeats=7):
    """Preview ticks within the live budget: the fit (solver and constructions) plus its application
    (face and layer). The snapshot, which builds the craniometry document, is reported beside it;
    it is the live timer's (cached=True), as in _live_timer_tick."""
    stages = {name: [] for name in ('snapshot', 'fit', 'constructions', 'apply')}
    for _ in range(repeats):
        start = time.perf_counter()
        snap = addon._build_snapshot(scene, cached=True)
        built = time.perf_counter()
        res = addon._compute_fit(snap)
        fitted = time.perf_counter()
        addon._apply_result(scene, res)
        applied = time.perf_counter()
        assert res['status'] == 'ok', res.get('error')
        addon._constructions_worker(snap, res['rot'], res['trans'], res['v_model'])
        stages['constructions'].append((time.perf_counter() - applied) * 1000.)
        stages['snapshot'].append((built - start) * 1000.)
        stages['fit'].append((fitted - built) * 1000.)
        stages['apply'].append((applied - fitted) * 1000.)
    assert [row['status'] for row in res['feature_rows']] == ['in_fit', 'in_fit'], res['feature_rows']
    # The panel text of a real result: each eye's residual on the Guyomarc'h axes, the nose
    # deviations on their own axes and the source labels (spec 2: the report in CLI and Blender).
    assert all(set(row['residual_axes_mm']) == {'superoinferior', 'mediolateral', 'anteroposterior'}
               for row in res['feature_rows']), res['feature_rows']
    assert '(SI ' in scene.gnm_live.eye_status, scene.gnm_live.eye_status
    status = scene.gnm_constructions.status.splitlines()
    assert any(line.startswith('  fitted pronasale (vertex 12296) minus prediction: ') for line in status), status
    assert any('[source not verified]' in line for line in status), status
    # The first tick creates the layer's objects; the median of the following ticks is checked.
    median = {name: float(np.median(values[1:])) for name, values in stages.items()}
    total = float(np.median(np.add(stages['fit'], stages['apply'])[1:]))
    bound = LIVE_BUDGET_MS * SHARED_RUNNER_FACTOR
    assert total <= bound, (total, bound, median)
    print(f"BLENDER_PREVIEW_BUDGET_PASS: eyes in the fit, {res['n']} markers, layers "
          f"{sorted(row['method'] for row in res['constructions'] if row['primitives'])}; median ms: "
          f"fit {median['fit']:.1f} (constructions {median['constructions']:.1f}) + apply {median['apply']:.1f} "
          f"= {total:.1f} <= {bound:.0f}; snapshot {median['snapshot']:.1f}; first tick "
          f"fit + apply {stages['fit'][0] + stages['apply'][0]:.1f}")
    return res


def check_constructions_not_exported(addon, directory):
    """No construction is a bone source, occludes a bone pick, or reaches the face or marker export."""
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Construction export checks')
    bpy.context.window.scene = scene
    layer = addon._core_module('blender_constructions')
    sources = addon._core_module('blender_sources')
    meshes = []
    leave_local_view = None
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'export-check-case'
        rows = _construction_rows(addon)
        layer.draw(scene, rows)
        objects = [o for o in scene.objects if o.name.startswith('GNM_CONSTR_')]
        assert len(objects) == sum(len(row['primitives']) for row in rows)
        for obj in objects:
            assert obj.type == 'EMPTY' or sources.generated_surface(obj), obj.name
            try:
                addon._register_bone_source(scene, obj)
            except ValueError:
                pass
            else:
                raise AssertionError(f'{obj.name} was registered as observed bone')
        assert not scene.gnm_bone_sources
        # The prefix alone excludes a mesh, without the generated flag.
        mesh = bpy.data.meshes.new('GNM_CONSTR_copy')
        meshes.append(mesh)
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        copy = bpy.data.objects.new('GNM_CONSTR_copy', mesh)
        scene.collection.objects.link(copy)
        assert sources.generated_surface(copy)
        bpy.data.objects.remove(copy)
        planes = {_oname(scene, row['method'], p['name']): p['coordinates']
                  for row in rows for p in row['primitives'] if p['kind'] == 'plane'}
        assert len(planes) == 4
        _check_bone_picks(scene, objects, planes)
        layer.clear(scene)
        print('BLENDER_CONSTRUCTIONS_NOT_SOURCES_PASS: never registered as bone, prefix excluded, '
              'no construction occludes a bone pick')

        path = os.environ.get('GNM_MODEL_PATH')
        if not path:
            print('CONSTRUCTION FACE EXPORT AND LIVE BUDGET NOT TESTED: set GNM_MODEL_PATH')
            return
        model = _live_eye_case(addon, scene, directory, path)
        # The right viewport's local view shows the fitted face: the new layer objects join it.
        space, leave_local_view = _local_view(scene, scene.objects[addon._case_name(addon.GNM_MESH_NAME, scene)])
        res = _check_live_budget(addon, scene)
        drawn = sorted(_cname(scene, row['method']) for row in res['constructions'] if row['primitives'])
        assert {_cname(scene, method) for method in ('eyes_guyomarch_2012', 'nose_rynn_2010',
                                                    'nose_tedeschi_oliveira_2016')} <= set(drawn), drawn
        assert sorted(c.name for c in scene.collection.children if c.name.startswith('GNM_CONSTR_')) == drawn
        assert scene.gnm_live.gerasimov_status.startswith('Gerasimov: '), scene.gnm_live.gerasimov_status
        constructions = {o.name for o in scene.objects if o.name.startswith('GNM_CONSTR_')}
        assert constructions
        if space is not None:
            assert all(scene.objects[name].local_view_get(space) for name in constructions)
            leave_local_view()
            leave_local_view = None
        # The local face: an independent mesh of the solver face alone.
        before = set(scene.objects)
        assert bpy.ops.gnm.finalize_local() == {'FINISHED'}, scene.gnm_live.status_text
        finalized = [o for o in scene.objects if o not in before]
        assert len(finalized) == 1 and finalized[0].type == 'MESH', finalized
        face = finalized[0]
        meshes.append(face.data)
        assert not face.name.startswith('GNM_CONSTR_')
        assert len(face.data.vertices) == model.vertex_count
        assert np.array_equal(addon._core_module('blender_postfit').topology(face.data), model.triangles)
        assert not any(c.name.startswith('GNM_CONSTR_') for c in face.users_collection)
        assert 'GNM_CONSTR_' not in face['gnm_local_finalize_record']
        # The marker export of the offline face fit names no construction.
        csv = Path(directory) / 'live-construction-markers.csv'
        addon._export_markers(scene, str(csv))
        assert 'GNM_CONSTR_' not in csv.read_text(encoding='utf-8')
        assert {o.name for o in scene.objects if o.name.startswith('GNM_CONSTR_')} == constructions
        print('BLENDER_CONSTRUCTIONS_NOT_EXPORTED_PASS: live layers drawn; finalized face = solver face '
              'topology and vertex count, record and marker CSV name no GNM_CONSTR_ object')
    finally:
        if leave_local_view is not None:
            leave_local_view()
        bpy.context.window.scene = previous
        addon._stop_live()
        addon._LIVE.__init__()
        layer.clear(scene)
        owned = {o.data for o in scene.objects if o.type == 'MESH'}
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for collection in list(scene.collection.children):
            bpy.data.collections.remove(collection)
        bpy.data.scenes.remove(scene)
        for mesh in owned | set(meshes):
            if mesh.name in bpy.data.meshes and not mesh.users:
                bpy.data.meshes.remove(mesh)


def _eye_row_fields(rows, fields=EYE_ROW_FIELDS):
    """Eye rows on the adapter's own fields, as Blender and the CLI report both write them."""
    return [{key: row[key] for key in fields} for row in rows]


@contextlib.contextmanager
def _cli_in_blender(addon):
    """The installed add-on's gnm_reconstruct.py, imported in Blender's own Python and NumPy.

    The CLI imports a top-level `cranio`: it is loaded from the add-on folder (the ZIP's code), then
    removed with gnm_reconstruct, and the root logger the CLI configures is restored.
    """
    folder = Path(addon.__file__).resolve().parent

    def cli_modules():
        return [name for name in sys.modules
                if name in ('gnm_reconstruct', 'cranio') or name.startswith('cranio.')]
    saved = {name: sys.modules.pop(name) for name in cli_modules()}
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    sys.path.insert(0, str(folder))
    try:
        cli = importlib.import_module('gnm_reconstruct')
        assert Path(cli.__file__).resolve().parent == folder, cli.__file__
        assert Path(sys.modules['cranio.pipeline'].__file__).resolve().parent == folder / 'cranio'
        yield cli
    finally:
        sys.path.remove(str(folder))
        for name in cli_modules():
            del sys.modules[name]
        sys.modules.update(saved)
        root.handlers[:] = handlers
        root.setLevel(level)


def _run_cli_in_blender(addon, arguments):
    """gnm_reconstruct.main(arguments) in Blender's runtime.

    Returns (exit code, log, [(eye observations, eye rows)] as the pipeline built them before the
    fit, [float64 face vertices] as the pipeline exported them).
    """
    with _cli_in_blender(addon) as cli:
        pipeline = sys.modules['cranio.pipeline']
        calls, faces = [], []
        build_eyes, export_obj = pipeline.eye_observations, pipeline.export_obj

        def eye_observations(*args, **kwargs):
            result = build_eyes(*args, **kwargs)
            calls.append(copy.deepcopy(result))  # the rows gain post-fit fields later
            return result

        def capture(output, vertices, triangles, **kwargs):
            faces.append(np.array(vertices, copy=True))
            return export_obj(output, vertices, triangles, **kwargs)
        pipeline.eye_observations, pipeline.export_obj = eye_observations, capture
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            code = cli.main(arguments)
        return code, log.getvalue(), calls, faces


def check_c6_eyes(addon, directory, typed=''):
    """C6 end to end with the eyes in the fit: the package the Blender flow exports (markers.csv and
    the craniometry document, with sk, dlom and feature_rules) and the CLI on that package alone give
    Blender's eye observations, eye rows and face. `typed`: the age is the text of the Case step, not a file."""
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        print('C6 EYES NOT TESTED: set GNM_MODEL_PATH')
        return
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('C6 eye checks')
    bpy.context.window.scene = scene
    layer = addon._core_module('blender_constructions')
    eyes = addon._core_module('eye_observations')
    meshes = []
    try:
        model = _live_eye_case(addon, scene, directory, path)
        if typed:
            scene.gnm_settings.age_context_path = ''
            scene.workflow.age_range = typed
        suffix = '-typed' if typed else ''
        # The package: the marker CSV v4 of the offline fit and the craniometry export.
        package = Path(directory) / f'c6-eye-package{suffix}'
        package.mkdir()
        csv, document_path = package / 'markers.csv', package / 'craniometry.json'
        addon._export_markers(scene, str(csv))
        scene.gnm_craniometry.export_path = str(document_path)
        assert bpy.ops.gnm.craniometry(action='EXPORT') == {'FINISHED'}
        _, _, meta = addon._core_module('io_csv').read_marker_csv(csv, {}, {})
        exported = json.loads(document_path.read_text(encoding='utf-8'))
        settings = scene.gnm_eyes
        block = {RULE: dict(in_fit=True, sigma_ap_mm=settings.sigma_ap_mm, sigma_frontal_mm=settings.sigma_frontal_mm)}
        assert meta['craniometry'].get('feature_rules') == block, meta['craniometry'].get('feature_rules')
        assert exported.get('feature_rules') == block, exported.get('feature_rules')
        # sk and dlom, with the FH, d and ec points, are accepted against the package's bone sources.
        for document in (meta['craniometry'], exported):
            accepted, refused = addon._core_module('craniometry').accepted_points(
                dict(document, bone_sources=meta['bone_sources']), eyes.GUYOMARCH_CODES)
            assert set(accepted) == set(P) and not refused, refused
        # The age the eyes need travels in the CSV: the CLI needs no --case-metadata.
        if typed:
            assert meta.get('age_at_death_estimate') == addon._core_module('age_context').step_estimate(typed), meta
            # Without the eyes the typed age stays out of the CSV: it is a fit input of the eye rule alone.
            settings.in_fit = False
            addon._export_markers(scene, str(package / 'without-eyes.csv'))
            _, _, plain = addon._core_module('io_csv').read_marker_csv(package / 'without-eyes.csv', {}, {})
            assert 'age_at_death_estimate' not in plain
            settings.in_fit = True
        else:
            assert meta['age_at_death_estimate']['range_years'] == list(AGE), meta.get('age_at_death_estimate')

        # Blender: the live snapshot's eye observations and the face of its solver (live and finalize).
        snap = addon._build_snapshot(scene)
        observations, rows = snap['feature_observations'], snap['feature_rows']
        assert [row['status'] for row in rows] == ['in_fit', 'in_fit'], rows
        solution, _ = addon._core_module('preview').fit_preview(model, snap, addon._fit_settings(scene.gnm_live))
        face = solution.vertices
        assert face.dtype == np.float64 and eyes.EYE_LABELS <= {m.label for m in solution.markers}
        # Finalize hashes the current geometry, never the live cache: with every cached digest
        # wrong (as after a change no handler reports), the live tick drops the eyes but the
        # finalized face is still the solver face with them.
        assert addon._build_snapshot(scene, cached=True)['feature_observations']
        assert addon._MANIFEST_CACHE
        for key, (_, transform) in list(addon._MANIFEST_CACHE.items()):
            addon._MANIFEST_CACHE[key] = ('0' * 64, transform)
        assert addon._build_snapshot(scene, cached=True)['feature_observations'] == []
        # The stored local face is this solver face (in float32 storage).
        before = set(scene.objects)
        assert bpy.ops.gnm.finalize_local() == {'FINISHED'}, scene.gnm_live.status_text
        addon._reset_manifest_cache()
        finalized, = [o for o in scene.objects if o not in before]
        meshes.append(finalized.data)
        assert np.array_equal(addon._core_module('blender_postfit').coordinates(finalized.data.vertices),
                              face.astype(np.float32))

        # The CLI on the package alone, in Blender's runtime: bit for bit.
        arguments = ['--input', str(csv), '--craniometry', str(document_path), '--npz', path]
        here = Path(directory) / f'c6-cli-blender-runtime{suffix}'
        code, log, calls, faces = _run_cli_in_blender(addon, arguments + ['--output', str(here / 'face.obj')])
        assert code == 0, log
        report = json.loads((here / 'face_report.json').read_text(encoding='utf-8'))
        assert not any('Fit settings differ' in warning for warning in report['warnings']), report['warnings']
        (cli_observations, cli_rows), = calls
        assert len(cli_observations) == len(observations) == 2
        for got, want in zip(cli_observations, observations):
            assert dataclasses.astuple(got) == dataclasses.astuple(want), (got, want)
            assert np.array_equal(got.target, want.target), (got.target, want.target)
        assert cli_rows == rows, (cli_rows, rows)
        assert _eye_row_fields(report['feature_constructions']['eyes']) == _eye_row_fields(rows)
        assert eyes.EYE_LABELS <= {marker['label'] for marker in report['solver']['markers']}
        assert faces and all(f.dtype == face.dtype and np.array_equal(f, face) for f in faces)
        runtimes = 'external CLI NOT TESTED: set GNM_EXTERNAL_PYTHON'

        # The CLI in its own environment: within 0.001 mm (Blender's NumPy and the CLI's).
        python = os.environ.get('GNM_EXTERNAL_PYTHON')
        if python:
            external = Path(directory) / f'c6-cli-external{suffix}'
            process = subprocess.run(
                [python, str(Path(addon.__file__).with_name('gnm_reconstruct.py')), *arguments,
                 '--output', str(external / 'face.obj')], capture_output=True, text=True, encoding='utf-8',
                errors='replace', timeout=300, **addon._core_module('external_python').process_options())
            assert process.returncode == 0, process.stdout + process.stderr
            other = json.loads((external / 'face_report.json').read_text(encoding='utf-8'))
            assert not any('Fit settings differ' in warning for warning in other['warnings']), other['warnings']
            other_rows = other['feature_constructions']['eyes']
            assert [row['status'] for row in other_rows] == ['in_fit', 'in_fit'], other_rows
            # The predicted points are compared below, within the tolerance across runtimes.
            states = ('side', 'label', 'status', 'reason')
            assert _eye_row_fields(other_rows, states) == _eye_row_fields(rows, states)
            targets = np.array([o.target for o in observations])
            other_targets = np.array([row['predicted_mm'] for row in other_rows], dtype=float)
            target_mm = float(np.linalg.norm(other_targets - targets, axis=1).max())
            vertices = np.array([line.split()[1:] for line in (external / 'face.obj').read_text().splitlines()
                                 if line.startswith('v ')], dtype=float)
            assert vertices.shape == face.shape, vertices.shape
            vertex_mm = float(np.linalg.norm(vertices - face, axis=1).max())
            assert target_mm <= RUNTIME_TOLERANCE_MM and vertex_mm <= RUNTIME_TOLERANCE_MM, (target_mm, vertex_mm)
            runtimes = (f"external CLI (NumPy {other['software']['numpy']} vs Blender's {np.__version__}): "
                        f"eye targets {'bit for bit' if np.array_equal(other_targets, targets) else 'differ'}, "
                        f"max eye target {target_mm:.3g} mm, max vertex {vertex_mm:.3g} mm "
                        f"(OBJ 6 decimals) <= {RUNTIME_TOLERANCE_MM} mm")
        print(f'BLENDER_C6_EYES{"_TYPED_AGE" if typed else ""}_PASS: package markers.csv + craniometry.json carry sk/dlom, feature_rules and '
              f'the age; CLI on the package in Blender\'s runtime: eye observations, eye rows and {len(face)} '
              f'vertices bit for bit; {runtimes}')
    finally:
        bpy.context.window.scene = previous
        addon._stop_live()
        addon._LIVE.__init__()
        layer.clear(scene)
        owned = {o.data for o in scene.objects if o.type == 'MESH'}
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for collection in list(scene.collection.children):
            bpy.data.collections.remove(collection)
        bpy.data.scenes.remove(scene)
        for mesh in owned | set(meshes):
            if mesh.name in bpy.data.meshes and not mesh.users:
                bpy.data.meshes.remove(mesh)


def run_constructions_checks(addon, directory):
    check_default_document_unchanged(addon)
    check_snapshot_eye_observations(addon, directory)
    check_guided_eyes(addon, directory)
    check_layer_created_toggled_cleared(addon)
    check_layers_per_case(addon)
    check_live_layer(addon)
    check_constructions_not_exported(addon, directory)
    check_c6_eyes(addon, directory)
    check_c6_eyes(addon, directory, typed='30')
