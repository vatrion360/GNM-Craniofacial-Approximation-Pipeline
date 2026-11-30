"""Unified 80-marker catalog in the add-on: no default depths, fit only with entered depths.

Run with blender -b --factory-startup --python-exit-code 1 --python tools/blender_catalog_checks.py
(optionally followed by `-- <addon zip>`). GNM_MODEL_PATH selects the model; the default is
models/gnm_head.npz. Synthetic geometry; this is a software check, not anatomy.
"""
from contextlib import contextmanager
import csv
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path(os.environ.get('GNM_MODEL_PATH') or ROOT/'models'/'gnm_head.npz')


def _fit_labels(addon, scene):
    return [item.label for item, _ in addon._included_fit_markers(scene)]


def _new_scene(name):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
    return scene


def _surface(addon, scene):
    mesh = bpy.data.meshes.new('Catalog synthetic bone surface')
    mesh.from_pydata([(-40, -40, 0), (40, -40, 0), (0, 40, 0)], [], [(0, 1, 2)])
    surface = bpy.data.objects.new('Catalog preserved bone', mesh)
    scene.collection.objects.link(surface)
    addon._register_bone_source(scene, surface).normals_reviewed = True
    scene.gnm_settings.normal_mode = 'FACE'  # one synthetic triangle has no local patch
    bpy.context.view_layer.update()
    return surface


def _remove(scene):
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.scenes.remove(scene)


def check_initialisation(addon, scene):
    landmarks = addon._core_module('landmarks')
    catalog = addon._core_module('catalog')
    vertices = addon._core_module('backend.gnm_backend').LABEL_TO_VERTEX
    assert not hasattr(scene.gnm_settings, 'marker_set')
    assert 'apply_paper_tissues' not in dir(bpy.ops.gnm)
    assert not hasattr(addon, 'GNM_OT_apply_paper_tissues')
    assert not hasattr(addon, 'ADDON_TO_JSON_KEY') and not hasattr(addon, '_json_confidence')
    items = scene.gnm_settings.bl_rna.properties['tissue_table'].enum_items
    assert [(e.identifier, e.value) for e in items] == [('NONE', 0), ('FILE', 3)]
    assert bpy.ops.gnm.init_markers() == {'FINISHED'}
    assert len(scene.gnm_markers) == 80
    assert [m.label for m in scene.gnm_markers] == landmarks.LANDMARK_ORDER
    for item in scene.gnm_markers:
        assert not item.is_property_set('wf_depth'), item.label
        assert item.tissue_depth_mm == 0.0 and item.tissue_source == '', item.label
        assert not item.is_placed and item.name == item.label
        assert item.side == landmarks.side_of(item.label)
        assert item.gnm_index == addon._encode_index(vertices[item.label], True)
        assert item.wf_kind == (catalog.BY_ID[item.label].type or 'NONE'), item.label
    assert scene.gnm_markers['Infraorbitale_Right'].wf_kind == 'NONE'
    assert scene.gnm_markers['Gonion_Right'].side == -1 and scene.gnm_markers['Gonion_Left'].side == 1
    # Repeating it adds nothing and keeps case values.
    scene.gnm_markers['Nasion'].marker_notes = 'kept'
    assert bpy.ops.gnm.init_markers() == {'FINISHED'}
    assert len(scene.gnm_markers) == 80 and scene.gnm_markers['Nasion'].marker_notes == 'kept'
    # No bundled landmark map is picked up any more; reviewed user maps stay explicit.
    scene.gnm_live.json_path = ''
    addon._autodetect_paths(scene)
    assert scene.gnm_live.json_path == ''
    print('BLENDER_CATALOG_INIT_PASS: 80 markers, no depth, no marker set, no Table 2 operator')


def check_fit_needs_entered_depth(addon, adapter, scene, surface):
    glabella, nasion = scene.gnm_markers['Glabella'], scene.gnm_markers['Nasion']
    addon._place_marker_at(bpy.context, glabella, Vector((0., 5., 0.)), surface)
    addon._place_marker_at(bpy.context, nasion, Vector((0., -5., 0.)), surface)
    bpy.context.view_layer.update()
    for item in (glabella, nasion):
        assert item.is_placed and not item.is_property_set('wf_depth')
        assert (item.target_empty.matrix_world.translation - item.bone_empty.matrix_world.translation).length < 1e-6
    assert 'Glabella' not in _fit_labels(addon, scene) and 'Nasion' not in _fit_labels(addon, scene)
    # Review focus 3: an entered 0.0 mm is entered, unlike "not entered".
    adapter.set_entered_depth(nasion, 0.0)
    assert nasion.is_property_set('wf_depth') and nasion.wf_depth == 0.0
    assert _fit_labels(addon, scene) == ['Nasion']
    adapter.set_entered_depth(nasion, 5.0)
    bpy.context.view_layer.update()
    bone = nasion.bone_empty.matrix_world.translation
    assert nasion.wf_depth == 5.0 and nasion.tissue_depth_mm == 5.0
    assert abs((nasion.target_empty.matrix_world.translation - bone).length - 5.0) < 1e-5
    # With a chosen direction the target follows it through apply_target.
    nasion.wf_direction = 'NORMAL'
    adapter.set_entered_depth(nasion, 6.0)
    bpy.context.view_layer.update()
    offset = nasion.target_empty.matrix_world.translation - nasion.bone_empty.matrix_world.translation
    assert nasion.tissue_depth_mm == 6.0 and abs(offset.length - 6.0) < 1e-5
    assert offset.normalized().dot(adapter.surface_axis(nasion)) > 1 - 1e-6
    adapter.set_entered_depth(nasion, 5.0)
    print('BLENDER_CATALOG_FIT_PASS: placed without depth excluded; entered 0.0 mm included')


def check_depth_writers(addon, adapter, scene):
    """Percentage edits scale entered depths only; they never create a depth."""
    glabella, nasion = scene.gnm_markers['Glabella'], scene.gnm_markers['Nasion']
    for item in scene.gnm_markers:
        item.adjust_depth_selected = item in (glabella, nasion)
    try:
        assert addon._core_module('blender_marker_depths').apply_adjustment(
            addon, bpy.context, 10., 'INCREASE') == 1
        bpy.context.view_layer.update()
        assert abs(nasion.wf_depth - 5.5) < 1e-6 and nasion.tissue_depth_mm == nasion.wf_depth
        offset = nasion.target_empty.matrix_world.translation - nasion.bone_empty.matrix_world.translation
        assert abs(offset.length - nasion.wf_depth) < 1e-5
        assert not glabella.is_property_set('wf_depth') and glabella.tissue_depth_mm == 0.0
        glabella.adjust_depth_selected = False
        for item in scene.gnm_markers:
            item.adjust_depth_selected = item == glabella
        try:
            addon._core_module('blender_marker_depths').apply_adjustment(addon, bpy.context, 10., 'INCREASE')
        except ValueError as exc:
            assert 'entered depth' in str(exc), str(exc)
        else:
            raise AssertionError('A percentage change created a depth')
    finally:
        for item in scene.gnm_markers:
            item.adjust_depth_selected = False
    adapter.set_entered_depth(nasion, 5.0)
    print('BLENDER_CATALOG_DEPTH_WRITERS_PASS: percentage edits only scale entered depths')


