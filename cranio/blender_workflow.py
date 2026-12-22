"""Scene adapter, manual input operators, diagnostics and reviewed case export."""
import csv
import json
import os
from pathlib import Path
import tempfile
import time
from zipfile import ZipFile, ZIP_DEFLATED

import bpy
import numpy as np
from bpy.props import (BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty,
                       IntProperty, PointerProperty, StringProperty)
from bpy.types import Operator, PropertyGroup
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from . import (blender_mapping, blender_marker_display, blender_marker_normals, blender_placement, blender_postfit,
               blender_sources, guided_solver, workflow)
from .backend.gnm_backend import OFFICIAL_V3_SHA256
from .catalog import LEGACY_AUTO_DEPTH_SOURCES
from . import blender_export_paths
from .export import atomic_text, export_obj, export_heatmap_ply
from .validation import sha256_file


addon = None
_batch = False
_preview_key = None


def selected(scene):
    idx = scene.gnm_marker_active_index
    return scene.gnm_markers[idx] if 0 <= idx < len(scene.gnm_markers) else None


def surface_axis(item):
    if item.is_placed:
        bone = item.bone_empty
        record = blender_marker_normals.receipt(bone.get('gnm_normal_record', '{}'))
        fallback = bone.get('gnm_workflow_surface', bone.get('gnm_normal', (0, 0, 0)))
        vector = blender_marker_normals.vector3(record.get('normal', fallback))
        if vector is not None:
            return vector.normalized()
    return Vector((0, 0, 0))


def normal_key(item, surface=None):
    if not item.is_placed:
        return ''
    return workflow.digest([list(item.bone_empty.matrix_world.translation), list(surface_axis(item) if surface is None else surface),
                            item.bone_empty.get('gnm_normal_record', '')])


def apply_target(item):
    """Place the skin target at the entered depth along the chosen direction; True if applied."""
    if not item.is_placed or not item.is_property_set('wf_depth') or item.wf_direction == 'NONE':
        return False
    axis = surface_axis(item) if item.wf_direction == 'NORMAL' else Vector(item.wf_vector)
    if axis.length < 1e-8:
        return False
    # Retain a legacy/manual normal before set_direction writes the chosen axis.
    if 'gnm_normal_record' not in item.bone_empty and 'gnm_workflow_surface' not in item.bone_empty:
        item.bone_empty['gnm_workflow_surface'] = list(surface_axis(item))
    item.tissue_depth_mm = item.wf_depth
    blender_marker_normals.set_direction(item, axis, item.id_data.gnm_settings.peg_thickness_mm)
    item.bone_empty['gnm_manual_anchor'] = list(item.bone_empty.matrix_world.translation)
    item.bone_empty['gnm_manual_target'] = list(item.target_empty.matrix_world.translation)
    return True


def _follow_entered_depth(item):
    """Move the target to the entered depth: chosen direction first, else the current marker axis.

    An entered depth is the user's own from now on: removing it later must not show it
    as an old automatic default again (legacy_default_depth).
    """
    if item.is_property_set('wf_depth') and item.legacy_default_depth:
        item.legacy_default_depth = False
    if apply_target(item) or not item.is_property_set('wf_depth'):
        return
    if item.tissue_depth_mm != item.wf_depth:
        # The tissue_depth_mm update keeps the bone point and the current axis.
        item.tissue_depth_mm = item.wf_depth


def set_entered_depth(item, value: float) -> None:
    """The one writer of a depth besides editing wf_depth directly.

    Setting wf_depth makes the value entered (0.0 included) and clears legacy_default_depth;
    the skin target then follows it through apply_target, or along the current axis
    without a direction.
    """
    global _batch
    previous, _batch = _batch, True
    try:
        item.wf_depth = float(value)
    finally:
        _batch = previous
    _follow_entered_depth(item)


def restore_depth(item, entered, depth_mm, legacy_default=None):
    """Rollback only: put back a previous depth state exactly, without moving any object.

    legacy_default is the saved legacy_default_depth, which set_entered_depth clears.
    """
    global _batch
    previous, _batch = _batch, True
    batch, addon._MARKER_DEPTH_BATCH = addon._MARKER_DEPTH_BATCH, True
    try:
        if entered is None:
            item.property_unset('wf_depth')
        else:
            item.wf_depth = entered
        item.tissue_depth_mm = depth_mm
        if legacy_default is not None:
            item.legacy_default_depth = legacy_default
    finally:
        _batch = previous
        addon._MARKER_DEPTH_BATCH = batch


def legacy_depth(item):
    """A depth an older version filled in automatically, not yet confirmed (B1), else None.

    Automatic: its source is a legacy automatic one, or it was the never-written old
    default (legacy_default_depth). It stays visible but outside the fit and the
    workflow state (snapshot).
    """
    if (item.is_placed and not item.is_property_set('wf_depth')
            and (item.legacy_default_depth or item.tissue_source.strip() in LEGACY_AUTO_DEPTH_SOURCES)):
        return float(item.tissue_depth_mm)
    return None


def confirm_legacy(scene, items):
    """Accept unconfirmed legacy depths as entered: value and source are kept."""
    count = 0
    for item in items:
        if legacy_depth(item) is not None:
            set_entered_depth(item, item.tissue_depth_mm)
            count += 1
    if count:
        addon._refresh_marker_objects(scene)
        addon._request_refit(scene)
    return count


def _edit(item, context):
    if not _batch and context:
        _follow_entered_depth(item)
        if item.is_placed:
            update_colour(item, context)


LEGACY_STATUS = 'Unconfirmed legacy depth'


def marker_status(item, row):
    """workflow.marker_status, telling an unconfirmed legacy depth apart from no depth."""
    status = workflow.marker_status(row)
    if status == 'Depth not entered' and legacy_depth(item) is not None:
        return LEGACY_STATUS
    return status


def marker_colour(status):
    return {
        'Unplaced': (.45, .48, .53, .6),
        'Excluded': (.32, .43, .60, .7),
        # Placed on bone, no depth entered yet: informative, outside the fit.
        'Depth not entered': (.85, .78, .30, .7),
        LEGACY_STATUS: (1., .45, .05, .8),
        'Checking placement source': (1., .62, .12, .8),
        'Missing values': (1., .62, .12, .8),
        'Ready': (.25, .85, .35, .8),
    }.get(status, (.95, .32, .22, .8))


def paint_marker(item, row):
    scene = item.id_data
    colour = marker_colour(marker_status(item, row))
    ghost = (scene.objects.get(addon._case_name(addon.GNM_GHOST_PREFIX + item.label, scene))
             if scene.gnm_settings.case_id else None)
    for obj in (item.bone_empty, item.target_empty, item.peg_object, ghost):
        blender_marker_display.paint(obj, colour)


def update_colour(item, context):
    if not _batch and addon is not None and context:
        paint_marker(item, marker_state(item.id_data, item))


def sync_colours(scene, hashes, rows=None):
    for item in scene.gnm_markers:
        paint_marker(item, rows[item.label] if rows is not None else marker_state(scene, item, hashes))


