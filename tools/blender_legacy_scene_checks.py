"""Open a case saved by the pre-catalog add-on and check the scene migration (spec 5.4c, 5.6).

Make the case first with the BASELINE add-on (see tools/make_legacy_scene.py), then run
this add-on on it:

    blender --background --factory-startup --python-exit-code 1 \
        --python tools/blender_legacy_scene_checks.py -- <legacy_case.blend> [<add-on ZIP>]

The case may also come from GNM_LEGACY_SCENE; the add-on ZIP defaults to the one
tools/build_addon.py builds. legacy_case.json, written next to the .blend by the generator,
holds what the old add-on read from the saved file. Prints BLENDER_LEGACY_SCENE_PASS only
when every check below ran. A software check on synthetic geometry, not anatomy.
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

ROOT = Path(__file__).resolve().parents[1]
B1_SCENE, REVIEWED_SCENE = 'Legacy B1 case', 'Legacy reviewed case'
OBJECT_PREFIXES = (('bone_empty', 'GNM_OS_'), ('target_empty', 'GNM_PIELE_'), ('peg_object', 'GNM_BAT_'))
STALE = 'Run diagnostics for the current inputs'
CHECKS = ('counts', 'labels', 'values', 'b1', 'receipts', 'review', 'tissue_table', 'stamp')
ran = []


def _evaluate(scene):
    """After opening a file only the active scene's object matrices are current."""
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        bpy.context.evaluated_depsgraph_get()


def _location(obj):
    return tuple(round(v, 5) for v in obj.matrix_world.translation) if obj else None


def _rows(manifest, scene_name):
    return {row['label']: row for row in manifest['scenes'][scene_name]['markers']}


def _fit_labels(addon, scene):
    return {item.label for item, _ in addon._included_fit_markers(scene)}


def check_counts(addon, manifest, calls, tag):
    """The load_post handler migrated both old scenes once, with the expected changes."""
    canonical = addon._core_module('catalog').canonical_label
    counts = dict(calls)
    assert set(counts) == {B1_SCENE, REVIEWED_SCENE}, calls
    for name in (B1_SCENE, REVIEWED_SCENE):
        renamed = sum(canonical(label) != label for label in _rows(manifest, name))
        stored = manifest['scenes'][name]['verified_vertices']
        renamed += sum(canonical(label) != label for label in stored)  # the case's reviewed map
        # Craniometry step 4 links and skin-distance endpoints.
        renamed += sum(canonical(label) != label for label in manifest['scenes'][name]['cranial_labels'])
        assert counts[name]['renamed'] == renamed, (name, counts[name], renamed)
        assert counts[name]['tissue_table_reset'] == 1, (name, counts[name])
    # The typed source only: the craniometry placeholders have no source (final review C1).
    assert counts[B1_SCENE]['auto_entered'] == 1, counts
    # Table 2, inherited, never written, depth never written, source never written, and the
    # values without a source: the depth left when the user cleared the source, and the depth
    # typed on a craniometry copy.
    assert counts[B1_SCENE]['legacy_unconfirmed'] == 7, counts
    assert counts[B1_SCENE]['digests_rewritten'] == 0, counts
    # Diagnostic, acceptance, second review and export key, all valid in the old file.
    assert counts[REVIEWED_SCENE]['digests_rewritten'] == 4, counts
    assert counts[REVIEWED_SCENE]['auto_entered'] == counts[REVIEWED_SCENE]['legacy_unconfirmed'] == 0, counts
    ran.append(('counts', tag))


