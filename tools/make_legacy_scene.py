"""Save a case with the pre-catalog add-on, for tools/blender_legacy_scene_checks.py.

Run in Blender with the BASELINE add-on (commit 5cd5590, add-on 21.0.10), never this branch:

    git worktree add --detach <tmp>/baseline 5cd5590
    python <tmp>/baseline/tools/build_addon.py
    blender --background --factory-startup --python-exit-code 1 --python tools/make_legacy_scene.py \
        -- <tmp>/baseline/dist/gnm_cranio-<version>.zip <output directory>

GNM_MODEL_PATH must name gnm_head.npz (the reviewed scene loads the donor and runs its
diagnostics). Writes, in <output directory>:
  legacy_case.blend            both scenes, 'Legacy reviewed case' active
  legacy_case_b1_active.blend  the same data, 'Legacy B1 case' active
  legacy_case.json             what the old add-on reads back from the saved file
  legacy_case_map.json, legacy_reviewed_case.zip  the reviewed map and the exported bundle
It imports nothing from the current branch: it drives the old add-on through its own
operators and properties. Synthetic geometry: a software fixture, not anatomy.
"""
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

# Pre-catalog labels and what each one exercises after migration (spec 5.4c, 5.6).
B1_SCENE = 'Legacy B1 case'
REVIEWED_SCENE = 'Legacy reviewed case'
AUTO_TABLE2 = 'Suborbitale_St'        # init_markers: Table 2 depth and source, untouched
AUTO_LEGACY = 'Gonion_St'             # init_markers: inherited depth, 'legacy-unvalidated', untouched
TYPED = 'Zygion_Dr'                   # depth and source typed by the user
EMPTY_SOURCE = 'Alare_St'             # source cleared by the user; no manual depth
GUIDED = 'Orbita_Dr_Ext'              # guided flow: wf_depth entered
NEVER_WRITTEN = 'Supraorbitale_Dr'    # row added through the API: depth and source never written
DEPTH_NEVER_WRITTEN = 'Gonion_Dr'     # row added through the API: source typed, depth never written
SOURCE_NEVER_WRITTEN = 'Infraorbitale_Dr'  # row added through the API: depth typed, source never written
API_ROWS = (NEVER_WRITTEN, DEPTH_NEVER_WRITTEN, SOURCE_NEVER_WRITTEN)
B1_PLACED = (AUTO_TABLE2, AUTO_LEGACY, TYPED, EMPTY_SOURCE, GUIDED, *API_ROWS)
# Step 4 rows the craniometry panel created (copy_bone_marker: 0.0 mm, 'unspecified'), by craniometry code.
CRANIOMETRY_PLACEHOLDER = 'Nasospinale_BazaNas'  # left as copied
CRANIOMETRY_TYPED = 'Glabella'                   # copied, then a depth typed; the source left as copied
CRANIOMETRY_COPIES = ((CRANIOMETRY_PLACEHOLDER, 'ns'), (CRANIOMETRY_TYPED, 'g'))
CRANIOMETRY_TYPED_DEPTH = 3.0
RECEIPTS = (TYPED, GUIDED, AUTO_TABLE2)  # reviewed with the old checkbox setter
STALE_RECEIPT = EMPTY_SOURCE             # reviewed, then its vertex changed: invalid in the old file
TYPED_DEPTH, TYPED_SOURCE = 4.0, 'CT manual'
GUIDED_DEPTH = 6.5
DEPTH_NEVER_WRITTEN_SOURCE = 'Observer typed source'
SOURCE_NEVER_WRITTEN_DEPTH = 5.8
REVIEWED_SITES = ('Nasion', 'Pogonion', 'Zygion_Dr', 'Eurion_St', 'Gonion_Dr', 'Orbita_Dr_Ext')
REVIEWED_MAP_LABEL = 'Zygion_Dr'  # the case's reviewed map moves this marker to a vertex of its own


def _addon(archive):
    extracted = tempfile.TemporaryDirectory()
    with ZipFile(archive) as bundle:
        bundle.extractall(extracted.name)
    sys.path.insert(0, extracted.name)
    addon = importlib.import_module('gnm_cranio')
    # The pre-catalog add-on: a marker-set choice, the Table 2 operator, no catalog migration.
    assert 'marker_set' in addon.GNMSettings.__annotations__, 'not the pre-catalog add-on'
    assert hasattr(addon, 'GNM_OT_apply_paper_tissues') and not hasattr(addon, '_migrate_scenes')
    return addon, extracted


