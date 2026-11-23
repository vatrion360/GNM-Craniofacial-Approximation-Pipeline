"""Existing specialist tools grouped by the workflow step that uses them."""
import textwrap
from bpy.types import UIList
from . import blender_workflow as adapter


def restoration(layout, context):
    scene = context.scene
    settings = scene.gnm_settings
    box2 = layout.box()
    box2.label(text="Fragment restoration (originals preserved)")
    box2.prop(settings, 'restoration_plane_object')
    box2.label(text="Reference object's local XY plane")
    box2.prop(settings, 'mandible_aligned')
    box2.prop(settings, 'restoration_tolerance_mm')
    row = box2.row(align=True)
    row.operator('gnm.region_add', icon='ADD')
    row.operator('gnm.region_remove', text='', icon='REMOVE')
    box2.template_list('GNM_UL_restoration_regions', '', scene, 'gnm_restoration_regions',
                       scene, 'gnm_restoration_active_index', rows=3)
    if scene.gnm_restoration_regions:
        region = scene.gnm_restoration_regions[scene.gnm_restoration_active_index]
        box2.prop(region, 'name')
        if region.action!='DONOR':
            box2.prop(region, 'source_object')
            box2.prop(region, 'action')
        else:
            box2.label(text='External donor copy; never observed bone')
        box2.prop(region, 'anatomy')
        if region.action == 'MIRROR':
            if region.source_object:
                box2.prop_search(region, 'vertex_group', region.source_object, 'vertex_groups')
            box2.prop(region, 'donor_side')
            box2.prop(region, 'plane_object')
        box2.prop(region, 'notes')
    adapter.addon._core_module('blender_surface_origin').draw(box2,scene)
    box2.prop(settings, 'aplica_materiale_distincte')
    row2 = box2.row(align=True)
    row2.operator('gnm.toggle_plane_preview', icon='MESH_PLANE', text='Plane')
    row2.operator('gnm.asymmetry_report', icon='TEXT', text='Asymmetry')
    box2.operator('gnm.mirror_reconstruct', icon='MOD_MIRROR')
    for line in textwrap.wrap(settings.restoration_status, width=48):
        box2.label(text=line)
    box2.label(text='Register every preserved fragment, including central bone')



def tissue(layout, context):
    scene = context.scene
    settings = scene.gnm_settings
    adjust = layout.box()
    selected = sum(m.adjust_depth_selected for m in scene.gnm_markers)
    adjust.label(text=f'Manual tissue-depth adjustment ({selected} selected)')
    row = adjust.row(align=True)
    row.operator('gnm.select_depth_markers', text='Select All').select = True
    row.operator('gnm.select_depth_markers', text='Clear Selection').select = False
    adjust.prop(settings, 'depth_adjust_percent')
    adjust.prop(settings, 'depth_adjust_mode', expand=True)
    adjust.operator('gnm.adjust_marker_depths', icon='CHECKMARK')
    adjust.label(text='Scales entered depths only; repeated edits compound')
    adjust.label(text='Manual scenario; not a calibrated BMI model')
    for line in textwrap.wrap(settings.depth_adjust_status, width=48):
        adjust.label(text=line)

    tissue_box = layout.box()
    tissue_box.label(text='Versioned tissue-table scenario')
    tissue_box.prop(settings, 'tissue_table')
    tissue_box.prop(settings, 'acquisition_posture')
    tissue_box.prop(settings, 'age_context_path')
    if settings.tissue_table == 'FILE':
        tissue_box.prop(settings, 'tissue_table_path')
    tissue_box.label(text='Uses the same selection checkboxes above')
    tissue_box.label(text='Replaces selected manual depths; bones stay fixed')
    tissue_box.prop(settings, 'tissue_axis_mode')
    if settings.tissue_axis_mode == 'SOURCE':
        tissue_box.prop(settings, 'tissue_directions_path')
        tissue_box.prop(settings, 'tissue_source_reviewed')
    else:
        tissue_box.prop(settings, 'tissue_axis_existing')
    tissue_box.operator('gnm.apply_tissue_table', icon='PRESET')
    for line in textwrap.wrap(settings.tissue_status, width=48):
        tissue_box.label(text=line)



def offline(layout, context):
    scene = context.scene
    settings = scene.gnm_settings
    box = layout.box()
    box.label(text="Offline fit (external Python)")
    box.prop(settings, "python_executable")
    box.operator("gnm.check_python", icon="CHECKMARK")
    for line in textwrap.wrap(settings.python_status, width=48):
        box.label(text=line)
    box.label(text="Windows: .venv / Scripts / python.exe")
    box.prop(settings, "case_directory")
    box.prop(settings, 'offline_dense')
    box.prop(settings, 'local_correction')
    box.prop(settings, 'offline_depth_weighting')
    if settings.offline_depth_weighting:
        box.prop(settings, 'tissue_table', text='SD reference')
        if settings.tissue_table == 'FILE':
            box.prop(settings, 'tissue_table_path')
    box.prop(settings, 'profile_enabled')
    if settings.profile_enabled:
        box.prop(settings, 'profile_path')
        box.label(text='Reviewed data required; offline marker-only fit')
    box.prop(settings, 'case_id')
    box.prop(settings, 'observer_id')
    box.prop(settings, 'protocol_id')
    box.label(text='Lambda: conditional LOO' if scene.gnm_live.loo_auto
                   else 'Lambda: adaptive from included markers')
    box.operator("gnm.run_offline", icon="PLAY")
    box.prop(scene.gnm_live, 'prior_justification')
    box.operator('gnm.run_offline', text='Compare Neutral / Selected Prior', icon='MOD_DATA_TRANSFER').prior_compare = True
    box.label(text='Comparison requires a selected prior and rationale')
    box.operator("gnm.cancel_offline", icon="CANCEL")
    box.label(text="Fit residuals are not reconstruction accuracy")