def check_export_reimport(addon, adapter, scene, directory):
    if not MODEL.is_file():
        print('CATALOG EXPORT/REIMPORT NOT TESTED: set GNM_MODEL_PATH')
        return
    io_csv = addon._core_module('io_csv')
    glabella = scene.gnm_markers['Glabella']
    bone = list(glabella.bone_empty.matrix_world.translation)
    scene.gnm_live.npz_path = str(MODEL)
    path = directory/'catalog-markers.csv'
    addon._export_markers(scene, str(path))
    targets, skipped, meta = io_csv.read_marker_csv(path, {}, {})
    assert [t.label for t in targets] == ['Nasion']
    assert ('Glabella', 'bone placed, depth not entered') in skipped
    assert set(meta['unused_bones_mm']) == {'Glabella'}
    np.testing.assert_allclose(meta['unused_bones_mm']['Glabella'], bone, atol=1e-6, rtol=0)
    assert 'requested_marker_set' not in meta
    with open(path, encoding='utf-8', newline='') as stream:
        rows = {row['label']: row for row in csv.DictReader(line for line in stream if not line.startswith('#'))}
    assert rows['Glabella']['placed'] == '0' and rows['Glabella']['x'] == rows['Glabella']['bone_x'] == ''
    assert rows['Nasion']['placed'] == '1' and float(rows['Nasion']['tissue_depth_mm']) == 5.0
    assert len(rows) == 80
    other = _new_scene('Catalog reimport')
    try:
        assert bpy.ops.gnm.import_marker_csv(filepath=str(path)) == {'FINISHED'}
        bpy.context.view_layer.update()
        restored = other.gnm_markers['Glabella']
        assert restored.is_placed and not restored.is_property_set('wf_depth')
        np.testing.assert_allclose(restored.bone_empty.matrix_world.translation, bone, atol=1e-6, rtol=0)
        assert restored.tissue_depth_mm == 0.0
        np.testing.assert_allclose(restored.target_empty.matrix_world.translation, bone, atol=1e-6, rtol=0)
        # B1 at the CSV boundary: a placed row with a documented source returns entered.
        nasion = other.gnm_markers['Nasion']
        assert nasion.is_placed and nasion.is_property_set('wf_depth') and nasion.wf_depth == 5.0
        assert nasion.tissue_source == rows['Nasion']['tissue_source'] != ''
        assert _fit_labels(addon, other) == ['Nasion']
        # A second import never replaces an existing placement.
        try:
            result = bpy.ops.gnm.import_marker_csv(filepath=str(path))
        except RuntimeError as exc:
            assert 'already placed' in str(exc), str(exc)
        else:
            assert result == {'CANCELLED'}
    finally:
        bpy.context.window.scene = scene
        _remove(other)
    print('BLENDER_CATALOG_EXPORT_REIMPORT_PASS: bone point without depth survives export and import; '
          'a documented depth returns entered')


def check_values_import(adapter, scene):
    glabella = scene.gnm_markers['Glabella']
    row = dict(adapter.values(glabella), depth=3.0, direction='NORMAL')
    adapter.set_rows(scene, {'Glabella': row})
    bpy.context.view_layer.update()
    assert glabella.is_property_set('wf_depth') and glabella.wf_depth == 3.0
    offset = glabella.target_empty.matrix_world.translation - glabella.bone_empty.matrix_world.translation
    assert glabella.tissue_depth_mm == 3.0 and abs(offset.length - 3.0) < 1e-5
    adapter.set_rows(scene, {'Glabella': dict(row, depth=None)})
    assert not glabella.is_property_set('wf_depth')
    print('BLENDER_CATALOG_VALUES_IMPORT_PASS: imported depths are entered values')


def check_table_enters_depth(addon, scene, surface, directory):
    """A user value equal to the stored distance (0.0 included) still becomes an entered depth."""
    tissue = addon._core_module('tissue')
    depths = addon._core_module('blender_marker_depths')
    rhinion, bregma, vertex, fresh = (scene.gnm_markers[label] for label in
                                      ('Rhinion', 'Bregma', 'Vertex', 'Supraglabella'))
    for item, xyz in ((rhinion, (10., 0., 0.)), (bregma, (-10., 0., 0.)), (vertex, (0., 15., 0.)),
                      (fresh, (0., -15., 0.))):
        addon._place_marker_at(bpy.context, item, Vector(xyz), surface)
    bpy.context.view_layer.update()
    # A stored distance without an entered depth (as in an older scene): 4 mm, wf_depth unset.
    bregma.tissue_depth_mm = 4.
    bpy.context.view_layer.update()
    assert not any(m.is_property_set('wf_depth') for m in (rhinion, bregma, vertex))
    assert rhinion.tissue_depth_mm == 0. and bregma.tissue_depth_mm == 4.
    path = directory/'catalog-user-table.json'
    doc = tissue.empty_table('catalog_synthetic')
    doc['citation'] = 'Synthetic fixture only'
    doc['landmarks']['Rhinion'] = dict(central_mm=0.)
    doc['landmarks']['Bregma'] = dict(central_mm=4.)
    doc['landmarks']['Supraglabella'] = dict(central_mm=3.)
    tissue.write_table(path, doc)
    for item in scene.gnm_markers:
        item.adjust_depth_selected = item in (rhinion, bregma, fresh)
    try:
        assert addon._core_module('blender_tissue').apply_selected_table(addon, bpy.context, path, True) == 3
    finally:
        for item in scene.gnm_markers:
            item.adjust_depth_selected = False
    bpy.context.view_layer.update()
    assert rhinion.is_property_set('wf_depth') and rhinion.wf_depth == 0. and rhinion.tissue_depth_mm == 0.
    np.testing.assert_allclose(rhinion.target_empty.matrix_world.translation,
                               rhinion.bone_empty.matrix_world.translation, atol=1e-6, rtol=0)
    assert bregma.is_property_set('wf_depth') and bregma.wf_depth == 4. and bregma.tissue_depth_mm == 4.
    # A freshly placed marker has no skin axis yet; the table depth follows its recorded normal.
    assert fresh.wf_depth == 3. and fresh.tissue_depth_mm == 3.
    offset = fresh.target_empty.matrix_world.translation - fresh.bone_empty.matrix_world.translation
    assert abs(offset.length - 3.) < 1e-5
    assert offset.normalized().dot(Vector(fresh.bone_empty['gnm_normal'])) > 1 - 1e-6
    replacement = json.loads(fresh.depth_adjustment_history)[-1]['replacement']
    assert replacement['before_axis_length_mm'] == 0. and 'recorded marker normal' in replacement['axis_from']
    np.testing.assert_allclose(replacement['before_target_mm'], fresh.bone_empty.matrix_world.translation, atol=1e-6)
    # The shared transaction itself: an unchanged value is skipped only when it is already entered.
    audit = lambda row, timestamp: (dict(utc=timestamp, method='synthetic_check'), row['old_source'])
    assert depths._apply_changes(addon, bpy.context, [vertex], lambda item: 0., audit) == 1
    assert vertex.is_property_set('wf_depth') and vertex.wf_depth == 0.
    assert depths._apply_changes(addon, bpy.context, [vertex], lambda item: 0., audit) == 0
    labels = _fit_labels(addon, scene)
    assert {'Rhinion', 'Bregma', 'Vertex', 'Supraglabella'} <= set(labels), labels
    print('BLENDER_CATALOG_TABLE_ENTERED_PASS: table/transaction values equal to the stored depth become entered')


def check_reviewed_map_keys(addon, scene, directory):
    if not MODEL.is_file():
        print('REVIEWED MAP KEYS NOT TESTED: model missing')
        return
    model = addon._load_gnm_model(str(MODEL))
    addon._bind_case(scene)
    addon._LIVE.model = model
    addon._LIVE.model_hash = addon._core_module('validation').sha256_file(str(MODEL))
    scene.gnm_live.json_path = str(directory/'catalog-reviewed-map.json')
    item = scene.gnm_markers.add()
    item.name = item.label = 'Orbita_Dr_Ext'
    item.gnm_vertex_override = 7426
    item.mapping_reviewed = True
    try:
        assert bpy.ops.gnm.export_landmark_json() == {'FINISHED'}
        document = json.loads(Path(scene.gnm_live.json_path).read_text(encoding='utf-8'))
        assert 'Ectoconchion_Right' in document['landmarks'] and 'Orbita_Dr_Ext' not in document['landmarks']
    finally:
        scene.gnm_markers.remove(scene.gnm_markers.find(item.name))
        addon._LIVE.model = None
        addon._LIVE.reviewed_map = {}
        scene.gnm_live.json_path = ''
    print('BLENDER_CATALOG_REVIEWED_MAP_PASS: exported map keys are catalog IDs')


LEGACY_DIAGNOSTIC = 'Run diagnostics for the current inputs'


def _place_rows(addon, scene, surface, labels):
    """Rows exactly as an old scene stored them: old labels, objects named after them.

    Built in a stamped scene, so placing does not migrate it yet; _make_legacy then
    removes the stamp, as in a file saved by an older version.
    """
    addon._core_module('blender_catalog_migration').mark_current(scene)
    for label in labels:
        item = scene.gnm_markers.add()
        item.name = item.label = label
    # Adding rows can reallocate the collection; look the items up again.
    for i, label in enumerate(labels):
        addon._place_marker_at(bpy.context, scene.gnm_markers[label], Vector((-24. + 8. * i, -20., 0.)), surface)
    bpy.context.view_layer.update()
    return {label: scene.gnm_markers[label] for label in labels}


def _old_depth(item, depth, source=None):
    """The old add-on stored a depth by moving the target with it."""
    item.tissue_depth_mm = depth
    if source is not None:
        item.tissue_source = source


def _old_default_depth(item):
    """A depth never written: the old default 5.0 mm placed the target; the property stays unset."""
    item.tissue_depth_mm = 5.
    item.property_unset('tissue_depth_mm')
    assert not item.is_property_set('tissue_depth_mm')


