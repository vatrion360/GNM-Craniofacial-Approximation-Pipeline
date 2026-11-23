"""Unified 80-marker catalog in the add-on: no default depths, fit only with entered depths.

Run with blender -b --factory-startup --python-exit-code 1 --python tools/blender_catalog_checks.py
(optionally followed by `-- <addon zip>`). GNM_MODEL_PATH selects the model; the default is
models/gnm_head.npz. Synthetic geometry; this is a software check, not anatomy.
"""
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
    assert ('Glabella', 'not placed') in skipped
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
        # Placements return as bone points; depths come back only when the user enters them.
        assert other.gnm_markers['Nasion'].is_placed and not other.gnm_markers['Nasion'].is_property_set('wf_depth')
        assert _fit_labels(addon, other) == []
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
    print('BLENDER_CATALOG_EXPORT_REIMPORT_PASS: bone point without depth survives export and import')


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
    finally:
        addon._stop_live()
        bpy.context.window.scene = previous
        _remove(scene)
    print('BLENDER_CATALOG_PASS')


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
    finally:
        addon.unregister()
        if extracted is not None:
            extracted.cleanup()
