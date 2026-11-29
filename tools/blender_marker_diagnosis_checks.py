"""Marker diagnosis in the real add-on: a slid marker is diagnosed tangential with a proposal, the CLI on
the exported package agrees, and Apply sets only an unreviewed vertex override that lowers its misfit."""
import json
import os
from pathlib import Path
import subprocess

import bpy
import numpy as np

from blender_skull_follow_checks import _skull_case

SLID = 'Glabella'
SLIDE_MM = 12.0


def run_marker_diagnosis_checks(addon, directory):
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        print('MARKER DIAGNOSIS NOT TESTED: set GNM_MODEL_PATH')
        return
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Marker diagnosis checks')
    bpy.context.window.scene = scene
    module = addon._core_module('blender_marker_diagnosis')
    try:
        model = _skull_case(addon, scene, path)
        scene.gnm_skull_follow.enabled = False
        item = addon._marker_item(scene, SLID)
        for empty in (item.target_empty, item.bone_empty):      # slide along the surface, depth unchanged
            empty.location.x += SLIDE_MM
        bpy.context.view_layer.update()
        assert bpy.ops.gnm.diagnose_markers() == {'FINISHED'}, scene.gnm_marker_diagnosis.status
        report = json.loads(scene.gnm_marker_diagnosis.rows_json)
        rows = {r['label']: r for r in report['rows']}
        assert SLID in rows and rows[SLID]['dominant'] == 'tangential', rows.get(SLID)
        proposal = rows[SLID]['proposal']
        assert proposal is not None and proposal['target_distance_mm'] < proposal['current_target_distance_mm']
        runtimes = 'external CLI NOT TESTED: set GNM_EXTERNAL_PYTHON'
        python = os.environ.get('GNM_EXTERNAL_PYTHON')
        if python:
            package = Path(directory) / 'diagnosis-package'
            package.mkdir()
            csv = package / 'markers.csv'
            addon._export_markers(scene, str(csv))
            process = subprocess.run(
                [python, str(Path(addon.__file__).with_name('gnm_reconstruct.py')), '--input', str(csv), '--npz', path,
                 '--output', str(package / 'out' / 'face.obj'), '--marker-diagnosis'], capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=600, **addon._core_module('external_python').process_options())
            assert process.returncode == 0, process.stdout + process.stderr
            cli = json.loads((package / 'out' / 'face_report.json').read_text(encoding='utf-8'))['marker_diagnosis']
            cli_rows = {r['label']: r for r in cli['rows']}
            assert sorted(cli_rows) == sorted(rows), (sorted(cli_rows), sorted(rows))
            assert all(cli_rows[k]['dominant'] == rows[k]['dominant'] for k in rows)
            assert cli_rows[SLID]['proposal']['vertex'] == proposal['vertex']
            runtimes = f'external CLI: same {len(rows)} rows, classes and proposal'
        before = rows[SLID]['residual_mm']
        assert bpy.ops.gnm.apply_marker_proposal(label=SLID, vertex=proposal['vertex']) == {'FINISHED'}
        assert item.gnm_vertex_override == proposal['vertex'] and not item.mapping_reviewed
        assert json.loads(scene.gnm_marker_diagnosis.rows_json)['rows'][list(rows).index(SLID)]['applied_vertex'] \
            == proposal['vertex']
        snap = addon._build_snapshot(scene)
        solution, _, _ = addon._core_module('preview').fit_snapshot(
            model, snap, addon._fit_settings(scene.gnm_live), live=False)
        after = next(m.residual_mm for m in solution.markers if m.label == SLID)
        assert after < before, (before, after)
        print(f'BLENDER_MARKER_DIAGNOSIS_PASS: {scene.gnm_marker_diagnosis.status}; {SLID} tangential, proposal '
              f"#{proposal['vertex']} applied as an unreviewed override, residual {before:.1f} -> {after:.1f} mm; "
              f'{runtimes}')
    finally:
        bpy.context.window.scene = previous
        addon._stop_live()
        addon._LIVE.__init__()
        owned = {o.data for o in scene.objects if o.type == 'MESH'}
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in owned:
            if mesh.name in bpy.data.meshes and not mesh.users:
                bpy.data.meshes.remove(mesh)