def _old_receipt(addon, item, vertex=None):
    catalog, mapping = addon._core_module('catalog'), addon._core_module('mapping')
    if vertex is None:
        vertex = addon._VERTEX_DATA.LABEL_TO_VERTEX[catalog.canonical_label(item.label)]
    item.mapping_receipt = mapping.correspondence_key(item.label, vertex, addon._VERTEX_DATA.OFFICIAL_V3_SHA256)


def _store_diagnostic(adapter, scene, labels):
    """A diagnostic, its acceptance, second review and export key, all current for the old state.

    Its inputs come from the verified state, as diagnose() records them.
    """
    workflow = adapter.workflow
    w = scene.workflow
    zygion, orbit, alare = labels
    diag = dict(inputs=workflow.input_digest(adapter.snapshot(scene, verify_placements=True)),
                findings=[dict(label=zygion, message='Residual exceeds k × sigma'),
                          dict(message='Synthetic unlabelled finding')],
                markers={zygion: dict(residual_mm=1.)},
                pairs={orbit: dict(partner='Orbita_St_Ext', reversed=False)},
                protected_markers={alare: dict(vertex=1, sigma_units=0.)})
    w.diagnostic = json.dumps(diag, sort_keys=True)
    w.acknowledgement = 'Synthetic findings'
    w.accepted_report = workflow.digest(diag)
    w.reviewer = 'second'
    w.reviewed_inputs = workflow.digest([w.reviewer, diag, w.acknowledgement])
    w.export_key = workflow.digest(diag)
    assert LEGACY_DIAGNOSTIC not in _step7(adapter, scene)


def _step7(adapter, scene):
    state = adapter.snapshot(scene, verify_placements=True)
    return [issue.message for issue in adapter.workflow.diagnostic_checks(state)]


def _make_legacy(migration, scene):
    """Placement stamps a scene as catalog-aware; an old file has no stamp."""
    assert scene.get(migration.STAMP)
    del scene[migration.STAMP]
    scene.gnm_settings['tissue_table'] = 1  # the removed bundled table (Review focus 4)
    assert scene.gnm_settings.get('tissue_table') == 1


def check_migration_rename_only(addon, adapter, directory):
    """Scene A: every marker has an entered depth, so the rename is the only change."""
    migration = addon._core_module('blender_catalog_migration')
    workflow = adapter.workflow
    scene = _new_scene('Catalog legacy scene A')
    try:
        surface = _surface(addon, scene)
        addon._case_token(scene)
        case = scene.gnm_settings.case_id[:12]
        old = ('Orbita_Dr_Ext', 'Suborbitale_St', 'Zygion_Dr', 'Alare_St')
        new = ('Ectoconchion_Right', 'Orbitale_Left', 'Zygion_Right', 'Alare_Left')
        items = _place_rows(addon, scene, surface, old)
        w = scene.workflow
        # The case's saved reviewed map, keyed by the old label, with a vertex of its own.
        w.verified_path = str(directory/'synthetic-reviewed-map.json')
        w.verified_vertices = json.dumps({'Orbita_Dr_Ext': 7427}, sort_keys=True)
        for depth, label in zip((5.5, 6.2, 4., 3.), old):
            adapter.set_entered_depth(items[label], depth)
            _old_receipt(addon, items[label], 7427 if label == 'Orbita_Dr_Ext' else None)
        # Unmigrated legacy labels already resolve like their catalog IDs.
        assert all(items[label].mapping_reviewed for label in old)
        ghost = bpy.data.objects.new(f'{addon.GNM_GHOST_PREFIX}Orbita_Dr_Ext_{case}', None)
        scene.collection.objects.link(ghost)
        point = scene.gnm_cranial_points.add()
        point.name = point.code = 'zy_R'
        point.linked_marker = point.copied_marker = 'Zygion_Dr'
        binding = scene.gnm_cranial_bindings.add()
        binding.name = binding.measurement = 'synthetic'
        binding.marker_a, binding.marker_b = 'Orbita_Dr_Ext', 'Suborbitale_St'
        scene.gnm_proposal_queue.rows.add().label = 'Alare_St'
        scene.gnm_repeat_state = json.dumps(dict(phase='A', A=dict(
            labels=list(old), points={'Zygion_Dr': dict(xyz_mm=[0., 0., 0.], source_id='s')})), sort_keys=True)
        scene.gnm_guide_preview = json.dumps(dict(scenario='complete', custom=dict(
            exclude=['Alare_St'], weights={'Zygion_Dr': .5})), sort_keys=True)
        bone_name = items['Zygion_Dr'].bone_empty.name
        assert bone_name == 'GNM_OS_Zygion_Dr'
        signature = {bone_name: dict(matrix=[[1., 0., 0., 0.]]), 'Synthetic mandible': dict(matrix=[[1.]])}
        scene.gnm_articulation.history = json.dumps([dict(before=signature, after=signature,
                                                          reviews=[dict(current_signature=signature)])])
        scene.gnm_articulation.record = json.dumps(dict(current_signature=signature))
        _store_diagnostic(adapter, scene, ('Zygion_Dr', 'Orbita_Dr_Ext', 'Alare_St'))
        _make_legacy(migration, scene)

        counts = migration.migrate_scene(scene)
        assert set(counts) == {'renamed', 'auto_entered', 'legacy_unconfirmed', 'digests_rewritten',
                               'tissue_table_reset'}, counts
        assert counts['renamed'] >= len(old) and counts['digests_rewritten'] == 4, counts
        assert counts['auto_entered'] == counts['legacy_unconfirmed'] == 0 and counts['tissue_table_reset'] == 1, counts
        assert [m.label for m in scene.gnm_markers] == list(new)
        assert [m.name for m in scene.gnm_markers] == list(new)
        for label in new:
            item = scene.gnm_markers[label]
            assert item.mapping_reviewed, label
            assert item.bone_empty.name == 'GNM_OS_' + label and item.target_empty.name == 'GNM_PIELE_' + label
            assert item.peg_object.name == 'GNM_BAT_' + label
        assert addon._resolve_vertex(scene.gnm_markers['Ectoconchion_Right']) == 7427
        assert ghost.name == f'{addon.GNM_GHOST_PREFIX}Ectoconchion_Right_{case}'
        # The diagnostic stays current; acceptance, second review and export key stay valid.
        diag = json.loads(w.diagnostic)
        assert LEGACY_DIAGNOSTIC not in _step7(adapter, scene)
        step7 = list(workflow.diagnostic_checks(adapter.snapshot(scene, verify_placements=True)))
        assert step7 and all(issue.warning for issue in step7)
        assert w.accepted_report == workflow.digest(diag) == w.export_key
        assert w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement])
        assert [f.get('label') for f in diag['findings']] == ['Zygion_Right', None]
        assert set(diag['markers']) == {'Zygion_Right'} and set(diag['protected_markers']) == {'Alare_Left'}
        assert diag['pairs'] == {'Ectoconchion_Right': dict(partner='Ectoconchion_Left', reversed=False)}
        # Other label-keyed stores in the scene.
        assert json.loads(w.verified_vertices) == {'Ectoconchion_Right': 7427}
        assert point.linked_marker == point.copied_marker == 'Zygion_Right'
        assert (binding.marker_a, binding.marker_b) == ('Ectoconchion_Right', 'Orbitale_Left')
        assert scene.gnm_proposal_queue.rows[0].label == 'Alare_Left'
        repeat = json.loads(scene.gnm_repeat_state)['A']
        assert repeat['labels'] == list(new) and set(repeat['points']) == {'Zygion_Right'}
        guide = json.loads(scene.gnm_guide_preview)['custom']
        assert guide == dict(exclude=['Alare_Left'], weights={'Zygion_Right': .5})
        history = json.loads(scene.gnm_articulation.history)[0]
        renamed = {'GNM_OS_Zygion_Right', 'Synthetic mandible'}
        assert set(history['before']) == set(history['after']) == renamed
        assert set(history['reviews'][0]['current_signature']) == renamed
        assert set(json.loads(scene.gnm_articulation.record)['current_signature']) == renamed
        assert scene.gnm_settings.tissue_table == 'NONE'
        assert scene.get(migration.STAMP) == addon._core_module('catalog').REVISION
        again = migration.migrate_scene(scene)
        assert not any(again.values()), again
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_MIGRATION_RENAME_PASS: labels, keys and objects renamed; reviews stay valid')


