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
sys.path.insert(0, str(ROOT/'tools'))
from blender_layout_stub import RecordingLayout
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
donor_fit = addon._core_module('donor_fit')
guided_solver = addon._core_module('guided_solver')
export_obj = addon._core_module('export').export_obj
read_marker_csv = addon._core_module('io_csv').read_marker_csv
PANELS = addon._core_module('workflow_ui').PANELS
C6_TOLERANCE_MM = .001


def obj_vertices(path):
    return np.array([line.split()[1:] for line in Path(path).read_text().splitlines() if line.startswith('v ')],
                    dtype=float)


def check_cli_matches_blender_across_runtimes(directory, npz):
    """C6 across runtimes: the CLI, in the external Python, on the exported markers.csv gives face.obj within 0.001 mm."""
    python = os.environ.get('GNM_EXTERNAL_PYTHON') or str(
        ROOT/'.venv'/('Scripts/python.exe' if os.name == 'nt' else 'bin/python'))
    if not Path(python).is_file():
        raise AssertionError(f'No external Python at {python}; set GNM_EXTERNAL_PYTHON to run the C6 check')
    output = directory/'cli'/'face.obj'
    subprocess.run([python, str(ROOT/'gnm_reconstruct.py'), '--input', str(directory/'markers.csv'), '--npz', npz,
                    '--output', str(output)], check=True)
    cli, blender = obj_vertices(output), obj_vertices(directory/'face.obj')
    assert cli.shape == blender.shape
    gap = float(np.linalg.norm(cli - blender, axis=1).max())
    assert gap <= C6_TOLERANCE_MM, gap
    report = json.loads(output.with_name('face_report.json').read_text(encoding='utf-8'))
    assert not any('Fit settings differ' in warning for warning in report['warnings']), report['warnings']
    print(f'BLENDER_CLI_MATCHES_ACROSS_RUNTIMES_PASS: vertices={len(cli)} max_mm={gap:.3e}')


def add_reference_frame(scene, bone, directory, centre):
    """A reviewed reference frame on the case bone; returns its record (R19: it travels with the export)."""
    craniometry = addon._core_module('blender_craniometry')
    assert bpy.ops.gnm.craniometry(action='INIT_EXTENDED') == {'FINISHED'}
    offsets = dict(po_R=(50, 0, 0), po_L=(-50, 0, 0), or_L=(-25, 60, 0), n=(0, 60, 30), b=(0, 0, 80), op=(0, -65, 10))
    for code, offset in offsets.items():
        scene.gnm_craniometry.active_point = next(i for i, p in enumerate(scene.gnm_cranial_points) if p.code == code)
        point = craniometry.selected_point(scene)
        point.definition_text = 'Synthetic location only, not anatomical evidence'
        point.definition_source = 'Synthetic Blender integration check'
        craniometry.place_point(bpy.context, point, centre + Vector(offset), bone)
        assert bpy.ops.gnm.craniometry(action='REVIEW') == {'FINISHED'}
    path = directory/'frame-config.json'
    path.write_text(json.dumps(dict(schema_version=1, orbitale='or_L', superior_code='b', midline_codes=['n', 'b', 'op'],
                                    source='Synthetic integration protocol', placement_error=None)), encoding='utf-8')
    scene.gnm_reference_frame.config_path = str(path)
    assert bpy.ops.gnm.reference_frame(action='COMPUTE') == {'FINISHED'}
    return addon._core_module('blender_reference_frame').current_record(scene)