def marker_properties():
    return dict(
        wf_depth=FloatProperty(name='Manual depth (mm)', min=0., update=_edit,
            description='Distance from the bone marker to the skin target along the chosen direction'),
        wf_direction=EnumProperty(name='Direction', items=[('NONE', 'Choose direction', ''),
            ('NORMAL', 'Surface normal', 'Place the target along the local perpendicular to the bone surface'),
            ('VECTOR', 'World vector', 'Place the target along the supplied Blender world direction')], update=_edit),
        wf_vector=FloatVectorProperty(name='World direction', size=3, update=_edit,
            description='Enter a nonzero XYZ vector in Blender world axes. Depth sets the length'),
        wf_sigma_n=FloatProperty(name='Normal σ (mm)', min=0., update=update_colour,
            description='Positive uncertainty scale for error perpendicular to the local bone surface'),
        wf_sigma_t=FloatProperty(name='Tangent σ (mm)', min=0., update=update_colour,
            description='Positive uncertainty scale shared by the two directions in the local tangent plane'),
        wf_source=StringProperty(name='Value source', update=update_colour),
        wf_note=StringProperty(name='Value note', update=update_colour),
        wf_kind=EnumProperty(name='Landmark type', description='How the protocol locates this point on the bone',
            items=[('NONE', 'Choose type', ''),
                   ('I', 'I · Anatomical junction', 'A meeting of anatomical structures, such as a suture intersection'),
                   ('II', 'II · Local curvature', 'A point located by local shape, such as the tip of a cusp'),
                   ('III', 'III · Relative position', 'A point located relative to a reference, such as an endpoint of maximum width')],
            update=update_colour),
        wf_constraint=EnumProperty(name='Constraint', items=[
            ('FULL', 'Full 3D', 'Fit the skin to the target along the normal and in the tangent plane'),
            ('NORMAL', 'Normal only', 'Fit the signed position along the normal. Tangential movement is free at this marker'),
            ('MINIMUM', 'Minimum along normal', 'Penalize only a shortfall along the normal. The skin may extend beyond the target')]),
        wf_normal_review=StringProperty(options={'HIDDEN'}, update=update_colour),
        wf_exclusion=StringProperty(name='Exclusion reason'))


def age_changed(self, context):
    """The typed years are a fit input of the eye rule alone, so only the eyes ask for a refit."""
    if addon is not None and addon._core_module('blender_craniometry').eyes_in_fit(self.id_data):
        addon._request_refit(self.id_data)


class GNMWorkflow(PropertyGroup):
    step: IntProperty(name='Step', min=1, max=len(workflow.STEPS), default=1)
    # Stamped when the file is saved; a case opened without it was recorded by an earlier add-on.
    layout_version: IntProperty(default=0, options={'HIDDEN'})
    refused: BoolProperty(default=False, options={'HIDDEN'})
    expert: BoolProperty(name='Expert')
    modality: StringProperty(name='Scan modality')
    age_range: StringProperty(name='Declared age interval', update=age_changed,
        description='Age at death in years: 30 or 30-35. With the eyes in the fit it opens the eye rule, valid from '
                    '18 years, unless an age file is chosen. It does not age the face')
    sex_range: StringProperty(name='Declared sex assessment')
    donor_id: StringProperty(name='Donor ID', default='GNM Head v3')
    donor_hash: StringProperty(name='Expected donor SHA-256', default=OFFICIAL_V3_SHA256)
    verified_path: StringProperty()
    verified_map_path: StringProperty()
    verified_vertices: StringProperty(default='{}', options={'HIDDEN'})
    topology_hash: StringProperty(name='Topology SHA-256')
    known_mm: FloatProperty(name='Known length (mm)', min=0.)
    tolerance_mm: FloatProperty(name='Length tolerance (mm)', min=0., default=0.5)
    length_a: PointerProperty(name='Measurement endpoint A', type=bpy.types.Object)
    length_b: PointerProperty(name='Measurement endpoint B', type=bpy.types.Object)
    laterality: BoolProperty(name='Reviewed anatomical left and right')
    protect: BoolProperty(name='Protect eye, lip and mouth regions', default=True)
    exact_tips: BoolProperty(name='Fit skin to marker tips', default=True,
        description='Manual donor: meet full 3D targets exactly and enforce normal-only and minimum constraints along the normal')
    radius_mm: FloatProperty(name='RBF radius (mm)', min=0.1, default=35.)
    field_sigma_mm: FloatProperty(name='RBF field scale (mm)', min=0.01, default=10.)
    k_sigma: FloatProperty(name='Residual limit (σ)', min=0.1, default=3.)
    preview: BoolProperty(name='Live donor preview', default=True)
    preview_status: StringProperty(options={'SKIP_SAVE'})
    preview_pairs: StringProperty(options={'SKIP_SAVE'})
    preview_protection: StringProperty(options={'SKIP_SAVE'})
    preview_object: PointerProperty(type=bpy.types.Object)
    diagnostic: StringProperty(options={'HIDDEN'})
    acknowledgement: StringProperty(name='Reason for accepting findings')
    accepted_report: StringProperty(options={'HIDDEN'})
    reviewer: StringProperty(name='Second reviewer ID')
    reviewed_inputs: StringProperty(options={'HIDDEN'})
    export_key: StringProperty(options={'HIDDEN'})
    expand_issues: BoolProperty(name='Show all affected markers')


def values(item):
    vector = item.wf_vector
    return dict(depth=item.wf_depth if item.is_property_set('wf_depth') else None,
                direction='' if item.wf_direction == 'NONE' else item.wf_direction,
                dx=vector[0], dy=vector[1], dz=vector[2],
                sigma_n=item.wf_sigma_n or None, sigma_t=item.wf_sigma_t or None,
                source=item.wf_source, note=item.wf_note)


def marker_state(scene, item, hashes=None):
    row = values(item)
    vertex = addon._resolve_vertex(item)
    if vertex is None and item.gnm_vertex_override >= 0:
        vertex = item.gnm_vertex_override
    surface = surface_axis(item)
    axis = surface if row['direction'] == 'NORMAL' else Vector(item.wf_vector).normalized()
    placed = item.is_placed
    bone = item.bone_empty.matrix_world.translation if placed else None
    target = item.target_empty.matrix_world.translation if placed else None
    included, weight, reason = addon._marker_terms(scene, item)
    issue = (blender_placement.placement_issue(item, hashes if hashes is not None else blender_placement.source_hashes(scene))
             if placed and included else '')
    return dict(row, vertex=vertex, included=included, weight=float(weight),
                placement_issue=issue,
                placement_sha256=item.bone_empty.get('gnm_source_sha256_at_placement', '') if placed else '',
                exclusion=item.wf_exclusion or (reason if item.use_for_fit and not included else ''),
                mapping_reviewed=item.mapping_reviewed, mapping_receipt=item.mapping_receipt,
                normal_reviewed=bool(placed and not issue and
                item.wf_normal_review == normal_key(item, surface) and surface.length > 0.9),
                kind='' if item.wf_kind == 'NONE' else item.wf_kind, constraint=item.wf_constraint,
                placement_note=item.marker_notes, bone_status=item.bone_status,
                bone_source_id=item.bone_empty.get('gnm_bone_source_id', '') if placed else '',
                placed=placed, bone=list(bone) if placed else None, target=list(target) if placed else None,
                axis=list(axis), normal=list(surface), target_consistent=bool(placed and row['depth'] is not None
                and axis.length > .9 and (target - bone - axis * row['depth']).length <= .05))