def check_migration_legacy_depths(addon, adapter, directory):
    """Scene B: B1 sorts old depths into entered, unconfirmed legacy and not entered."""
    migration = addon._core_module('blender_catalog_migration')
    scene = _new_scene('Catalog legacy scene B')
    try:
        surface = _surface(addon, scene)
        old = ('Orbita_Dr_Ext', 'Suborbitale_St', 'Zygion_Dr', 'Alare_St', 'Supraorbitale_Dr', 'Gonion_Dr',
               'Infraorbitale_Dr')
        items = _place_rows(addon, scene, surface, old)
        adapter.set_entered_depth(items['Orbita_Dr_Ext'], 5.5)
        _old_receipt(addon, items['Orbita_Dr_Ext'])
        _old_depth(items['Suborbitale_St'], 6.2, 'legacy-unvalidated')
        _old_depth(items['Zygion_Dr'], 4., 'CT manual')
        # An explicitly empty source and the old 5.0 mm default: no source is never entered
        # automatically; a value above 0 stays visible as unconfirmed legacy (final review C1).
        _old_default_depth(items['Alare_St'])
        items['Alare_St'].tissue_source = ''
        assert items['Alare_St'].is_property_set('tissue_source')
        # Ruling 2: depth and source never written carried the old defaults.
        _old_default_depth(items['Supraorbitale_Dr'])
        assert not items['Supraorbitale_Dr'].is_property_set('tissue_source')
        # Revised ruling 2: depth never written (old 5.0 default) but a source typed by the user.
        _old_default_depth(items['Gonion_Dr'])
        items['Gonion_Dr'].tissue_source = 'Observer typed source'
        # A written depth whose source was never written: the old 'legacy-unvalidated'.
        _old_depth(items['Infraorbitale_Dr'], 5.8)
        assert not items['Infraorbitale_Dr'].is_property_set('tissue_source')
        _store_diagnostic(adapter, scene, ('Zygion_Dr', 'Orbita_Dr_Ext', 'Alare_St'))
        _make_legacy(migration, scene)

        counts = migration.migrate_scene(scene)
        assert counts['renamed'] >= len(old) and counts['digests_rewritten'] >= 1, counts
        assert counts['auto_entered'] == 1 and counts['legacy_unconfirmed'] == 5, counts
        assert counts['tissue_table_reset'] == 1 and scene.gnm_settings.tissue_table == 'NONE', counts
        markers = scene.gnm_markers
        orbitale, zygion, alare = markers['Orbitale_Left'], markers['Zygion_Right'], markers['Alare_Left']
        supra, ecto, gonion = markers['MidSupraorbital_Right'], markers['Ectoconchion_Right'], markers['Gonion_Right']
        assert adapter.legacy_depth(gonion) == 5. and not gonion.is_property_set('wf_depth')
        assert gonion.tissue_source == 'Observer typed source' and 'Gonion_Right' not in _fit_labels(addon, scene)
        assert adapter.marker_status(gonion, adapter.marker_state(scene, gonion)) == 'Unconfirmed legacy depth'
        infra = markers['Infraorbitale_Right']
        assert abs(adapter.legacy_depth(infra) - 5.8) < 1e-6 and infra.tissue_source == 'legacy-unvalidated'
        assert abs(adapter.legacy_depth(orbitale) - 6.2) < 1e-6 and not orbitale.is_property_set('wf_depth')
        assert orbitale.tissue_source == 'legacy-unvalidated'
        assert 'Orbitale_Left' not in _fit_labels(addon, scene)
        status = adapter.marker_status(orbitale, adapter.marker_state(scene, orbitale))
        assert status == 'Unconfirmed legacy depth', status
        assert adapter.marker_colour(status) != adapter.marker_colour('Depth not entered')
        assert zygion.is_property_set('wf_depth') and zygion.wf_depth == 4. and zygion.tissue_source == 'CT manual'
        assert 'Zygion_Right' in _fit_labels(addon, scene)
        assert adapter.legacy_depth(alare) == 5. and not alare.is_property_set('wf_depth') and alare.legacy_default_depth
        assert alare.tissue_source == '' and 'Alare_Left' not in _fit_labels(addon, scene)
        assert adapter.marker_status(alare, adapter.marker_state(scene, alare)) == 'Unconfirmed legacy depth'
        assert adapter.legacy_depth(supra) == 5. and supra.tissue_source == 'legacy-unvalidated'
        assert ecto.wf_depth == 5.5 and ecto.mapping_reviewed and adapter.legacy_depth(ecto) is None
        # B1 changed an input after the digests were rewritten: the old result is stale again.
        assert LEGACY_DIAGNOSTIC in _step7(adapter, scene)
        # legacy_depth is not part of the workflow state: neither keys nor input digest.
        state = adapter.snapshot(scene, verify_placements=True)
        assert not any('legacy' in key for row in state['markers'].values() for key in row)
        inputs = adapter.workflow.input_digest(state)
        gonion.legacy_default_depth = False
        assert adapter.legacy_depth(gonion) is None
        assert adapter.workflow.input_digest(adapter.snapshot(scene, verify_placements=True)) == inputs
        gonion.legacy_default_depth = True
        check_unconfirmed_csv_round_trip(addon, adapter, scene, directory)
        # Confirm the selected marker, then all remaining legacy values.
        scene.gnm_marker_active_index = markers.find('MidSupraorbital_Right')
        assert bpy.ops.gnm.confirm_legacy_depth() == {'FINISHED'}
        assert supra.wf_depth == 5. and adapter.legacy_depth(supra) is None
        assert bpy.ops.gnm.confirm_all_legacy_depths() == {'FINISHED'}
        assert abs(orbitale.wf_depth - 6.2) < 1e-6 and orbitale.tissue_source == 'legacy-unvalidated'
        assert gonion.wf_depth == 5. and gonion.tissue_source == 'Observer typed source'
        assert alare.wf_depth == 5. and alare.tissue_source == ''
        assert {'Orbitale_Left', 'MidSupraorbital_Right', 'Gonion_Right', 'Infraorbitale_Right', 'Alare_Left'} <= set(
            _fit_labels(addon, scene))
        assert not any(adapter.legacy_depth(m) is not None for m in markers)
        again = migration.migrate_scene(scene)
        assert not any(again.values()), again
        check_legacy_csv_import(addon, adapter, scene, directory)
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_MIGRATION_B1_PASS: legacy depths, old default depths and values without a source '
          'unconfirmed; other sources entered')


def check_unconfirmed_csv_round_trip(addon, adapter, scene, directory):
    """An unconfirmed legacy value leaves and returns with its value, source and target, unconfirmed."""
    if not MODEL.is_file():
        print('UNCONFIRMED LEGACY ROUND TRIP NOT TESTED: set GNM_MODEL_PATH')
        return
    io_csv = addon._core_module('io_csv')
    scene.gnm_live.npz_path = str(MODEL)
    path = directory/'catalog-unconfirmed-markers.csv'
    addon._export_markers(scene, str(path))
    _, _, meta = io_csv.read_marker_csv(path, {}, {})
    legacy = dict(Orbitale_Left=(6.2, 'legacy-unvalidated'), MidSupraorbital_Right=(5., 'legacy-unvalidated'),
                  Gonion_Right=(5., 'Observer typed source'), Infraorbitale_Right=(5.8, 'legacy-unvalidated'),
                  Alare_Left=(5., ''))
    # Ectoconchion_Right: entered without a source, so its confirmation travels with it.
    assert set(meta['legacy_depths']) == set(legacy) and meta['confirmed_legacy_depths'] == ['Ectoconchion_Right']
    assert set(meta['unused_bones_mm']) == set(legacy)
    assert 'tissue_reference' not in meta and 'definition_reference' not in meta
    for label, (depth, source) in legacy.items():
        entry = meta['legacy_depths'][label]
        assert abs(entry['depth_mm'] - depth) < 1e-6 and entry['source'] == source, label
        np.testing.assert_allclose(entry['target_mm'], scene.gnm_markers[label].target_empty.matrix_world.translation,
                                   atol=1e-6, rtol=0)

    def unconfirmed(other):
        markers = other.gnm_markers
        for label, (depth, source) in legacy.items():
            item = markers[label]
            assert not item.is_property_set('wf_depth') and item.tissue_source == source, label
            assert abs(adapter.legacy_depth(item) - depth) < 1e-6, label
            assert item.legacy_default_depth == (label in ('Gonion_Right', 'Alare_Left')), label
            offset = item.target_empty.matrix_world.translation - item.bone_empty.matrix_world.translation
            assert abs(offset.length - depth) < 1e-4, label
        assert set(_fit_labels(addon, other)) == {'Ectoconchion_Right', 'Zygion_Right'}
    _reimport(scene, path, unconfirmed)
    # A legacy value must belong to a bone-only row; the file is refused otherwise.
    stray = _with_metadata(path, directory/'catalog-unconfirmed-stray.csv',
                           legacy_depths=dict(meta['legacy_depths'], Zygion_Dr=dict(meta['legacy_depths']['Orbitale_Left'])))
    other = _new_scene('Catalog legacy refused')
    try:
        try:
            result = bpy.ops.gnm.import_marker_csv(filepath=str(stray))
        except RuntimeError as exc:
            assert 'Zygion_Right: legacy depth without a bone-only row' in str(exc), str(exc)
        else:
            assert result == {'CANCELLED'}
        assert not any(m.is_placed for m in other.gnm_markers)
    finally:
        bpy.context.window.scene = scene
        _remove(other)
    print('BLENDER_CATALOG_UNCONFIRMED_ROUND_TRIP_PASS: an unconfirmed legacy value keeps value, source and target')


