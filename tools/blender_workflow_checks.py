"""Run with blender -b --factory-startup --python-exit-code 1 --python <this file>."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from zipfile import ZipFile

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if '--' in sys.argv:
    archive = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    sys.path.insert(0, str(archive))
    # Several existing asset loaders need real package-relative data paths.
    extracted = tempfile.TemporaryDirectory()
    with ZipFile(archive) as bundle:
        bundle.extractall(extracted.name)
    sys.path.insert(0, extracted.name)
    addon = importlib.import_module('gnm_cranio')
else:
    addon = importlib.import_module('addon_v13')
adapter = addon._core_module('blender_workflow')
workflow = addon._core_module('workflow')
offline = addon._core_module('donor_fit').main
read_marker_csv = addon._core_module('io_csv').read_marker_csv
PANELS = addon._core_module('workflow_ui').PANELS


def blocked(operator, path):
    try:
        result = operator(filepath=str(path))
        assert result == {'CANCELLED'}
    except RuntimeError as exc:
        assert 'Step ' in str(exc) or 'geometry changed' in str(exc)
    assert not path.exists()


def check_viewport_status(scene):
    item = scene.gnm_markers['Nasion']
    source = scene.gnm_bone_sources[0].source_object
    ghost = scene.objects[addon._case_name(addon.GNM_GHOST_PREFIX + item.label, scene)]
    objects = (item.bone_empty, item.target_empty, item.peg_object, ghost)
    ui_list = addon._core_module('workflow_ui').GNM_UL_workflow
    labels = []
    layout = SimpleNamespace(row=lambda **_: layout, label=lambda text, **_: labels.append(text))

    def check(status, colour):
        adapter.preview_tick()
        ui_list.draw_item(None, bpy.context, layout, scene, item, 0, scene, '')
        assert labels[-1] == status, labels[-1]
        for obj in objects:
            np.testing.assert_allclose(obj.color[:3], colour, atol=1e-6, rtol=0, err_msg=obj.name)

    w = scene.workflow
    previous = w.step, w.preview
    w.step = 4
    for preview in (False, True):
        w.preview = preview
        check('Ready', (.25, .85, .35))
        changed = source.modifiers.new('Viewport source edit', 'SOLIDIFY')
        bpy.context.view_layer.update()
        check('Check placement', (.95, .32, .22))
        reasons = workflow.marker_checks(adapter.snapshot(scene))
        assert any(issue.label == item.label and 'Bone surface changed' in issue.message for issue in reasons)
        if preview:
            assert w.preview_object.hide_get()
        source.modifiers.remove(changed)
        bpy.context.view_layer.update()
        check('Ready', (.25, .85, .35))
        if preview:
            assert not w.preview_object.hide_get(), w.preview_status
    w.preview = False
    item.wf_sigma_n = 0
    check('Missing values', (1., .62, .12))
    item.use_for_fit = False
    check('Excluded', (.32, .43, .60))
    item.use_for_fit = True
    item.wf_sigma_n = 0.8
    w.preview = True
    # A missing prerequisite is rechecked. A failed fit with identical inputs
    # should not spend solver time on every timer tick.
    from unittest.mock import patch
    with patch.object(adapter.donor_fit, 'deform', side_effect=ValueError('Synthetic solver rejection')) as solve:
        adapter.preview_tick()
        adapter.preview_tick()
        assert solve.call_count == 1 and w.preview_status == 'Synthetic solver rejection'
    w.step, w.preview = previous
    print('BLENDER_VIEWPORT_MARKERS_PASS')


def check_marker_guidance(scene):
    ui = addon._core_module('workflow_ui')
    item = scene.gnm_markers['Nasion']
    values = adapter.values(item)
    kind = item.wf_kind
    view = bpy.context.preferences.view
    original_language = view.language
    labels, actions = [], []

    def operator(*args, **kwargs):
        result = SimpleNamespace()
        actions.append(result)
        return result

    layout = SimpleNamespace(label=lambda text, **_: labels.append(text), operator=operator)
    try:
        view.language = 'ro_RO'
        tr = bpy.app.translations.pgettext_iface
        kinds = item.bl_rna.properties['wf_kind'].enum_items
        assert [option.identifier for option in kinds] == ['NONE', 'I', 'II', 'III']
        for identifier in ('I', 'II', 'III'):
            item.wf_kind = identifier
            option = kinds[identifier]
            assert tr(option.name) != option.name
            labels.clear()
            ui.selected_description(layout, item, 'wf_kind')
            assert ' '.join(labels) == tr(option.description) != option.description
        for name in ('wf_sigma_n', 'wf_sigma_t', 'wf_vector', 'wf_depth'):
            tip = item.bl_rna.properties[name].description
            assert tr(tip) != tip
        for z in (4., -4.):
            adapter.set_rows(scene, {item.label: dict(values, depth=5., direction='VECTOR', dx=3., dy=0., dz=z)})
            bpy.context.view_layer.update()
            adapter.blender_placement.source_hashes(scene, force=True)
            labels.clear()
            ui.target_components(layout, scene, item)
            assert labels == [f'Os–țintă · pe normală   {z:+.2f} mm',
                              'Os–țintă · în planul tangent   3.00 mm'], labels
        old_review = item.wf_normal_review
        item.wf_normal_review = ''
        labels.clear()
        ui.target_components(layout, scene, item)
        assert not labels and actions[-1].step == 4 and actions[-1].label == item.label
        item.wf_normal_review = old_review
    finally:
        view.language = original_language
        item.wf_kind = kind
        adapter.set_rows(scene, {item.label: values})
        bpy.context.view_layer.update()
    print('BLENDER_MARKER_GUIDANCE_PASS')


def check_donor_pick():
    pick = addon._core_module('blender_mapping').pick_vertex
    mesh = bpy.data.meshes.new('Two close donor surfaces')
    faces = np.array([[0, 1, 2], [3, 4, 5]])
    mesh.from_pydata([(0, 0, 0), (4, 0, 0), (0, 4, 0),
                      (1, 1, -.01), (2, 1, -.01), (1, 2, -.01)], [], faces.tolist())
    obj = bpy.data.objects.new('Pick fixture', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.scale = (2, 1, .5)
    obj.location = (12, -3, 4)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    ray = (obj.matrix_world @ Vector((1, 1, 3)), Vector((0, 0, -1)))
    model = SimpleNamespace(triangles=faces, vertex_count=6)
    assert pick(obj, graph, *ray, model) == 0
    obj.modifiers.new('Changed topology', 'SOLIDIFY')
    bpy.context.view_layer.update()
    try:
        pick(obj, graph, *ray, model)
    except ValueError as exc:
        assert 'topology' in str(exc)
    else:
        raise AssertionError('Picking accepted modified topology')
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def check_case_geometry(directory):
    previous_scene = bpy.context.scene
    scene = bpy.data.scenes.new('Acquisition frame regression')
    bpy.context.window.scene = scene

    def fragment(name, x, units='mm', mode='SHARED'):
        path = directory / (name + '.obj')
        scale = {'mm': 1., 'cm': 10.}[units]
        path.write_text(f'v {x/scale} 0 0\nv {(x+10)/scale} 0 0\nv {x/scale} {10/scale} 0\nf 1 2 3\n')
        assert bpy.ops.gnm.import_setup(filepath=str(path), source_units=units, frame_mode=mode) == {'FINISHED'}
        return bpy.context.active_object

    def vertex(obj):
        return obj.matrix_world @ obj.data.vertices[0].co

    def point(name, position):
        obj = bpy.data.objects.new(name, None)
        scene.collection.objects.link(obj)
        obj.location = position
        return obj

    a = fragment('first', 0)
    b = fragment('second', 100, units='cm')
    assert abs((vertex(a) - vertex(b)).length - 100) < 1e-4
    samples = np.array([list(vertex(a) + Vector((1, 1, -1))), list(vertex(b) + Vector((1, 1, 1)))])
    first, second = scene.gnm_bone_sources
    absent, _ = adapter.exterior_clearance(scene, samples)
    assert absent['status'] == 'not_assessed' and absent['negative_vertices'] is None
    first.normals_reviewed = True
    mixed, _ = adapter.exterior_clearance(scene, samples)
    assert mixed['status'] == 'partial' and mixed['tested_vertices'] == mixed['negative_vertices'] == 1
    assert [r['nearest_vertices'] for r in mixed['sources']] == [1, 1]
    assert [r['tested_vertices'] for r in mixed['sources']] == [1, 0]
    second.normals_reviewed = True
    complete, _ = adapter.exterior_clearance(scene, samples)
    assert complete['status'] == 'assessed' and complete['tested_vertices'] == 2 and complete['negative_vertices'] == 1
    independent = fragment('separate', 400, mode='INDEPENDENT')
    assert (vertex(independent) - vertex(a)).length < 1e-4
    plane = point('reference', (12., 0., 0.))
    scene.gnm_settings.restoration_plane_object = plane
    item = scene.gnm_markers.add()
    item.label = 'Nasion'
    item.bone_empty = point('observation', vertex(b))
    item.target_empty = point('target', vertex(b) + Vector((0, 0, 2)))
    cranial = scene.gnm_cranial_points.add()
    cranial.bone_empty = point('craniometric observation', vertex(b))
    scene.gnm_settings.normal_mode = 'FACE'
    for label in ('Glabella', 'Rhinion', 'Pogonion'):
        observed = scene.gnm_markers.add()
        observed.name = observed.label = label
        addon._place_marker_at(bpy.context, observed, vertex(a) + Vector((2, 2, 0)), a, 0)
        scene.gnm_marker_active_index = len(scene.gnm_markers) - 1
        adapter.toggle_review(scene, 'NORMAL')
    valid, moved = scene.gnm_markers['Glabella'], scene.gnm_markers['Rhinion']
    original_hash = valid.bone_empty['gnm_source_sha256_at_placement']
    moved.bone_empty.location.z += 3
    incomplete = scene.gnm_markers['Pogonion'].bone_empty
    incomplete['gnm_normal_record'] = '{'
    # A disabled fit source still belongs to this acquisition.
    next(row for row in scene.gnm_bone_sources if row.source_object == b).enabled = False
    bpy.context.view_layer.objects.active = a
    bpy.context.view_layer.update()
    original = vertex(b)
    assert bpy.ops.gnm.recenter_on_plane() == {'FINISHED'}
    verified = adapter.snapshot(scene, verify_placements=True)['markers']
    assert verified['Glabella']['normal_reviewed'] and not verified['Glabella']['placement_issue']
    assert valid.bone_empty['gnm_source_sha256_at_placement'] != original_hash
    trace = json.loads(valid.bone_empty['gnm_normal_record'])['case_translations']
    assert len(trace) == 1 and trace[0]['previous_geometry_sha256'] == original_hash
    assert moved.bone_empty['gnm_source_sha256_at_placement'] == original_hash
    assert verified['Rhinion']['placement_issue'] and not verified['Rhinion']['normal_reviewed']
    assert verified['Pogonion']['placement_issue'] and not verified['Pogonion']['normal_reviewed']
    assert incomplete['gnm_source_sha256_at_placement'] == original_hash
    assert (vertex(b) - (original - Vector((12, 0, 0)))).length < 1e-4
    assert (vertex(b) - item.bone_empty.matrix_world.translation).length < 1e-4
    assert (vertex(b) - cranial.bone_empty.matrix_world.translation).length < 1e-4
    assert abs((vertex(b) - item.target_empty.matrix_world.translation).length - 2) < 1e-4
    scene_name, first_name, previous_name = scene.name, a.name, previous_scene.name
    path = directory / 'recentered.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.data.scenes[scene_name]
    bpy.context.window.scene = scene
    assert adapter.snapshot(scene, verify_placements=True)['markers']['Glabella']['normal_reviewed']
    c = fragment('third', 150)
    assert abs((vertex(c) - vertex(scene.objects[first_name])).length - 150) < 1e-4
    # Legacy scenes have per-object receipts but no shared acquisition key.
    del scene[addon._core_module('blender_acquisition').FRAME_KEY]
    recovered = fragment('legacy_shared', 175)
    assert abs((vertex(recovered) - vertex(c)).length - 25) < 1e-4
    assert not adapter.snapshot(scene)['skull']['unregistered']
    del scene[addon._core_module('blender_acquisition').FRAME_KEY]
    c.location.x += 35
    bpy.context.view_layer.update()
    count = len(scene.objects)
    try:
        fragment('ambiguous', 180)
    except RuntimeError as exc:
        assert 'different frames' in str(exc)
    else:
        raise AssertionError('Ambiguous legacy frames accepted')
    assert len(scene.objects) == count
    bpy.context.view_layer.objects.active = scene.objects[first_name]
    adopted = fragment('adopted', 180, mode='ACTIVE')
    assert abs((vertex(adopted) - vertex(scene.objects[first_name])).length - 180) < 1e-4
    bpy.context.window.scene = bpy.data.scenes[previous_name]
    bpy.data.scenes.remove(scene)
    print('BLENDER_V21_ACQUISITION_PASS')


def run(directory):
    scene = bpy.context.scene
    w = scene.workflow
    blocked(bpy.ops.gnm.workflow_export, directory/'blocked.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'blocked.csv')
    for index, cls in enumerate(PANELS, 1):
        w.step = index
        assert [panel for panel in PANELS if panel.poll(bpy.context)] == [cls]
        for panel, owner in [('GNM_PT_craniometry', 2), ('GNM_PT_features', 2),
                             ('GNM_PT_articulation', 2), ('GNM_PT_rule_checks', 6),
                             ('GNM_PT_sensitivity', 7), ('GNM_PT_record', 8)]:
            specialist = getattr(bpy.types, panel)
            assert specialist.bl_parent_id == f'GNM_PT_workflow_{owner}'
            assert specialist.poll(bpy.context) == (index == owner)
    w.step = 4
    settings = scene.gnm_settings
    settings.case_id, settings.observer_id, settings.protocol_id = 'synthetic', 'one', 'test'
    settings.acquisition_posture = 'synthetic upright'
    w.age_range, w.sex_range, w.modality = 'undeclared', 'undeclared', 'synthetic'
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
    bone = scene.objects['Cube']
    source = addon._register_bone_source(scene, bone)
    source.normals_reviewed = True
    w.length_a, w.length_b = bone, scene.objects['Camera']
    w.known_mm = (w.length_a.matrix_world.translation - w.length_b.matrix_world.translation).length
    w.laterality = True
    bpy.ops.gnm.init_workflow_definitions()
    scene.gnm_live.npz_path = str(ROOT/'models/gnm_head.npz')
    map_path = directory/'case-map.json'
    initial_map = dict(schema_version=1, model_sha256=w.donor_hash, landmarks={})
    map_path.write_text(json.dumps(initial_map), encoding='utf8')
    scene.gnm_live.json_path = str(map_path)
    assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
    # Use actual surface placements on six synthetic planar patches. Each patch
    # produces its own hit triangle on the same evaluated bone mesh.
    sites, vertices, triangles = {}, [], []
    settings.normal_mode = 'FACE'
    for item in scene.gnm_markers:
        item.mapping_reviewed = True
        if item.label not in ('Nasion', 'Pogonion', 'Zygion_Dr', 'Eurion_St', 'Gonion_Dr', 'Prosthion_BuzaSup'):
            item.use_for_fit, item.wf_exclusion = False, 'Synthetic subset'
            continue
        target = Vector(addon._LIVE.model.mu[addon._resolve_vertex(item)])
        if item.label == 'Pogonion':
            target += Vector((1.3, -2.1, 3.2))
        if item.label == 'Prosthion_BuzaSup':
            item.wf_constraint = 'NORMAL'
            target.z += 12.
        point = target - Vector((0, 0, 2))
        sites[item.label] = (point, len(triangles))
        first_vertex = len(vertices)
        triangles.append(tuple(range(first_vertex, first_vertex + 3)))
        vertices.extend(point + Vector(d) for d in [(-1, -1, 0), (1, -1, 0), (0, 1, 0)])
    bone.data.clear_geometry()
    bone.data.from_pydata(vertices, [], triangles)
    bone.data.update()
    bpy.context.view_layer.update()
    for label, (point, face) in sites.items():
        item = scene.gnm_markers[label]
        addon._place_marker_at(bpy.context, item, point, bone, face)
        item.wf_kind = 'I'
        scene.gnm_marker_active_index = scene.gnm_markers.find(label)
        adapter.toggle_review(scene, 'NORMAL')
        adapter.set_rows(scene, {item.label: dict(depth=2., direction='NORMAL', dx=0, dy=0, dz=0,
                         sigma_n=.8, sigma_t=1., source='Synthetic', note='Fixture')})
    bpy.context.view_layer.update()
    check_marker_guidance(scene)
    assert bpy.ops.gnm.toggle_live() == {'FINISHED'} and scene.gnm_live.live_active
    assert bpy.ops.gnm.workflow_action(action='MANUAL_PREVIEW') == {'FINISHED'}
    assert not scene.gnm_live.live_active
    adapter.preview_tick()
    assert w.preview_object and not w.preview_object.hide_get(), w.preview_status
    lip = 'Prosthion_BuzaSup'
    assert json.loads(w.preview_protection)['markers'][lip]['sigma_units'] > w.k_sigma
    w.step = 7
    conflict = adapter.diagnose(scene)
    assert any(row.get('blocking') and row.get('label') == lip for row in conflict['findings'])
    w.acknowledgement = 'Inspect the protected target'
    try:
        adapter.toggle_review(scene, 'ACCEPT')
    except ValueError as exc:
        assert 'protected target' in str(exc)
    else:
        raise AssertionError('Blanket acknowledgement accepted a protected target conflict')
    blocked(bpy.ops.gnm.workflow_export, directory/'protected.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'protected.csv')
    scene.gnm_markers[lip].use_for_fit = False
    scene.gnm_markers[lip].wf_exclusion = 'Isolate the remaining synthetic controls'
    chin = scene.gnm_markers['Pogonion']
    original_values = adapter.values(chin)
    adapter.set_rows(scene, {chin.label: dict(original_values, direction='VECTOR', depth=50., dx=0, dy=1, dz=0)})
    bpy.context.view_layer.update()
    stressed = adapter.diagnose(scene)
    new_pairs = stressed['self_contacts']['new_face_pairs']
    assert new_pairs
    issue = 'New exterior triangle contacts after deformation'
    assert any(i.message == issue and not i.warning for i in workflow.diagnostic_checks(adapter.snapshot(scene)))
    blocked(bpy.ops.gnm.workflow_export, directory/'contacts-without-review.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'contacts-without-review.csv')
    w.acknowledgement = 'Reviewed new exterior contacts in the synthetic stress case'
    adapter.toggle_review(scene, 'ACCEPT')
    assert any(i.message == issue and i.warning for i in workflow.diagnostic_checks(adapter.snapshot(scene)))
    print('BLENDER_NEW_CONTACT_PAIRS', len(new_pairs))
    adapter.set_rows(scene, {chin.label: original_values})
    bpy.context.view_layer.update()
    craniometry = addon._core_module('blender_craniometry')
    assert bpy.ops.gnm.craniometry(action='INIT') == {'FINISHED'}
    count = len(scene.gnm_markers)
    for label in ('Nasion', 'Pogonion'):
        scene.gnm_craniometry.new_point = label + ' patch'
        assert bpy.ops.gnm.craniometry(action='ADD_POINT') == {'FINISHED'}
        location, face = sites[label]
        assert not craniometry.place_reference(bpy.context, craniometry.selected_point(scene), location, bone, face)
        assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
    assert len(scene.gnm_markers) == count
    assert bpy.ops.gnm.craniometry(action='ADD_DISTANCE') == {'FINISHED'}
    control = scene.gnm_donor_distances[0]
    control.point_a, control.point_b = 'case:Nasion patch', 'case:Pogonion patch'
    control.vertex_a, control.vertex_b = 1200, 3000
    bone_length = (sites['Nasion'][0] - sites['Pogonion'][0]).length
    donor_length = np.linalg.norm(addon._LIVE.model.mu[1200] - addon._LIVE.model.mu[3000])
    control.offset_mm = float(donor_length - bone_length + 1.)
    report = adapter.diagnose(scene)
    assert abs(report['donor_distances'][0]['bone_mm'] - bone_length) < 1e-4
    assert report['tested_skin_vertices'] == int(addon._LIVE.model.group_mask('skin_exterior').sum()) == 11460
    contacts = report['self_contacts']
    model = addon._LIVE.model
    exterior = np.all(model.group_mask('skin_exterior')[model.triangles], axis=1)
    assert contacts['exterior_faces'] == exterior.sum()
    assert contacts['comparable_faces'] > 0 and contacts['new_face_pairs'] is not None
    assert all(exterior[i] and exterior[j] for i, j in contacts['new_face_pairs'])
    print('BLENDER_EXTERIOR_CONTACTS', contacts)
    if report['findings']:
        w.acknowledgement = 'Synthetic cube and test markers'
        adapter.toggle_review(scene, 'ACCEPT')
    w.reviewer = 'two'
    adapter.toggle_review(scene, 'REVIEWER')
    w.step = 8
    marker = scene.gnm_markers['Nasion']
    original_vertex = addon._resolve_vertex(marker)
    changed_map = dict(initial_map, landmarks={'Nasion': dict(vertex_index=original_vertex + 1, reviewed=True)})
    map_path.write_text(json.dumps(changed_map), encoding='utf8')
    bundle = directory/'case.zip'
    assert bpy.ops.gnm.workflow_export(filepath=str(bundle)) == {'FINISHED'}
    with ZipFile(bundle) as archive:
        archive.extractall(directory)
    manifest = json.loads((directory/'checklist.json').read_text())
    for name, digest in manifest['sha256'].items():
        assert hashlib.sha256((directory/name).read_bytes()).hexdigest() == digest
    assert manifest['second_reviewed']
    assert manifest['bone_clearance_status'] == 'assessed'
    assert manifest['self_contact_status'] == contacts['status']
    assert manifest['donor_revision'] == workflow.EXACT_DONOR_REVISION
    for label in sites:
        if scene.gnm_markers[label].use_for_fit and scene.gnm_markers[label].wf_constraint == 'FULL':
            assert report['markers'][label]['residual_mm'] < .0001
    _, _, metadata = read_marker_csv(directory/'markers.csv', {}, {})
    assert metadata['workflow']['step'] == 8
    assert metadata['craniometry']['donor_distances'] == metadata['workflow']['skull']['donor_distances']
    assert metadata['workflow']['diagnostic']['self_contacts'] == contacts
    assert json.loads((directory/'review.json').read_text(encoding='utf8'))['diagnostic']['self_contacts'] == contacts
    lines = (directory/'markers.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True)
    digest = metadata['workflow']['markers']['Nasion']['placement_sha256']
    for index, line in enumerate(lines):
        if line.startswith('Nasion,'):
            assert digest in line
            lines[index] = line.replace(digest, '0'*64)
            break
    changed_csv = directory/'changed-source.csv'
    changed_csv.write_text(''.join(lines), encoding='utf-8')
    try:
        read_marker_csv(changed_csv, {}, {})
    except ValueError as exc:
        assert 'Nasion' in str(exc) and 'placement' in str(exc)
    else:
        raise AssertionError('Modified placement provenance passed CSV verification')
    assert offline(['--input', str(directory/'markers.csv'), '--npz', scene.gnm_live.npz_path,
                    '--output', str(directory/'offline.obj')]) == 0
    assert (directory/'offline.obj').read_bytes() == (directory/'face.obj').read_bytes()
    if os.environ.get('GNM_EXTERNAL_PYTHON'):
        subprocess.run([os.environ['GNM_EXTERNAL_PYTHON'], str(ROOT/'gnm_reconstruct.py'),
                        '--input', str(directory/'markers.csv'), '--npz', scene.gnm_live.npz_path,
                        '--output', str(directory/'external.obj')], check=True)
        def vertices(name):
            return np.array([line.split()[1:] for line in (directory/name).read_text().splitlines()
                             if line.startswith('v ')], dtype=float)
        np.testing.assert_allclose(vertices('external.obj'), vertices('face.obj'), rtol=0, atol=2e-6)
    blend = directory/'workflow.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    assert scene.workflow.step == 8
    marker = scene.gnm_markers['Nasion']
    assert marker.mapping_reviewed and addon._resolve_vertex(marker) == original_vertex
    marker.gnm_vertex_override = 17821
    assert addon._resolve_vertex(marker) is None and not marker.mapping_reviewed
    assert any(i.label == 'Nasion' and 'outside' in i.message for i in workflow.donor_checks(adapter.snapshot(scene)))
    marker.gnm_vertex_override = -1
    assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
    assert addon._resolve_vertex(marker) == original_vertex + 1 and not marker.mapping_reviewed
    assert scene.gnm_markers['Pogonion'].mapping_reviewed
    blocked(bpy.ops.gnm.workflow_export, directory/'stale-map.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'stale-map.csv')
    try:
        adapter.diagnose(scene)
    except ValueError as exc:
        assert 'Step 3' in str(exc) and 'Nasion' in str(exc)
    else:
        raise AssertionError('Diagnostic accepted a different donor vertex')
    map_path.write_text(json.dumps(initial_map), encoding='utf8')
    assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
    assert adapter.checked_state(scene)['second_reviewed']
    donor = scene.objects[addon._case_name(addon.GNM_MESH_NAME, scene)]
    changed = donor.modifiers.new('Changed donor triangles', 'SOLIDIFY')
    bpy.context.view_layer.update()
    assert not adapter.snapshot(scene, verify_donor=True)['donor_verified']
    blocked(bpy.ops.gnm.workflow_export, directory/'changed-donor.zip')
    donor.modifiers.remove(changed)
    bpy.context.view_layer.update()
    check_viewport_status(scene)
    scene.gnm_marker_active_index = scene.gnm_markers.find('Nasion')
    source = scene.gnm_bone_sources[0].source_object
    modifier = source.modifiers.new('Changed after review', 'SOLIDIFY')
    bpy.context.view_layer.update()
    try:
        adapter.toggle_review(scene, 'NORMAL')
    except ValueError as exc:
        assert 'Bone surface changed' in str(exc)
    else:
        raise AssertionError('Normal review accepted a modified source')
    try:
        adapter.diagnose(scene)
    except ValueError as exc:
        assert 'Step 2' in str(exc) and 'bone surface' in str(exc)
    else:
        raise AssertionError('Donor distance accepted stale bone geometry')
    scene.gnm_donor_distances[0].enabled = False
    try:
        adapter.diagnose(scene)
    except ValueError as exc:
        assert 'Step 4' in str(exc)
    else:
        raise AssertionError('Fresh diagnostic accepted a stale placement')
    blocked(bpy.ops.gnm.workflow_export, directory/'stale-placement.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'stale-placement.csv')
    scene.gnm_donor_distances[0].enabled = True
    source.modifiers.remove(modifier)
    bpy.context.view_layer.update()
    assert not adapter.snapshot(scene, verify_placements=True)['markers']['Nasion']['placement_issue']
    item = scene.gnm_markers['Nasion']
    item.wf_sigma_n *= 2
    blocked(bpy.ops.gnm.workflow_export, directory/'stale.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'stale.csv')
    item.wf_sigma_n = 0
    assert any(i.label == 'Nasion' for i in workflow.evaluate(adapter.snapshot(scene))[4])


addon.register()
try:
    with tempfile.TemporaryDirectory() as directory:
        check_donor_pick()
        check_case_geometry(Path(directory))
        run(Path(directory))
    print('BLENDER_WORKFLOW_PASS')
finally:
    addon.unregister()
    if '--' in sys.argv:
        extracted.cleanup()