def _craniometry_document(scene, hashes, model_hash):
    """The craniometry document of a solver state, or None when neither a chord row nor the eyes are in the fit.

    Only an enabled binding or donor distance brings chords to the fit, and only `gnm_eyes.in_fit`
    the Guyomarc'h eyes, as in the live preview. Its bone sources are the cached placement hashes of
    the enabled sources the case uses (blender_placement), so a panel redraw never reads source
    geometry or the model file.
    """
    if not hasattr(scene, 'gnm_cranial_bindings') or not scene.gnm_settings.case_id or not addon._is_mm_scene(scene):
        return None
    module = addon._core_module('blender_craniometry')
    if not module.chord_rows_enabled(scene) and not module.eyes_in_fit(scene):
        return None
    used = blender_placement.needed_sources(scene) & {row.uid for row in scene.gnm_bone_sources if row.enabled}
    manifest = [dict(id=uid, geometry_sha256=hashes[uid]) for uid in sorted(used) if hashes.get(uid)]
    return module.document(scene, manifest, model_hash, include_frame=False)


def snapshot(scene, *, verify_placements=False, verify_donor=False, method=None, draft=False):
    """The guided-workflow state.

    method None: a signed manual donor case (workflow.is_signed_donor_case) keeps its donor state,
    built exactly as before add-on 22.0, so donor_fit replays it; every other case is a unified
    solver state (solver settings, explicit weights, the craniometry document of its chords and
    eyes, and the age the eye rule reads while the eyes are in the fit).
    workflow.DONOR_METHOD or workflow.SOLVER_METHOD builds that state; the catalog migration
    rewrites a stored digest with the state it was computed for.
    A craniometry document that is not valid yet raises ValueError, so nothing is fitted or exported
    without it. draft: only for drawing; the state then names the reason in skull['craniometry_problem'].
    """
    w, settings = scene.workflow, scene.gnm_settings
    case = {key: getattr(settings, key) if hasattr(settings, key) else getattr(w, key)
            for key, _ in workflow.CASE_FIELDS}
    case.update(notes=settings.case_notes, cranial_modification=settings.cranial_modification)
    registered = {r.source_object for r in scene.gnm_bone_sources if r.source_object
                  and r.source_object.name in scene.objects}
    sources = {r.source_object for r in scene.gnm_bone_sources if r.enabled and r.source_object in registered}
    regions = {r.result_object for r in scene.gnm_restoration_regions if r.enabled}
    missing = [obj.name for obj in scene.objects if
               (obj.get('gnm_acquisition_sha256') and obj not in registered) or
               (obj.get('gnm_region_patch') and obj not in regions)]
    for region in scene.gnm_restoration_regions:
        if region.enabled and region.action != 'DONOR' and region.source_object not in sources:
            missing.append(region.name)
    if any(r.enabled and r.source_object not in sources for r in scene.gnm_bone_sources):
        missing.append('Missing bone source')
    endpoints = [obj for obj in (w.length_a, w.length_b) if obj and obj.name in scene.objects]
    measured = ((endpoints[0].matrix_world.translation - endpoints[1].matrix_world.translation).length
                if len(endpoints) == 2 else None)
    verified = bool(w.verified_path and w.donor_hash == OFFICIAL_V3_SHA256 and
                    bpy.path.abspath(scene.gnm_live.npz_path) == w.verified_path and
                    scene.gnm_live.json_path == w.verified_map_path and w.topology_hash)
    if verified:
        donor = scene.objects.get(addon._case_name(addon.GNM_MESH_NAME, scene))
        verified = blender_mapping.topology_matches(donor, w.topology_hash, force=verify_donor or verify_placements)
    skull = dict(metric=addon._is_mm_scene(scene), measured_mm=measured, known_mm=w.known_mm,
                 tolerance_mm=w.tolerance_mm, laterality=w.laterality, unregistered=sorted(missing),
                 sources=sorted((r.uid, r.source_object.name, r.flip_normals, r.normals_reviewed,
                                 list(sum((list(v) for v in r.source_object.matrix_world), [])))
                                for r in scene.gnm_bone_sources if r.enabled and r.source_object in sources))
    diag = json.loads(w.diagnostic) if w.diagnostic else None
    hashes = blender_placement.source_hashes(scene, force=verify_placements)
    distances = []
    if getattr(scene, 'gnm_donor_distances', None):
        distances = addon._core_module('blender_craniometry').distance_rows(scene, hashes)
    markers = {m.label: marker_state(scene, m, hashes) for m in scene.gnm_markers}
    review = dict(diagnostic=diag, acknowledgement=w.acknowledgement, accepted_report=w.accepted_report,
                  reviewer=w.reviewer, reviewed_inputs=w.reviewed_inputs)
    if method == workflow.DONOR_METHOD or (method is None and diag and w.accepted_report):
        # R13: exactly the state add-ons before 22.0 signed: no key added since, the catalog
        # confidence as the default weight, and the donor-only settings.
        donor_skull = dict(skull, donor_distances=workflow.donor_distance_rows(distances)) if distances else skull
        donor = dict(schema=1, method=workflow.DONOR_METHOD, step=w.step, case=case, skull=donor_skull,
                     donor_verified=verified, topology_hash=w.topology_hash,
                     markers={m.label: dict(markers[m.label], weight=float(addon._marker_terms(
                         scene, m, legacy_confidence=True)[1])) for m in scene.gnm_markers},
                     settings=dict(donor_revision=(workflow.EXACT_DONOR_REVISION if w.exact_tips else
                                                   workflow.DISTANCE_DONOR_REVISION if distances
                                                   else workflow.DONOR_REVISION), diagnostic_revision=3,
                                   placement_revision=1, correspondence_revision=1,
                                   **{k: getattr(w, k) for k in ('protect', 'radius_mm', 'field_sigma_mm', 'k_sigma')}),
                     **review)
        if method == workflow.DONOR_METHOD or workflow.is_signed_donor_case(donor):
            return donor
    try:
        document = _craniometry_document(scene, hashes, case['donor_hash'])
    except ValueError as exc:
        if not draft:
            raise
        document, skull['craniometry_problem'] = None, str(exc)
    if document is not None:
        skull['craniometry'] = document
        # The chord rows of the fit; equal to the document's, as validate_exchange requires.
        distances = document.get('donor_distances', [])
        if addon._core_module('blender_craniometry').eyes_in_fit(scene):
            # The age the eye rule reads (blender_tissue.declared_age_range): the declaration last read
            # from the age file or the years of the Case step, as the live preview uses it.
            tissue = addon._core_module('blender_tissue')
            age = tissue.declared_age_range(scene)
            skull['eye_age_range_years'] = None if age is None else list(age)
            # Notes only (an unreviewed estimate); never part of the eye observations.
            skull['eye_age_reviewed'] = tissue.declared_age_reviewed(scene)
    if distances:
        skull['donor_distances'] = distances
    return dict(schema=workflow.SOLVER_STATE_SCHEMA, method=workflow.SOLVER_METHOD, step=w.step, case=case, skull=skull,
                donor_verified=verified, topology_hash=w.topology_hash, markers=markers,
                settings=workflow.solver_settings(), **review)