def _with_metadata(path, target, **changes):
    """A copy of a v3 CSV with edited metadata; a value of None removes the key."""
    lines = path.read_bytes().decode('utf-8').splitlines(keepends=True)
    meta = json.loads(lines[1][1:])
    for key, value in changes.items():
        if value is None:
            meta.pop(key, None)
        else:
            meta[key] = value
    lines[1] = '# ' + json.dumps(meta, sort_keys=True, ensure_ascii=False) + '\n'
    target.write_bytes(''.join(lines).encode('utf-8'))
    return target


def _reimport(scene, path, check):
    other = _new_scene('Catalog legacy reimport')
    try:
        assert bpy.ops.gnm.import_marker_csv(filepath=str(path)) == {'FINISHED'}
        check(other)
    finally:
        bpy.context.window.scene = scene
        _remove(other)


def check_legacy_csv_import(addon, adapter, scene, directory):
    """Every depth is kept; it is entered unless an older version may have written it (C1, B1)."""
    if not MODEL.is_file():
        print('LEGACY CSV IMPORT NOT TESTED: set GNM_MODEL_PATH')
        return
    io_csv = addon._core_module('io_csv')
    scene.gnm_live.npz_path = str(MODEL)
    path = directory/'catalog-legacy-markers.csv'
    addon._export_markers(scene, str(path))
    _, _, meta = io_csv.read_marker_csv(path, {}, {})
    assert meta['unused_bones_mm'] == {}
    # Confirmation is recorded for entered depths whose source alone would leave them
    # unconfirmed: automatic sources and no source.
    assert meta['confirmed_legacy_depths'] == ['Ectoconchion_Right', 'Orbitale_Left', 'Alare_Left',
                                               'MidSupraorbital_Right', 'Infraorbitale_Right']
    assert meta['legacy_depths'] == {}
    with open(path, encoding='utf-8', newline='') as stream:
        rows = {row['label']: row for row in csv.DictReader(line for line in stream if not line.startswith('#'))}
    assert set(rows) == {'Ectoconchion_Right', 'Orbitale_Left', 'Zygion_Right', 'Alare_Left', 'MidSupraorbital_Right',
                         'Gonion_Right', 'Infraorbitale_Right'}
    assert rows['Orbitale_Left']['tissue_source'] == 'legacy-unvalidated' and rows['Orbitale_Left']['placed'] == '1'
    assert rows['Ectoconchion_Right']['tissue_source'] == '' and rows['Ectoconchion_Right']['placed'] == '1'
    depths = dict(Ectoconchion_Right=5.5, Orbitale_Left=6.2, Zygion_Right=4., Alare_Left=5.,
                  MidSupraorbital_Right=5., Gonion_Right=5., Infraorbitale_Right=5.8)
    sources = dict(Ectoconchion_Right='', Orbitale_Left='legacy-unvalidated', Zygion_Right='CT manual',
                   Alare_Left='', MidSupraorbital_Right='legacy-unvalidated', Gonion_Right='Observer typed source',
                   Infraorbitale_Right='legacy-unvalidated')
    # Without a recorded confirmation these wait: an automatic source, or no source with a value.
    waiting = {label for label, source in sources.items() if source in ('', 'legacy-unvalidated')}

    def round_trip(other):
        # Confirmed values (automatic or without a source) and documented sources: all entered.
        markers = other.gnm_markers
        for label, depth in depths.items():
            item = markers[label]
            assert item.is_property_set('wf_depth') and abs(item.wf_depth - depth) < 1e-6, label
            assert item.tissue_source == sources[label] and adapter.legacy_depth(item) is None, label
            offset = item.target_empty.matrix_world.translation - item.bone_empty.matrix_world.translation
            assert abs(offset.length - item.tissue_depth_mm) < 1e-4, label
        assert set(_fit_labels(addon, other)) == set(depths)
    _reimport(scene, path, round_trip)

    # As an older export: no confirmation recorded, except one listed under its old label.
    older = _with_metadata(path, directory/'catalog-legacy-older.csv', confirmed_legacy_depths=['Suborbitale_St'])

    def unconfirmed(other):
        markers = other.gnm_markers
        assert abs(markers['Orbitale_Left'].wf_depth - 6.2) < 1e-6
        for label in waiting - {'Orbitale_Left'}:
            item = markers[label]
            assert not item.is_property_set('wf_depth') and item.tissue_source == sources[label], label
            assert abs(adapter.legacy_depth(item) - depths[label]) < 1e-6, label
            assert item.legacy_default_depth == (sources[label] == ''), label
        assert set(_fit_labels(addon, other)) == set(depths) - waiting | {'Orbitale_Left'}
    _reimport(scene, older, unconfirmed)

    def no_record(other):
        # Without the key, automatic sources and values without a source stay unconfirmed.
        for label in waiting:
            assert abs(adapter.legacy_depth(other.gnm_markers[label]) - depths[label]) < 1e-6, label
        assert set(_fit_labels(addon, other)) == set(depths) - waiting
    _reimport(scene, _with_metadata(path, directory/'catalog-legacy-oldest.csv', confirmed_legacy_depths=None),
              no_record)
    # A confirmation must name a placed row; the file is refused before the scene changes.
    stray = _with_metadata(path, directory/'catalog-legacy-stray.csv', confirmed_legacy_depths=['Nasospinale_BazaNas'])
    other = _new_scene('Catalog legacy refused')
    try:
        try:
            result = bpy.ops.gnm.import_marker_csv(filepath=str(stray))
        except RuntimeError as exc:
            assert 'without a placed row: Nasospinale' in str(exc), str(exc)
        else:
            assert result == {'CANCELLED'}
        assert not any(m.is_placed for m in other.gnm_markers)
    finally:
        bpy.context.window.scene = scene
        _remove(other)
    print('BLENDER_CATALOG_LEGACY_IMPORT_PASS: CSV depths entered; confirmed values survive export and import; '
          'automatic ones and values without a source stay unconfirmed')


def _session_report():
    assert bpy.ops.gnm.session_report() == {'FINISHED'}
    return bpy.data.texts['GNM_Session_Report'].as_string()


def check_migration_placeholder_sources(addon, adapter):
    """C1: a row with no source ('' or 'unspecified') is never entered by the migration.

    Older code wrote 0.0 mm / 'unspecified' as a placeholder (a step 4 row copied from
    craniometry). That stays not entered; a value above 0 with no source is shown as an
    unconfirmed legacy value until the user confirms it.
    """
    migration = addon._core_module('blender_catalog_migration')
    scene = _new_scene('Catalog legacy placeholders')
    try:
        surface = _surface(addon, scene)
        old = ('Nasospinale_BazaNas', 'Pogonion', 'Zygion_St', 'Eurion_Dr', 'Glabella', 'Gonion_St')
        items = _place_rows(addon, scene, surface, old)
        _old_depth(items['Nasospinale_BazaNas'], 0., 'unspecified')  # as copy_bone_marker wrote it
        _old_depth(items['Pogonion'], 0., '')
        _old_depth(items['Zygion_St'], 3.5, 'unspecified')  # a depth typed later; the source left as it was
        _old_depth(items['Eurion_Dr'], 4.2, '')
        _old_depth(items['Glabella'], 2., ' Unspecified ')
        _old_default_depth(items['Gonion_St'])
        items['Gonion_St'].tissue_source = 'unspecified'
        for item in items.values():
            assert item.is_property_set('tissue_source'), item.label
        _make_legacy(migration, scene)

        counts = migration.migrate_scene(scene)
        assert counts['auto_entered'] == 0 and counts['legacy_unconfirmed'] == 4, counts
        markers = scene.gnm_markers
        fit = set(_fit_labels(addon, scene))
        for label, source in (('Nasospinale', 'unspecified'), ('Pogonion', '')):
            item = markers[label]
            assert not item.is_property_set('wf_depth') and adapter.legacy_depth(item) is None, label
            assert item.tissue_depth_mm == 0. and item.tissue_source == source and not item.legacy_default_depth, label
            assert adapter.marker_status(item, adapter.marker_state(scene, item)) == 'Depth not entered', label
        legacy = dict(Zygion_Left=(3.5, 'unspecified'), Eurion_Right=(4.2, ''), Glabella=(2., ' Unspecified '),
                      Gonion_Left=(5., 'unspecified'))
        for label, (depth, source) in legacy.items():
            item = markers[label]
            assert not item.is_property_set('wf_depth') and item.legacy_default_depth, label
            assert abs(adapter.legacy_depth(item) - depth) < 1e-6 and item.tissue_source == source, label
            assert adapter.marker_status(item, adapter.marker_state(scene, item)) == adapter.LEGACY_STATUS, label
        assert not fit & ({'Nasospinale', 'Pogonion'} | set(legacy)), fit
        # M4: the session report shows an unconfirmed value with its number.
        report = _session_report()
        assert "  Zygion_Left: legacy value, unconfirmed: 3.50 mm; source: 'unspecified'" in report, report
        assert "  Nasospinale: not entered; source: 'unspecified'" in report, report
        assert bpy.ops.gnm.confirm_all_legacy_depths() == {'FINISHED'}
        for label, (depth, source) in legacy.items():
            item = markers[label]
            assert abs(item.wf_depth - depth) < 1e-6 and item.tissue_source == source, label
            assert not item.legacy_default_depth and adapter.legacy_depth(item) is None, label
        assert set(_fit_labels(addon, scene)) == set(legacy)
        assert "  Zygion_Left: 3.50 mm; source: 'unspecified'" in _session_report()
        assert not any(migration.migrate_scene(scene).values())
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_PLACEHOLDER_MIGRATION_PASS: no source is never entered on open; 0.0 mm stays not entered, '
          'a value is unconfirmed legacy')


