"""Blender checks of the nose and eye constructions: real RNA, export and live snapshot.

Synthetic geometry and values only; no anatomical evidence. Called by tools/blender_smoke.py.
"""
import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace

import bpy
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

        # Eyes stay out of the fit by default; no sigma is assumed and the document records none.
        settings = scene.gnm_eyes
        assert (settings.in_fit, settings.sigma_ap_mm, settings.sigma_frontal_mm) == (False, 0., 0.)
        assert cm.document(scene)['feature_rules'] == {
            RULE: dict(in_fit=False, sigma_ap_mm=None, sigma_frontal_mm=None)}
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


def run_constructions_checks(addon, directory):
    check_snapshot_eye_observations(addon, directory)
