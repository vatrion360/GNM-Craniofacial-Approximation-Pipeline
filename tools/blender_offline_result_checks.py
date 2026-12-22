"""Blender checks of the offline result in the panel: real RNA and external runs, synthetic values only.

Called by tools/blender_smoke.py after its external fit, while the scene of that fit is current.
"""
import json
import time
from pathlib import Path

import bpy

from blender_layout_stub import RecordingLayout

CHANGED = 'Previous result · inputs changed'


def _drawn(addon, state=None):
    """The offline result as the panel draws it for the current scene, or for a given workflow state."""
    layout = RecordingLayout()
    addon._core_module('workflow_ui').offline_result(
        layout, bpy.context, state or addon._core_module('blender_workflow').snapshot(bpy.context.scene))
    return layout


def _stop_timer(addon):
    # Polling from a headless script does not unregister a timer that returned None.
    if bpy.app.timers.is_registered(addon._offline_poll):
        bpy.app.timers.unregister(addon._offline_poll)


def _run_offline(addon, scene):
    """One external fit to the end; its case folder."""
    assert bpy.ops.gnm.run_offline() == {'FINISHED'}
    folder, deadline = Path(addon._OFFLINE['folder']), time.monotonic() + 180
    while addon._OFFLINE['process'] is not None and time.monotonic() < deadline:
        addon._offline_poll()
        time.sleep(.05)
    _stop_timer(addon)
    assert scene.gnm_settings.offline_status.startswith('Completed;'), scene.gnm_settings.offline_status
    return folder


def check_fresh_result(addon, scene, folder):
    """The imported fit is drawn under its status and is not called outdated."""
    ui, state = addon._core_module('workflow_ui'), addon._core_module('blender_workflow').snapshot(scene)
    layout = _drawn(addon)
    assert layout.labels[0] == f'Offline fit {folder.name}', layout.labels
    criteria = json.loads((folder / 'face_report.json').read_text(encoding='utf-8'))['acceptance']
    names = {'pass': 'Pass', 'flag': 'Flagged', 'not_assessed': 'Not assessed'}
    for key in ('c1', 'c3', 'c4', 'c5', 'c6'):
        assert f"{key.upper()}   {names[criteria[key]['status']]}" in layout.labels, (key, layout.labels)
    assert 'Skin vertices in bone: not assessed' in layout.labels     # this run had no bone
    assert CHANGED not in layout.labels and 'The mandible seems open' not in layout.labels
    # Verifying the GNM head after the run changes no input of it.
    other = dict(state, donor_verified=not state['donor_verified'])
    assert CHANGED not in _drawn(addon, other).labels
    whole = RecordingLayout()
    ui.result(whole, bpy.context, state)
    status = next(n for n, text in enumerate(whole.labels) if text.startswith('Completed;'))
    assert status < whole.labels.index(f'Offline fit {folder.name}') < whole.labels.index('Offline statistical fit')


def check_changed_inputs(addon, scene):
    """A setting only the offline fit reads makes the result outdated; setting it back does not."""
    state = addon._core_module('blender_workflow').snapshot(scene)
    live, settings = scene.gnm_live, scene.gnm_settings
    for owner, name, value in ((live, 'prior_strength', live.prior_strength * 2),
                               (settings, 'offline_dense', not settings.offline_dense)):
        previous = getattr(owner, name)
        setattr(owner, name, value)
        try:
            assert CHANGED in _drawn(addon).labels, name
            # While a placement source is still being checked the panel claims nothing.
            row = dict(state['markers']['Nasion'], placement_issue='Checking placement source')
            checking = dict(state, markers=dict(state['markers'], Nasion=row))
            assert CHANGED not in _drawn(addon, checking).labels, name
        finally:
            setattr(owner, name, previous)
        assert CHANGED not in _drawn(addon).labels, name