def offline_inputs(scene, state):
    """Fingerprint of what an offline fit of this scene uses. Opens no file: it runs at every redraw.

    Unlike workflow.input_digest it leaves out the verification of the GNM head, which changes no result,
    and adds the settings that only the offline fit and the live preview read.
    """
    owners = ((scene.gnm_live, ('identity_subspace', 'prior_strength', 'prior_sex', 'prior_ethnicity',
                                'prior_weight', 'prior_dir')),
              (scene.gnm_settings, ('offline_dense', 'profile_enabled', 'profile_path')),
              (scene.gnm_skull_follow, ('enabled', 'radius_mm', 'background_path')))
    return workflow.digest([{key: state[key] for key in ('case', 'skull', 'markers', 'settings')},
                            *({name: getattr(owner, name) for name in names} for owner, names in owners)])


def toggle_review(scene, action):
    w, item = scene.workflow, selected(scene)
    if action == 'NORMAL':
        if not item or not item.is_placed or surface_axis(item).length < .9:
            raise ValueError('Place the selected marker before reviewing its normal')
        issue = blender_placement.placement_issue(item, blender_placement.source_hashes(scene, force=True))
        if issue:
            raise ValueError(f'{item.label}: {issue}')
        item.wf_normal_review = normal_key(item)
    elif action == 'ACCEPT':
        if not w.acknowledgement.strip() or not w.diagnostic:
            raise ValueError('Enter a reason and run diagnostics')
        report = json.loads(w.diagnostic)
        if any(finding.get('blocking') for finding in report['findings']):
            raise ValueError('Resolve the blocking findings: protected target conflicts, markers over their '
                             'z limit (reposition them in Markers, or exclude them with a reason in Marker '
                             'checks), or eye observations over their fit limit (check the orbital points and '
                             'eye sigmas, or turn the eyes off)')
        w.accepted_report = workflow.digest(report)
    elif action == 'REVIEWER':
        state = snapshot(scene, verify_placements=True)
        workflow.require_ready(state)
        if not w.reviewer.strip() or w.reviewer.strip() == scene.gnm_settings.observer_id.strip():
            raise ValueError('Enter a distinct second reviewer ID')
        w.reviewed_inputs = workflow.digest([w.reviewer, state['diagnostic'], w.acknowledgement])


def assign_values(item, row):
    item.wf_direction = row['direction'] or 'NONE'
    item.wf_vector = tuple(row[k] or 0. for k in ('dx', 'dy', 'dz'))
    item.wf_sigma_n, item.wf_sigma_t = row['sigma_n'] or 0., row['sigma_t'] or 0.
    item.wf_source, item.wf_note = row['source'], row['note']
    # Depth last, so its target follows the direction assigned above.
    if row['depth'] is None:
        item.property_unset('wf_depth')
    else:
        set_entered_depth(item, row['depth'])


def set_rows(scene, rows):
    global _batch
    items = {m.label: m for m in scene.gnm_markers}
    for label in rows:
        item = items[label]
        for obj in (item.target_empty, item.peg_object):
            if obj and (obj.constraints or obj.parent or obj.animation_data):
                raise ValueError(f'{label}: detach constrained marker geometry before importing')
    _batch = True
    try:
        for label, row in rows.items():
            assign_values(items[label], row)
            apply_target(items[label])
    finally:
        _batch = False
    for label in rows:
        update_colour(items[label], bpy.context)


class GNM_OT_workflow_values(Operator):
    bl_idname = 'gnm.workflow_values'
    bl_label = 'Marker values CSV'
    bl_options = {'REGISTER', 'UNDO'}
    filepath: StringProperty(subtype='FILE_PATH', default='marker_values.csv')
    importing: BoolProperty()
    check_existing: BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        scene = context.scene
        try:
            if self.importing:
                with open(self.filepath, encoding='utf-8-sig', newline='') as stream:
                    rows = workflow.read_values(stream, {m.label for m in scene.gnm_markers})
                set_rows(scene, rows)
            else:
                with atomic_text(self.filepath) as stream:
                    writer = csv.DictWriter(stream, ('label', *workflow.VALUE_FIELDS), lineterminator='\n')
                    writer.writeheader()
                    writer.writerows(dict(label=m.label, **values(m)) for m in scene.gnm_markers)
        except (ValueError, OSError, csv.Error) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


LENGTH_POINT_NAMES = {'A': 'GNM_LENGTH_A', 'B': 'GNM_LENGTH_B'}


def place_length_point(scene, which, obj, face, location, depsgraph):
    """Put endpoint ``which`` (A or B) of the known length on the vertex of the hit bone triangle
    nearest to the click, and make it the scene's endpoint. Returns the vertex index."""
    if which not in LENGTH_POINT_NAMES:
        raise ValueError('Choose endpoint A or B')
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.data
    if not 0 <= face < len(mesh.polygons):
        raise ValueError('Click a face of a registered bone')
    world = evaluated.matrix_world
    vertex = min(mesh.polygons[face].vertices, key=lambda i: ((world @ mesh.vertices[i].co) - location).length)
    point = world @ mesh.vertices[vertex].co
    name = addon._case_name(LENGTH_POINT_NAMES[which], scene)
    empty = scene.objects.get(name)
    if empty is None:
        empty = bpy.data.objects.new(name, None)
        empty.empty_display_type, empty.empty_display_size = 'SPHERE', scene.gnm_settings.marker_size_mm
        empty.show_name = True
        scene.collection.objects.link(empty)
    empty['gnm_generated'] = True
    empty['gnm_length_endpoint'] = which
    empty['gnm_length_vertex'] = int(vertex)
    empty['gnm_length_source'] = obj.name
    empty.location = point
    setattr(scene.workflow, 'length_a' if which == 'A' else 'length_b', empty)
    return int(vertex)


class GNM_OT_pick_length_point(Operator):
    bl_idname = 'gnm.pick_length_point'
    bl_label = 'Pick Vertex'
    bl_description = ('Click the registered skull: the endpoint goes to the nearest vertex of the clicked triangle. '
                      'Right click or Esc cancels')
    bl_options = {'REGISTER', 'UNDO'}
    which: EnumProperty(items=[('A', 'A', ''), ('B', 'B', '')])

    def invoke(self, context, event):
        if not addon._bone_sources(context.scene):
            self.report({'ERROR'}, 'Register the observed skull first')
            return {'CANCELLED'}
        context.window_manager.modal_handler_add(self)
        self.report({'INFO'}, f'Click the skull for endpoint {self.which}')
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        from bpy_extras import view3d_utils
        if event.type in {'RIGHTMOUSE', 'ESC'}:
            return {'CANCELLED'}
        if event.type != 'LEFTMOUSE' or event.value != 'PRESS':
            return {'PASS_THROUGH'}
        hit, location, obj, face = False, None, None, None
        for area in context.window.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            for region in area.regions:
                xy = (event.mouse_x - region.x, event.mouse_y - region.y)
                if region.type != 'WINDOW' or not (0 <= xy[0] < region.width and 0 <= xy[1] < region.height):
                    continue
                with context.temp_override(area=area, region=region):
                    view = context.region_data
                    if view is None:
                        continue
                    origin = view3d_utils.region_2d_to_origin_3d(region, view, xy)
                    direction = view3d_utils.region_2d_to_vector_3d(region, view, xy)
                    hit, location, _, obj, face = addon._ray_cast_skull(
                        context.scene, context.evaluated_depsgraph_get(), origin, direction, return_face=True)
        if not hit:
            return {'RUNNING_MODAL'}
        try:
            vertex = place_length_point(context.scene, self.which, obj, face, location,
                                        context.evaluated_depsgraph_get())
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, f'Endpoint {self.which}: {obj.name} vertex {vertex}')
        return {'FINISHED'}