def check_placeholder_csv_import(addon, adapter, directory):
    """C1 at the CSV boundary: a row with no source is entered only when the file records its confirmation."""
    io_csv = addon._core_module('io_csv')
    vertices = addon._VERTEX_DATA.LABEL_TO_VERTEX
    catalog = addon._core_module('catalog')
    cases = (('Nasospinale_BazaNas', 'unspecified', 0.), ('Pogonion', '', 0.), ('Glabella', 'unspecified', 4.),
             ('Rhinion', '', 3.), ('Nasion', ' Unspecified ', 1.5), ('Menton', '', 2.5), ('Vertex', 'CT manual', 2.))
    rows = []
    for i, (label, source, depth) in enumerate(cases):
        bone = (10. * i, 0., 0.)
        rows.append(dict(label=label, vertex=vertices[catalog.canonical_label(label)], placed=1, weight=1,
                         x=bone[0], y=bone[1], z=bone[2] + depth, bone_x=bone[0], bone_y=bone[1], bone_z=bone[2],
                         tissue_depth_mm=depth, tissue_source=source))
    path = directory/'catalog-placeholder-sources.csv'
    io_csv.write_marker_csv_v3(path, rows, dict(confirmed_legacy_depths=['Menton']))
    scene = _new_scene('Catalog placeholder import')
    try:
        assert bpy.ops.gnm.import_marker_csv(filepath=str(path)) == {'FINISHED'}
        bpy.context.view_layer.update()
        markers = scene.gnm_markers
        for label in ('Nasospinale', 'Pogonion'):
            item = markers[label]
            assert item.is_placed and not item.is_property_set('wf_depth'), label
            assert adapter.legacy_depth(item) is None and item.tissue_depth_mm == 0. and not item.legacy_default_depth
            assert adapter.marker_status(item, adapter.marker_state(scene, item)) == 'Depth not entered', label
        # The reader spells an empty source 'unspecified'; the scene keeps it empty.
        for label, source, depth in (('Glabella', '', 4.), ('Rhinion', '', 3.), ('Nasion', 'Unspecified', 1.5)):
            item = markers[label]
            assert not item.is_property_set('wf_depth') and item.legacy_default_depth, label
            assert abs(adapter.legacy_depth(item) - depth) < 1e-6 and item.tissue_source == source, label
            offset = item.target_empty.matrix_world.translation - item.bone_empty.matrix_world.translation
            assert abs(offset.length - depth) < 1e-4, label
        menton, vertex = markers['Menton'], markers['Vertex']
        assert menton.wf_depth == 2.5 and menton.tissue_source == '' and adapter.legacy_depth(menton) is None
        assert vertex.wf_depth == 2. and vertex.tissue_source == 'CT manual'
        assert set(_fit_labels(addon, scene)) == {'Menton', 'Vertex'}
        assert bpy.ops.gnm.confirm_all_legacy_depths() == {'FINISHED'}
        assert set(_fit_labels(addon, scene)) == {'Menton', 'Vertex', 'Glabella', 'Rhinion', 'Nasion'}
        assert not markers['Nasospinale'].is_property_set('wf_depth')
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_PLACEHOLDER_IMPORT_PASS: CSV rows without a source: 0.0 mm not entered, a value '
          'unconfirmed, a recorded confirmation entered')


def check_entered_depth_clears_legacy_flag(addon, adapter):
    """M3: once a depth is entered it is the user's own; removing it later does not bring the legacy flag back."""
    migration = addon._core_module('blender_catalog_migration')
    depths = addon._core_module('blender_marker_depths')
    scene = _new_scene('Catalog legacy flag')
    try:
        surface = _surface(addon, scene)
        old = ('Gonion_Dr', 'Eurion_St', 'Zygion_St')
        items = _place_rows(addon, scene, surface, old)
        for item in items.values():
            _old_default_depth(item)
            item.tissue_source = 'Observer typed source'
        _make_legacy(migration, scene)
        migration.migrate_scene(scene)
        gonion, eurion, zygion = (scene.gnm_markers[label] for label in ('Gonion_Right', 'Eurion_Left', 'Zygion_Left'))
        assert all(m.legacy_default_depth and adapter.legacy_depth(m) == 5. for m in (gonion, eurion, zygion))
        # Confirmed through set_entered_depth, then the entered depth is removed again.
        scene.gnm_marker_active_index = scene.gnm_markers.find('Gonion_Right')
        assert bpy.ops.gnm.confirm_legacy_depth() == {'FINISHED'}
        assert not gonion.legacy_default_depth
        gonion.property_unset('wf_depth')
        assert adapter.legacy_depth(gonion) is None
        assert adapter.marker_status(gonion, adapter.marker_state(scene, gonion)) == 'Depth not entered'
        # Typed straight into the field.
        eurion.wf_depth = 6.
        assert not eurion.legacy_default_depth
        eurion.property_unset('wf_depth')
        assert adapter.legacy_depth(eurion) is None
        # A depth transaction that fails is rolled back with the flag.
        def failing(row, timestamp):
            raise RuntimeError('injected audit failure')
        try:
            depths._apply_changes(addon, bpy.context, [zygion], lambda item: 6., failing)
        except RuntimeError as exc:
            assert 'injected audit failure' in str(exc), str(exc)
        else:
            raise AssertionError('The injected failure did not stop the depth change')
        assert not zygion.is_property_set('wf_depth') and zygion.legacy_default_depth
        assert adapter.legacy_depth(zygion) == 5.
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_LEGACY_FLAG_PASS: an entered depth clears the legacy flag; a rollback restores it')


class _Locking:
    """A value that can be written until it is locked: a rollback entry that cannot be restored."""

    def __init__(self):
        self._value, self.locked = 'saved', False

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, value):
        if self.locked:
            raise OSError('locked during rollback')  # not one of the migration's _UNREADABLE types
        self._value = value


def check_journal_undo_continues(addon):
    """M5: a rollback entry that cannot be restored does not stop the others."""
    migration = addon._core_module('blender_catalog_migration')

    class Owner:
        pass
    first, lock, last = Owner(), _Locking(), Owner()
    first.value, last.value = 'saved', 'saved'
    journal = migration._Journal()
    for owner in (first, lock, last):
        journal.set(owner, 'value', 'changed')
    lock.locked = True
    failures = journal.undo()
    assert (first.value, lock.value, last.value) == ('saved', 'changed', 'saved')
    assert len(failures) == 1 and 'locked during rollback' in failures[0], failures
    print('BLENDER_CATALOG_JOURNAL_PASS: a failing rollback entry does not stop the others')