def _metric(scene):
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001


def _reviewed_vertex(addon, model):
    """A donor vertex near the inherited candidate and used by no other marker."""
    vertices = addon._VERTEX_DATA.LABEL_TO_VERTEX
    used = set(vertices.values())
    distance = np.linalg.norm(model.mu - model.mu[vertices[REVIEWED_MAP_LABEL]], axis=1)
    return next(int(v) for v in np.argsort(distance) if int(v) not in used)


def build_reviewed_scene(addon, out, model_path):
    """A guided-flow case through step 8: placed, valued, diagnosed, accepted, second-reviewed, exported."""
    adapter = addon._core_module('blender_workflow')
    scene = bpy.context.scene
    scene.name = REVIEWED_SCENE
    w, settings = scene.workflow, scene.gnm_settings
    settings.case_id, settings.observer_id, settings.protocol_id = 'legacyreviewed01', 'one', 'test'
    settings.acquisition_posture = 'synthetic upright'
    w.age_range, w.sex_range, w.modality = 'undeclared', 'undeclared', 'synthetic'
    _metric(scene)
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bone = bpy.data.objects.new('Legacy reviewed bone', bpy.data.meshes.new('Legacy reviewed bone'))
    scene.collection.objects.link(bone)
    ends = []
    for name, location in (('Legacy length A', (0., 0., 0.)), ('Legacy length B', (0., 0., 100.))):
        obj = bpy.data.objects.new(name, None)
        obj.location = location
        scene.collection.objects.link(obj)
        ends.append(obj)
    addon._register_bone_source(scene, bone).normals_reviewed = True
    w.length_a, w.length_b = ends
    w.known_mm, w.laterality = 100., True
    assert bpy.ops.gnm.init_workflow_definitions() == {'FINISHED'}
    scene.gnm_live.npz_path = model_path
    sha256 = addon._core_module('validation').sha256_file(model_path)
    model = addon._load_gnm_model(model_path)
    vertex = _reviewed_vertex(addon, model)
    map_path = out/'legacy_case_map.json'
    map_path.write_text(json.dumps(dict(schema_version=1, model_sha256=sha256, landmarks={
        REVIEWED_MAP_LABEL: dict(vertex_index=vertex, reviewed=True)}), sort_keys=True), encoding='utf8')
    scene.gnm_live.json_path = str(map_path)
    assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
    assert json.loads(w.verified_vertices) == {REVIEWED_MAP_LABEL: vertex}
    # One triangle per site, 2 mm under the donor vertex; the surface normal is +Z.
    sites, vertices, triangles = {}, [], []
    settings.normal_mode = 'FACE'
    for item in scene.gnm_markers:
        item.mapping_reviewed = True  # the old checkbox setter writes the receipt
        if item.label not in REVIEWED_SITES:
            item.use_for_fit, item.wf_exclusion = False, 'Not placed in this fixture'
            continue
        point = Vector(addon._LIVE.model.mu[addon._resolve_vertex(item)]) - Vector((0, 0, 2))
        sites[item.label] = (point, len(triangles))
        first = len(vertices)
        triangles.append((first, first + 1, first + 2))
        vertices.extend(point + Vector(d) for d in [(-1, -1, 0), (1, -1, 0), (0, 1, 0)])
    bone.data.from_pydata(vertices, [], triangles)
    bone.data.update()
    bpy.context.view_layer.update()
    for label, (point, face) in sites.items():
        item = scene.gnm_markers[label]
        addon._place_marker_at(bpy.context, item, point, bone, face)
        item.wf_kind = 'I'
        scene.gnm_marker_active_index = scene.gnm_markers.find(label)
        adapter.toggle_review(scene, 'NORMAL')
        adapter.set_rows(scene, {label: dict(depth=2., direction='NORMAL', dx=0, dy=0, dz=0, sigma_n=.8,
                                             sigma_t=1., source='Fixture', note='Legacy reviewed case')})
    bpy.context.view_layer.update()
    w.step = 7
    report = adapter.diagnose(scene)
    assert not any(f.get('blocking') for f in report['findings']), report['findings']
    w.acknowledgement = 'Legacy fixture findings reviewed'
    adapter.toggle_review(scene, 'ACCEPT')
    w.reviewer = 'second'
    adapter.toggle_review(scene, 'REVIEWER')
    w.step = 8
    assert bpy.ops.gnm.workflow_export(filepath=str(out/'legacy_reviewed_case.zip')) == {'FINISHED'}
    assert w.export_key == w.accepted_report == adapter.workflow.digest(report)
    # A bundled table that the catalog removes (stored index 2).
    settings.tissue_table = 'var2026_table2'
    return scene