def check_signed_donor_replay(scene, directory):
    """Review Focus 5: a case signed on the donor stays on the donor, exports and replays the donor face;
    an edit moves it to the solver and says so."""
    w = scene.workflow
    saved = [w.diagnostic, w.acknowledgement, w.accepted_report, w.reviewed_inputs, w.export_key]
    model = adapter.loaded_model(scene)
    # Sign the case as an add-on before 22.0 did: a donor diagnostic, accepted for its donor state.
    state = adapter.snapshot(scene, verify_placements=True, method=workflow.DONOR_METHOD)
    assert state['settings']['donor_revision'] == workflow.EXACT_DONOR_REVISION
    assert all('sigma_confirmed' not in row for row in state['skull'].get('donor_distances', []))
    vertices, _, report = donor_fit.deform(model, state, diagnostic=True)
    clearance, hashes = adapter.exterior_clearance(scene, vertices[model.group_mask('skin_exterior')])
    report.update(inputs=workflow.input_digest(state), geometry=hashes, bone_clearance=clearance,
                  tested_skin_vertices=clearance['tested_vertices'],
                  negative_clearance_vertices=clearance['negative_vertices'])
    w.diagnostic = json.dumps(report, sort_keys=True, allow_nan=False)
    w.acknowledgement = 'Signed on the manual donor'
    w.accepted_report = workflow.digest(json.loads(w.diagnostic))
    w.reviewed_inputs = workflow.digest([w.reviewer, json.loads(w.diagnostic), w.acknowledgement])
    signed = adapter.snapshot(scene, verify_placements=True)
    assert signed['method'] == workflow.DONOR_METHOD and workflow.is_signed_donor_case(signed)
    assert not workflow.moved_to_solver(signed)
    expected = donor_fit.deform(model, signed)[0]
    bundle = directory/'signed'
    bundle.mkdir()
    assert bpy.ops.gnm.workflow_export(filepath=str(bundle/'signed.zip')) == {'FINISHED'}
    with ZipFile(bundle/'signed.zip') as archive:
        archive.extractall(bundle)
    export_obj(bundle/'expected.obj', expected, model.triangles)
    assert (bundle/'face.obj').read_bytes() == (bundle/'expected.obj').read_bytes()
    checklist = json.loads((bundle/'checklist.json').read_text())
    assert checklist['method'] == workflow.DONOR_METHOD and checklist['donor_revision'] == workflow.EXACT_DONOR_REVISION
    assert 'solver_revision' not in checklist
    # Outside Blender only python -m cranio.donor_fit replays the donor face.
    assert donor_fit.main(['--input', str(bundle/'markers.csv'), '--npz', scene.gnm_live.npz_path,
                           '--output', str(bundle/'offline.obj')]) == 0
    assert (bundle/'offline.obj').read_bytes() == (bundle/'face.obj').read_bytes()
    item = scene.gnm_markers['Nasion']
    sigma = item.wf_sigma_t
    item.wf_sigma_t = sigma + .25
    moved = adapter.snapshot(scene)
    assert moved['method'] == workflow.SOLVER_METHOD and workflow.moved_to_solver(moved)
    assert 'donor_revision' not in moved['settings'] and 'k_sigma' not in moved['settings']
    blocked(bpy.ops.gnm.workflow_export, directory/'moved.zip')
    item.wf_sigma_t = sigma
    w.diagnostic, w.acknowledgement, w.accepted_report, w.reviewed_inputs, w.export_key = saved
    assert adapter.snapshot(scene)['method'] == workflow.SOLVER_METHOD
    print('BLENDER_SIGNED_DONOR_REPLAY_PASS')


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
        # The list names the marker status in Markers (it names the correspondence in the GNM step).
        step, scene.workflow.step = scene.workflow.step, workflow.number('markers')
        ui_list.draw_item(None, bpy.context, layout, scene, item, 0, scene, '')
        scene.workflow.step = workflow.number('gnm_fit')
        ui_list.draw_item(None, bpy.context, layout, scene, item, 0, scene, '')
        scene.workflow.step = step
        assert labels[-3] == status and labels[-1] == 'Reviewed', labels[-4:]   # name, status per row
        for obj in objects:
            np.testing.assert_allclose(obj.color[:3], colour, atol=1e-6, rtol=0, err_msg=obj.name)
            # What the viewport draws: an Empty ignores obj.color, so every marker object is a mesh whose
            # status material shows in the default Solid/Material mode as well as in Object colour mode.
            assert obj.type == 'MESH', (obj.name, obj.type)
            material = obj.data.materials[0]
            np.testing.assert_allclose(material.diffuse_color[:3], colour, atol=1e-6, rtol=0, err_msg=obj.name)
            assert addon._core_module('blender_sources').generated_surface(obj), obj.name

    w = scene.workflow
    previous = w.step, w.preview
    w.step = workflow.number('gnm_fit')        # the manual preview is a GNM fit, offered in that step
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
    with patch.object(adapter.guided_solver, 'deform', side_effect=ValueError('Synthetic solver rejection')) as solve:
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
        assert not labels and actions[-1].step == workflow.number('markers') and actions[-1].label == item.label
        item.wf_normal_review = old_review
    finally:
        view.language = original_language
        item.wf_kind = kind
        adapter.set_rows(scene, {item.label: values})
        bpy.context.view_layer.update()
    print('BLENDER_MARKER_GUIDANCE_PASS')


