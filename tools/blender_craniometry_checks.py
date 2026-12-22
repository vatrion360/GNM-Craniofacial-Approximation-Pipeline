"""Actual RNA/geometry/export checks for the installed add-on, independent of UI mocks."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import bpy
import numpy as np
from mathutils import Vector

from blender_layout_stub import RecordingLayout


def check_unfinished_distance(addon):
    """A ticked row that is not filled in yet is an issue of its step: the panels are drawn, the fit waits."""
    adapter, module, ui, workflow = (addon._core_module(name) for name in (
        'blender_workflow', 'blender_craniometry', 'workflow_ui', 'workflow'))
    previous, scene = bpy.context.window.scene, bpy.data.scenes.new('Unfinished craniometry distance')
    bpy.context.window.scene = scene
    step = next(panel for panel in ui.PANELS if panel.key == 'craniometry')

    def drawn(panel):
        layout = RecordingLayout()
        panel.draw(SimpleNamespace(layout=layout, key=getattr(panel, 'key', ''), number=getattr(panel, 'number', 0)),
                   bpy.context)
        return ''.join(''.join(layout.labels).split())

    def shown(text):
        return ''.join(text.split()) in drawn(step)
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'unfinished-distance'
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        scene.workflow.step = workflow.number('craniometry')
        untouched = workflow.input_digest(adapter.snapshot(scene))
        # The first tick picks the only target the fit accepts; an explicit choice is kept and named as refused.
        row, chosen = scene.gnm_cranial_bindings['zy-zy'], scene.gnm_cranial_bindings['eu-eu']
        assert row.target_mode == 'skin_markers' and not row.is_property_set('target_mode')
        chosen.target_mode = 'skin_markers'
        row.enabled = chosen.enabled = True
        assert (row.target_mode, row.target_mm) == ('reviewed_prediction', 0.) and chosen.target_mode == 'skin_markers'
        refused = 'Refused by the fit: it counts the markers twice'
        for key, expected in (('eu-eu', True), ('zy-zy', False)):
            scene.gnm_craniometry.active_measurement = scene.gnm_cranial_bindings.find(key)
            assert (''.join(refused.split()) in drawn(module.GNM_PT_craniometry)) is expected, key
        chosen.enabled = False
        for change, reason in (
                (dict(), 'zy-zy: reviewed skin target must be finite and positive'),
                (dict(target_mm=130.), 'zy-zy: document marker_a'),
                (dict(marker_a='Zygion_Right', marker_b='Zygion_Left'), 'zy-zy: document method')):
            for name, value in change.items():
                setattr(row, name, value)
            assert drawn(ui.GNM_PT_panel) is not None and shown(workflow.CRANIOMETRY_INCOMPLETE) and shown(reason), reason
            state = adapter.snapshot(scene, draft=True)
            assert state['skull']['craniometry_problem'] == reason, state['skull']['craniometry_problem']
            assert ui.started(workflow.number('craniometry'), state)
            for refuses in (adapter.snapshot, adapter.diagnose):
                try:
                    refuses(scene)
                except ValueError as exc:
                    assert str(exc) == reason, exc
                else:
                    raise AssertionError(f'{refuses.__name__} accepted an unfinished distance')
        row.method = 'Synthetic documented prediction'
        state = adapter.snapshot(scene, draft=True)
        assert 'craniometry_problem' not in state['skull'] and state == adapter.snapshot(scene)
        assert not shown(workflow.CRANIOMETRY_INCOMPLETE)
        row.enabled = False
        assert workflow.input_digest(adapter.snapshot(scene)) == untouched
        print('BLENDER_UNFINISHED_DISTANCE_PASS')
    finally:
        bpy.context.window.scene = previous
        bpy.data.scenes.remove(scene)


def check_ticked_and_unticked(addon):
    """With the eyes in the fit all 14 rows are inputs of the case. A row ticked only to be looked at leaves
    them as they were; what the user typed or chose stays."""
    adapter, workflow = addon._core_module('blender_workflow'), addon._core_module('workflow')
    previous, scene = bpy.context.window.scene, bpy.data.scenes.new('Ticked and unticked distance')
    bpy.context.window.scene = scene

    def inputs():
        state = adapter.snapshot(scene)
        assert len(state['skull']['craniometry']['bindings']) == 14
        return workflow.input_digest(state)
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'ticked-distance'
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        scene.gnm_eyes.in_fit = True
        row, before = scene.gnm_cranial_bindings['zy-zy'], inputs()
        row.enabled = True
        assert row.target_mode == 'reviewed_prediction'
        row.enabled = False
        assert inputs() == before and not row.is_property_set('target_mode')
        # What was typed comes back with the next tick.
        row.enabled = True
        row.target_mm, row.marker_a, row.marker_b, row.method = 130., 'Zygion_Right', 'Zygion_Left', 'Synthetic method'
        filled = inputs()
        row.enabled = False
        row.enabled = True
        assert row.target_mode == 'reviewed_prediction' and inputs() == filled
        # A mode the user picks, also while the row is ticked, is theirs.
        for mode in ('skin_markers', 'reviewed_prediction'):
            row.target_mode = mode
            row.enabled = False
            chosen = inputs()
            row.enabled = True
            row.enabled = False
            assert row.is_property_set('target_mode') and row.target_mode == mode and inputs() == chosen, mode
            row.enabled = True
        print('BLENDER_TICKED_DISTANCE_PASS')
    finally:
        bpy.context.window.scene = previous
        bpy.data.scenes.remove(scene)


def run_craniometry_checks(addon, directory):
    check_unfinished_distance(addon)
    check_ticked_and_unticked(addon)
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Craniometry software checks')
    bpy.context.window.scene = scene
    module = addon._core_module('blender_craniometry')
    core = addon._core_module('craniometry')
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.normal_mode = 'FACE'
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
        assert len(scene.gnm_cranial_points) == 22 and len(scene.gnm_cranial_bindings) == 14
        assert all(row['bone_mm'] is None for row in core.measure(module.document(scene)))
        mesh = bpy.data.meshes.new('Synthetic preserved vault')
        mesh.from_pydata([(-80, -20, 0), (80, -20, 0), (80, 20, 0), (-80, 20, 0)], [], [(0, 1, 2), (0, 2, 3)])
        obj = bpy.data.objects.new('Preserved vault', mesh)
        scene.collection.objects.link(obj)
        source = addon._register_bone_source(scene, obj)
        source.anatomy = 'CRANIUM'
        bpy.context.view_layer.update()
        original = addon._source_manifest(scene, bpy.context.evaluated_depsgraph_get())
        points = {p.code: p for p in scene.gnm_cranial_points}
        for code, x, vertex in [('eu_R', 60., 0), ('eu_L', -60., 1)]:
            point = points[code]
            module.place_point(bpy.context, point, Vector((x, 0, 0)), obj)
            scene.gnm_craniometry.active_point = list(core.POINTS).index(code)
            assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
            assert module._review_current(scene, point)
            point.skin_vertex, point.skin_depth_mm = vertex, 5.
            point.tissue_source = 'Synthetic software fixture; not anatomical evidence'
            assert bpy.ops.gnm.craniometry(action='SKIN') == {'FINISHED'}
            marker = scene.gnm_markers[-1]
            assert not marker.use_for_fit and not marker.mapping_reviewed
            marker.mapping_reviewed = marker.use_for_fit = True
            # A chord endpoint must be fitted, so it needs a declared sigma (synthetic value).
            marker.wf_sigma_n = marker.wf_sigma_t = 1.
        bpy.context.view_layer.update()
        assert addon._source_manifest(scene, bpy.context.evaluated_depsgraph_get()) == original
        rows = {r['measurement']: r for r in core.measure(module.document(scene))}
        assert rows['eu-eu']['bone_mm'] == 120. and rows['eu-eu']['definition_reviewed']
        assert rows['ba-b']['status'] == 'missing'
        # Moving the point invalidates anatomical review even if geometry has not changed.
        point = points['eu_R']
        point.bone_empty.location.x += 1
        bpy.context.view_layer.update()
        assert not module._review_current(scene, point)
        point.bone_empty.location.x -= 1
        bpy.context.view_layer.update()
        assert module._review_current(scene, point)
        if os.environ.get('GNM_MODEL_PATH'):
            scene.gnm_live.npz_path = os.environ['GNM_MODEL_PATH']
            binding = next(b for b in scene.gnm_cranial_bindings if b.measurement == 'eu-eu')
            binding.marker_a, binding.marker_b = 'Cranio_eu_R', 'Cranio_eu_L'
            binding.method = 'Synthetic documented skin-distance prediction'
            # The skin-marker distance would count the markers twice: chords use a reviewed prediction.
            binding.target_mode, binding.target_mm = 'reviewed_prediction', 130.
            binding.mapping_reviewed, binding.enabled = True, True
            before = addon._fingerprint(scene)
            snap = addon._build_snapshot(scene)
            assert snap['chords'] == [] and snap['chords_skipped'] == [('eu-eu', core.CHORD_SIGMA_SKIP)]
            binding.sigma_mm = 2.
            chord, = addon._build_snapshot(scene)['chords']
            assert (chord.name, chord.vertices, chord.target_mm, chord.sigma_mm) == ('eu-eu', (0, 1), 130., 2.)
            for code, x in [('ba', 4.), ('b', 24.)]:
                module.place_reference(bpy.context, points[code], Vector((x, 0, 0)), obj)
                scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find(code)
                assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
            scene.gnm_craniometry.active_measurement = scene.gnm_cranial_bindings.find('ba-b')
            assert bpy.ops.gnm.craniometry(action='ADD_DISTANCE') == {'FINISHED'}
            independent = scene.gnm_donor_distances[0]
            independent.vertex_a, independent.vertex_b = 2, 3
            independent.offset_mm, independent.sigma_mm = 1.5, 1.
            # Basion and Bregma are step 4 markers of the same bone sites: placing the step 2 point fills them.
            assert len(scene.gnm_markers) == 4
            for code, label in [('ba', 'Basion'), ('b', 'Bregma')]:
                copied = scene.gnm_markers[label]
                assert copied.is_placed and points[code].copied_marker == label
                assert (copied.bone_empty.matrix_world.translation
                        - points[code].bone_empty.matrix_world.translation).length < 1e-6
            assert addon._build_snapshot(scene)['chords'][-1].target_mm == 21.5
            binding.sigma_mm = 3.
            assert addon._fingerprint(scene) != before
            path = Path(directory)/'cranial-markers.csv'
            addon._export_markers(scene, str(path))
            targets, _, meta = addon._core_module('io_csv').read_marker_csv(path, {}, {})
            assert meta['fit_settings']['craniometry_sha256'] == core.document_sha256(meta['craniometry'])
            chords, skipped = core.resolve_chords(meta['craniometry'], [t.label for t in targets],
                [t.vertex for t in targets], [t.xyz for t in targets], meta['marker_records'],
                meta['bone_positions_mm'], meta['model_sha256'])
            snap = addon._build_snapshot(scene)
            assert chords == snap['chords'] and skipped == snap['chords_skipped'] == []
            # An excluded endpoint must remove only its dependent chord.
            scene.gnm_markers[1].use_for_fit = False
            snap = addon._build_snapshot(scene)
            assert [chord.name for chord in snap['chords']] == ['ba – b']
            assert snap['chords_skipped'] == [('eu-eu', 'skin endpoint not included in fit')]
            scene.gnm_markers[1].use_for_fit = True
            # Neither a reconstructed endpoint nor stale source geometry is accepted as observed.
            scene.gnm_markers[1].bone_status = 'reconstructed'
            try:
                addon._build_snapshot(scene)
            except ValueError as exc:
                assert 'observed bone' in str(exc)
            else:
                raise AssertionError('Accepted an inferred measurement control')
            scene.gnm_markers[1].bone_status = 'observed'
            obj.location.z += .5
            bpy.context.view_layer.update()
            try:
                addon._build_snapshot(scene)
            except ValueError as exc:
                assert 'current' in str(exc)
            else:
                raise AssertionError('Accepted a stale measurement control')
            obj.location.z -= .5
            bpy.context.view_layer.update()
        scene.gnm_craniometry.export_path = str(Path(directory)/'craniometry.json')
        assert bpy.ops.gnm.craniometry(action='EXPORT') == {'FINISHED'}
        exported = json.loads(Path(scene.gnm_craniometry.export_path).read_text())
        assert len(exported['measurements']) == 14
        assert core.measure(exported)[4]['bone_mm'] == 120.
        # Clear a borrowed reference without deleting the marker it points to.
        point = points['eu_R']
        name = point.bone_empty.name
        scene.gnm_craniometry.active_point = list(core.POINTS).index('eu_R')
        assert bpy.ops.gnm.craniometry(action='CLEAR') == {'FINISHED'}
        assert name in bpy.data.objects and scene.gnm_markers[0].bone_empty.name == name
        assert point.bone_empty is None
        # Step 2 creates the canonical bone observation once and preserves a subsequent independent edit.
        point = points['n']
        assert not module.place_reference(bpy.context, point, Vector((0, 0, 0)), obj)
        marker = scene.gnm_markers['Nasion']
        assert marker.is_placed and not marker.is_property_set('wf_depth') and not marker.wf_normal_review
        count = len(scene.gnm_markers)
        assert not module.place_reference(bpy.context, point, Vector((1, 0, 0)), obj)
        assert len(scene.gnm_markers) == count and marker.bone_empty.location.x == 1.
        marker.bone_empty.location.x += 4.
        bpy.context.view_layer.update()
        assert 'retained' in module.place_reference(bpy.context, point, Vector((2, 0, 0)), obj)
        assert marker.bone_empty.location.x == 5. and point.bone_empty.location.x == 2.
        scene.gnm_craniometry.active_point = scene.gnm_cranial_points.find('n')
        marker.wf_note = 'Existing case note'
        assert bpy.ops.gnm.craniometry(action='COPY_MARKER') == {'FINISHED'}
        assert marker.bone_empty.location.x == 2. and marker.wf_note == 'Existing case note'
        for code, x in [('d_R', 12.), ('d_L', -12.)]:
            module.place_point(bpy.context, points[code], Vector((x, 0, 0)), obj)
        assert bpy.ops.gnm.craniometry(action='SYNC') == {'FINISHED'}
        binding = scene.gnm_cranial_bindings['d-d']
        assert (binding.marker_a, binding.marker_b) == ('Dacryon_Right', 'Dacryon_Left')
        orbital = scene.gnm_markers[binding.marker_a]
        assert orbital.is_placed
        orbital.bone_empty.location.y = .7
        bpy.context.view_layer.update()
        assert not module.place_reference(bpy.context, points['d_R'], Vector((12, 0, 0)), obj)
        assert abs(orbital.bone_empty.location.y - .7) < 1e-6
        count = len(scene.gnm_markers)
        assert bpy.ops.gnm.craniometry(action='SYNC') == {'FINISHED'}
        assert len(scene.gnm_markers) == count
        # A step 2 point whose step 4 marker is the same landmark fills that marker when it is placed
        # (manual test 2026-11-29: placed fmt/ft/po/ss/zm points left their markers unplaced).
        assert not module.place_reference(bpy.context, points['fmt_R'], Vector((40., 5., 0)), obj)
        copied = scene.gnm_markers['FrontomalareTemporale_Right']
        assert copied.is_placed and points['fmt_R'].copied_marker == 'FrontomalareTemporale_Right'
        assert (copied.bone_empty.matrix_world.translation - Vector((40., 5., 0))).length < 1e-6
        # Ectoconchion and Alare keep separate localization protocols: no step 4 copy.
        module.place_reference(bpy.context, points['ec_R'], Vector((35., 8., 0)), obj)
        assert 'Ectoconchion_Right' not in scene.gnm_markers and not points['ec_R'].copied_marker
        assert bpy.ops.gnm.workflow_action(action='BONE_POINT', label='ba') == {'FINISHED'}
        assert scene.workflow.step == addon._core_module('workflow').number('craniometry') \
            and module.selected_point(scene).code == 'ba'
        # Units and display helper lifetime are explicit.
        scene.unit_settings.scale_length = 1.
        try:
            module.document(scene)
        except ValueError as exc:
            assert '0.001' in str(exc)
        else:
            raise AssertionError('Accepted metre coordinates as mm')
        module.toggle_segment()
        assert module._draw_handle is not None
        addon._gnm_live_on_load_post(None)
        assert module._draw_handle is None
        print('BLENDER_CRANIOMETRY_PASS: 22 points, 14 chords, fit chords, units, missing/inferred/stale, CSV parity')
    finally:
        addon._stop_live()
        module.clear_segment()
        bpy.context.window.scene = previous
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
