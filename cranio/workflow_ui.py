"""Blender sidebar for the workflow steps (order and keys: cranio.workflow.STEPS)."""
import textwrap
from collections import defaultdict

import bpy
from bpy.types import Panel, UIList
from mathutils import Vector

from . import blender_atlas, blender_constructions, blender_workflow as adapter, workflow, workflow_expert as expert
from .checks import pairs_text
from .eye_observations import EYE_LABELS
from .report import OFFLINE_SUMMARY_SCHEMA


def action(layout, text, name, *, step='case', label='', icon='NONE', depress=False):
    """A workflow button; ``step`` is a step key (or a position, for the numbered tabs)."""
    op = layout.operator('gnm.workflow_action', text=text, icon=icon, depress=depress)
    op.action, op.step, op.label = name, workflow.number(step) if isinstance(step, str) else step, label


def props(layout, owner, *names):
    for name in names:
        layout.prop(owner, name)


def section(layout, identifier, title):
    header, body = layout.panel(identifier, default_closed=True)
    header.label(text=title)
    return body


def lines(layout, text):
    for line in textwrap.wrap(text, width=46):
        layout.label(text=line)


def issue_text(layout, message, issues):
    """One message with the names and values of its issues, and a button when another step fixes it."""
    tr = bpy.app.translations.pgettext_iface
    text = tr(message)
    if text == message:         # a joined list of reasons: 'Enter depth, Enter tissue source'
        text = ', '.join(tr(part) for part in message.split(', '))
    lines(layout, text)
    for issue in issues:
        if issue.detail:
            lines(layout, issue.detail)
    step = next((issue.step for issue in issues if issue.step), '')
    if step:
        action(layout, workflow.STEPS[workflow.number(step) - 1].title, 'GO', step=step, icon='BACK')


def selected_description(layout, item, name):
    option = item.bl_rna.properties[name].enum_items[getattr(item, name)]
    if option.description:
        lines(layout, bpy.app.translations.pgettext_iface(option.description))


def table(layout, scene):
    layout.template_list('GNM_UL_workflow', '', scene, 'gnm_markers', scene, 'gnm_marker_active_index', rows=6)
    item = adapter.selected(scene)
    if item:
        layout.label(text=item.label, icon='EMPTY_AXIS')
    return item