def import_bone_points(context, path):
    """Recreate bone placements from a v3 or v4 marker CSV; every depth in the file is kept.

    Bone points come from the placed rows and from `unused_bones_mm` (placed without
    depth). A placed row's depth follows B1 (spec 5.4c): it is entered when its source
    is documented, or when `confirmed_legacy_depths` lists it. Otherwise it is never
    entered automatically: an automatic legacy source, or no source ('' / 'unspecified')
    with a value above 0, is kept as an unconfirmed legacy value; no source with 0.0 mm
    is not entered (final review C1). A bone-only row listed in `legacy_depths` returns
    as the same unconfirmed legacy value. Directions and reviews are entered again (or
    via the values CSV). All rows are checked before the scene changes; existing
    placements are never replaced.
    """
    from .blender_catalog_migration import ensure_current
    from .catalog import auto_depth_source, canonical_label, canonicalize_keys, placeholder_source
    from .io_csv import confirmed_legacy_labels, read_marker_csv
    from .validation import finite_array
    scene = context.scene
    if not addon._is_mm_scene(scene):
        raise ValueError('Expected metric scene scale 0.001: 1 Blender coordinate = 1 mm')
    _, _, meta = read_marker_csv(path, {}, {})
    if meta['version'] not in (3, 4):
        raise ValueError('Bone points need a v3 or v4 marker CSV')
    unused = meta.get('unused_bones_mm') or {}
    if not isinstance(unused, dict):
        raise ValueError('unused_bones_mm must map marker labels to [x, y, z]')
    # label -> (bone, placed-row record or None, unconfirmed legacy (depth, source, target) or None)
    points = {label: (finite_array(xyz, f'{label} bone', (3,)), None, None)
              for label, xyz in canonicalize_keys(unused).items()}
    for label, bone in meta['bone_positions_mm'].items():
        if label in points:
            raise ValueError(f'{label}: listed as placed and as unused')
        record = meta['marker_records'][label]
        points[label] = (np.asarray(bone, dtype=float), record, None)
    confirmed = confirmed_legacy_labels(meta)
    stray = sorted(label for label in confirmed if points.get(label, (None, None, None))[1] is None)
    if stray:
        raise ValueError('Confirmed legacy depths without a placed row: ' + ', '.join(stray))
    legacy_rows = meta.get('legacy_depths') or {}
    if not isinstance(legacy_rows, dict):
        raise ValueError('legacy_depths must map marker labels to legacy depth records')
    for label, entry in canonicalize_keys(legacy_rows).items():
        if label not in points or points[label][1] is not None:
            raise ValueError(f'{label}: legacy depth without a bone-only row')
        if (not isinstance(entry, dict) or set(entry) != {'depth_mm', 'source', 'target_mm'}
                or type(entry['depth_mm']) not in (int, float) or not isinstance(entry['source'], str)
                or not np.isfinite(entry['depth_mm']) or entry['depth_mm'] < 0):
            raise ValueError(f'{label}: malformed legacy depth')
        target = finite_array(entry['target_mm'], f'{label} legacy target', (3,))
        points[label] = (points[label][0], None, (float(entry['depth_mm']), entry['source'], target))
    items = {canonical_label(m.label): m for m in scene.gnm_markers}
    occupied = [label for label in points if label in items and
                (items[label].bone_empty or items[label].target_empty or items[label].peg_object)]
    if occupied:
        raise ValueError('Markers already placed; no existing placement will be replaced: ' + ', '.join(occupied))
    unknown = [label for label in points if label not in items and label not in addon._VERTEX_DATA.LABEL_TO_VERTEX]
    if unknown:
        raise ValueError('Add these case markers before importing: ' + ', '.join(unknown))
    # An old scene is migrated (then stamped) before this import writes into it.
    ensure_current(scene)
    for label in points:
        if label not in items:
            addon._add_marker(scene, label)
    # Adding rows can reallocate the collection; look the items up again.
    items = {canonical_label(m.label): m for m in scene.gnm_markers}
    for label, (bone, record, legacy) in points.items():
        item = items[label]
        for attr, prefix in (('bone_empty', 'GNM_OS_'), ('target_empty', 'GNM_PIELE_')):
            obj = blender_marker_display.new_point(scene, prefix + item.label, bone.tolist(),
                                                   scene.gnm_settings.marker_size_mm)
            setattr(item, attr, obj)
        axis, depth, source = None, None, ''
        if record is not None:
            item.bone_status, item.marker_notes = record['bone_status'], record['marker_notes']
            for key, name in (('bone_source_id', 'gnm_bone_source_id'),
                              ('bone_source_geometry_sha256', 'gnm_source_sha256_at_placement')):
                if record[key]:
                    item.bone_empty[name] = record[key]
            offset = Vector(record['target_xyz_mm']) - Vector(bone.tolist())
            axis = offset.normalized() if offset.length > 1e-9 else None
            depth = record.get('tissue_depth_mm')
            # The reader spells an empty source 'unspecified'.
            source = '' if record['tissue_source'] == 'unspecified' else record['tissue_source'].strip()
        elif legacy is not None:
            offset = Vector(legacy[2].tolist()) - Vector(bone.tolist())
            axis = offset.normalized() if offset.length > 1e-9 else None
        if depth is not None or legacy is not None:
            # The file's value and source are kept as they are; no object moves yet.
            batch, addon._MARKER_DEPTH_BATCH = addon._MARKER_DEPTH_BATCH, True
            try:
                if depth is not None:
                    item.tissue_depth_mm = depth
                    if source:
                        item.tissue_source = source
                    if label not in confirmed and placeholder_source(source) and depth > 0:
                        # A value without a source, as older code wrote it: unconfirmed legacy.
                        item.legacy_default_depth = True
                else:
                    # Still unconfirmed: never entered here; legacy_depth() reports it.
                    item.tissue_depth_mm, legacy_source = legacy[0], legacy[1]
                    if legacy_source:
                        item.tissue_source = legacy_source
                    item.legacy_default_depth = not auto_depth_source(legacy_source) and (
                        legacy[0] > 0 or not placeholder_source(legacy_source))
            finally:
                addon._MARKER_DEPTH_BATCH = batch
        context.view_layer.update()
        # Without a recorded target, a legacy value keeps its target on the bone.
        if axis is not None or (item.tissue_depth_mm > 0 and legacy is None):
            # Same rule as a fresh placement: the current depth (0.0 without one) along the axis.
            blender_marker_normals.set_direction(item, axis if axis is not None else
                                                 Vector(item.bone_empty.get('gnm_normal', (0, 0, 1))),
                                                 scene.gnm_settings.peg_thickness_mm)
        if depth is not None and (label in confirmed or not (auto_depth_source(source) or placeholder_source(source))):
            set_entered_depth(item, depth)
        apply_target(item)
    addon._refresh_marker_objects(scene)
    addon._request_refit(scene)
    return len(points)