def bones(layout, context):
    scene = context.scene
    settings = scene.gnm_settings
    bones = layout.box()
    bones.label(text='Observed bone sources')
    bones.operator('gnm.register_bone_sources')
    for source in scene.gnm_bone_sources:
        row = bones.row(align=True)
        row.prop(source, 'enabled', text='')
        row.prop(source, 'source_object', text='')
        row.prop(source, 'anatomy', text='')
        row = bones.row(align=True)
        row.prop(source, 'normals_reviewed')
        row.prop(source, 'flip_normals')
        row.prop(source, 'use_dense')
    bones.prop(scene.gnm_settings, 'mandible_aligned')


def _draw_live_section(layout, context):
    """Statistical preview and optional dense alignment, in step 7."""
    scene = context.scene
    st = scene.gnm_live
    box = layout.column()
    box.label(text=st.model_status)
    row = box.row(align=True)
    row.operator("gnm.toggle_live",
                 icon="PAUSE" if st.live_active else "PLAY",
                 text="Stop Live" if st.live_active else "Start Live",
                 depress=st.live_active)
    row.prop(st, "show_ghosts", text="",
             icon="HIDE_OFF" if st.show_ghosts else "HIDE_ON")

    # Preview regularisation heuristic; see docs/SCIENCE.md.
    box.prop(st, "identity_subspace")
    box.prop(st, "lambda_base", slider=True)
    box.prop(st, "loo_auto")
    row = box.row(align=True)
    row.prop(st, 'lambda_min')
    row.prop(st, 'lambda_max')
    try:
        used = sum(1 for _ in adapter.addon._included_fit_markers(scene))
        value = adapter.addon._adaptive_lambda(used, st.lambda_base, st.lambda_min, st.lambda_max)
        box.label(text=f"Included: {used}; conditional LOO tuning" if st.loo_auto
                       else f"Included: {used}; adaptive lambda = {value:.4g}")
    except ValueError as exc:
        box.label(text=str(exc)[:80], icon='ERROR')

    if st.status_text:
        box.label(text=st.status_text[:170])
    box.prop(st, 'settle_delay')
    box.label(text=(
        f"Fit: {st.n_fitted}/{len(scene.gnm_markers)} markers  |  "
        f"RMS {st.rms_mm:.2f} mm  |  {st.last_fit_ms:.0f} ms"))

    box.operator('gnm.finalize_local', icon='MESH_DATA')

    pr = box.box()
    pr.label(text="Demographic prior (optional):")
    rowp = pr.row(align=True)
    rowp.prop(st, "prior_sex", text="")
    rowp.prop(st, "prior_ethnicity", text="")
    rowp2 = pr.row(align=True)
    rowp2.prop(st, "prior_weight")
    rowp2.label(text=st.prior_status)
    pr.label(text='Experimental; not demographic identification')

    db = box.box()
    db.label(text=st.skull_status)
    db.operator("gnm.icp_deform", icon="SNAP_FACE",
                text="Align & Deform from Skull (ICP)")
    rowd2 = db.row(align=True)
    rowd2.prop(st, "dense_enabled")
    rowd2.prop(st, "dense_scalp_only")
    rowd3 = db.row(align=True)
    rowd3.prop(st, "dense_strength")
    rowd3.prop(st, "dense_nose_weight")
    if st.dense_status:
        db.label(text=st.dense_status[:170])
    if st.gerasimov_status:
        db.label(text=st.gerasimov_status[:170])
    sub = box.box()
    sub.label(text="Advanced:")
    sub.prop(st, "update_hz")
    sub.prop(st, "dense_max_rows")
    sub.prop(st, "clip_sigma")
    sub.prop(st, "prior_dir")


class GNM_UL_restoration_regions(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        row = layout.row(align=True)
        row.prop(item, 'enabled', text='')
        row.label(text=item.name, icon='MOD_MIRROR' if item.action == 'MIRROR' else 'LOCKED')


class GNM_UL_markers(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        row = layout.row(align=True)
        row.prop(item, 'adjust_depth_selected', text='')
        row.label(text="", icon="CHECKMARK" if item.is_placed else "RADIOBUT_OFF")
        side_str = "[M]" if item.side == 0 else ("[R]" if item.side == -1 else "[L]")
        row.label(text=f"{side_str} {item.label}")
        row.prop(item, "use_for_fit", text="")
        if context.scene.gnm_guide_active or context.scene.gnm_origin_policy:
            try:
                included,weight,reason = adapter.addon._marker_terms(context.scene,item)
                row.label(text=f'{weight:g}' if included else reason)
            except ValueError:
                row.label(text='Stale guide')
        # Editing here enters the depth; an unentered depth stays outside the fit.
        row.prop(item, "wf_depth", text="mm" if item.is_property_set('wf_depth') else "— mm")
        # V13: iconita de status a correspondentei GNM (manual > V12 > JSON).
        # Protejata cu try/except: nu trebuie sa crape lista daca modelul
        # live nu e incarcat.
        try:
            st_icon, st_txt = adapter.addon._gnm_live_row_status(item)
            sub = row.row(align=True)
            sub.enabled = False
            sub.label(text=st_txt, icon=st_icon)
        except Exception:
            pass