def check_findings(addon, scene):
    """What the fit found, each with the button to the step that fixes it; nothing from an unreadable summary."""
    workflow, settings = addon._core_module('workflow'), scene.gnm_settings
    eye, kept = addon._core_module('eye_observations').EYE_LABEL['L'], settings.offline_summary
    fixes = [('GO', workflow.number('marker_checks'), 'Nasion'), ('GO', workflow.number('craniometry'), '')]
    summary = json.loads(kept)
    summary.update(jaw_open=[['Prosthion', 'Pogonion'], ['Prosthion', 'Infradentale']], skin_in_bone=1,
                   blocking_markers=['Nasion', eye], warnings=['First synthetic warning', 'Second synthetic warning'])
    summary['acceptance'].update(c1={'status': 'flag'}, flags=['C1 global fit 1.30 exceeds 1'])
    view = bpy.context.preferences.view
    language = view.language
    try:
        settings.offline_summary = json.dumps(summary)
        for view.language, texts, buttons in (
                ('en_US', ['The mandible seems open', 'C1   Flagged', 'Skin vertices in bone: 1', 'Other warnings (2)'],
                 ['Skull', 'Nasion · Reposition or exclude', eye + ' · Check the orbital points']),
                ('ro_RO', ['Mandibula pare deschisă', 'C1   Semnalat', 'Vertecși de piele în os: 1',
                           'Alte avertismente (2)'],
                 ['Skull', 'Nasion · Repoziționează sau exclude',
                  eye + ' · Verifică punctele orbitale'])):
            layout = _drawn(addon)
            for text in (*texts, 'C1 global fit 1.30 exceeds 1', 'First synthetic warning', 'Second synthetic warning'):
                assert text in layout.labels, (text, layout.labels)
            joined = ''.join(''.join(layout.labels).split())
            assert 'Prosthion–Pogonion·Prosthion–Infradentale' in joined, layout.labels
            assert [text for text, _ in layout.operators] == buttons, layout.operators
            assert [(button.action, button.step, button.label) for _, button in layout.operators] == [
                ('GO', workflow.number('skull'), ''), *fixes]
        for text in ('', '{', '[]', '{}', '{"schema": 2}'):
            settings.offline_summary = text
            layout = _drawn(addon)
            assert not layout.labels and not layout.operators, (text, layout.labels)
        # The diagnostics of the same step send the same findings to the same places.
        view.language = 'en_US'
        diagnostic, layout = scene.workflow.diagnostic, RecordingLayout()
        scene.workflow.diagnostic = json.dumps(dict(
            inputs='', markers={}, solver_revision='gnm-joint-1',
            findings=[dict(label=label, message='Synthetic', blocking=True) for label in ('Nasion', eye)]))
        try:
            addon._core_module('workflow_ui').result(
                layout, bpy.context, addon._core_module('blender_workflow').snapshot(scene))
        finally:
            scene.workflow.diagnostic = diagnostic
        assert [(button.action, button.step, button.label) for text, button in layout.operators
                if text.startswith(('Nasion', eye))] == fixes, layout.operators
    finally:
        view.language = language
        settings.offline_summary = kept


def check_unread_age_file(addon, scene, directory):
    """The launch reads a chosen age file for the first time; its own result is not outdated by that."""
    adapter, age_context = addon._core_module('blender_workflow'), addon._core_module('age_context')
    settings, eyes = scene.gnm_settings, scene.gnm_eyes
    previous = settings.case_id, eyes.in_fit, eyes.sigma_ap_mm, eyes.sigma_frontal_mm, settings.age_context_path
    path = directory / 'offline-result-age.json'
    path.write_text(json.dumps({age_context.KEY: dict(
        age_context.empty_estimate(), range_years=[30, 35], method='Synthetic', source='Synthetic', reviewed=True)}),
        encoding='utf-8')
    folder = None
    try:
        settings.case_id = settings.case_id or 'offline-result-check'
        eyes.in_fit, eyes.sigma_ap_mm, eyes.sigma_frontal_mm = True, 2.3, 1.4
        settings.age_context_path = str(path)
        assert adapter.snapshot(scene)['skull']['eye_age_range_years'] is None
        folder = _run_offline(addon, scene)
        assert adapter.snapshot(scene)['skull']['eye_age_range_years'] == [30, 35]
        layout = _drawn(addon)
        assert layout.labels[0] == f'Offline fit {folder.name}' and CHANGED not in layout.labels, layout.labels
    finally:
        (settings.case_id, eyes.in_fit, eyes.sigma_ap_mm, eyes.sigma_frontal_mm, settings.age_context_path) = previous
        scene.pop(addon._core_module('blender_tissue').AGE_RECORD, None)
        for obj in [obj for obj in scene.objects if folder and obj.name.startswith('GNM_Offline_' + folder.name)]:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)


def check_launches(addon, scene):
    """A refused launch keeps the summary, a started one clears it, and cancelling does not bring it back."""
    adapter, settings = addon._core_module('blender_workflow'), scene.gnm_settings
    kept, python, inputs = settings.offline_summary, settings.python_executable, adapter.offline_inputs
    assert kept

    def fail(*args):
        raise ValueError('Synthetic fingerprint failure')
    settings.python_executable = str(Path(__file__).resolve().parents[1] / 'gnm_reconstruct.py')
    try:
        assert bpy.ops.gnm.run_offline() == {'CANCELLED'}
    except RuntimeError as exc:
        assert 'not a Python executable' in str(exc), exc
    finally:
        settings.python_executable = python
    assert addon._OFFLINE['process'] is None and settings.offline_summary == kept
    adapter.offline_inputs = fail                       # no fingerprint is no reason to refuse the fit
    try:
        assert bpy.ops.gnm.run_offline() == {'FINISHED'}
    finally:
        adapter.offline_inputs = inputs
    assert settings.offline_summary == '' and addon._OFFLINE['inputs'] == ''
    assert bpy.ops.gnm.cancel_offline() == {'FINISHED'}
    assert settings.offline_summary == '' and not _drawn(addon).labels
    # Without a fingerprint the imported result says nothing about its inputs.
    settings.offline_summary = json.dumps(dict(json.loads(kept), inputs=''))
    scene.gnm_live.prior_strength *= 2
    try:
        assert CHANGED not in _drawn(addon).labels and _drawn(addon).labels
    finally:
        scene.gnm_live.prior_strength /= 2
        settings.offline_summary = kept


def run_offline_result_checks(addon, scene, folder):
    """``folder``: the case folder of the external fit just imported in ``scene``."""
    assert bpy.context.scene == scene
    check_fresh_result(addon, scene, folder)
    check_changed_inputs(addon, scene)
    check_findings(addon, scene)
    check_unread_age_file(addon, scene, folder.parent.parent)
    check_launches(addon, scene)
    print('BLENDER_OFFLINE_RESULT_PASS')
