"""Run in Blender 4.2+: blender --background --factory-startup --python-exit-code 1 --python tools/blender_smoke.py.

Tests the actual ZIP namespace, registration, tissue updates, v4 export and
cleanup. Set GNM_MODEL_PATH to also exercise model loading and marker export.
Set GNM_EXTERNAL_PYTHON to test the external fitting/import/cancellation path.
This is an engineering smoke check, not a visual/anatomical validation.
"""
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import zipfile

import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
from blender_hardening_checks import run_source_checks, run_map_checks
from blender_fragment_checks import run_fragment_checks, run_duplicate_checks
from blender_normal_checks import run_normal_checks
from blender_craniometry_checks import run_craniometry_checks
from blender_extended_reference_checks import run_extended_reference_checks
from blender_reference_frame_checks import run_reference_frame_checks
from blender_feature_checks import run_feature_checks
from blender_rule_checks import run_rule_checks
from blender_constructions_checks import run_constructions_checks
from blender_skull_follow_checks import run_skull_follow_checks
from blender_musculature_checks import run_musculature_checks, run_stage_capture_checks
from blender_marker_diagnosis_checks import run_marker_diagnosis_checks
from blender_sensitivity_checks import run_sensitivity_checks
from blender_articulation_checks import run_articulation_checks, run_articulation_undo
from blender_profile_checks import run_profile_options, run_profile_external
from blender_prior_audit_checks import run_prior_audit_checks
from blender_record_checks import run_record_checks
from blender_capture_checks import run_capture_checks
from blender_proposal_checks import run_proposal_checks
from blender_queue_checks import run_queue_checks
from blender_repeatability_checks import run_repeatability_checks
from blender_scenario_checks import run_scenario_checks
from blender_surface_origin_checks import run_surface_origin_checks
from blender_atlas_checks import run_atlas_checks
from blender_finalize_checks import run_finalize_checks
from blender_performance_checks import run_performance_checks
from blender_dental_checks import run_dental_pick, run_saved_dental
from blender_depth_checks import run_depth_checks, run_depth_undo_checks
from blender_tissue_checks import run_tissue_checks, run_tissue_undo_checks, run_offline_weighting_checks
from blender_context_checks import run_context_checks
from blender_uncertainty_checks import run_uncertainty_checks
from blender_direction_checks import run_direction_checks
from blender_postfit_checks import run_postfit_checks
from blender_catalog_checks import run_catalog_checks
from blender_solver_checks import run_solver_checks

from build_addon import default_archive