def check_labels(addon, manifest, tag):
    """Every label is a catalog ID, in the saved order; marker and ghost objects follow."""
    catalog = addon._core_module('catalog')
    for name in (B1_SCENE, REVIEWED_SCENE):
        scene, rows = bpy.data.scenes[name], _rows(manifest, name)
        assert [m.label for m in scene.gnm_markers] == [catalog.canonical_label(label) for label in rows], name
        for item, (old, row) in zip(scene.gnm_markers, rows.items()):
            assert item.label in catalog.BY_ID and item.name == item.label, (name, item.label)
            for attr, prefix in OBJECT_PREFIXES:
                saved = row['objects'][attr]
                if saved is None:
                    assert getattr(item, attr) is None, (name, item.label, attr)
                    continue
                assert saved.startswith(prefix + old), (name, saved)
                assert getattr(item, attr).name == prefix + item.label + saved[len(prefix + old):], (
                    name, getattr(item, attr).name)
        case = manifest['scenes'][name]['case_id'][:12]
        ghosts = sorted(obj.name for obj in scene.objects if obj.name.startswith(addon.GNM_GHOST_PREFIX))
        assert ghosts == sorted(addon.GNM_GHOST_PREFIX + catalog.canonical_label(
            ghost[len(addon.GNM_GHOST_PREFIX):-len(case) - 1]) + '_' + case
            for ghost in manifest['scenes'][name]['ghosts']), name
    assert len(manifest['scenes'][REVIEWED_SCENE]['ghosts']) == 48
    # No marker object anywhere in the file keeps an old spelling.
    for obj in bpy.data.objects:
        for _, prefix in OBJECT_PREFIXES:
            if obj.name.startswith(prefix):
                label = obj.name[len(prefix):].split('.')[0]
                assert label in catalog.BY_ID, obj.name
    ran.append(('labels', tag))


def check_values(addon, manifest, tag):
    """No value lost: depth, source, entered depth, placement and fit switch as the old file held them."""
    migration = addon._core_module('blender_catalog_migration')
    for name in (B1_SCENE, REVIEWED_SCENE):
        scene = bpy.data.scenes[name]
        _evaluate(scene)
        for item, row in zip(scene.gnm_markers, _rows(manifest, name).values()):
            key = (name, row['label'])
            # The old add-on read never-written properties as their defaults 5.0 / 'legacy-unvalidated'.
            assert abs(item.tissue_depth_mm - row['tissue_depth_mm']) < 1e-6, (key, item.tissue_depth_mm)
            assert item.tissue_source == row['tissue_source'], (key, item.tissue_source)
            if row['placed'] and not row['depth_written']:
                assert item.tissue_depth_mm == migration.LEGACY_DEFAULT_DEPTH_MM, key
            if row['placed'] and not row['source_written']:
                assert item.tissue_source == migration.LEGACY_DEFAULT_SOURCE, key
            if row['wf_depth'] is not None:
                assert item.is_property_set('wf_depth') and abs(item.wf_depth - row['wf_depth']) < 1e-6, key
            assert item.is_placed == row['placed'] and item.use_for_fit == row['use_for_fit'], key
            assert addon._resolve_vertex(item) == row['vertex'], (key, addon._resolve_vertex(item))
            if row['placed']:
                np.testing.assert_allclose(item.bone_empty.matrix_world.translation, row['bone_mm'], atol=1e-5)
                np.testing.assert_allclose(item.target_empty.matrix_world.translation, row['target_mm'], atol=1e-5)
    canonical = addon._core_module('catalog').canonical_label
    reviewed = bpy.data.scenes[REVIEWED_SCENE].workflow
    assert json.loads(reviewed.verified_vertices) == {
        canonical(k): v for k, v in manifest['scenes'][REVIEWED_SCENE]['verified_vertices'].items()}
    ran.append(('values', tag))


