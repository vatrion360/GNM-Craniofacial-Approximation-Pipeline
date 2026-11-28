"""Blender checks of the nose and eye constructions: real RNA, export and live snapshot.

Synthetic geometry and values only; no anatomical evidence. Called by tools/blender_smoke.py.
"""
import dataclasses
import json
import os
from pathlib import Path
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

        # The age file is read by Apply and the marker export only, never by the live snapshot.
        age_path = Path(directory) / 'eye-age.json'
        age = dict(addon._core_module('age_context').empty_estimate(), range_years=list(AGE),
                   method='Synthetic age method', source='Synthetic age source', reviewed=True)
        age_path.write_text(json.dumps({'age_at_death_estimate': age}), encoding='utf-8')
        scene.gnm_settings.age_context_path = str(age_path)
        snap = addon._build_snapshot(scene)
        assert snap['feature_observations'] == []
        assert [row['reason'] for row in snap['feature_rows']] == ['age not declared'] * 2
        assert tissue.scene_age_metadata(scene)['age_at_death_estimate'] == age
        assert tissue.declared_age_range(scene) == AGE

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
        # Stale bone geometry is refused against the scene's current manifest.
        bone.location.z += .5
        bpy.context.view_layer.update()
        snap = addon._build_snapshot(scene)
        assert snap['feature_observations'] == []
        assert all('missing or stale bone source' in row['reason'] for row in snap['feature_rows'])
        bone.location.z -= .5
        bpy.context.view_layer.update()
        _same_observations(addon._build_snapshot(scene)['feature_observations'], expected)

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
        print('BLENDER_EYE_SNAPSHOT_PASS: sk/dlom references, feature_rules, age read on Apply/export only, '
              'live eye observations = exported document, stale source refused, eye panel')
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

        # Without the eyes the guided state and fit are as before: no document, no eye observation.
        settings.in_fit = False
        state = adapter.snapshot(scene, verify_placements=True)
        assert 'craniometry' not in state['skull'] and 'eye_age_range_years' not in state['skull']
        _, _, report = guided.deform_case(model, state)
        assert not eyes.EYE_LABELS & set(report['markers']) and 'eyes' not in report
        print('BLENDER_GUIDED_EYES_PASS: guided state carries the eye document and age; eyes in its solver '
              'markers, equal to the live observations; none without the eyes')
    finally:
        bpy.context.window.scene = previous
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in meshes:
            if not mesh.users:
                bpy.data.meshes.remove(mesh)


def run_constructions_checks(addon, directory):
    check_default_document_unchanged(addon)
    check_snapshot_eye_observations(addon, directory)
    check_guided_eyes(addon, directory)