def check_rollback_keeps_original_error(addon, adapter):
    """M5: a migration that fails is rolled back in full; its own error, not a rollback error, is raised."""
    migration = addon._core_module('blender_catalog_migration')
    scene = _reviewed_legacy_scene(addon, adapter, migration, 'Catalog legacy, rollback error')
    lock = _Locking()
    real = migration._rewrite_digests

    def failing(scene_, before, rename, journal):
        real(scene_, before, rename, journal)
        journal.set(lock, 'value', 'changed')
        lock.locked = True
        raise RuntimeError('injected fault after step 4')
    try:
        w = scene.workflow
        saved = ([(m.label, m.name, m.mapping_receipt, m.bone_empty.name) for m in scene.gnm_markers],
                 [w.diagnostic, w.accepted_report, w.reviewed_inputs, w.export_key])
        migration._rewrite_digests = failing
        try:
            migration.migrate_scene(scene)
        except RuntimeError as exc:
            assert 'injected fault' in str(exc), repr(exc)
            assert any('locked during rollback' in note for note in getattr(exc, '__notes__', ())), repr(exc)
        else:
            raise AssertionError('The injected fault did not stop the migration')
        finally:
            migration._rewrite_digests = real
        assert ([(m.label, m.name, m.mapping_receipt, m.bone_empty.name) for m in scene.gnm_markers],
                [w.diagnostic, w.accepted_report, w.reviewed_inputs, w.export_key]) == saved
        assert migration.STAMP not in scene
        assert migration.migrate_scene(scene)['renamed'] == 2
        _assert_review_current(adapter, scene)
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_ROLLBACK_ERROR_PASS: the rollback completes past a failing entry; the original error is raised')


def check_current_scene_skips_snapshots(addon, scene):
    """M2: opening a catalog-aware scene with nothing to rename takes no placement-verifying snapshot."""
    migration = addon._core_module('blender_catalog_migration')
    w = scene.workflow
    diagnostic, real, calls = w.diagnostic, migration._state, []

    def counting(target):
        calls.append(target.name)
        return real(target)
    w.diagnostic = json.dumps(dict(inputs='synthetic'), sort_keys=True)
    migration._state = counting
    try:
        assert scene.get(migration.STAMP)
        assert not any(migration.migrate_scene(scene).values())
        assert calls == [], calls
    finally:
        migration._state = real
        w.diagnostic = diagnostic
    print('BLENDER_CATALOG_CURRENT_SCENE_PASS: a current scene with nothing to rename is not re-verified on open')


def check_new_scene_untouched(addon, adapter, scene, surface):
    """A scene written by this version never acquires a legacy depth on open."""
    migration = addon._core_module('blender_catalog_migration')
    fresh, glabella = scene.gnm_markers['Gnathion'], scene.gnm_markers['Glabella']
    addon._place_marker_at(bpy.context, fresh, Vector((0., -25., 0.)), surface)
    assert scene.get(migration.STAMP)
    # Placed without depth: never written, or an entered depth removed again.
    assert fresh.is_placed and not fresh.is_property_set('tissue_depth_mm')
    assert glabella.is_placed and not glabella.is_property_set('wf_depth')
    glabella.tissue_source = 'Typed without a depth'
    counts = migration.migrate_scene(scene)
    assert not any(counts.values()), counts
    assert not fresh.is_property_set('tissue_depth_mm') and not fresh.is_property_set('tissue_source')
    assert not glabella.is_property_set('wf_depth')
    assert adapter.legacy_depth(fresh) is None and adapter.legacy_depth(glabella) is None
    print('BLENDER_CATALOG_NEW_SCENE_PASS: catalog-aware scenes keep placed-without-depth markers')


def _bone_only_csv(addon, path, label, xyz):
    """A minimal v3 CSV holding one bone point placed without depth."""
    addon._core_module('io_csv').write_marker_csv_v3(path, [dict(label=label, placed=0)],
                                                      dict(unused_bones_mm={label: list(xyz)}))
    return path


def check_migrate_before_stamp(addon, adapter, directory):
    """Placing or importing into an old scene that never went through load_post migrates it first."""
    migration = addon._core_module('blender_catalog_migration')
    for way in ('placement', 'CSV import'):
        scene = _new_scene(f'Catalog legacy, {way} first')
        try:
            surface = _surface(addon, scene)
            items = _place_rows(addon, scene, surface, ('Suborbitale_St', 'Zygion_Dr', 'Supraorbitale_Dr'))
            _old_depth(items['Suborbitale_St'], 6.2, 'legacy-unvalidated')
            _old_depth(items['Zygion_Dr'], 4., 'CT manual')
            _old_default_depth(items['Supraorbitale_Dr'])
            # As appended from another file, or open before the add-on was enabled.
            _make_legacy(migration, scene)
            if way == 'placement':
                addon._add_marker(scene, 'Nasion')
                addon._place_marker_at(bpy.context, scene.gnm_markers['Nasion'], Vector((0., 10., 0.)), surface)
            else:
                path = _bone_only_csv(addon, directory/'catalog-bone-only.csv', 'Nasion', (0., 10., 0.))
                assert bpy.ops.gnm.import_marker_csv(filepath=str(path)) == {'FINISHED'}
            markers = scene.gnm_markers
            assert [m.label for m in markers] == ['Orbitale_Left', 'Zygion_Right', 'MidSupraorbital_Right',
                                                  'Nasion'], way
            assert abs(adapter.legacy_depth(markers['Orbitale_Left']) - 6.2) < 1e-6, way
            assert adapter.legacy_depth(markers['MidSupraorbital_Right']) == 5., way
            assert markers['Zygion_Right'].wf_depth == 4., way
            nasion = markers['Nasion']
            assert nasion.is_placed and adapter.legacy_depth(nasion) is None, way
            assert not nasion.is_property_set('tissue_depth_mm') and not nasion.is_property_set('wf_depth'), way
            assert scene.get(migration.STAMP) and scene.gnm_settings.tissue_table == 'NONE', way
        finally:
            bpy.context.window.scene = bpy.data.scenes['Catalog checks']
            _remove(scene)
    print('BLENDER_CATALOG_MIGRATE_BEFORE_STAMP_PASS: placement and CSV import migrate an old scene before stamping')


@contextmanager
def _fault_after_digests(migration):
    """Steps 2 to 4 have all written, then the run stops: the most a rollback has to undo."""
    real = migration._rewrite_digests

    def failing(*args):
        real(*args)
        raise RuntimeError('injected fault after step 4')
    migration._rewrite_digests = failing
    try:
        yield
    finally:
        migration._rewrite_digests = real


def _assert_review_current(adapter, scene):
    w, workflow = scene.workflow, adapter.workflow
    diag = json.loads(w.diagnostic)
    assert LEGACY_DIAGNOSTIC not in _step7(adapter, scene), scene.name
    assert w.accepted_report == workflow.digest(diag) == w.export_key, scene.name
    assert w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement]), scene.name


def check_fault_recovery(addon, adapter):
    """A migration stopped after renaming is rolled back; the next run keeps the reviews."""
    migration = addon._core_module('blender_catalog_migration')
    scene = _reviewed_legacy_scene(addon, adapter, migration, 'Catalog legacy, fault')
    try:
        w = scene.workflow

        def saved_state():
            return ([(m.label, m.name, m.mapping_receipt, m.bone_empty.name, m.target_empty.name, m.peg_object.name)
                     for m in scene.gnm_markers],
                    [w.diagnostic, w.accepted_report, w.reviewed_inputs, w.export_key])
        before = saved_state()
        with _fault_after_digests(migration):
            try:
                migration.migrate_scene(scene)
            except RuntimeError as exc:
                assert 'injected fault' in str(exc), str(exc)
            else:
                raise AssertionError('The injected fault did not stop the migration')
        # Labels, receipts, object names and digests are exactly as saved; still unstamped.
        assert saved_state() == before and migration.STAMP not in scene
        counts = migration.migrate_scene(scene)
        assert counts['renamed'] == 2 and counts['digests_rewritten'] == 4, counts
        assert [m.label for m in scene.gnm_markers] == ['Zygion_Right', 'Alare_Left']
        assert all(m.mapping_reviewed for m in scene.gnm_markers)
        _assert_review_current(adapter, scene)
    finally:
        bpy.context.window.scene = bpy.data.scenes['Catalog checks']
        _remove(scene)
    print('BLENDER_CATALOG_FAULT_ROLLBACK_PASS: a failed migration is rolled back; the retry keeps the reviews')