def check_b1(addon, manifest, tag):
    """Automatic, never-written and source-less depths wait for confirmation; typed and guided ones are entered.

    A row with no source and 0.0 mm (the craniometry copy's placeholder) is simply not entered.
    """
    adapter = addon._core_module('blender_workflow')
    catalog = addon._core_module('catalog')
    scene, rows, roles = bpy.data.scenes[B1_SCENE], _rows(manifest, B1_SCENE), manifest['roles']
    markers = scene.gnm_markers

    def item(role):
        return markers[catalog.canonical_label(roles[role])]
    assert {m.label for m in (item('auto_table2'), item('typed'), item('empty_source'), item('guided'))} == {
        'Orbitale_Left', 'Zygion_Right', 'Alare_Left', 'Ectoconchion_Right'}
    fit = _fit_labels(addon, scene)
    legacy = dict(auto_table2=rows[roles['auto_table2']]['tissue_depth_mm'],
                  auto_legacy=rows[roles['auto_legacy']]['tissue_depth_mm'],
                  never_written=5., depth_never_written=5.,
                  source_never_written=rows[roles['source_never_written']]['tissue_depth_mm'],
                  empty_source=rows[roles['empty_source']]['tissue_depth_mm'],
                  craniometry_typed=rows[roles['craniometry_typed']]['tissue_depth_mm'])
    assert legacy['empty_source'] > 0 and legacy['craniometry_typed'] == 3., legacy
    for role, depth in legacy.items():
        marker = item(role)
        assert not marker.is_property_set('wf_depth'), role
        assert abs(adapter.legacy_depth(marker) - depth) < 1e-6, (role, adapter.legacy_depth(marker))
        assert marker.label not in fit, role
        status = adapter.marker_status(marker, adapter.marker_state(scene, marker))
        assert status == adapter.LEGACY_STATUS, (role, status)
    # The Table 2 string the old file holds is the frozen recognition literal.
    assert item('auto_table2').tissue_source == catalog.LEGACY_TABLE2_SOURCE
    assert item('depth_never_written').legacy_default_depth
    assert item('depth_never_written').tissue_source == 'Observer typed source'
    assert item('never_written').tissue_source == item('source_never_written').tissue_source == 'legacy-unvalidated'
    typed = item('typed')
    assert typed.is_property_set('wf_depth') and typed.wf_depth == 4. and typed.tissue_source == 'CT manual'
    assert adapter.legacy_depth(typed) is None and typed.label in fit
    # No source and a value above 0: unconfirmed legacy, the source kept as it was.
    empty, copied = item('empty_source'), item('craniometry_typed')
    assert empty.tissue_source == '' and empty.legacy_default_depth
    assert copied.label == 'Glabella' and copied.tissue_source == 'unspecified' and copied.legacy_default_depth
    # The craniometry copy's placeholder (0.0 mm, 'unspecified') is not entered and not legacy.
    placeholder = item('craniometry_placeholder')
    assert placeholder.label == 'Nasospinale' and not placeholder.is_property_set('wf_depth')
    assert adapter.legacy_depth(placeholder) is None and not placeholder.legacy_default_depth
    assert placeholder.tissue_depth_mm == 0. and placeholder.tissue_source == 'unspecified'
    assert placeholder.label not in fit
    assert adapter.marker_status(placeholder, adapter.marker_state(scene, placeholder)) == 'Depth not entered'
    guided = item('guided')
    assert guided.wf_depth == 6.5 and guided.tissue_depth_mm == 6.5 and adapter.legacy_depth(guided) is None
    assert fit == {'Zygion_Right', 'Ectoconchion_Right'}, fit
    # The reviewed case: every placed marker had an entered depth; all of them stay in the fit.
    reviewed = bpy.data.scenes[REVIEWED_SCENE]
    sites = {catalog.canonical_label(label) for label in roles['reviewed_sites']}
    assert _fit_labels(addon, reviewed) == sites
    assert not any(adapter.legacy_depth(m) is not None for m in reviewed.gnm_markers)
    ran.append(('b1', tag))


def check_receipts(addon, manifest, tag):
    """A correspondence review valid in the old file is valid under the catalog ID; a stale one stays stale."""
    catalog, mapping = addon._core_module('catalog'), addon._core_module('mapping')
    sha = addon._VERTEX_DATA.OFFICIAL_V3_SHA256
    roles = manifest['roles']
    for name in (B1_SCENE, REVIEWED_SCENE):
        markers = bpy.data.scenes[name].gnm_markers
        for old, row in _rows(manifest, name).items():
            item = markers[catalog.canonical_label(old)]
            if row['mapping_reviewed']:
                assert item.mapping_reviewed, (name, old)
                assert item.mapping_receipt == mapping.correspondence_key(item.label, row['vertex'], sha), (name, old)
            else:
                assert not item.mapping_reviewed and item.mapping_receipt == row['mapping_receipt'], (name, old)
    b1 = _rows(manifest, B1_SCENE)
    assert all(b1[label]['mapping_reviewed'] for label in roles['receipts'])
    assert b1[roles['stale_receipt']]['mapping_receipt'] and not b1[roles['stale_receipt']]['mapping_reviewed']
    assert all(row['mapping_reviewed'] for row in manifest['scenes'][REVIEWED_SCENE]['markers'])
    ran.append(('receipts', tag))