def build_b1_scene(addon):
    """Old depths and sources as each old path left them (spec 5.4c)."""
    adapter = addon._core_module('blender_workflow')
    scene = bpy.data.scenes.new(B1_SCENE)
    bpy.context.window.scene = scene
    _metric(scene)
    mesh = bpy.data.meshes.new('Legacy B1 bone')
    mesh.from_pydata([(-40, -40, 0), (40, -40, 0), (0, 40, 0)], [], [(0, 1, 2)])
    surface = bpy.data.objects.new('Legacy B1 bone', mesh)
    scene.collection.objects.link(surface)
    addon._register_bone_source(scene, surface).normals_reviewed = True
    scene.gnm_settings.normal_mode = 'FACE'
    bpy.context.view_layer.update()
    # Rows created through the collection API keep depth and source never written;
    # init_markers below skips them because their labels already exist.
    for label in API_ROWS:
        item = scene.gnm_markers.add()
        item.name = item.label = label
        item.gnm_index = addon._encode_index(addon._VERTEX_DATA.LABEL_TO_VERTEX[label], True)
        item.side = addon._MARKER_DATA.LANDMARK_INFO[label][1]
    scene.gnm_settings.marker_set = 'EXTENDED_48'
    assert bpy.ops.gnm.init_markers() == {'FINISHED'}
    assert len(scene.gnm_markers) == 48
    for i, label in enumerate(B1_PLACED):
        addon._place_marker_at(bpy.context, scene.gnm_markers[label], Vector((-24. + 6. * i, -20., 0.)), surface)
    bpy.context.view_layer.update()
    markers = scene.gnm_markers
    markers[TYPED].tissue_depth_mm = TYPED_DEPTH  # the old update moves the target
    markers[TYPED].tissue_source = TYPED_SOURCE
    markers[EMPTY_SOURCE].tissue_source = ''
    adapter.set_rows(scene, {GUIDED: dict(depth=GUIDED_DEPTH, direction='NORMAL', dx=0, dy=0, dz=0, sigma_n=.8,
                                          sigma_t=1., source='Fixture guided value', note='')})
    markers[DEPTH_NEVER_WRITTEN].tissue_source = DEPTH_NEVER_WRITTEN_SOURCE
    markers[SOURCE_NEVER_WRITTEN].tissue_depth_mm = SOURCE_NEVER_WRITTEN_DEPTH
    # The craniometry copy creates a step 4 row only when the list lacks it (a smaller
    # marker set): remove the row, then let the old panel code copy the bone point.
    craniometry = addon._core_module('blender_craniometry')
    craniometry.initialize(scene)
    for i, (label, code) in enumerate(CRANIOMETRY_COPIES):
        markers.remove(markers.find(label))
        point = scene.gnm_cranial_points[code]
        assert craniometry.counterpart(point) == label, (code, craniometry.counterpart(point))
        warning = craniometry.place_reference(bpy.context, point, Vector((-10. + 10. * i, -30., 0.)), surface)
        assert warning == '', warning
        assert markers[label].tissue_depth_mm == 0. and markers[label].tissue_source == 'unspecified'
    markers[CRANIOMETRY_TYPED].tissue_depth_mm = CRANIOMETRY_TYPED_DEPTH  # the old update moves the target
    for label in (*RECEIPTS, STALE_RECEIPT):
        markers[label].mapping_reviewed = True
    stale = markers[STALE_RECEIPT]
    stale.gnm_vertex_override = addon._resolve_vertex(stale) + 1
    bpy.context.view_layer.update()
    scene.gnm_settings.tissue_table = 'legacy_hardcoded'  # stored index 1
    return scene