class GNM_OT_import_marker_csv(Operator):
    bl_idname = 'gnm.import_marker_csv'
    bl_label = 'Import marker bone points (v3 CSV)'
    bl_description = ('Place markers at the bone points of a v3 marker CSV. Depths return as entered, except '
                      'values an older version may have filled in (automatic legacy source, or no source) that '
                      'the file does not record as confirmed: they wait for confirmation in Markers. '
                      'Existing placements are kept')
    bl_options = {'REGISTER', 'UNDO'}
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default='*.csv', options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        try:
            count = import_bone_points(context, bpy.path.abspath(self.filepath))
        except (ValueError, OSError, KeyError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, f'Placed {count} bone points; review their depths in Markers')
        return {'FINISHED'}


class GNM_OT_confirm_legacy_depth(Operator):
    bl_idname = 'gnm.confirm_legacy_depth'
    bl_label = 'Confirm'
    bl_description = 'Keep the legacy depth of the selected marker, and its source, as an entered value'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        item = selected(context.scene) if hasattr(context.scene, 'gnm_markers') else None
        return item is not None and legacy_depth(item) is not None

    def execute(self, context):
        confirm_legacy(context.scene, [selected(context.scene)])
        return {'FINISHED'}


class GNM_OT_confirm_all_legacy_depths(Operator):
    bl_idname = 'gnm.confirm_all_legacy_depths'
    bl_label = 'Confirm all legacy values'
    bl_description = 'Keep every unconfirmed legacy depth, and its source, as an entered value'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return (hasattr(context.scene, 'gnm_markers')
                and any(legacy_depth(item) is not None for item in context.scene.gnm_markers))

    def execute(self, context):
        count = confirm_legacy(context.scene, list(context.scene.gnm_markers))
        self.report({'INFO'}, f'Confirmed {count} legacy depths')
        return {'FINISHED'}


def loaded_model(scene):
    if (addon._LIVE.model is None or addon._LIVE.case_token != addon._case_token(scene)
            or not scene.workflow.verified_path or scene.workflow.verified_path != bpy.path.abspath(scene.gnm_live.npz_path)):
        raise ValueError('Load the GNM model for this scene')
    return addon._LIVE.model


def show_result(scene, model, vertices):
    w = scene.workflow
    obj = w.preview_object
    if not obj or obj.name not in scene.objects:
        mesh = bpy.data.meshes.new('GNM donor preview')
        mesh.from_pydata(vertices.tolist(), [], model.triangles.tolist())
        obj = bpy.data.objects.new('GNM donor preview', mesh)
        obj['gnm_generated'] = True
        addon._gnm_collection().objects.link(obj)
        w.preview_object = obj
        addon._sync_gnm_to_right_local_view(bpy.context)
    obj.data.vertices.foreach_set('co', np.asarray(vertices, dtype=np.float32).ravel())
    obj.data.update()
    obj.matrix_world = Matrix.Identity(4)
    obj.hide_set(False)
    donor = scene.objects.get(addon._case_name(addon.GNM_MESH_NAME, scene))
    if donor and not donor.hide_get():
        donor.hide_set(True)
        donor['gnm_hidden_for_donor_preview'] = True
    addon._update_ghosts_from_fit(scene, vertices, 1., np.eye(3), np.zeros(3))
    return obj


def hide_preview(scene):
    obj = scene.workflow.preview_object
    if obj and obj.name in bpy.context.view_layer.objects and not obj.hide_get():
        obj.hide_set(True)
    if scene.gnm_settings.case_id:
        donor = scene.objects.get(addon._case_name(addon.GNM_MESH_NAME, scene))
        if donor and donor.get('gnm_hidden_for_donor_preview') and donor.name in bpy.context.view_layer.objects:
            donor.hide_set(False)
            del donor['gnm_hidden_for_donor_preview']
            if addon._LIVE.model and not scene.gnm_live.live_active:
                addon._ensure_ghosts(bpy.context)