def check_review(addon, manifest, tag):
    """The diagnostic current in the old file stays current, with acceptance, second review and export."""
    adapter = addon._core_module('blender_workflow')
    workflow, catalog = adapter.workflow, addon._core_module('catalog')
    old = manifest['scenes'][REVIEWED_SCENE]['review']
    assert old['diagnostic_current'] and old['accepted'] and old['second_reviewed'] and old['exported'], old
    scene = bpy.data.scenes[REVIEWED_SCENE]
    previous = bpy.context.window.scene
    bpy.context.window.scene = scene
    try:
        w = scene.workflow
        diag = json.loads(w.diagnostic)
        state = adapter.snapshot(scene, verify_placements=True)
        assert diag['inputs'] == workflow.input_digest(state)
        issues = workflow.evaluate(state)[6]
        assert STALE not in [issue.message for issue in issues], [issue.message for issue in issues]
        assert all(issue.warning for issue in issues), [issue.message for issue in issues]
        assert w.accepted_report == workflow.digest(diag) == w.export_key
        assert w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement])
        assert sorted(diag['markers']) == sorted(catalog.canonical_label(label) for label in old['marker_keys'])
        # The reviewed case is still ready through step 7, as it was when exported.
        workflow.require_ready(state)
    finally:
        bpy.context.window.scene = previous
    ran.append(('review', tag))


def check_tissue_table(manifest, tag):
    assert manifest['scenes'][B1_SCENE]['tissue_table'] == 'legacy_hardcoded'
    assert manifest['scenes'][REVIEWED_SCENE]['tissue_table'] == 'var2026_table2'
    for name in (B1_SCENE, REVIEWED_SCENE):
        assert bpy.data.scenes[name].gnm_settings.tissue_table == 'NONE', name
    ran.append(('tissue_table', tag))


def check_stamp(addon, tag):
    migration, catalog = addon._core_module('blender_catalog_migration'), addon._core_module('catalog')
    for name in (B1_SCENE, REVIEWED_SCENE):
        assert bpy.data.scenes[name].get(migration.STAMP) == catalog.REVISION, name
    ran.append(('stamp', tag))


def check_open(addon, manifest, calls, tag):
    check_counts(addon, manifest, calls, tag)
    check_labels(addon, manifest, tag)
    check_values(addon, manifest, tag)
    check_b1(addon, manifest, tag)
    check_receipts(addon, manifest, tag)
    check_review(addon, manifest, tag)
    check_tissue_table(manifest, tag)
    check_stamp(addon, tag)


def fingerprint(scene):
    _evaluate(scene)
    w = scene.workflow
    rows = [(m.label, m.name, round(m.tissue_depth_mm, 6), m.tissue_source, m.is_property_set('tissue_depth_mm'),
             m.is_property_set('tissue_source'), m.wf_depth if m.is_property_set('wf_depth') else None,
             m.legacy_default_depth, m.mapping_receipt, m.gnm_vertex_override, m.use_for_fit,
             tuple(getattr(m, attr).name if getattr(m, attr) else None for attr, _ in OBJECT_PREFIXES),
             _location(m.bone_empty), _location(m.target_empty)) for m in scene.gnm_markers]
    return dict(stamp=scene.get('gnm_landmark_catalog'), tissue_table=scene.gnm_settings.tissue_table, rows=rows,
                workflow=(w.diagnostic, w.accepted_report, w.reviewed_inputs, w.export_key, w.verified_vertices),
                objects=sorted(obj.name for obj in scene.objects))


def check_reopen(addon, calls, directory):
    """A migrated, saved file opens unchanged: the handler finds nothing left to do."""
    migration = addon._core_module('blender_catalog_migration')
    before = {name: fingerprint(bpy.data.scenes[name]) for name in (B1_SCENE, REVIEWED_SCENE)}
    path = Path(directory)/'legacy_case_migrated.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    calls.clear()
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert sorted(name for name, _ in calls) == [B1_SCENE, REVIEWED_SCENE], calls
    assert not any(any(counts.values()) for _, counts in calls), calls
    for name in (B1_SCENE, REVIEWED_SCENE):
        assert fingerprint(bpy.data.scenes[name]) == before[name], name
        assert not any(migration.migrate_scene(bpy.data.scenes[name]).values()), name
        assert fingerprint(bpy.data.scenes[name]) == before[name], name
    ran.append(('reopen', 'migrated'))