class GNM_UL_workflow(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        scene = context.scene
        row = layout.row(align=True)
        row.label(text=item.label)
        if workflow.step_key(scene.workflow.step) == 'gnm_fit':
            status = 'Reviewed' if item.mapping_reviewed else 'Review correspondence'
        else:
            status = adapter.marker_status(item, adapter.marker_state(scene, item))
        row.label(text=status, icon='CHECKMARK' if status in ('Ready', 'Reviewed') else
                  'ERROR' if status == adapter.LEGACY_STATUS else 'DOT')


def donor_case(state):
    """A signed manual donor case, replayed by the frozen donor solver; its donor settings stay visible."""
    return state['method'] == workflow.DONOR_METHOD


def case(layout, context, state):
    s = context.scene
    for key, _ in workflow.CASE_FIELDS:
        layout.prop(s.gnm_settings if hasattr(s.gnm_settings, key) else s.workflow, key)
    props(layout, s.gnm_settings, 'cranial_modification', 'case_notes')


def skull(layout, context, state):
    scene = context.scene
    w = scene.workflow
    layout.operator('gnm.import_setup', text='Import skull')
    expert.bones(layout, context)
    props(layout, scene.unit_settings, 'system', 'scale_length')
    for which, name in (('A', 'length_a'), ('B', 'length_b')):
        row = layout.row(align=True)
        row.prop(w, name)
        row.operator('gnm.pick_length_point', text='', icon='EYEDROPPER').which = which
    props(layout, w, 'known_mm', 'tolerance_mm')
    if w.length_a and w.length_b:
        distance = (w.length_a.matrix_world.translation - w.length_b.matrix_world.translation).length
        layout.label(text=f'{distance:.2f} mm')
    layout.prop(w, 'laterality')
    layout.operator('gnm.recenter_on_plane')
    layout.operator('gnm.prepare_skull', text='Prepare bone samples for the nasal diagnostic')
    body = section(layout, 'gnm_fragments', 'Fragments and restoration')
    if body is not None:
        expert.restoration(body, context)


def definitions(layout, context, state):
    s = context.scene
    props(layout, s.gnm_live, 'npz_path', 'json_path')
    layout.operator('gnm.load_live_model')
    if s.workflow.topology_hash:
        layout.label(text='Topology SHA-256')
        lines(layout, s.workflow.topology_hash)
    item = table(layout, s)
    if item:
        vertex = adapter.addon._resolve_vertex(item)
        if vertex is not None:
            label = bpy.app.translations.pgettext_iface('Donor vertex')
            layout.label(text=f'{label}   {vertex}')
        layout.prop(item, 'mapping_reviewed')
        row = layout.row(align=True)
        row.operator('gnm.pick_gnm_vertex')
        row.operator('gnm.clear_gnm_override', text='', icon='X')
        blender_atlas.draw(layout, s)
    layout.operator('gnm.setup_dual_viewports', text='Set up dual viewports')
    body = section(layout, 'gnm_atlas_tools', 'Reviewed map export')
    if body is not None:
        body.operator('gnm.export_landmark_json')


def markers(layout, context, state):
    scene = context.scene
    placed = [p for p in scene.gnm_cranial_points if p.bone_empty and p.bone_empty.name in scene.objects]
    if placed:
        body = section(layout, 'gnm_cranial_step4', 'Placed points from Craniometry')
        if body is not None:
            cm = adapter.addon._core_module('blender_craniometry')
            body.operator('gnm.craniometry', text='Add missing counterpart markers').action = 'SYNC'
            for point in placed:
                label = cm.counterpart(point) or point.linked_marker
                if label and scene.gnm_markers.get(label) and scene.gnm_markers[label].bone_empty:
                    action(body, f'{point.code} · {label}', 'GO', step='markers', label=label)
                else:
                    title = label or bpy.app.translations.pgettext_iface('Bone distance point')
                    action(body, f'{point.code} · {title}', 'BONE_POINT', label=point.code)
    if donor_case(state):
        layout.prop(scene.workflow, 'exact_tips')
    # The 80 catalogue markers, unplaced; markers copied from Craniometry and entered values are kept.
    layout.operator('gnm.init_workflow_definitions', text='Add missing markers', icon='ADD')
    layout.operator('gnm.toggle_skull_overlay', depress=scene.gnm_live.overlay_skull)
    item = table(layout, scene)
    if not item:
        return
    if item.is_placed:
        coords = ', '.join(f'{v:.2f}' for v in item.bone_empty.matrix_world.translation)
        layout.label(text=f'XYZ (mm)   {coords}')
    layout.prop(item, 'wf_kind')
    selected_description(layout, item, 'wf_kind')
    props(layout, item, 'wf_constraint', 'bone_status')
    row = layout.row(align=True)
    row.operator('gnm.place_marker', text='Place marker')
    row.operator('gnm.next_unplaced', text='Next unplaced')
    row.operator('gnm.delete_marker', text='', icon='TRASH')
    props(layout, scene.gnm_settings, 'normal_mode', 'normal_radius_mm')
    row = layout.row(align=True)
    row.operator('gnm.marker_normal', text='Preview normal').action = 'PREVIEW'
    row.operator('gnm.marker_normal', text='Reorient').action = 'APPLY'
    row.operator('gnm.marker_normal', text='', icon='HIDE_ON').action = 'CLEAR'
    state = adapter.marker_state(scene, item)
    issue = state['placement_issue']
    if issue:
        lines(layout, bpy.app.translations.pgettext_iface(issue))
    action(layout, 'Review surface normal', 'NORMAL', icon='CHECKMARK',
           depress=state['normal_reviewed'])
    if item.is_placed:
        values = section(layout, 'gnm_step4_values', 'Values for this marker')
        if values is not None:
            marker_values(values, item)
            pair = adapter.addon._pair_label(item.label)
            if pair:
                action(values, bpy.app.translations.pgettext_iface('Copy values to partner') + ' · ' + pair, 'PAIR')
    lines(layout, scene.gnm_settings.normal_status)
    layout.prop(scene.gnm_live, 'show_ghosts')
    props(layout, scene.gnm_settings, 'marker_size_mm', 'peg_thickness_mm')
    body = section(layout, 'gnm_placement_tools', 'Placement proposals and repeatability')
    if body is not None:
        body.operator('gnm.import_marker_csv', icon='IMPORT')
        adapter.addon._core_module('blender_proposals').draw(body, scene)
        adapter.addon._core_module('blender_repeatability').draw(body, scene)
    marker_batch(layout, context)


def marker_values(layout, item):
    col = layout.column()
    col.use_property_split = True
    col.prop(item, 'wf_depth')
    legacy = adapter.legacy_depth(item)
    if legacy is not None:
        # B1: shown with its value, outside the fit until confirmed or edited.
        row = col.row(align=True)
        row.label(text=f"{bpy.app.translations.pgettext_iface('Legacy value, unconfirmed')}: {legacy:g} mm",
                  icon='ERROR')
        row.operator('gnm.confirm_legacy_depth')
    col.prop(item, 'wf_direction')
    if item.wf_direction == 'VECTOR':
        col.prop(item, 'wf_vector')
    props(col, item, 'wf_sigma_n', 'wf_sigma_t')
    tr = bpy.app.translations.pgettext_iface
    for text in SIGMA_GUIDE:
        lines(layout, tr(text))
    if item.wf_direction == 'VECTOR':
        lines(layout, bpy.app.translations.pgettext_iface(
            'The world vector sets the target direction. Both σ values use the bone surface as their reference.'))
    props(col, item, 'wf_source', 'wf_note')


# What normal and tangent sigma are and how to read them from a tissue-depth table (step Markers).
SIGMA_GUIDE = (
    'Normal σ: uncertainty of the depth along the bone normal. Tangent σ: uncertainty of where the point '
    'lies on the bone surface.',
    'From a tissue table: normal σ is the SD of the depth for the declared group. With only the 10th and '
    '90th percentiles, normal σ ≈ (p90 − p10) / 2.56, assuming a normal distribution.',
    'Tangent σ is how precisely the point can be located on the bone; it is larger for type II and III '
    'landmarks than for type I. NORMAL and MINIMUM markers do not need it.')


def marker_batch(layout, context):
    """Values for many markers at once: legacy confirmations, case-wide σ, CSV and tissue tables."""
    s = context.scene
    legacy = sum(adapter.legacy_depth(m) is not None for m in s.gnm_markers)
    if legacy:
        title = bpy.app.translations.pgettext_iface('Confirm all legacy values', 'Operator')
        layout.operator('gnm.confirm_all_legacy_depths', text=f'{title} ({legacy})', icon='CHECKMARK')
    # Fills only the sigma fields still empty on placed, included markers; the declaration travels with the CSV.
    layout.operator('gnm.declare_sigma', text='Declare σ for markers without σ', icon='MODIFIER')
    row = layout.row(align=True)
    row.operator('gnm.workflow_values', text='Export values CSV', icon='EXPORT').importing = False
    row.operator('gnm.workflow_values', text='Import values CSV', icon='IMPORT').importing = True
    body = section(layout, 'gnm_tissue_tables', 'Tissue tables and batch editing')
    if body is not None:
        body.template_list('GNM_UL_markers', 'expert', s, 'gnm_markers', s, 'gnm_marker_active_index')
        adapter.addon._core_module('blender_scenarios').draw(body, s)
        expert.tissue(body, context)


def target_components(layout, scene, item):
    state = adapter.marker_state(scene, item)
    if not state['included']:
        return
    if not state['normal_reviewed']:
        action(layout, 'Review surface normal', 'GO', step='markers', label=item.label)
        return
    normal = Vector(state['normal'])
    offset = Vector(state['target']) - Vector(state['bone'])
    along = offset.dot(normal)
    tangent = (offset - along * normal).length
    tr = bpy.app.translations.pgettext_iface
    layout.label(text=f"{tr('Bone to target · normal')}   {along:+.2f} mm")
    layout.label(text=f"{tr('Bone to target · tangent')}   {tangent:.2f} mm")


def review(layout, context, state):
    s = context.scene
    w = s.workflow
    item = table(layout, s)
    if item:
        props(layout, item, 'use_for_fit', 'wf_constraint', 'marker_notes')
        selected_description(layout, item, 'wf_constraint')
        if not item.use_for_fit:
            layout.prop(item, 'wf_exclusion')
        if item.is_placed:
            xyz = ', '.join(f'{v:.2f}' for v in item.target_empty.matrix_world.translation)
            layout.label(text=f"{bpy.app.translations.pgettext_iface('Target (mm)')}   {xyz}")
            target_components(layout, s, item)
            action(layout, 'Apply manual target', 'TARGET')
        pair = adapter.addon._pair_label(item.label)
        partner = s.gnm_markers.get(pair) if pair else None
        if partner:
            action(layout, partner.label, 'GO', step='marker_checks', label=partner.label)
            if item.is_placed and partner.is_placed:
                width = (partner.bone_empty.matrix_world.translation - item.bone_empty.matrix_world.translation).length
                layout.label(text=f'Pair separation   {width:.2f} mm')
                if all(m.is_property_set('wf_depth') for m in (item, partner)):
                    layout.label(text=f'Δ depth   {abs(partner.wf_depth - item.wf_depth):.2f} mm')
        props(layout, item, 'fit_weight', 'use_for_plane')
    body = section(layout, 'gnm_dental_checks', 'Dental consistency')
    if body is not None:
        props(body, s.gnm_record, 'report_path', 'artifacts_path')
        adapter.addon._core_module('blender_dental').draw(body, s.gnm_record)
    if donor_case(state):
        # Donor-only settings, kept in the state for the replay; a solver case does not use them.
        props(layout, w, 'exact_tips', 'protect', 'k_sigma', 'radius_mm', 'field_sigma_mm')
    layout.operator('gnm.audit_landmarks')
    layout.operator('gnm.asymmetry_report')


def preview_findings(layout, context, state):
    """Findings of the manual preview (a GNM fit): protected targets and reversed pairs."""
    w = context.scene.workflow
    if w.preview and w.preview_protection:
        import json
        preview = json.loads(w.preview_protection)
        if preview['markers'] and preview['inputs'] == workflow.input_digest(state):
            layout.label(text='Targets on protected vertices')
            for label, details in preview['markers'].items():
                icon = 'ERROR' if details['sigma_units'] > w.k_sigma or details.get('gap_mm', 0.) > 1e-4 else 'LOCKED'
                action(layout, f"{label}   {details['sigma_units']:.2f} σ", 'GO', step='marker_checks', label=label,
                       icon=icon)
    if w.preview and w.preview_pairs:
        import json
        for label, pair in json.loads(w.preview_pairs).items():
            if pair['reversed']:
                action(layout, label + ' · ' + bpy.app.translations.pgettext_iface('Review laterality'),
                       'GO', step='marker_checks', label=label, icon='ERROR')


def acceptance(layout, report):
    """C1 and C3-C6 of a solver report: status and the flag text, if any."""
    tr = bpy.app.translations.pgettext_iface
    criteria = report.get('acceptance')
    if not criteria:
        return
    statuses = {'pass': 'Pass', 'flag': 'Flagged', 'not_assessed': 'Not assessed'}
    for key in ('c1', 'c3', 'c4', 'c5', 'c6'):
        status = criteria[key]['status']
        layout.label(text=f"{key.upper()}   {tr(statuses[status])}", icon='ERROR' if status == 'flag' else 'NONE')
    for flag in criteria['flags']:
        lines(layout, flag)


def over_limit(layout, label, fix='Reposition or exclude'):
    """A marker over its limit, with a button to the step that fixes it. An eye has no marker to reposition:
    its orbital points and its sigmas are at the craniometry step."""
    eye = label in EYE_LABELS
    text = bpy.app.translations.pgettext_iface('Check the orbital points' if eye else fix)
    action(layout, f'{label} · {text}', 'GO', step='craniometry' if eye else 'marker_checks',
           label='' if eye else label, icon='ERROR')


def offline_result(layout, context, state):
    """The offline fit last imported into the scene, from the summary kept there; it reads no file."""
    import json
    try:
        summary = json.loads(context.scene.gnm_settings.offline_summary)
    except ValueError:
        return
    if not isinstance(summary, dict) or summary.get('schema') != OFFLINE_SUMMARY_SCHEMA:
        return
    tr = bpy.app.translations.pgettext_iface
    layout.label(text=f"{tr('Offline fit')} {summary['folder']}")
    checking = any(row['placement_issue'] == 'Checking placement source' for row in state['markers'].values())
    if summary['inputs'] and not checking and summary['inputs'] != adapter.offline_inputs(context.scene, state):
        layout.label(text='Previous result · inputs changed', icon='ERROR')
    if summary['jaw_open']:
        message = 'The mandible seems open'
        issue_text(layout, message, [workflow.Issue(message, step='skull', detail=pairs_text(summary['jaw_open']))])
    acceptance(layout, summary)
    for label in summary['blocking_markers']:
        over_limit(layout, label)
    count = summary['skin_in_bone']
    layout.label(text=f"{tr('Skin vertices in bone')}: {tr('not assessed') if count is None else count}")
    if summary['warnings']:
        others = section(layout, 'gnm_offline_warnings', f"{tr('Other warnings')} ({len(summary['warnings'])})")
        if others is not None:
            for text in summary['warnings']:
                lines(others, text)


def result(layout, context, state):
    s = context.scene
    w = s.workflow
    action(layout, 'Run diagnostics', 'DIAGNOSE', icon='PLAY')
    if w.diagnostic:
        import json
        report = json.loads(w.diagnostic)
        if report['inputs'] != workflow.input_digest(state):
            layout.label(text='Previous result · inputs changed', icon='ERROR')
        clearance = report.get('bone_clearance')
        acceptance(layout, report)
        tr = bpy.app.translations.pgettext_iface
        for distance in report.get('donor_distances', []) + report.get('chords', []):
            layout.label(text=f"{distance['name']} · {tr('Donor target')} {distance['target_mm']:.2f} mm")
            layout.label(text=f"{tr('Fitted length')} {distance['fitted_mm']:.2f} mm · Δ {distance['residual_mm']:+.2f} mm")
        if clearance:
            translate = bpy.app.translations.pgettext_iface
            scope = {'assessed': 'Assessed', 'partial': 'Partially assessed', 'not_assessed': 'Not assessed'}
            layout.label(text=f"{translate('Local bone clearance')} · {translate(scope[clearance['status']])}")
            layout.label(text=f"{translate('Exterior vertices tested')}   {clearance['tested_vertices']} / {clearance['exterior_vertices']}")
            if clearance['negative_vertices'] is not None:
                layout.label(text=f"{translate('Negative signed distance')}   {clearance['negative_vertices']}")
            for source in clearance['sources']:
                label = (f"{source['name']} · {source['tested_vertices']} / {source['nearest_vertices']}"
                         if source['normals_reviewed'] else f"{source['name']} · {translate('Normals unreviewed')}")
                layout.label(text=label)
        else:
            layout.label(text='Run diagnostics to update clearance coverage', icon='INFO')
        contacts = report.get('self_contacts', {})
        if 'comparable_faces' in contacts:
            tr = bpy.app.translations.pgettext_iface
            status = {'assessed': 'Assessed', 'partial': 'Partially assessed', 'not_assessed': 'Not assessed'}
            layout.label(text=f"{tr('Exterior triangle contacts')} · {tr(status[contacts['status']])}")
            layout.label(text=f"{tr('Comparable triangles')}   {contacts['comparable_faces']} / {contacts['exterior_faces']}")
            for key, title in [('donor', 'Pairs found on donor'), ('result', 'Pairs found on result')]:
                if key in contacts:
                    layout.label(text=f"{tr(title)}   {contacts[key]['pairs_found']}")
                    if not contacts[key]['complete']:
                        layout.label(text='Candidate limit reached', icon='INFO')
            new = contacts['new_face_pairs']
            if new is not None:
                layout.label(text=f"{tr('New contact pairs')}   {len(new)}", icon='ERROR' if new else 'NONE')
                if new:
                    layout.label(text=f"{tr('First face pair')}   {new[0][0]} / {new[0][1]}")
        else:
            layout.label(text='Triangle self-contacts not assessed')
        # The donor's displacement screen and identity-span distance do not exist for the solver
        # (its face lies in the identity span by construction).
        for title, key in [('Reversed / collapsed faces', 'reversed_or_collapsed_faces'),
                           ('Vertices above k × σ', 'displacement_exceedance_vertices'),
                           ('Distance to identity span (RMS mm)', 'identity_span_rms_mm')]:
            if key in report:
                layout.label(text=f'{bpy.app.translations.pgettext_iface(title)}   {report[key]:.4g}')
        item = adapter.selected(s)
        if item and item.label in report['markers']:
            row = report['markers'][item.label]
            if 'limit' in row:
                layout.label(text=f"Residual   {row['residual_mm']:.2f} mm   (z {row['sigma_units']:.2f} / {row['limit']:g})",
                             icon='ERROR' if row['flagged'] else 'NONE')
            else:
                layout.label(text=f"Residual   {row['residual_mm']:.2f} mm   ({row['sigma_units']:.2f} σ)")
                layout.label(text=f"Influence   {row['influence']:.3f}")
        if any(finding.get('blocking') for finding in report['findings']):
            fix = 'Reposition or exclude' if report.get('solver_revision') else 'Review protection'
            for finding in report['findings']:
                if finding.get('blocking'):
                    over_limit(layout, finding['label'], fix)
        elif report['findings']:
            layout.prop(w, 'acknowledgement')
            action(layout, 'Accept listed findings', 'ACCEPT')
    live = section(layout, 'gnm_statistical_preview', 'Statistical fit and ICP')
    if live is not None:
        expert._draw_live_section(live, context)
    if s.gnm_settings.offline_status:
        lines(layout, s.gnm_settings.offline_status)
    offline_result(layout, context, state)
    offline = section(layout, 'gnm_external_fit', 'Offline statistical fit')
    if offline is not None:
        expert.offline(offline, context)


def export(layout, context, state):
    s = context.scene
    layout.prop(s.gnm_record, 'output_parent')
    if not s.gnm_record.output_parent:
        from .blender_export_paths import default_folder
        layout.label(text=str(default_folder()), icon='FILE_FOLDER')
    layout.prop(s.workflow, 'reviewer')
    action(layout, 'Record second review', 'REVIEWER', icon='CHECKMARK')
    layout.operator('gnm.export_csv', icon='EXPORT')
    layout.label(text='Bundle: mesh, displacement map, review, hashes')
    files = layout.column()
    files.operator_context = 'INVOKE_DEFAULT'
    files.operator('gnm.session_report', text='Save session report (.txt)')
    files.operator('gnm.capturi_standardizate', text='Save three views (.png)')


def craniometry(layout, context, state):
    """The craniometry, features and eyes panels hang under this step."""


def gnm_fit(layout, context, state):
    """The GNM head and its correspondences, then the fit: diagnostics, live and offline."""
    definitions(layout, context, state)
    preview_findings(layout, context, state)
    result(layout, context, state)


def anatomy(layout, context, state):
    """Anatomical information after the fit (optional): the nose and eye constructions; the rules
    and the post-fit presentation hang under this step."""
    st = context.scene.gnm_live
    if st.gerasimov_status:
        layout.label(text=st.gerasimov_status[:170])
    blender_constructions.draw_panel(layout, context.scene)


DRAW = dict(case=case, skull=skull, craniometry=craniometry, markers=markers, marker_checks=review,
            gnm_fit=gnm_fit, anatomy=anatomy, export=export)
assert tuple(DRAW) == workflow.KEYS, 'every step needs exactly one draw function'


class GNM_OT_init_workflow_definitions(bpy.types.Operator):
    bl_idname = 'gnm.init_workflow_definitions'
    bl_label = 'Add missing markers'
    bl_description = 'Add the missing catalogue markers, unplaced and without depth; existing case data is kept'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        result = bpy.ops.gnm.init_markers()
        if adapter.addon._LIVE.model and context.scene.workflow.verified_path:
            adapter.addon._ensure_ghosts(context)
        return result


class GNM_PT_panel(Panel):
    bl_label = 'GNM Scientific Markers'
    bl_idname = 'GNM_PT_panel'
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'GNM Markers'
    bl_order = 0

    def draw(self, context):
        scene, layout = context.scene, self.layout
        if scene.workflow.refused:
            box = layout.box()
            box.alert = True
            lines(box, bpy.app.translations.pgettext_iface(workflow.OLD_CASE))
            box.operator('gnm.new_case_scene', icon='ADD')
            return
        state = adapter.snapshot(scene, draft=True)
        step = state['step']
        key = workflow.step_key(step)
        if workflow.moved_to_solver(state):
            note = layout.box()
            note.label(text='Fit method', icon='INFO')
            lines(note, bpy.app.translations.pgettext_iface(workflow.METHOD_CHANGED))
        groups = workflow.evaluate(state)
        row = layout.row(align=True)
        for n, issues in enumerate(groups, 1):
            if workflow.step_key(n) == workflow.LAST and not issues and scene.workflow.export_key != workflow.digest(state['diagnostic']):
                icon = 'RADIOBUT_OFF'
            elif not issues:
                icon = 'CHECKMARK'
            elif all(i.warning for i in issues):
                icon = 'ERROR'
            elif n > step and not started(n, state):
                icon = 'RADIOBUT_OFF'
            else:
                icon = 'CANCEL'
            action(row, str(n), 'GO', step=n, icon=icon, depress=n == step)
        nav = layout.row(align=True)
        back = nav.row(align=True)
        back.enabled = step > 1
        action(back, '', 'GO', step=max(1, step - 1), icon='TRIA_LEFT')
        next_button = nav.row(align=True)
        next_button.enabled = not any(not issue.warning for issues in groups[:step] for issue in issues)
        last = key == workflow.LAST
        action(next_button, 'Export reviewed bundle' if last else 'Next step', 'NEXT',
               icon='EXPORT' if last else 'TRIA_RIGHT')
        if key in workflow.PREVIEW_STEPS:
            row = layout.row(align=True)
            if scene.gnm_live.live_active:
                action(row, 'Switch from statistical to manual preview', 'MANUAL_PREVIEW')
            else:
                row.prop(scene.workflow, 'preview', toggle=True)
            if scene.workflow.preview and not scene.gnm_live.live_active:
                lines(layout, scene.workflow.preview_status)


def started(n, state):
    """Whether the step at position ``n`` has any input yet (an untouched later step shows an empty circle)."""
    rows = state['markers'].values()
    skull = state['skull']
    return dict(case=lambda: bool(state['case']['observer_id']), skull=lambda: bool(skull['sources']),
                craniometry=lambda: any(skull.get(key) for key in ('craniometry', 'donor_distances',
                                                                   'craniometry_problem')),
                markers=lambda: any(r['placed'] for r in rows),
                marker_checks=lambda: any(r['exclusion'] for r in rows),
                gnm_fit=lambda: bool(state['donor_verified'] or state['diagnostic']), anatomy=lambda: False,
                export=lambda: False)[workflow.step_key(n)]()


class StepPanel:
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'GNM Markers'
    bl_parent_id = 'GNM_PT_panel'

    @classmethod
    def poll(cls, context):
        return workflow.at_step(context, cls.key)

    def draw(self, context):
        state = adapter.snapshot(context.scene, draft=True)
        if self.key == 'markers':
            rows = [row for row in state['markers'].values() if row['included']]
            for title, complete in (('Placed', sum(row['placed'] for row in rows)),
                                    ('Complete values', sum(not any(workflow.value_errors(row)) for row in rows))):
                caption = f'{bpy.app.translations.pgettext_iface(title)}  {complete} / {len(rows)}'
                if hasattr(self.layout, 'progress'):
                    self.layout.progress(factor=complete / max(1, len(rows)), text=caption)
                else:
                    self.layout.label(text=caption)
        DRAW[self.key](self.layout, context, state)
        groups = workflow.evaluate(state)
        # Earlier unmet prerequisites remain reachable after jumping tabs.
        first = next((n for n, group in enumerate(groups[:self.number-1], 1)
                      if any(not i.warning for i in group)), None)
        if first:
            action(self.layout, workflow.STEPS[first-1].title, 'GO', step=first, icon='BACK')
        grouped = defaultdict(list)
        for issue in groups[self.number - 1]:
            grouped[issue.message].append(issue)
        if any(len(group) > 1 for group in grouped.values()):
            self.layout.prop(context.scene.workflow, 'expand_issues')
        for message, issues in grouped.items():
            box = self.layout.box()
            box.alert = not issues[0].warning
            issue_text(box, message, issues)
            labels = [issue.label for issue in issues if issue.label]
            if labels:
                # Compact and navigable even when every marker of the case needs attention.
                box.label(text=f"{len(labels)} / {len(state['markers'])}")
                active = adapter.selected(context.scene)
                index = (labels.index(active.label) + 1) % len(labels) if active and active.label in labels else 0
                for target in labels if context.scene.workflow.expand_issues else [labels[index]]:
                    action(box, target, 'GO', step=first if self.key == workflow.LAST and first else self.number,
                           label=target, icon='VIEWZOOM')


PANELS = tuple(type(workflow.panel_id(spec.key), (StepPanel, Panel),
                    dict(key=spec.key, number=n, bl_label=spec.title, __module__=__name__))
               for n, spec in enumerate(workflow.STEPS, 1))
CLASSES = (GNM_OT_init_workflow_definitions, expert.GNM_UL_restoration_regions, expert.GNM_UL_markers,
           GNM_UL_workflow, GNM_PT_panel, *PANELS)


def register():
    from .workflow_ro import translations
    bpy.app.translations.register(__name__, translations)
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    bpy.app.translations.unregister(__name__)