def check_issue_text():
    """A step warning draws its text, the untranslated names under it and a button to the step that fixes it."""
    ui, checks = addon._core_module('workflow_ui'), addon._core_module('checks')
    romanian = addon._core_module('workflow_ro')._ro
    pairs = checks.pairs_text([('Prosthion', 'Pogonion'), ('Prosthion', 'Infradentale')])
    issue = workflow.Issue(checks.JAW_OPEN, warning=True, step='skull', detail=pairs)
    view = bpy.context.preferences.view
    original_language = view.language
    try:
        for language, text in (('en_US', checks.JAW_OPEN), ('ro_RO', romanian[checks.JAW_OPEN])):
            view.language = language
            layout = RecordingLayout()
            ui.issue_text(layout, issue.message, [issue])
            assert ''.join(''.join(layout.labels).split()) == ''.join((text + pairs).split()), (language, layout.labels)
            (title, button), = layout.operators
            assert (title, button.action, button.step) == ('Skull', 'GO', workflow.number('skull'))
        # A joined list of reasons is still translated part by part, without a button.
        layout = RecordingLayout()
        reasons = 'Enter depth, Enter tissue source'
        ui.issue_text(layout, reasons, [workflow.Issue(reasons, 'Nasion')])
        assert layout.labels == ['Introdu adâncimea, Introdu sursa valorii'] and not layout.operators, layout.labels
    finally:
        view.language = original_language
    print('BLENDER_ISSUE_TEXT_PASS')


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
    assert [cls.key for cls in PANELS] == list(workflow.KEYS)
    for index, cls in enumerate(PANELS, 1):
        w.step = index
        assert [panel for panel in PANELS if panel.poll(bpy.context)] == [cls]
        for panel, key in [('GNM_PT_articulation', 'skull'), ('GNM_PT_reference_frame', 'skull'),
                           ('GNM_PT_craniometry', 'craniometry'), ('GNM_PT_features', 'craniometry'),
                           ('GNM_PT_skull_follow', 'gnm_fit'),
                           ('GNM_PT_sensitivity', 'gnm_fit'), ('GNM_PT_rule_checks', 'anatomy'),
                           ('GNM_PT_postfit', 'anatomy'), ('GNM_PT_record', 'export')]:
            specialist = getattr(bpy.types, panel)
            assert specialist.bl_parent_id == workflow.panel_id(key), panel
            assert specialist.poll(bpy.context) == (index == workflow.number(key)), (panel, index)
    w.step = workflow.number('gnm_fit')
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
        if item.label not in ('Nasion', 'Pogonion', 'Zygion_Right', 'Eurion_Left', 'Gonion_Right', 'Prosthion'):
            item.use_for_fit, item.wf_exclusion = False, 'Synthetic subset'
            continue
        target = Vector(addon._LIVE.model.mu[addon._resolve_vertex(item)])
        if item.label == 'Pogonion':
            target += Vector((1.3, -2.1, 3.2))
        if item.label == 'Prosthion':
            # Far beyond what the identity span reaches at this sigma: the solver flags it.
            item.wf_constraint = 'NORMAL'
            target.z += 60.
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
    check_length_vertex_pick(scene, bone)
    check_marker_guidance(scene)
    assert bpy.ops.gnm.toggle_live() == {'FINISHED'} and scene.gnm_live.live_active
    assert bpy.ops.gnm.workflow_action(action='MANUAL_PREVIEW') == {'FINISHED'}
    assert not scene.gnm_live.live_active
    adapter.preview_tick()
    assert w.preview_object and not w.preview_object.hide_get(), w.preview_status
    state = adapter.snapshot(scene)
    # A new case is a solver case: no donor setting in its state, the donor settings hidden.
    assert state['method'] == workflow.SOLVER_METHOD and state['settings'] == workflow.solver_settings()
    assert not workflow.moved_to_solver(state)
    # The NORMAL lip target 12 mm off the skin exceeds its z limit; the preview names it.
    lip = 'Prosthion'
    assert 'over the z limit' in w.preview_status and lip in w.preview_status, w.preview_status
    assert json.loads(w.preview_protection)['markers'] == {}
    w.step = workflow.number('gnm_fit')
    conflict = adapter.diagnose(scene)
    assert conflict['method'] == workflow.SOLVER_METHOD and conflict['markers'][lip]['flagged']
    assert any(row.get('blocking') and row.get('label') == lip and 'reposition or exclude with a reason' in row['message']
               for row in conflict['findings'])
    w.acknowledgement = 'Inspect the flagged target'
    try:
        adapter.toggle_review(scene, 'ACCEPT')
    except ValueError as exc:
        assert 'blocking findings' in str(exc)
    else:
        raise AssertionError('Blanket acknowledgement accepted a marker over its z limit')
    blocked(bpy.ops.gnm.workflow_export, directory/'flagged.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'flagged.csv')
    scene.gnm_markers[lip].use_for_fit = False
    scene.gnm_markers[lip].wf_exclusion = 'Isolate the remaining synthetic controls'
    # A finding a written reason can accept: exterior normals not reviewed.
    bone_source = scene.gnm_bone_sources[0]
    bone_source.normals_reviewed = False
    reviewable = adapter.diagnose(scene)
    assert not any(row.get('blocking') for row in reviewable['findings']), reviewable['findings']
    issue = f'Review exterior normals: {bone_source.source_object.name}'
    assert any(i.message == issue and not i.warning for i in workflow.diagnostic_checks(adapter.snapshot(scene)))
    blocked(bpy.ops.gnm.workflow_export, directory/'normals-without-review.zip')
    blocked(bpy.ops.gnm.export_csv, directory/'normals-without-review.csv')
    w.acknowledgement = 'Synthetic patches: exterior normals not reviewed'
    adapter.toggle_review(scene, 'ACCEPT')
    assert any(i.message == issue and i.warning for i in workflow.diagnostic_checks(adapter.snapshot(scene)))
    bone_source.normals_reviewed = True
    print('BLENDER_ACCEPTABLE_FINDINGS_PASS', len(reviewable['findings']))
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
    # A new distance has no sigma: it blocks Craniometry (and would be skipped by the fit) until one is entered.
    assert any('tolerance' in i.message
               for i in workflow.craniometry_checks(adapter.snapshot(scene, verify_placements=True)))
    control.sigma_mm = .5
    frame = add_reference_frame(scene, bone, directory, sites['Nasion'][0])
    assert frame['status'] == 'current'
    state = adapter.snapshot(scene, verify_placements=True)
    document = state['skull']['craniometry']
    assert state['skull']['donor_distances'] == document['donor_distances'] and document['donor_distances'][0]['sigma_confirmed']
    # The state's document has no frame snapshot: it stays out of the input digest (R19).
    assert 'reference_frame' not in document
    report = adapter.diagnose(scene)
    chord, = [row for row in report['chords'] if row['name'] == control.point_a + ' – ' + control.point_b]
    assert abs(chord['target_mm'] - (bone_length + control.offset_mm)) < 1e-4 and chord['sigma_mm'] == .5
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
    w.step = workflow.number('export')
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
    assert manifest['method'] == workflow.SOLVER_METHOD and manifest['solver_revision'] == 'gnm-joint-1'
    assert 'donor_revision' not in manifest and set(manifest['acceptance']) >= {'c1', 'c3', 'c4', 'c5', 'c6'}
    for label in sites:
        if scene.gnm_markers[label].use_for_fit:
            assert not report['markers'][label]['flagged'], (label, report['markers'][label])
    _, _, metadata = read_marker_csv(directory/'markers.csv', {}, {})
    assert metadata['version'] == 4 and metadata['workflow']['step'] == workflow.number('export')
    assert metadata['workflow']['method'] == workflow.SOLVER_METHOD
    assert metadata['workflow']['schema'] == workflow.SOLVER_STATE_SCHEMA
    # R19: the guided CSV document is the state's one plus the current reference-frame snapshot.
    assert metadata['craniometry']['reference_frame'] == frame and frame['status'] == 'current'
    assert {key: value for key, value in metadata['craniometry'].items() if key != 'reference_frame'} == \
        metadata['workflow']['skull']['craniometry']
    assert metadata['craniometry']['donor_distances'] == metadata['workflow']['skull']['donor_distances']
    assert metadata['fit_settings'] == dict(guided_solver.FIT_SETTINGS, craniometry_sha256=addon._core_module(
        'craniometry').document_sha256(metadata['craniometry']))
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
    # The donor replay refuses a solver case; the CLI fits it with the solver.
    try:
        donor_fit.main(['--input', str(directory/'markers.csv'), '--npz', scene.gnm_live.npz_path,
                        '--output', str(directory/'offline.obj')])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError('The donor replay accepted a solver case')
    check_cli_matches_blender_across_runtimes(directory, scene.gnm_live.npz_path)
    check_signed_donor_replay(scene, directory)
    blend = directory/'workflow.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    assert scene.workflow.step == workflow.number('export')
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
        assert f"Step {workflow.number('gnm_fit')}" in str(exc) and 'Nasion' in str(exc)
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
        assert f"Step {workflow.number('craniometry')}" in str(exc) and 'bone surface' in str(exc)
    else:
        raise AssertionError('Donor distance accepted stale bone geometry')
    scene.gnm_donor_distances[0].enabled = False
    try:
        adapter.diagnose(scene)
    except ValueError as exc:
        assert f"Step {workflow.number('markers')}" in str(exc)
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
    assert any(i.label == 'Nasion' for i in workflow.evaluate(adapter.snapshot(scene))[workflow.number('markers') - 1])


def check_length_vertex_pick(scene, bone):
    """The known-length endpoints snap to the nearest vertex of the clicked bone triangle."""
    w = scene.workflow
    previous = w.length_a, w.length_b
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bone.evaluated_get(depsgraph).data
    face = mesh.polygons[0]
    corners = [bone.matrix_world @ mesh.vertices[i].co for i in face.vertices]
    click = corners[1].lerp(bone.matrix_world @ face.center, .2)   # inside the triangle, nearest corner 1
    try:
        assert adapter.place_length_point(scene, 'A', bone, 0, click, depsgraph) == face.vertices[1]
        bpy.context.view_layer.update()
        assert (w.length_a.matrix_world.translation - corners[1]).length < 1e-6
        assert adapter.place_length_point(scene, 'B', bone, 0, corners[2], depsgraph) == face.vertices[2]
        assert w.length_a.get('gnm_length_endpoint') == 'A' and w.length_b.get('gnm_length_vertex') == face.vertices[2]
        assert addon._core_module('blender_sources').generated_surface(w.length_a)
        moved = w.length_a
        adapter.place_length_point(scene, 'A', bone, 0, corners[0], depsgraph)
        assert w.length_a == moved, 'picking again moves the same endpoint'
    finally:
        for obj in (w.length_a, w.length_b):
            if obj is not None and obj.get('gnm_length_endpoint'):
                bpy.data.objects.remove(obj, do_unlink=True)
        w.length_a, w.length_b = previous
    print('BLENDER_LENGTH_VERTEX_PICK_PASS')


def check_autosave_keeps_current_case(directory):
    """Blender's autosave runs no save handler. A case worked on in this session is stamped by the live
    timer, so a recovered autosave opens as a current case, not as one from an earlier version."""
    scene = bpy.context.scene
    assert adapter.has_case_data(scene) and not scene.workflow.refused
    markers = [m.label for m in scene.gnm_markers]
    scene.workflow.layout_version = 0                           # never saved in this session
    adapter.preview_tick()
    assert scene.workflow.layout_version == workflow.SOLVER_STATE_SCHEMA, 'the live timer stamps a current case'
    autosave = directory/'autosave.blend'
    bpy.app.handlers.save_pre.remove(adapter.stamp_layout)     # as Blender's autosave writes the file
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(autosave), copy=True)
    finally:
        bpy.app.handlers.save_pre.append(adapter.stamp_layout)
    bpy.ops.wm.open_mainfile(filepath=str(autosave))
    scene = bpy.context.scene
    assert not scene.workflow.refused, 'a recovered autosave of a current case was refused'
    assert [m.label for m in scene.gnm_markers] == markers
    assert any(panel.poll(bpy.context) for panel in PANELS)
    print('BLENDER_AUTOSAVE_CURRENT_CASE_PASS')