def check_confirm_all(addon, manifest):
    """'Confirm all legacy values' keeps every legacy value and source and brings them into the fit."""
    adapter = addon._core_module('blender_workflow')
    catalog = addon._core_module('catalog')
    scene = bpy.data.scenes[B1_SCENE]
    bpy.context.window.scene = scene
    _evaluate(scene)
    legacy = {m.label: (m.tissue_depth_mm, m.tissue_source, _location(m.target_empty))
              for m in scene.gnm_markers if adapter.legacy_depth(m) is not None}
    assert len(legacy) == 7, legacy
    assert bpy.ops.gnm.confirm_all_legacy_depths() == {'FINISHED'}
    bpy.context.view_layer.update()
    for label, (depth, source, target) in legacy.items():
        item = scene.gnm_markers[label]
        assert item.is_property_set('wf_depth') and abs(item.wf_depth - depth) < 1e-6, label
        assert item.tissue_depth_mm == depth and item.tissue_source == source, label
        assert adapter.legacy_depth(item) is None and _location(item.target_empty) == target, label
    placed = {catalog.canonical_label(row['label']) for row in manifest['scenes'][B1_SCENE]['markers'] if row['placed']}
    placeholder = catalog.canonical_label(manifest['roles']['craniometry_placeholder'])
    assert _fit_labels(addon, scene) == placed - {placeholder}, _fit_labels(addon, scene)
    assert not any(adapter.legacy_depth(m) is not None for m in scene.gnm_markers)
    ran.append(('confirm_all', B1_SCENE))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    blend = Path(argv[0] if argv else os.environ.get('GNM_LEGACY_SCENE', ''))
    if not blend.is_file():
        raise SystemExit('usage: ... --python tools/blender_legacy_scene_checks.py -- <legacy_case.blend> [<add-on ZIP>]'
                         ' (or set GNM_LEGACY_SCENE)')
    blend = blend.resolve()
    manifest = json.loads((blend.parent/'legacy_case.json').read_text(encoding='utf8'))
    assert manifest['addon_version'] == '21.0.10', manifest['addon_version']
    if len(argv) > 1:
        archive = Path(argv[1]).resolve()
    else:
        sys.path.insert(0, str(ROOT/'tools'))
        from build_addon import default_archive
        archive = default_archive()
    extracted = tempfile.TemporaryDirectory()
    with ZipFile(archive) as bundle:
        bundle.extractall(extracted.name)
    sys.path.insert(0, extracted.name)
    addon = importlib.import_module('gnm_cranio')
    addon.register()
    migration = addon._core_module('blender_catalog_migration')
    original, calls = migration.migrate_scene, []

    def recording(scene):
        counts = original(scene)
        calls.append((scene.name, dict(counts)))
        return counts
    migration.migrate_scene = recording
    try:
        with tempfile.TemporaryDirectory() as directory:
            for name, active in manifest['files'].items():
                calls.clear()
                bpy.ops.wm.open_mainfile(filepath=str(blend.parent/name))
                assert bpy.context.scene.name == active, (name, bpy.context.scene.name)
                check_open(addon, manifest, calls, name)
                if name == blend.name:
                    check_reopen(addon, calls, directory)
                    check_confirm_all(addon, manifest)
                print(f'BLENDER_LEGACY_SCENE_FILE_PASS: {name} (active scene {active!r})')
    finally:
        migration.migrate_scene = original
        addon.unregister()
        extracted.cleanup()
    expected = {(check, name) for check in CHECKS for name in manifest['files']}
    expected |= {('reopen', 'migrated'), ('confirm_all', B1_SCENE)}
    assert set(ran) == expected and len(ran) == len(expected), sorted(set(expected) ^ set(ran))
    print(f'BLENDER_LEGACY_SCENE_PASS: {len(ran)} checks on a case saved by add-on {manifest["addon_version"]} '
          f'in Blender {manifest["blender"]}')


if __name__ == '__main__':
    main()