def _location(obj):
    return list(obj.matrix_world.translation) if obj else None


def read_scene(addon, scene):
    """What the old add-on reads from the saved scene.

    Object matrices of a scene that is not the active one are evaluated first: after
    opening a file only the active scene's are current.
    """
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        bpy.context.evaluated_depsgraph_get()
    markers = []
    for item in scene.gnm_markers:
        markers.append(dict(
            label=item.label, name=item.name, placed=item.is_placed,
            tissue_depth_mm=item.tissue_depth_mm, tissue_source=item.tissue_source,
            depth_written=item.is_property_set('tissue_depth_mm'),
            source_written=item.is_property_set('tissue_source'),
            wf_depth=item.wf_depth if item.is_property_set('wf_depth') else None,
            mapping_reviewed=item.mapping_reviewed, mapping_receipt=item.mapping_receipt,
            vertex=addon._resolve_vertex(item), use_for_fit=item.use_for_fit,
            objects={attr: getattr(item, attr).name if getattr(item, attr) else None
                     for attr in ('bone_empty', 'target_empty', 'peg_object')},
            bone_mm=_location(item.bone_empty), target_mm=_location(item.target_empty)))
    # Marker labels the craniometry stores hold (step 4 links, skin-distance endpoints).
    cranial_labels = [getattr(point, name) for point in scene.gnm_cranial_points
                      for name in ('linked_marker', 'copied_marker')]
    cranial_labels += [getattr(row, name) for row in scene.gnm_cranial_bindings for name in ('marker_a', 'marker_b')]
    return dict(tissue_table=scene.gnm_settings.tissue_table, case_id=scene.gnm_settings.case_id,
                verified_vertices=json.loads(scene.workflow.verified_vertices or '{}'),
                ghosts=sorted(obj.name for obj in scene.objects if obj.name.startswith(addon.GNM_GHOST_PREFIX)),
                cranial_labels=[label for label in cranial_labels if label],
                markers=markers)


