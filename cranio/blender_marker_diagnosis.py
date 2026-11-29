"""Blender side of the marker diagnosis: why each flagged marker misfits, with reviewable proposals.

Diagnose runs on the face Finalize would store (cranio.preview.fit_snapshot, live=False), so its
rows are those of the CLI's --marker-diagnosis on the exported package. Apply sets only the
marker's vertex override and leaves the correspondence unreviewed: the operator still reviews it.
"""
import json
from pathlib import Path
import textwrap

import bpy
from bpy.props import IntProperty, PointerProperty, StringProperty
from bpy.types import Operator, PropertyGroup

_api = None


def _core(name):
    return _api._core_module(name)


class GNMMarkerDiagnosisSettings(PropertyGroup):
    rows_json: StringProperty(default='', options={'SKIP_SAVE'})
    status: StringProperty(default='', options={'SKIP_SAVE'})


def run(context):
    """The diagnosis report for the current scene (flagged markers of the Finalize face)."""
    scene = context.scene
    live = _api._LIVE
    if live.model is None or live.case_token != _api._case_token(scene):
        raise ValueError('Load the GNM model for this case first')
    snap = _api._build_snapshot(scene)
    settings = _api._fit_settings(scene.gnm_live)
    prior_path = _api._prior_path(scene)
    prior = None if prior_path is None else _core('prior').load_prior(Path(prior_path), live.model.identity_dim)
    preview = _core('preview')
    solution, follow, _ = preview.fit_snapshot(live.model, snap, settings, prior, live=False)
    flagged = set(solution.flagged)
    if follow is not None:
        flagged |= set(_core('skull_follow.run').flagged_after(follow.report))
    eyes = _core('eye_observations').EYE_LABELS
    observations = preview.observations_from_snapshot(snap)[0] + list(snap.get('feature_observations', ()))
    report = _core('marker_diagnosis').diagnose(live.model, solution.vertices, observations, solution.markers,
                                                sorted(flagged - set(eyes)))
    for row in report['rows']:
        item = _api._marker_item(scene, row['label'])
        row['mapping_source'] = ('operator-selected' if item is not None and item.gnm_vertex_override >= 0
                                 else 'catalog or reviewed map')
    state = scene.gnm_marker_diagnosis
    state.rows_json = json.dumps(_core('skull_follow.run').json_safe(report))
    c = report['counts']
    state.status = (f"{len(report['rows'])} flagged: {c['tangential']} tangential, {c['normal']} normal, "
                    f"{c['mixed']} mixed; {report['proposals']} proposals")
    name = f'GNM_Marker_Diagnosis_{scene.gnm_settings.case_id or "case"}'
    text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    text.clear()
    text.write('\n'.join(_core('marker_diagnosis').text_lines(report)))
    return report


class GNM_OT_diagnose_markers(Operator):
    bl_idname = 'gnm.diagnose_markers'
    bl_label = 'Diagnose Flagged Markers'
    bl_description = ('Split the misfit of every flagged marker into its normal and tangential parts and propose '
                      'a vertex for a tangential one; nothing is changed')

    def execute(self, context):
        try:
            report = run(context)
            self.report({'INFO'}, context.scene.gnm_marker_diagnosis.status)
            return {'FINISHED'} if report is not None else {'CANCELLED'}
        except (OSError, ValueError) as exc:
            context.scene.gnm_marker_diagnosis.status = f'Diagnosis failed: {exc}'
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class GNM_OT_apply_marker_proposal(Operator):
    bl_idname = 'gnm.apply_marker_proposal'
    bl_label = 'Apply Proposed Vertex'
    bl_description = 'Set this marker\'s vertex override to the proposed vertex; the correspondence stays unreviewed'
    bl_options = {'REGISTER', 'UNDO'}

    label: StringProperty()
    vertex: IntProperty(default=-1, min=-1)

    def execute(self, context):
        scene = context.scene
        item = _api._marker_item(scene, self.label)
        if item is None or self.vertex < 0:
            self.report({'ERROR'}, f'No marker {self.label!r} or no proposal')
            return {'CANCELLED'}
        item.gnm_vertex_override = self.vertex
        item.mapping_reviewed = False
        state = scene.gnm_marker_diagnosis
        if state.rows_json:
            report = json.loads(state.rows_json)
            for row in report['rows']:
                if row['label'] == self.label:
                    row['applied_vertex'] = self.vertex
            state.rows_json = json.dumps(report)
        _api._refresh_ghosts(scene)
        _api._request_refit(scene)
        self.report({'INFO'}, f'{self.label}: vertex override #{self.vertex}; review the correspondence')
        return {'FINISHED'}


def draw(layout, context):
    """The diagnosis box of the live section: button, summary and one row per flagged marker."""
    state = getattr(context.scene, 'gnm_marker_diagnosis', None)
    if state is None:
        return
    box = layout.box()
    box.operator('gnm.diagnose_markers', icon='VIEWZOOM')
    for part in textwrap.wrap(state.status, width=60):
        box.label(text=part)
    if not state.rows_json:
        return
    for row in json.loads(state.rows_json)['rows']:
        normal = 'n/a' if row['normal_mm'] is None else f"{row['normal_mm']:+.1f}"
        tangent = 'n/a' if row['tangent_mm'] is None else f"{row['tangent_mm']:.1f}"
        line = box.row(align=True)
        line.label(text=f"{row['label']}: z {row['z']:.1f} | n {normal} t {tangent} mm | {row['dominant']}")
        proposal = row.get('proposal')
        if row.get('applied_vertex') is not None:
            line.label(text=f"applied #{row['applied_vertex']} - review it", icon='CHECKMARK')
        elif proposal is not None:
            op = line.operator('gnm.apply_marker_proposal', text=(
                f"#{proposal['vertex']} ({proposal['current_target_distance_mm']:.1f}->"
                f"{proposal['target_distance_mm']:.1f} mm)"))
            op.label, op.vertex = row['label'], proposal['vertex']


CLASSES = (GNMMarkerDiagnosisSettings, GNM_OT_diagnose_markers, GNM_OT_apply_marker_proposal)


def register(addon):
    global _api
    _api = addon
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.gnm_marker_diagnosis = PointerProperty(type=GNMMarkerDiagnosisSettings)


def unregister():
    if hasattr(bpy.types.Scene, 'gnm_marker_diagnosis'):
        del bpy.types.Scene.gnm_marker_diagnosis
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