def preview_tick():
    global _preview_key
    stamp_layout()
    scene = bpy.context.scene
    if scene is None or not hasattr(scene, 'workflow'):
        return .5
    w = scene.workflow
    if w.verified_path and scene.gnm_settings.case_id:
        donor = scene.objects.get(addon._case_name(addon.GNM_MESH_NAME, scene))
        blender_mapping.topology_matches(donor, w.topology_hash, refresh=True)
    hashes = blender_placement.source_hashes(scene, refresh=True)
    preview_step = workflow.step_key(w.step) in workflow.PREVIEW_STEPS
    if not w.preview or not preview_step or scene.gnm_live.live_active:
        sync_colours(scene, hashes)
        before = w.step < workflow.number(workflow.PREVIEW_STEPS[0])
        if w.preview_object and ((not w.preview and preview_step) or before or scene.gnm_live.live_active):
            hide_preview(scene)
        _preview_key = None
        return .35
    key = None
    try:
        for item in scene.gnm_markers:
            if item.is_placed and 'gnm_manual_anchor' in item.bone_empty:
                bone = item.bone_empty
                moved = (bone.matrix_world.translation - Vector(bone['gnm_manual_anchor'])).length > 1e-5
                unchanged_target = (item.target_empty.matrix_world.translation - Vector(bone['gnm_manual_target'])).length < 1e-5
                if moved and unchanged_target:
                    apply_target(item)
        state = snapshot(scene)
        sync_colours(scene, hashes, state['markers'])
        model = loaded_model(scene)
        if not state['donor_verified']:
            raise ValueError('Load and verify the GNM donor')
        for label, row in state['markers'].items():
            if row['included'] and row['placed'] and not row['mapping_reviewed']:
                raise ValueError(f'{label}: Review skin correspondence')
            if row['placement_issue']:
                raise ValueError(f"{label}: {row['placement_issue']}")
        key = (scene.as_pointer(), workflow.input_digest(state))
        if key != _preview_key:
            _preview_key = key
            addon._refresh_ghosts(scene, colours_synced=True)
            start = time.perf_counter()
            vertices, _, report = guided_solver.deform_case(model, state)
            show_result(scene, model, vertices)
            w.preview_pairs = json.dumps(report['pairs'])
            w.preview_protection = json.dumps({'inputs': key[1], 'markers': report['protected_markers']})
            status = f'{(time.perf_counter() - start) * 1000:.0f} ms'
            flagged = [label for label, row in report['markers'].items() if row.get('flagged')]
            if flagged:
                status += ' · over the z limit: ' + ', '.join(flagged)
            w.preview_status = status
    except (ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
        # Retry when a stale placement recovers, but do not repeatedly solve
        # identical validly placed inputs that the numerical solver rejected.
        _preview_key = key
        if w.preview_object:
            hide_preview(scene)
        if w.preview_pairs:
            w.preview_pairs = ''
        if w.preview_protection:
            w.preview_protection = ''
        if w.preview_status != str(exc):
            w.preview_status = str(exc)
    return .08


def geometry_receipt(scene):
    manifest = addon._source_manifest(scene, bpy.context.evaluated_depsgraph_get())
    return {r['id']: r['geometry_sha256'] for r in manifest}


def exterior_clearance(scene, skin):
    """Assign each exterior vertex to its nearest enabled observed source before using its normal."""
    graph = bpy.context.evaluated_depsgraph_get()
    minimum = np.full(len(skin), np.inf)
    owner = np.full(len(skin), -1, dtype=int)
    signed = np.full(len(skin), np.nan)
    hashes = {}
    sources = []
    for source_index, row in enumerate(addon._bone_sources(scene)):
        points, triangles, sha, _ = blender_sources.source_geometry(row.source_object, graph, row.flip_normals)
        hashes[row.uid] = sha
        sources.append(dict(id=row.uid, name=row.source_object.name, anatomy=row.anatomy,
                            normals_reviewed=row.normals_reviewed))
        tree = BVHTree.FromPolygons(points.tolist(), triangles.tolist(), all_triangles=True)
        for index, point in enumerate(skin):
            closest, normal, _, distance = tree.find_nearest(point)
            if closest is None:
                continue
            # For coincident fragments, an unreviewed normal must not acquire a
            # sign merely because its source happened to be registered second.
            if distance < minimum[index] or (distance == minimum[index] and not row.normals_reviewed):
                minimum[index] = distance
                owner[index] = source_index
                signed[index] = (Vector(point) - closest).dot(normal) if row.normals_reviewed and normal.length_squared else np.nan
    tested = np.isfinite(signed)
    negative = signed < -.05
    for index, source in enumerate(sources):
        assigned = owner == index
        source.update(nearest_vertices=int(assigned.sum()), tested_vertices=int((assigned & tested).sum()),
                      negative_vertices=int((assigned & negative).sum()))
    tested_count = int(tested.sum())
    status = 'not_assessed' if not tested_count else 'assessed'
    if tested_count and (tested_count != len(skin) or any(not s['normals_reviewed'] for s in sources)):
        status = 'partial'
    return dict(status=status, surface='skin_exterior', exterior_vertices=len(skin), tested_vertices=tested_count,
                negative_vertices=int(negative.sum()) if tested_count else None, tolerance_mm=.05, sources=sources,
                method='Signed local distance to the nearest enabled observed bone surface',
                interpretation='Vertex counts describe the distance queries. Anatomical coverage and solid containment are unverified.'), hashes


def record_eye_age(scene):
    """With the eyes in the fit, read the age file now, as tissue Apply and the marker export do.

    Diagnostics is an explicit action, so the guided state it digests carries the declared age
    and the first export is not refused only because the age was never Applied.
    """
    if addon._core_module('blender_craniometry').eyes_in_fit(scene):
        addon._core_module('blender_tissue').scene_age_metadata(scene)


def diagnose(scene):
    require_current_case(scene)
    record_eye_age(scene)
    state = snapshot(scene, verify_placements=True)
    workflow.require_ready(state, through='marker_checks')
    workflow.require_correspondences(state)
    model = loaded_model(scene)
    donor = scene.objects.get(addon._case_name(addon.GNM_MESH_NAME, scene))
    if not donor or not np.array_equal(blender_postfit.topology(donor.data), model.triangles):
        raise ValueError('GNM mesh topology differs from the loaded asset')
    vertices, _, report = guided_solver.deform_case(model, state, diagnostic=True)
    clearance, hashes = exterior_clearance(scene, vertices[model.group_mask('skin_exterior')])
    for source in clearance['sources']:
        if not source['normals_reviewed']:
            report['findings'].append(dict(message=f"Review exterior normals: {source['name']}"))
    if clearance['tested_vertices'] < clearance['exterior_vertices']:
        report['findings'].append(dict(message='Bone clearance unassessed for part or all of the exterior skin'))
    penetrations = clearance['negative_vertices']
    report.update(inputs=workflow.input_digest(state), geometry=hashes,
                  bone_clearance=clearance,
                  tested_skin_vertices=clearance['tested_vertices'], negative_clearance_vertices=penetrations)
    if penetrations:
        report['findings'].append(dict(message=f'{penetrations} skin vertices behind nearest bone surface'))
    if scene.gnm_live.live_active:
        addon._stop_live()
    show_result(scene, model, vertices)
    scene.workflow.diagnostic = json.dumps(report, sort_keys=True, allow_nan=False)
    return report


def checked_state(scene):
    require_current_case(scene)
    state = snapshot(scene, verify_placements=True)
    workflow.require_ready(state)
    if state['diagnostic']['geometry'] != geometry_receipt(scene):
        raise ValueError('Bone geometry changed. Run diagnostics again')
    donor = scene.objects.get(addon._case_name(addon.GNM_MESH_NAME, scene))
    if donor is None or not np.array_equal(blender_postfit.topology(donor.data), loaded_model(scene).triangles):
        raise ValueError('Reload the verified donor topology')
    state['second_reviewed'] = bool(state['reviewer'].strip() and state['reviewed_inputs'] ==
        workflow.digest([state['reviewer'], state['diagnostic'], state['acknowledgement']]))
    return state


class GNM_OT_workflow_action(Operator):
    bl_idname = 'gnm.workflow_action'
    bl_label = 'Workflow action'
    bl_options = {'REGISTER', 'UNDO'}
    action: StringProperty()
    step: IntProperty(min=1, max=len(workflow.STEPS))
    label: StringProperty()

    @classmethod
    def description(cls, context, properties):
        if properties.action == 'GO':
            title = bpy.app.translations.pgettext_iface(workflow.STEPS[properties.step - 1].title)
            return f'{title} · {properties.label}' if properties.label else title
        if properties.action == 'PAIR' and context:
            item = selected(context.scene)
            if item and item.wf_direction == 'VECTOR':
                return bpy.app.translations.pgettext_iface(
                    'Copy the same world vector to the partner. Check its direction on the opposite side')
        return bpy.app.translations.pgettext_iface({
            'NEXT': 'Next step', 'NORMAL': 'Review surface normal', 'ACCEPT': 'Accept listed findings',
            'REVIEWER': 'Record second review', 'DIAGNOSE': 'Run diagnostics',
            'PAIR': 'Copy values to partner', 'TARGET': 'Apply manual target'}.get(properties.action, 'Review'))

    def execute(self, context):
        scene = context.scene
        try:
            require_current_case(scene)
            if self.action == 'GO':
                scene.workflow.step = self.step
                index = scene.gnm_markers.find(self.label)
                if index >= 0:
                    scene.gnm_marker_active_index = index
                    obj = scene.gnm_markers[index].bone_empty
                    if obj and obj.visible_get():
                        context.view_layer.objects.active = obj
                        obj.select_set(True)
            elif self.action == 'BONE_POINT':
                index = scene.gnm_cranial_points.find(self.label)
                if index < 0:
                    raise ValueError('Cranial point is missing')
                scene.gnm_craniometry.active_point = index
                scene.workflow.step = workflow.number('craniometry')
            elif self.action == 'MANUAL_PREVIEW':
                if scene.gnm_live.live_active:
                    addon._stop_live()
                scene.workflow.preview = True
                preview_tick()
            elif self.action == 'NEXT':
                step = scene.workflow.step
                workflow.require_ready(snapshot(scene, verify_placements=step >= workflow.number('markers'),
                                                verify_donor=step >= workflow.number('gnm_fit')), through=step)
                if workflow.step_key(step) == workflow.LAST:
                    result = bpy.ops.gnm.workflow_export('INVOKE_DEFAULT')
                    return {'CANCELLED'} if 'CANCELLED' in result else {'FINISHED'}
                scene.workflow.step += 1
            elif self.action == 'DIAGNOSE':
                diagnose(scene)
            elif self.action == 'PAIR':
                item = selected(scene)
                pair = addon._pair_label(item.label) if item else None
                if not pair or not scene.gnm_markers.get(pair):
                    raise ValueError('Select a bilateral marker with a defined partner')
                set_rows(scene, {pair: values(item)})
            elif self.action == 'TARGET':
                apply_target(selected(scene))
            else:
                toggle_review(scene, self.action)
        except (ValueError, OSError, RuntimeError, np.linalg.LinAlgError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class GNM_OT_workflow_export(Operator):
    bl_idname = 'gnm.workflow_export'
    bl_label = 'Export reviewed bundle'
    filepath: StringProperty(subtype='FILE_PATH', default='gnm_case.zip')
    check_existing: BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        try:
            self.filepath = str(blender_export_paths.export_file(context.scene, self.filepath, 'gnm_case.zip'))
        except (ValueError, OSError) as exc:
            self.report({'ERROR'}, blender_export_paths.error_message(exc, self.filepath))
            return {'CANCELLED'}
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        scene = context.scene
        try:
            state = checked_state(scene)
            path = blender_export_paths.export_file(scene, self.filepath, 'gnm_case.zip')
            model = loaded_model(scene)
            # The solver face (displacement from the posed mean face), or the signed donor face on replay.
            vertices, magnitudes, report = guided_solver.deform_case(model, state)
            with tempfile.TemporaryDirectory(dir=path.parent) as directory:
                folder = Path(directory)
                addon._export_markers(scene, str(folder/'markers.csv'), workflow_state=state)
                export_obj(folder/'face.obj', vertices, model.triangles)
                export_heatmap_ply(folder/'displacement.ply', vertices, model.triangles, magnitudes)
                (folder/'review.json').write_text(json.dumps(state, indent=2, ensure_ascii=False,
                                                            allow_nan=False), encoding='utf8')
                files = sorted(folder.iterdir())
                fit = (dict(donor_revision=state['settings']['donor_revision'])
                       if state['method'] == workflow.DONOR_METHOD else
                       dict(solver_revision=state['settings']['solver_revision'], acceptance=report['acceptance']))
                checklist = dict(method=state['method'], **fit,
                                 steps=[s.title for s in workflow.STEPS], reviewer=state['reviewer'],
                                 second_reviewed=state['second_reviewed'],
                                 accepted_findings=state['acknowledgement'],
                                 bone_clearance_status=state['diagnostic']['bone_clearance']['status'],
                                 self_contact_status=state['diagnostic']['self_contacts']['status'],
                                 sha256={p.name: sha256_file(p) for p in files})
                manifest = folder/'checklist.json'
                manifest.write_text(json.dumps(checklist, indent=2, ensure_ascii=False), encoding='utf8')
                archive = folder/'bundle.tmp'
                with ZipFile(archive, 'w', ZIP_DEFLATED) as out:
                    for p in [*files, manifest]:
                        out.write(p, p.name)
                os.replace(archive, path)
            scene.workflow.export_key = workflow.digest(state['diagnostic'])
        except (ValueError, OSError, RuntimeError, np.linalg.LinAlgError) as exc:
            self.report({'ERROR'}, blender_export_paths.error_message(exc, self.filepath))
            return {'CANCELLED'}
        return {'FINISHED'}


@bpy.app.handlers.persistent
def geometry_changed(scene, graph):
    blender_mapping.invalidate(graph)
    blender_placement.invalidate(graph)
    if not hasattr(scene, 'workflow') or not scene.workflow.diagnostic:
        return
    tracked = {r.source_object for r in scene.gnm_bone_sources if r.enabled and r.source_object}
    tracked.update(obj.data for obj in list(tracked))
    if any(update.is_updated_geometry and update.id.original in tracked for update in graph.updates):
        scene.workflow.diagnostic = ''


def has_case_data(scene):
    """Whether the scene holds a case (markers, a case ID or registered bone)."""
    return bool(len(scene.gnm_markers) or scene.gnm_settings.case_id.strip() or len(scene.gnm_bone_sources))


def refuse_if_old(scene):
    """Mark a case recorded before the reordered workflow as refused (on open); True when refused."""
    w = getattr(scene, 'workflow', None)
    if w is None:
        return False
    if not w.refused and w.layout_version < workflow.SOLVER_STATE_SCHEMA and has_case_data(scene):
        w.refused = True
    return w.refused


def require_current_case(scene):
    if scene.workflow.refused:
        raise ValueError(workflow.OLD_CASE)


@bpy.app.handlers.persistent
def refuse_old_cases(*_):
    """On open (before the add-on's scene migration): refuse every case saved without the layout stamp;
    every other case is current and is stamped at once."""
    for scene in bpy.data.scenes:
        if scene.library is None:
            refuse_if_old(scene)
    stamp_layout()


@bpy.app.handlers.persistent
def stamp_layout(*_):
    """Record the workflow layout of every case that is not refused: on open, while it is worked on (the
    live timer) and on save. Blender's autosave runs no save handler, so the stamp must already be in
    the scene; without it a recovered autosave of a current case would be refused."""
    for scene in bpy.data.scenes:
        w = getattr(scene, 'workflow', None)
        if (scene.library is None and w is not None and not w.refused
                and w.layout_version != workflow.SOLVER_STATE_SCHEMA):
            w.layout_version = workflow.SOLVER_STATE_SCHEMA


class GNM_OT_new_case_scene(Operator):
    bl_idname = 'gnm.new_case_scene'
    bl_label = 'New case'
    bl_description = 'Start a new case in a new scene; the refused old case stays in the file unchanged'

    def execute(self, context):
        scene = bpy.data.scenes.new('GNM case')
        scene.workflow.layout_version = workflow.SOLVER_STATE_SCHEMA
        context.window.scene = scene
        return {'FINISHED'}


CLASSES = (GNMWorkflow, GNM_OT_new_case_scene, GNM_OT_pick_length_point, GNM_OT_workflow_values, GNM_OT_import_marker_csv, GNM_OT_confirm_legacy_depth,
           GNM_OT_confirm_all_legacy_depths, GNM_OT_workflow_action, GNM_OT_workflow_export)


def register(module):
    global addon
    from . import workflow_ui
    addon = module
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.workflow = PointerProperty(type=GNMWorkflow)
    workflow_ui.register()
    bpy.app.handlers.depsgraph_update_post.append(geometry_changed)
    bpy.app.handlers.save_pre.append(stamp_layout)
    bpy.app.handlers.load_post.insert(0, refuse_old_cases)
    for handlers in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        handlers.append(blender_placement.reset)
        handlers.append(blender_mapping.reset)
    bpy.app.timers.register(preview_tick, first_interval=.5, persistent=True)


def unregister():
    global addon, _preview_key
    from . import workflow_ui
    if bpy.app.timers.is_registered(preview_tick):
        bpy.app.timers.unregister(preview_tick)
    bpy.app.handlers.depsgraph_update_post.remove(geometry_changed)
    if stamp_layout in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(stamp_layout)
    if refuse_old_cases in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(refuse_old_cases)
    for handlers in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        handlers.remove(blender_placement.reset)
        handlers.remove(blender_mapping.reset)
    blender_mapping.reset()
    blender_placement.reset()
    workflow_ui.unregister()
    del bpy.types.Scene.workflow
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    addon, _preview_key = None, None