def check_old_case_refused(directory):
    """A case saved without the layout stamp is refused on open, untouched, and New case starts over."""
    scene = bpy.context.scene
    assert adapter.has_case_data(scene) and not scene.workflow.refused
    markers = [m.label for m in scene.gnm_markers]
    old = directory/'old-layout.blend'
    bpy.app.handlers.save_pre.remove(adapter.stamp_layout)     # as an earlier add-on saved it
    try:
        scene.workflow.layout_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(old))
    finally:
        bpy.app.handlers.save_pre.append(adapter.stamp_layout)
    bpy.ops.wm.open_mainfile(filepath=str(old))
    scene = bpy.context.scene
    assert scene.workflow.refused and [m.label for m in scene.gnm_markers] == markers
    assert not any(panel.poll(bpy.context) for panel in PANELS)
    step = scene.workflow.step
    try:
        assert bpy.ops.gnm.workflow_action(action='NEXT') == {'CANCELLED'}
    except RuntimeError as exc:
        assert 'earlier version' in str(exc), exc
    assert scene.workflow.step == step, 'A refused case moved to the next step'
    assert bpy.ops.gnm.new_case_scene() == {'FINISHED'}
    fresh = bpy.context.scene
    assert fresh != scene and not fresh.workflow.refused and not adapter.has_case_data(fresh)
    assert PANELS[0].poll(bpy.context)
    print('BLENDER_OLD_CASE_REFUSED_PASS')


addon.register()
try:
    with tempfile.TemporaryDirectory() as directory:
        check_issue_text()
        check_donor_pick()
        check_case_geometry(Path(directory))
        run(Path(directory))
        check_autosave_keeps_current_case(Path(directory))
        check_old_case_refused(Path(directory))
    print('BLENDER_WORKFLOW_PASS')
finally:
    addon.unregister()
    if '--' in sys.argv:
        extracted.cleanup()