archive = default_archive()
with tempfile.TemporaryDirectory() as directory:
    with zipfile.ZipFile(archive) as z:
        z.extractall(directory)
    sys.path.insert(0, directory)
    addon = importlib.import_module('gnm_cranio')
    tissue = addon._core_module('tissue')
    empty, warnings = tissue.validate_table(tissue.empty_table('engineering_test'))
    assert empty['landmarks'] == {} and warnings
    print('BLENDER_TISSUE_SCHEMA_PASS')
    for table_id in ('legacy_hardcoded', 'var2026_table2'):
        try:
            tissue.load_table(table_id)
        except ValueError:
            pass  # No tissue table is bundled; only the user's own files load.
        else:
            raise AssertionError(f'Bundled table {table_id} still loads')
    print('BLENDER_TISSUE_DATA_PASS')
    registry = addon._core_module('rules').load_registry()
    assert len(registry.document['rules']) == 10
    # The four construction rules have a code-owned implementation; the six stubs have none.
    executable = {'eyes_guyomarch_2012', 'nose_rynn_2010', 'nose_tedeschi_oliveira_2016',
                  'nose_gerasimov_ullrich_stephan_2011'}
    assert all(row['status'] == 'needs_verification' for row in registry.document['rules'])
    assert all(row['implementation_id'] is None for row in registry.document['rules']
               if row['id'] not in executable)
    assert registry.warnings and registry.record()['execution'] == 'gated_rules'
    print('BLENDER_RULE_REGISTRY_PASS')
    availability = addon._core_module('rules.engine').readiness(registry)
    statuses = {r['id']: r['execution_status'] for r in availability['rules']}
    assert list(statuses.values()).count('not_configured') == 5
    assert statuses['ears_guyomarch_stephan_2012'] == 'unused'
    assert {key for key, value in statuses.items() if value == 'available'} == executable
    assert all(r['result']['prediction'] is None and r['result']['sd'] is None
               and r['result']['applicable'] is None for r in availability['rules'])
    print('BLENDER_RULE_CONTRACTS_PASS')
    comparison = addon._core_module('rules.comparison')
    contracts = addon._core_module('rules.contracts')
    mapping = comparison.empty_map()
    mapping.update(model_sha256='0'*64, vertex_count=3)
    measurements = comparison.measure_and_compare(
        [[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]], [[0, 1, 2]], [[0, 1, 2]], '0'*64, mapping)
    assert all(r['measurement_status'] == 'not_assessed' for r in measurements['features'].values())
    residual = comparison.compare_prediction(contracts.Prediction(5, 'mm'),
        contracts.RuleResult(contracts.Prediction(3, 'mm'), 2, True, ('Synthetic result',)))
    assert residual['standardized_residual'] == 1 and residual['light'] == 'not_assessed'
    print('BLENDER_RULE_COMPARISON_PASS')
    for _ in range(2):
        addon.register()
        assert hasattr(bpy.context.scene, 'gnm_markers')
        assert hasattr(bpy.context.scene, 'gnm_rule_checks')
        addon.unregister()
        assert not hasattr(bpy.types.Scene, 'gnm_markers')
        assert not hasattr(bpy.types.Scene, 'gnm_rule_checks')
    addon.register()
    try:
        run_fragment_checks(addon)
        run_source_checks(addon, directory)
        run_normal_checks(addon)
        run_craniometry_checks(addon, directory)
        run_extended_reference_checks(addon, directory)
        run_reference_frame_checks(addon, directory)
        run_feature_checks(addon, directory)
        run_rule_checks(addon, directory)
        run_constructions_checks(addon, directory)
        run_skull_follow_checks(addon, directory)
        run_musculature_checks(addon, directory)
        run_marker_diagnosis_checks(addon, directory)
        run_profile_options(addon, directory)
        run_articulation_checks(addon, directory)
        run_sensitivity_checks(addon, directory)
        run_performance_checks(addon)
        run_depth_checks(addon)
        run_tissue_checks(addon)
        run_context_checks(addon)
        run_uncertainty_checks(addon)
        run_catalog_checks(addon, directory)
        scene = bpy.context.scene
        scene.unit_settings.system = 'METRIC'
        scene.unit_settings.scale_length = .001
        adapter = addon._core_module('blender_workflow')
        assert not hasattr(scene.gnm_settings, 'marker_set')
        assert bpy.ops.gnm.init_markers() == {'FINISHED'}
        assert len(scene.gnm_markers) == 80
        assert not any(m.is_property_set('wf_depth') or m.tissue_depth_mm or m.tissue_source
                       for m in scene.gnm_markers)
        item = scene.gnm_markers[0]
        for attr, position in [('bone_empty', (0, 0, 0)), ('target_empty', (0, 0, 6))]:
            obj = bpy.data.objects.new(attr, None)
            scene.collection.objects.link(obj)
            obj.location = position
            setattr(item, attr, obj)
        bpy.context.view_layer.update()
        adapter.set_entered_depth(item, 8)
        bpy.context.view_layer.update()
        assert abs(item.target_empty.matrix_world.translation.z - 8) < 1e-5
        item.gnm_vertex_override = 12310
        bone_name = item.bone_empty.name
        assert bpy.ops.gnm.init_markers() == {'FINISHED'}
        assert len(scene.gnm_markers) == 80
        item = scene.gnm_markers[0]
        assert item.bone_empty.name == bone_name and item.tissue_depth_mm == 8 and item.wf_depth == 8
        assert item.gnm_vertex_override == 12310
        if os.environ.get('GNM_MODEL_PATH'):
            scene.gnm_live.npz_path = os.environ['GNM_MODEL_PATH']
            model = addon._load_gnm_model(scene.gnm_live.npz_path)
            assert model.vertex_count == 17821
            addon._ensure_cranio(scene.gnm_live.npz_path)
            run_map_checks(addon, scene, model, directory)
            run_solver_checks(addon, directory)
            item.gnm_vertex_override = 12310
            path = Path(directory) / 'test.csv'
            addon._export_markers(scene, str(path))
            backend = addon._core_module('backend').GNMBackend(scene.gnm_live.npz_path)
            targets, _, meta = addon._core_module('io_csv').read_marker_csv(path, backend.index_to_label,
                                                                          backend.landmark_vertex_map)
            assert targets[0].vertex == 12310
            assert meta['bone_positions_mm']['Nasion'] == [0, 0, 0]
            original_csv = path.read_bytes()
            other = scene.gnm_markers[1]
            original_label = other.label
            try:
                other.label = item.label
                try:
                    addon._export_markers(scene, str(path))
                except ValueError as exc:
                    assert 'duplicate label' in str(exc)
                else:
                    raise AssertionError('duplicate export must fail')
                assert path.read_bytes() == original_csv
                assert not list(path.parent.glob(path.name+'.*.tmp'))
            finally:
                other.label = original_label
            assert bpy.ops.gnm.session_report() == {'FINISHED'}
            session_report = bpy.data.texts['GNM_Session_Report'].as_string()
            assert 'GNM table' not in session_report
            assert repr(item.tissue_source) in session_report
            assert 'operator-recorded; not independently verified' in session_report
            print('BLENDER_ATOMIC_MARKER_EXPORT_PASS')
            assert 'apply_paper_tissues' not in dir(bpy.ops.gnm)
            if os.environ.get('GNM_EXTERNAL_PYTHON'):
                # Synthetic mean targets test software plumbing, not anatomy.
                synthetic_depth = 5.
                for marker in scene.gnm_markers:
                    marker.gnm_vertex_override = -1
                    marker.mapping_reviewed = True
                    marker.bone_status = 'observed'
                    target = model.mu[addon._resolve_vertex(marker)]
                    bone = target.copy()
                    bone[2] -= synthetic_depth
                    for attr, position in [('bone_empty', bone), ('target_empty', target)]:
                        obj = getattr(marker, attr)
                        if obj is None:
                            obj = bpy.data.objects.new(marker.label + attr, None)
                            scene.collection.objects.link(obj)
                            setattr(marker, attr, obj)
                        obj.location = position.tolist()
                    marker.tissue_source = 'synthetic model mean; software test only'
                bpy.context.view_layer.update()
                # Only entered depths reach the fit.
                assert addon._build_snapshot(scene)['labels'] == ['Nasion']
                for marker in scene.gnm_markers:
                    adapter.set_entered_depth(marker, synthetic_depth)
                bpy.context.view_layer.update()
                scene.gnm_settings.mandible_aligned = True
                run_duplicate_checks(addon, scene, model)
                assert bpy.ops.gnm.load_live_model() == {'FINISHED'}
                # No sigma is assumed: every marker is skipped until the case declares one.
                result = addon._compute_fit(addon._build_snapshot(scene))
                assert result['status'] == 'error' and len(result['skipped']) == 80
                assert bpy.ops.gnm.declare_sigma(sigma_n_mm=1., sigma_t_mm=1.) == {'FINISHED'}
                result = addon._compute_fit(addon._build_snapshot(scene))
                assert result['rms'] < .001 and result['solver']['converged'] and not result['skipped']
                addon._start_live(scene)
                addon._live_timer_tick()
                assert scene.gnm_live.n_fitted == 80 and scene.gnm_live.rms_mm < .001
                assert scene.gnm_live.identity_subspace == 'all'
                scene.gnm_live.identity_subspace = 'head'
                addon._LIVE.refit_requested_at = time.monotonic()-2
                addon._live_timer_tick()
                assert addon._LIVE.cfg['identity_subspace'] == 'head'
                assert len(addon._LIVE.last_c) == 253
                assert not addon._LIVE.last_c[170:].any()
                fitted = scene.objects[addon._case_name(addon.GNM_MESH_NAME)]
                stamp = json.loads(fitted['gnm_fit_state'])
                assert stamp['diagnostics']['identity_subspace'] == 'head'
                assert stamp['diagnostics']['method'] == 'gnm-joint-1'
                assert not any(stamp['identity_coefficients'][170:])
                print('BLENDER_HEAD_ONLY_LIVE_PASS')
                addon._stop_live()
                addon._LIVE.geometry_epoch += 1
                previous_status = scene.gnm_live.status_text
                addon._apply_result(scene, dict(result, rms=999))
                assert scene.gnm_live.status_text == previous_status
                print('BLENDER_SHARED_FIT_TIMER_STALE_RESULT_PASS')
                settings = scene.gnm_settings
                settings.case_directory = str(Path(directory) / 'caz sintetic șță')
                # The formerly accepted .py selection must fail before a case
                # directory/process is created, with a useful Windows remedy.
                settings.python_executable = str(root / 'gnm_reconstruct.py')
                try:
                    assert bpy.ops.gnm.run_offline() == {'CANCELLED'}
                except RuntimeError as exc:
                    assert 'not a Python executable' in str(exc)
                assert addon._OFFLINE['process'] is None
                assert not Path(settings.case_directory).exists()
                assert 'Scripts/python.exe' in settings.offline_status
                print('BLENDER_BAD_INTERPRETER_PREVENTED')
                settings.python_executable = os.environ['GNM_EXTERNAL_PYTHON']
                assert bpy.ops.gnm.check_python() == {'FINISHED'}
                assert 'numpy/scipy/trimesh OK' in settings.python_status
                for marker in scene.gnm_markers:
                    if marker.label == 'Vertex':
                        marker.use_for_fit = False
                assert len(addon._build_snapshot(scene)['labels']) == 79
                assert bpy.ops.gnm.run_offline() == {'FINISHED'}
                assert bpy.app.timers.is_registered(addon._offline_poll)
                folder = Path(addon._OFFLINE['folder'])
                deadline = time.monotonic() + 180
                while addon._OFFLINE['process'] is not None and time.monotonic() < deadline:
                    addon._offline_poll()
                    time.sleep(.05)
                if not settings.offline_status.startswith('Completed;'):
                    print((folder / 'run.log').read_text(encoding='utf-8'))
                    raise AssertionError(settings.offline_status)
                assert 'QC:' in settings.offline_status and 'bone clearance not assessed' in settings.offline_status
                report = json.loads((folder / 'face_report.json').read_text(encoding='utf-8'))
                assert report['config']['identity_subspace'] == 'head'
                assert not any(report['identity_coefficients'][170:])
                assert report['marker_metadata']['requested_identity_subspace'] == 'head'
                print('BLENDER_HEAD_ONLY_EXTERNAL_PASS')
                assert report['metrics']['final_fit']['rmse_mm'] < .01
                assert len(report['landmarks']) == 79
                # The fixed prior multiplier replaces lambda; the CSV v4 carries the declared sigma.
                assert report['lambda'] == 1. and report['config']['prior_strength'] == 1.
                assert report['solver']['revision'] == 'gnm-joint-1'
                assert not report['marker_metadata']['marker_records']['Vertex']['use_for_fit']
                imported = [obj for obj in scene.objects if obj.get('gnm_report') == str(folder / 'face_report.json')]
                assert len(imported) == 1 and len(imported[0].data.vertices) == model.vertex_count
                # Direct polling in this headless script does not unregister a
                # timer returning None, unlike Blender's event loop.
                if bpy.app.timers.is_registered(addon._offline_poll):
                    bpy.app.timers.unregister(addon._offline_poll)
                run_saved_dental(scene, directory, folder)
                run_record_checks(addon, scene, directory, folder, imported[0])
                run_capture_checks(addon, scene, directory, folder, imported[0])
                run_stage_capture_checks(addon, scene, directory, folder)
                run_offline_weighting_checks(addon, scene, directory, folder, report)
                run_profile_external(addon, scene, model, directory, report)
                run_prior_audit_checks(addon, scene, model, directory)
                assert bpy.ops.gnm.run_offline() == {'FINISHED'}
                process = addon._OFFLINE['process']
                assert bpy.ops.gnm.cancel_offline() == {'FINISHED'}
                assert process.poll() is not None
                assert not bpy.app.timers.is_registered(addon._offline_poll)
                print('BLENDER_EXTERNAL_FIT_IMPORT_CANCEL_PASS')
            else:
                print('EXTERNAL FIT NOT TESTED: set GNM_EXTERNAL_PYTHON')
        else:
            print('MODEL LOAD/EXPORT NOT TESTED: set GNM_MODEL_PATH')
        if os.environ.get('GNM_MODEL_PATH'):
            run_postfit_checks(addon)
        run_articulation_undo(addon)
        run_depth_undo_checks(addon)
        run_tissue_undo_checks(addon)
        run_direction_checks(addon)
        run_atlas_checks(addon)
        run_proposal_checks(addon)
        run_queue_checks(addon)
        run_repeatability_checks(addon)
        run_scenario_checks(addon)
        run_dental_pick(addon)
        run_surface_origin_checks(addon)
        if os.environ.get('GNM_MODEL_PATH') and os.environ.get('GNM_EXTERNAL_PYTHON'):
            run_finalize_checks(addon, directory)
    finally:
        addon.unregister()
    assert not bpy.app.timers.is_registered(addon._offline_poll)
    assert not bpy.app.timers.is_registered(addon._live_timer_tick)
    assert not bpy.app.timers.is_registered(addon._core_module('blender_record').poll_job)
print('BLENDER_SMOKE_PASS')