def review_state(addon, scene):
    """The old add-on's own verdict on the stored diagnostic and its signatures."""
    adapter = addon._core_module('blender_workflow')
    workflow, w = adapter.workflow, scene.workflow
    diag = json.loads(w.diagnostic)
    state = adapter.snapshot(scene, verify_placements=True)
    issues = [issue.message for issue in workflow.evaluate(state)[6]]
    return dict(diagnostic_current=diag.get('inputs') == workflow.input_digest(state),
                step7=issues, accepted=w.accepted_report == workflow.digest(diag),
                second_reviewed=w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement]),
                exported=w.export_key == workflow.digest(diag),
                finding_labels=sorted({f['label'] for f in diag['findings'] if f.get('label')}),
                marker_keys=sorted(diag.get('markers', {})))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if len(argv) != 2:
        raise SystemExit('usage: ... --python tools/make_legacy_scene.py -- <baseline add-on ZIP> <output directory>')
    archive, out = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    model_path = os.environ.get('GNM_MODEL_PATH', '')
    if not Path(model_path).is_file():
        raise SystemExit('GNM_MODEL_PATH must name gnm_head.npz')
    model_path = str(Path(model_path).resolve())
    out.mkdir(parents=True, exist_ok=True)
    addon, extracted = _addon(archive)
    addon.register()
    try:
        reviewed = build_reviewed_scene(addon, out, model_path)
        build_b1_scene(addon)
        blend, copy = out/'legacy_case.blend', out/'legacy_case_b1_active.blend'
        bpy.context.window.scene = bpy.data.scenes[B1_SCENE]
        bpy.ops.wm.save_as_mainfile(filepath=str(copy), copy=True)
        bpy.context.window.scene = reviewed
        bpy.ops.wm.save_as_mainfile(filepath=str(blend))
        # Read the saved file back with the old add-on: the manifest describes the file.
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        assert bpy.context.scene.name == REVIEWED_SCENE
        review = review_state(addon, bpy.data.scenes[REVIEWED_SCENE])  # the active scene, as opened
        scenes = {name: read_scene(addon, bpy.data.scenes[name]) for name in (REVIEWED_SCENE, B1_SCENE)}
        scenes[REVIEWED_SCENE]['review'] = review
        assert review['diagnostic_current'] and review['accepted'] and review['second_reviewed'] and review['exported'], review
        assert 'Run diagnostics for the current inputs' not in review['step7'], review
        b1 = {m['label']: m for m in scenes[B1_SCENE]['markers']}
        assert scenes[B1_SCENE]['tissue_table'] == 'legacy_hardcoded'
        assert scenes[REVIEWED_SCENE]['tissue_table'] == 'var2026_table2'
        assert all(b1[label]['placed'] for label in B1_PLACED)
        assert not b1[NEVER_WRITTEN]['depth_written'] and not b1[NEVER_WRITTEN]['source_written']
        assert not b1[DEPTH_NEVER_WRITTEN]['depth_written'] and b1[DEPTH_NEVER_WRITTEN]['source_written']
        assert b1[SOURCE_NEVER_WRITTEN]['depth_written'] and not b1[SOURCE_NEVER_WRITTEN]['source_written']
        assert b1[NEVER_WRITTEN]['tissue_depth_mm'] == 5. and b1[NEVER_WRITTEN]['tissue_source'] == 'legacy-unvalidated'
        assert b1[EMPTY_SOURCE]['source_written'] and b1[EMPTY_SOURCE]['tissue_source'] == ''
        assert b1[EMPTY_SOURCE]['wf_depth'] is None and not b1[EMPTY_SOURCE]['mapping_reviewed']
        assert b1[TYPED]['wf_depth'] is None and b1[TYPED]['tissue_depth_mm'] == TYPED_DEPTH
        assert b1[GUIDED]['wf_depth'] == GUIDED_DEPTH and b1[GUIDED]['tissue_depth_mm'] == GUIDED_DEPTH
        assert all(b1[label]['mapping_reviewed'] for label in RECEIPTS)
        assert b1[AUTO_TABLE2]['tissue_source'] == addon._core_module('paper_reference').TISSUE_SOURCE
        assert b1[AUTO_LEGACY]['tissue_source'] == 'legacy-unvalidated'
        for label, _ in CRANIOMETRY_COPIES:
            row = b1[label]
            assert row['placed'] and row['depth_written'] and row['source_written'] and row['wf_depth'] is None, row
            assert row['tissue_source'] == 'unspecified', row
        assert b1[CRANIOMETRY_PLACEHOLDER]['tissue_depth_mm'] == 0.
        assert b1[CRANIOMETRY_TYPED]['tissue_depth_mm'] == CRANIOMETRY_TYPED_DEPTH
        assert CRANIOMETRY_PLACEHOLDER in scenes[B1_SCENE]['cranial_labels']
        for row in b1.values():
            if row['placed']:
                offset = np.subtract(row['target_mm'], row['bone_mm'])
                assert abs(np.linalg.norm(offset) - row['tissue_depth_mm']) < 1e-4, (
                    row['label'], np.linalg.norm(offset), row['tissue_depth_mm'])
        manifest = dict(
            addon_version='.'.join(map(str, addon.bl_info['version'])), blender=bpy.app.version_string,
            model_path=model_path,
            roles=dict(auto_table2=AUTO_TABLE2, auto_legacy=AUTO_LEGACY, typed=TYPED, empty_source=EMPTY_SOURCE,
                       guided=GUIDED, never_written=NEVER_WRITTEN, depth_never_written=DEPTH_NEVER_WRITTEN,
                       source_never_written=SOURCE_NEVER_WRITTEN, craniometry_placeholder=CRANIOMETRY_PLACEHOLDER,
                       craniometry_typed=CRANIOMETRY_TYPED, receipts=list(RECEIPTS),
                       stale_receipt=STALE_RECEIPT, reviewed_sites=list(REVIEWED_SITES),
                       reviewed_map_label=REVIEWED_MAP_LABEL),
            files={blend.name: REVIEWED_SCENE, copy.name: B1_SCENE},
            scenes=scenes)
        (out/'legacy_case.json').write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding='utf8')
    finally:
        addon.unregister()
        extracted.cleanup()
    print(f'LEGACY_SCENE_WRITTEN: {blend} (add-on {manifest["addon_version"]}, Blender {bpy.app.version_string})')


if __name__ == '__main__':
    main()