def run_catalog_checks(addon, directory):
    adapter = addon._core_module('blender_workflow')
    previous = bpy.context.window.scene
    scene = _new_scene('Catalog checks')
    try:
        check_initialisation(addon, scene)
        surface = _surface(addon, scene)
        check_fit_needs_entered_depth(addon, adapter, scene, surface)
        check_depth_writers(addon, adapter, scene)
        check_export_reimport(addon, adapter, scene, Path(directory))
        check_values_import(adapter, scene)
        check_table_enters_depth(addon, scene, surface, Path(directory))
        check_reviewed_map_keys(addon, scene, Path(directory))
        check_migration_rename_only(addon, adapter, Path(directory))
        check_migration_legacy_depths(addon, adapter, Path(directory))
        check_migration_placeholder_sources(addon, adapter)
        check_placeholder_csv_import(addon, adapter, Path(directory))
        check_entered_depth_clears_legacy_flag(addon, adapter)
        check_new_scene_untouched(addon, adapter, scene, surface)
        check_current_scene_skips_snapshots(addon, scene)
        check_migrate_before_stamp(addon, adapter, Path(directory))
        check_fault_recovery(addon, adapter)
        check_journal_undo_continues(addon)
        check_rollback_keeps_original_error(addon, adapter)
    finally:
        addon._stop_live()
        bpy.context.window.scene = previous
        _remove(scene)
    print('BLENDER_CATALOG_PASS')


def _known_length(scene):
    """Step 2 endpoints 100 mm apart, as every reviewed case has them.

    load_post runs before the opened file is evaluated, when object matrices still read
    the origin: a migration that read them then would measure 0 mm (Task 10b).
    """
    ends = []
    for end, z in (('A', 0.), ('B', 100.)):
        obj = bpy.data.objects.new(f'{scene.name} length {end}', None)
        obj.location = (0., 0., z)
        scene.collection.objects.link(obj)
        ends.append(obj)
    scene.workflow.length_a, scene.workflow.length_b = ends
    scene.workflow.known_mm = 100.
    bpy.context.view_layer.update()


def _reviewed_legacy_scene(addon, adapter, migration, name):
    """An old reviewed case whose only change on open is the rename."""
    scene = _new_scene(name)
    surface = _surface(addon, scene)
    _known_length(scene)
    items = _place_rows(addon, scene, surface, ('Zygion_Dr', 'Alare_St'))
    for depth, item in zip((4., 3.), items.values()):
        adapter.set_entered_depth(item, depth)
        _old_receipt(addon, item)
    _store_diagnostic(adapter, scene, ('Zygion_Dr', 'Orbita_Dr_Ext', 'Alare_St'))
    _make_legacy(migration, scene)
    return scene


def check_load_post(addon, directory):
    """Opening a file migrates its old scenes through the add-on's load_post handler."""
    assert any(getattr(h, '__name__', '') == '_gnm_live_on_load_post' for h in bpy.app.handlers.load_post)
    adapter = addon._core_module('blender_workflow')
    migration = addon._core_module('blender_catalog_migration')
    old = _new_scene('Catalog legacy file')
    surface = _surface(addon, old)
    items = _place_rows(addon, old, surface, ('Suborbitale_St', 'Zygion_Dr'))
    _old_depth(items['Suborbitale_St'], 6.2, 'legacy-unvalidated')
    _old_depth(items['Zygion_Dr'], 4., 'CT manual')
    _make_legacy(migration, old)
    _reviewed_legacy_scene(addon, adapter, migration, 'Catalog legacy reviewed, inactive')
    current = _new_scene('Catalog current file')
    surface = _surface(addon, current)
    _place_rows(addon, current, surface, ('Nasion',))
    # Saved last, so it is the active scene of the file.
    _reviewed_legacy_scene(addon, adapter, migration, 'Catalog legacy reviewed')
    path = Path(directory)/'catalog-legacy.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert bpy.context.scene.name == 'Catalog legacy reviewed'
    for name in ('Catalog legacy reviewed', 'Catalog legacy reviewed, inactive'):
        reviewed = bpy.data.scenes[name]
        assert [m.label for m in reviewed.gnm_markers] == ['Zygion_Right', 'Alare_Left'], name
        assert all(m.mapping_reviewed for m in reviewed.gnm_markers), name
        # The placement-hash cache is empty after opening; the rename alone keeps the reviews.
        w, workflow = reviewed.workflow, adapter.workflow
        diag = json.loads(w.diagnostic)
        bpy.context.window.scene = reviewed
        assert LEGACY_DIAGNOSTIC not in _step7(adapter, reviewed), name
        assert w.accepted_report == workflow.digest(diag) == w.export_key, name
        assert w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement]), name
    old, current = bpy.data.scenes['Catalog legacy file'], bpy.data.scenes['Catalog current file']
    assert [m.label for m in old.gnm_markers] == ['Orbitale_Left', 'Zygion_Right']
    assert abs(adapter.legacy_depth(old.gnm_markers['Orbitale_Left']) - 6.2) < 1e-6
    assert old.gnm_markers['Zygion_Right'].wf_depth == 4.
    assert old.gnm_settings.tissue_table == 'NONE'
    nasion = current.gnm_markers['Nasion']
    assert nasion.is_placed and not nasion.is_property_set('tissue_depth_mm')
    assert adapter.legacy_depth(nasion) is None and nasion.tissue_source == ''
    assert all(scene.get(migration.STAMP) for scene in bpy.data.scenes)
    # A second open of the migrated, saved file is no longer treated as old.
    again = Path(directory)/'catalog-migrated.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(again))
    bpy.ops.wm.open_mainfile(filepath=str(again))
    old, current = bpy.data.scenes['Catalog legacy file'], bpy.data.scenes['Catalog current file']
    orbitale = old.gnm_markers['Orbitale_Left']
    assert abs(adapter.legacy_depth(orbitale) - 6.2) < 1e-6 and not orbitale.is_property_set('wf_depth')
    assert old.gnm_markers['Zygion_Right'].wf_depth == 4.
    nasion = current.gnm_markers['Nasion']
    assert not nasion.is_property_set('tissue_depth_mm') and adapter.legacy_depth(nasion) is None
    for name in ('Catalog legacy reviewed', 'Catalog legacy reviewed, inactive'):
        bpy.context.window.scene = bpy.data.scenes[name]
        _assert_review_current(adapter, bpy.data.scenes[name])
    assert all(not any(migration.migrate_scene(scene).values()) for scene in bpy.data.scenes)
    print('BLENDER_CATALOG_LOAD_POST_PASS: opening an old file migrates it and keeps its reviews; '
          'a current file is unchanged; a second open changes nothing')


def check_register_migrates(addon):
    """Enabling the add-on with an old scene already open migrates it at once."""
    adapter = addon._core_module('blender_workflow')
    migration = addon._core_module('blender_catalog_migration')
    previous = bpy.context.window.scene
    scene = _new_scene('Catalog legacy, enabled late')
    surface = _surface(addon, scene)
    items = _place_rows(addon, scene, surface, ('Suborbitale_St',))
    _old_depth(items['Suborbitale_St'], 6.2, 'legacy-unvalidated')
    _make_legacy(migration, scene)
    addon.unregister()
    addon.register()
    scene = bpy.data.scenes['Catalog legacy, enabled late']
    try:
        assert [m.label for m in scene.gnm_markers] == ['Orbitale_Left']
        assert abs(adapter.legacy_depth(scene.gnm_markers['Orbitale_Left']) - 6.2) < 1e-6
        assert scene.get(migration.STAMP) and scene.gnm_settings.tissue_table == 'NONE'
    finally:
        bpy.context.window.scene = previous
        _remove(scene)
    print('BLENDER_CATALOG_REGISTER_PASS: enabling the add-on migrates the scenes already open')


def check_fault_on_open(addon, directory):
    """A migration that fails while a file opens leaves the scene as saved; the next open completes it."""
    adapter = addon._core_module('blender_workflow')
    migration = addon._core_module('blender_catalog_migration')
    _reviewed_legacy_scene(addon, adapter, migration, 'Catalog legacy, fault on open')
    path = Path(directory)/'catalog-fault.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    with _fault_after_digests(migration):
        bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.data.scenes['Catalog legacy, fault on open']
    assert [m.label for m in scene.gnm_markers] == ['Zygion_Dr', 'Alare_St'] and migration.STAMP not in scene
    # The user saves what the failed open left, and opens it again.
    saved = Path(directory)/'catalog-fault-saved.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved))
    bpy.ops.wm.open_mainfile(filepath=str(saved))
    scene = bpy.data.scenes['Catalog legacy, fault on open']
    bpy.context.window.scene = scene
    assert [m.label for m in scene.gnm_markers] == ['Zygion_Right', 'Alare_Left'] and scene.get(migration.STAMP)
    _assert_review_current(adapter, scene)
    print('BLENDER_CATALOG_FAULT_ON_OPEN_PASS: a failed open leaves the scene as saved; the next open keeps the reviews')


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    extracted = None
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
            run_catalog_checks(addon, directory)
            check_register_migrates(addon)
            # Last: opening a file replaces every scene of this session.
            check_load_post(addon, directory)
            check_fault_on_open(addon, directory)
    finally:
        addon.unregister()
        if extracted is not None:
            extracted.cleanup()
