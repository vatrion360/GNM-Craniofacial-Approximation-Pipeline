"""GNM Craniofacial Markers 23.1.0 / software package 5.4.0.

Install the complete ZIP built with tools/build_addon.py. The bundled numerical
core is imported under the add-on namespace. Optional previews run serially in
Blender's main thread and may pause the UI; final fitting uses a separate Python
process polled by a timer. No background Python thread calls Blender APIs.

No tissue depth is built in: only depths the user enters reach the fit. Built-in
weights and skin-vertex correspondences are inherited research heuristics, not a
validated anatomical standard. Review tissue sources, target
directions and landmark definitions before casework. Export v4 preserves bone
positions, skin targets, per-marker sigma, constraint and surface normal, manual
vertex overrides and model provenance. Preview, finalization and the offline CLI
fit through the same unified statistical solver (cranio.solver).
"""

import csv
import os
import datetime
from pathlib import Path
import tempfile
from functools import lru_cache
# V13: module standard suplimentare pentru workflow-ul live.
import json
import shutil
import sys
import threading
import time
import textwrap
import bpy
import bmesh
import numpy as np  # livrat cu Blender (fitul live e numpy-pur, fara scipy)
from mathutils import Matrix, Vector, kdtree
from bpy.props import (
    StringProperty, FloatProperty, IntProperty, PointerProperty,
    CollectionProperty, EnumProperty, BoolProperty,
)
from bpy.types import PropertyGroup, Operator
from bpy_extras import view3d_utils

bl_info = {
    "name": "GNM Scientific Markers",
    "author": "VATRION",
    "version": (23, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > GNM Markers",
    "category": "3D View",
}

# -----------------------------------------------------------------------
# BAZA DE DATE MARKERI
# -----------------------------------------------------------------------
def _core_module(name):
    import importlib
    # ZIP vendors the numerical package under this add-on namespace. Never
    # evict unrelated modules or infer executable code paths from model paths.
    return importlib.import_module((__package__ + ".cranio." if __package__ else "cranio.") + name)


# One canonical registry supplies the GUI and offline pipeline.
_MARKER_DATA = _core_module('landmarks')
_VERTEX_DATA = _core_module('backend.gnm_backend')
_MAPPING = _core_module('mapping')
_CATALOG = _core_module('catalog')

def _encode_index(v_id: int, is_exact: bool) -> int:
    return -(v_id + 1) if is_exact else v_id


def _add_marker(scene, label):
    """Append one unplaced catalogue marker: no depth, no source, catalogue type."""
    item = scene.gnm_markers.add()
    item.name = item.label = label
    item.gnm_index = _encode_index(_VERTEX_DATA.LABEL_TO_VERTEX[label], True)
    item.side = _MARKER_DATA.side_of(label)
    row = _CATALOG.BY_ID.get(label)
    item.wf_kind = row.type if row is not None and row.type else 'NONE'
    return item

def _get_or_create_material(name: str, color: tuple):
    """Returneaza materialul cu numele dat, creandu-l daca nu exista deja.
    Folosit doar pentru distinctia vizuala os-original vs. os-reconstruit."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = color
    return mat

def _pair_label(label: str):
    """Returneaza eticheta perechii contralaterale (Right<->Left) pentru un marker
    lateral, sau None daca eticheta e a unui marker median (fara pereche)."""
    return _MARKER_DATA.pair_label(label)

def _plane_markers(scene):
    return [item for item in scene.gnm_markers
            if item.side == 0 and item.bone_empty is not None
            and item.use_for_plane and item.bone_status == 'observed'
            and not item.bone_empty.get('gnm_repaired_face')
            and item.label not in _MARKER_DATA.MANDIBULAR_LANDMARKS]


def _fit_midsagittal_plane(scene):
    """Observed cranial references only; detached mandible cannot tilt the plane."""
    plane_object = scene.gnm_settings.restoration_plane_object
    if plane_object is not None:
        try:
            return _core_module('blender_restoration').object_plane(plane_object)
        except ValueError:
            return None
    points = [item.bone_empty.matrix_world.translation[:] for item in _plane_markers(scene)]
    try:
        centre, normal, rms = _core_module('restoration').fit_reference_plane(points)
        return Vector(centre), Vector(normal), rms
    except (ValueError, np.linalg.LinAlgError):
        return None

def _compute_asymmetry_rows(scene, plane_co, normal):
    """Pentru fiecare pereche Dr/St deja plasata complet, calculeaza distanta
    fiecareia fata de planul dat si diferenta dintre cele doua parti.
    Returneaza o lista de (nume_baza, dist_dr, dist_st, diferenta), sortata
    descrescator dupa diferenta (cele mai asimetrice primele)."""
    markers_by_label = {m.label: m for m in scene.gnm_markers}
    seen = set()
    rows = []
    for item in scene.gnm_markers:
        if item.side not in (-1, 1):
            continue
        if item.label in _MARKER_DATA.MANDIBULAR_LANDMARKS and not scene.gnm_settings.mandible_aligned:
            continue
        if item.label in seen:
            continue
        pair_lbl = _pair_label(item.label)
        seen.add(item.label)
        if pair_lbl:
            seen.add(pair_lbl)
        pair_item = markers_by_label.get(pair_lbl) if pair_lbl else None

        if item.bone_empty is None or pair_item is None or pair_item.bone_empty is None:
            continue

        base_name = item.label.replace("_Right", "").replace("_Left", "")
        dr_item = item if item.side == -1 else pair_item
        st_item = pair_item if item.side == -1 else item

        d_dr = abs((dr_item.bone_empty.matrix_world.translation - plane_co).dot(normal))
        d_st = abs((st_item.bone_empty.matrix_world.translation - plane_co).dot(normal))
        rows.append((base_name, d_dr, d_st, abs(d_dr - d_st)))

    rows.sort(key=lambda r: -r[3])
    return rows

def _estimate_facial_axes(scene):
    """Estimeaza un sistem de axe aproximativ pentru craniu (dreapta, sus,
    fata), folosind markerii deja plasati - necesar ca sa pozitionam camera
    de documentare consistent, indiferent de orientarea globala a craniului
    dupa import.

    'Dreapta' vine din normala planului medio-sagital (deja validata).
    'Sus' e presupus Z global (craniul e de regula importat aproximativ
    vertical). 'Fata' e estimata din Glabella/Nasion (anterior) fata de
    media Eurion_Right/Left (cel mai apropiat proxy posterior disponibil in
    setul curent de markeri - nu exista un landmark strict posterior, deci
    aceasta axa e o aproximare, nu o masuratoare riguroasa).

    Returneaza (centru, axa_dreapta, axa_sus, axa_fata) sau None daca nu sunt
    destui markeri pentru o estimare rezonabila.
    """
    from mathutils import Vector

    plane = _fit_midsagittal_plane(scene)
    if plane is None:
        return None
    plane_co, right_axis, _ = plane
    up_axis = Vector((0.0, 0.0, 1.0))

    markers_by_label = {m.label: m for m in scene.gnm_markers}
    anterior_pts = [
        markers_by_label[lbl].bone_empty.matrix_world.translation
        for lbl in ("Glabella", "Nasion")
        if lbl in markers_by_label and markers_by_label[lbl].bone_empty is not None
    ]
    posterior_pts = [
        markers_by_label[lbl].bone_empty.matrix_world.translation
        for lbl in ("Eurion_Right", "Eurion_Left")
        if lbl in markers_by_label and markers_by_label[lbl].bone_empty is not None
    ]
    if not anterior_pts or not posterior_pts:
        return None

    anterior_avg = sum(anterior_pts, Vector()) / len(anterior_pts)
    posterior_avg = sum(posterior_pts, Vector()) / len(posterior_pts)
    forward_axis = (anterior_avg - posterior_avg).normalized()

    return plane_co, right_axis, up_axis, forward_axis

# -----------------------------------------------------------------------
# PROPRIETATI
# -----------------------------------------------------------------------
def _case_token(scene):
    import uuid
    if not scene.gnm_settings.case_id:
        scene.gnm_settings.case_id = uuid.uuid4().hex
    return (int(scene.as_pointer()), scene.gnm_settings.case_id)


def _bind_case(scene):
    token = _case_token(scene)
    if _LIVE.case_token != token:
        _stop_live()
        _LIVE.__init__()
        _LIVE.case_token, _LIVE.scene_name = token, scene.name


def _source_changed(self, context):
    _MANIFEST_CACHE.clear()
    if context and context.scene and _LIVE.case_token == _case_token(context.scene):
        _LIVE.geometry_epoch += 1
        _LIVE.skull, _LIVE.last_c, _LIVE.pending, _LIVE.result = None, None, None, None
        _LIVE.refit_requested_at = None
        context.scene.gnm_live.skull_status = 'Bone sources changed; prepare again'


class GNMBoneSource(PropertyGroup):
    uid: StringProperty()
    source_object: PointerProperty(type=bpy.types.Object, update=_source_changed)
    enabled: BoolProperty(name='Use', default=True, update=_source_changed)
    use_dense: BoolProperty(name='Dense', default=True, update=_source_changed)
    normals_reviewed: BoolProperty(name='Exterior normals reviewed', default=False, update=_source_changed)
    flip_normals: BoolProperty(name='Reverse normals', default=False, update=_source_changed)
    anatomy: EnumProperty(name='Anatomy', items=[('CRANIUM', 'Cranium', ''), ('NASAL', 'Nasal', ''),
        ('MANDIBLE', 'Mandible', ''), ('MIXED', 'Mixed / unclassified', '')], default='MIXED', update=_source_changed)


def _bone_sources(scene, dense=False):
    rows = []
    for row in scene.gnm_bone_sources:
        if not row.enabled or (dense and not row.use_dense):
            continue
        obj = row.source_object
        if (obj is None or obj.name not in scene.objects or _core_module('blender_sources').generated_surface(obj)
                or any(r.donor_reference==obj for r in scene.gnm_restoration_regions)):
            raise ValueError('Registered bone source is missing or is generated geometry')
        rows.append(row)
    return rows


def _register_bone_source(scene, obj):
    import uuid
    if any(r.donor_reference==obj for r in scene.gnm_restoration_regions):
        raise ValueError('Known external donor reference cannot be registered as observed case bone')
    if obj.type != 'MESH' or _core_module('blender_sources').generated_surface(obj):
        raise ValueError('Register preserved bone only; generated faces, pegs and inferred patches are excluded')
    row = next((row for row in scene.gnm_bone_sources if row.source_object == obj), None)
    if row is None:
        row = scene.gnm_bone_sources.add()
        row.uid, row.source_object = uuid.uuid4().hex, obj
    return row


class GNM_OT_register_bone_sources(Operator):
    bl_idname = 'gnm.register_bone_sources'
    bl_label = 'Register Selected Preserved Bones'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            selected = [o for o in context.selected_objects if o.type == 'MESH']
            if not selected or any(_core_module('blender_sources').generated_surface(o) for o in selected):
                raise ValueError('Select preserved bone meshes only')
            for obj in selected:
                _register_bone_source(context.scene, obj)
            return {'FINISHED'}
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


# Geometry digests of the live timer's snapshot only, so an unchanged skull is hashed once and
# not on every refit. An entry is keyed by scene, source, object, mesh and normal flip; it goes
# when the depsgraph reports a geometry or transform update of its object or mesh (the rule of
# blender_placement's placement hashes), on any frame change (keyframed or driven sources move
# without such an update), on any bone-source setting change, and on load, undo and redo.
# Every explicit action (finalize, diagnostics, export, the offline fit) builds its snapshot and
# documents with a fresh manifest: only _live_timer_tick passes cached=True.
_MANIFEST_CACHE = {}


@bpy.app.handlers.persistent
def _reset_manifest_cache(*_args):
    _MANIFEST_CACHE.clear()


def _invalidate_manifest_cache(graph):
    if not _MANIFEST_CACHE:
        return
    changed = {update.id.original.as_pointer() for update in graph.updates
               if update.is_updated_geometry or update.is_updated_transform}
    for key in list(_MANIFEST_CACHE):
        if key[2] in changed or key[3] in changed:
            del _MANIFEST_CACHE[key]


@bpy.app.handlers.persistent
def _manifest_cache_on_depsgraph(_scene, depsgraph):
    """Always installed (live preview on or off), so a restarted preview never reuses a stale digest."""
    _invalidate_manifest_cache(depsgraph)


_MANIFEST_HANDLERS = (('depsgraph_update_post', _manifest_cache_on_depsgraph),
                      ('frame_change_post', _reset_manifest_cache), ('load_post', _reset_manifest_cache),
                      ('undo_post', _reset_manifest_cache), ('redo_post', _reset_manifest_cache))


def _remove_manifest_handlers():
    for kind, handler in _MANIFEST_HANDLERS:
        handlers = getattr(bpy.app.handlers, kind)
        for h in list(handlers):
            if getattr(h, '__name__', '') == handler.__name__:
                handlers.remove(h)


def _source_manifest(scene, depsgraph, *, cached=False):
    """One row per enabled registered bone source, with its evaluated geometry SHA-256.

    `cached` (the live timer's snapshot only) reuses a digest that nothing has invalidated; the
    source checks of source_geometry run first on every call, cached or not.
    """
    sources = _core_module('blender_sources')
    rows = []
    for row in _bone_sources(scene):
        obj = row.source_object
        sources.require_source(obj)  # before the key: a non-mesh source is a ValueError
        key = (scene.as_pointer(), row.uid, obj.as_pointer(), obj.data.as_pointer(), bool(row.flip_normals))
        entry = _MANIFEST_CACHE.get(key) if cached else None
        if entry is None:
            _, _, digest, transform = sources.source_geometry(obj, depsgraph, row.flip_normals)
            if cached:
                _MANIFEST_CACHE[key] = (digest, transform)
        else:
            digest, transform = entry
            transform = [list(r) for r in transform]
        rows.append(dict(id=row.uid, name=obj.name, geometry_sha256=digest, evaluated_world_matrix=transform,
            anatomy=row.anatomy, use_dense=row.use_dense, normals_reviewed=row.normals_reviewed, explicit_normal_flip=row.flip_normals,
            acquisition_path=obj.get('gnm_acquisition_path', ''), acquisition_sha256=obj.get('gnm_acquisition_sha256', ''),
            acquisition_units=obj.get('gnm_acquisition_units', ''), acquisition_to_world=list(obj.get('gnm_acquisition_to_world', [])),
            import_object_matrix=list(obj.get('gnm_import_object_matrix', []))))
    return rows


def _assert_prepared_current(scene, depsgraph):
    if _LIVE.skull is not None:
        current = [row for row in _source_manifest(scene, depsgraph) if row['use_dense']]
        if current != _LIVE.skull['sources']:
            _source_changed(None, bpy.context)
            raise ValueError('Bone geometry/transform changed; Prepare Registered Bones again')


def _export_registered_bones(scene, path, depsgraph):
    vertices, faces, offset = [], [], 0
    for row in _bone_sources(scene, True):
        if not row.normals_reviewed:
            raise ValueError('Review exterior normals before dense fitting')
        if row.anatomy in ('MANDIBLE', 'MIXED') and not scene.gnm_settings.mandible_aligned:
            raise ValueError('Classify bones and review mandibular articulation before dense fitting')
        points, triangles, _, _ = _core_module('blender_sources').source_geometry(row.source_object, depsgraph, row.flip_normals)
        vertices.append(points)
        faces.append(triangles+offset)
        offset += len(points)
    if not vertices:
        raise ValueError('Register and enable preserved dense bone surfaces')
    _core_module('export').export_obj(path, np.concatenate(vertices), np.concatenate(faces))


def _normal_settings_changed(self, context):
    if context and context.scene:
        _core_module('blender_marker_normals').clear_preview(context.scene)
        context.scene.gnm_settings.normal_status = 'Preview the selected marker before reorienting'


def _tissue_selection_changed(self, context):
    self.tissue_axis_existing = False
    self.tissue_source_reviewed = False
    self.tissue_status = 'Selection alone preserves case values; review source and axes before Apply'


class GNMSettings(PropertyGroup):
    case_id: StringProperty(name='Pseudonymous case ID')
    acquisition_posture: StringProperty(name='Case acquisition posture', default='',
        description='Optional declared posture; leave empty if unknown. No CT inference or geometric correction')
    age_context_path: StringProperty(name='Age assessment JSON', subtype='FILE_PATH', default='',
        description='Optional age_at_death_estimate case document; read on Apply, export and diagnostics only. '
                    'It replaces the Case step age for the eyes; no ageing or automatic table selection')
    observer_id: StringProperty(name='Observer ID')
    protocol_id: StringProperty(name='Protocol / revision')
    offline_dense: BoolProperty(name='Include registered bones offline', default=False,
        description='Send the registered bones to the offline fit for the marker-skull distance check '
                    'and skin-bone QC; they add no rows to the fit')
    # Retired with the unified solver (TPS correction, SD depth weighting): kept registered
    # so older scenes open, hidden from the UI and never read.
    local_correction: BoolProperty(name='Local correction offline (retired)', default=False, options={'HIDDEN'})
    offline_depth_weighting: BoolProperty(name='Weight offline fit by tissue SD (retired)', default=False,
                                          options={'HIDDEN'})
    profile_enabled: BoolProperty(name='Reviewed sagittal profile offline', default=False,
        description='Fixed-pose refinement from an explicit reviewed JSON manifest; no live preview change')
    profile_path: StringProperty(name='Profile JSON', subtype='FILE_PATH', default='')

    # Explicit numbers keep saved selections on their index (1 and 2 were bundled tables).
    tissue_table: EnumProperty(name='Tissue table', items=[
        ('NONE', 'Keep case values', 'No application', 0),
        ('FILE', 'Local JSON table', 'Versioned tissue schema; review citation and cohort', 3)],
        default='NONE', update=_tissue_selection_changed)
    tissue_table_path: StringProperty(name='Table JSON', subtype='FILE_PATH', update=_tissue_selection_changed)
    tissue_axis_mode: EnumProperty(name='Depth direction', items=[
        ('EXISTING', 'Current marker axes', 'Existing-axis sensitivity scenario'),
        ('SOURCE', 'Reviewed source directions', 'Apply explicit directions from a reviewed manifest')],
        default='EXISTING', update=_tissue_selection_changed)
    tissue_directions_path: StringProperty(name='Direction JSON', subtype='FILE_PATH', update=_tissue_selection_changed)
    tissue_source_reviewed: BoolProperty(name='I reviewed the direction definitions and frame', default=False)
    tissue_axis_existing: BoolProperty(name='Use current axes as an explicit assumption', default=False,
        description='Source directions are NOT enforced; selected manual depths will be replaced')
    tissue_status: StringProperty(default='Keep case values; table application is explicit')

    cranial_modification: EnumProperty(name="Cranial modification", items=[
        ('unknown', "Not assessed", "No assessment recorded"),
        ('absent', "Not observed", "Operator reports no intentional modification"),
        ('present', "Present / suspected", "Document altered vault and review the general GNM model's applicability")], default='unknown')
    case_notes: StringProperty(name="Case / restoration notes")
    python_status: StringProperty(default="Select an installed 64-bit Python 3.10+ interpreter")
    python_executable: StringProperty(name="Python executable / venv folder", subtype="FILE_PATH", description="Windows: select .venv/Scripts/python.exe, not gnm_reconstruct.py or blender.exe")
    case_directory: StringProperty(name="Case output folder", subtype="DIR_PATH")
    offline_status: StringProperty(default="Ready")
    # JSON of the last imported offline fit: report.offline_summary, its folder and offline_inputs at the launch.
    offline_summary: StringProperty(options={'HIDDEN'})
    marker_size_mm: FloatProperty(name="Marker Radius (mm)", default=1.5, min=0.1)
    peg_thickness_mm: FloatProperty(name="Peg Thickness (mm)", default=0.5, min=0.1)
    depth_adjust_percent: FloatProperty(name='Change (%)', default=10., min=0., soft_max=100.,
        description='Percentage of the current selected depths; repeated applications compound')
    depth_adjust_mode: EnumProperty(name='Operation', items=[
        ('INCREASE', 'Increase', 'Current depth multiplied by (1 + percentage / 100)'),
        ('DECREASE', 'Decrease', 'Current depth multiplied by (1 - percentage / 100); at most 100%')],
        default='INCREASE')
    depth_adjust_status: StringProperty(default='Select rows using the left-hand adjustment checkboxes')
    normal_mode: EnumProperty(name='Marker direction', items=[
        ('LOCAL_PLANE', 'Stabilized local normal', 'Area-weighted plane on a connected surface patch; review edges and anatomical direction'),
        ('FACE', 'Face normal', 'Perpendicular to the single evaluated triangle')],
        default='LOCAL_PLANE', update=_normal_settings_changed)
    normal_radius_mm: FloatProperty(name='Local radius (mm)', default=3., min=.25, max=20.,
        description='Engineering scale, not a tissue-table standard; smaller near anatomical features',
        update=_normal_settings_changed)
    normal_status: StringProperty(default='Existing markers change only with Reorient Selected')

    restoration_plane_object: PointerProperty(
        name="Cranial reference plane", type=bpy.types.Object,
        description="Optional object whose local XY plane defines symmetry; otherwise use observed cranial midline markers")
    mandible_aligned: BoolProperty(name="Mandible articulated with cranium", default=False,
        description="Confirm its pose/occlusion has been reviewed before using the cranial plane for mandibular regions")
    restoration_tolerance_mm: FloatProperty(name="Overlap tolerance (mm)", default=0.1, min=0.001, max=2.0,
        description="Suppress generated triangles fully within this distance of registered preserved surfaces; inspect partial intersections")
    aplica_materiale_distincte: BoolProperty(name="Color inferred patches", default=True)
    restoration_status: StringProperty(default="Register each fragment; preserve central anatomy")


    sursa_fisier: StringProperty(name="Source File (Skull)", default="")
    ultim_export_csv: StringProperty(name="Last CSV Export", default="")
    ultim_export_timestamp: StringProperty(name="Last Export Date", default="")

_MARKER_DEPTH_BATCH = False


def _update_tissue_depth(self, context):
    if _MARKER_DEPTH_BATCH:
        return
    if self.bone_empty is None or self.target_empty is None:
        return
    bone = self.bone_empty.matrix_world.translation
    direction = self.target_empty.matrix_world.translation - bone
    if direction.length < 1e-9:
        direction = Vector(self.bone_empty.get("gnm_normal", (0, 0, 1)))
    _core_module('blender_marker_normals').set_direction(
        self, direction, context.scene.gnm_settings.peg_thickness_mm)
    _core_module('blender_marker_normals').clear_preview(context.scene)
    _request_refit(context.scene)


def _marker_fit_changed(self, context):
    if _MARKER_DEPTH_BATCH:
        return
    if context is not None and hasattr(context.scene, 'gnm_live'):
        _refresh_marker_objects(context.scene)
        _request_refit(context.scene)


def _mapping_reviewed(item):
    saved = item.mapping_receipt
    return bool(saved and saved == _MAPPING.correspondence_key(
        item.label, _resolve_vertex(item), _VERTEX_DATA.OFFICIAL_V3_SHA256))


def _set_mapping_review(item, reviewed):
    item.mapping_receipt = (_MAPPING.correspondence_key(
        item.label, _resolve_vertex(item), _VERTEX_DATA.OFFICIAL_V3_SHA256) if reviewed else '')


class GNMMarkerItem(PropertyGroup):
    __annotations__ = _core_module("blender_workflow").marker_properties()
    gnm_index: IntProperty()
    label: StringProperty()
    # Bone-to-target distance in mm. No depth is supplied by default; an entered depth
    # lives in wf_depth and reaches this value through blender_workflow.set_entered_depth.
    tissue_depth_mm: FloatProperty(default=0.0, min=0.0, update=_update_tissue_depth)
    adjust_depth_selected: BoolProperty(name='Select for depth operation', default=False,
        description='Select this row for the bulk depth edit; independent of Include in fit')
    depth_adjustment_history: StringProperty(default='[]', options={'HIDDEN'})
    tissue_source: StringProperty(name="Tissue source / method", default='', update=_marker_fit_changed)
    # Set only when an old scene opens: the depth was never written, so it held the old
    # automatic 5.0 mm default, although a source was typed. Unconfirmed until confirmed (B1).
    legacy_default_depth: BoolProperty(options={'HIDDEN'})
    use_for_fit: BoolProperty(name="Include in fit", default=True, update=_marker_fit_changed)
    fit_weight: FloatProperty(name="Fit weight (0 = 1)", default=0.0, min=0.0, max=1.0, update=_marker_fit_changed,
        description="Explicit multiplier of this marker's precision; 0 leaves it at 1. Uncertainty belongs in sigma")
    mapping_receipt: StringProperty(options={'HIDDEN'})
    mapping_reviewed: BoolProperty(name="Skin correspondence reviewed", get=_mapping_reviewed,
                                   set=_set_mapping_review, update=_marker_fit_changed)
    bone_status: EnumProperty(name="Bone provenance", items=[
        ('unspecified', "Not recorded", "Record whether the site is preserved or inferred"),
        ('observed', "Observed", "Landmark on preserved scanned anatomy"),
        ('reconstructed', "Digitally repaired", "Landmark on repaired or mirrored bone"),
        ('inferred', "Inferred", "Location inferred from incomplete anatomy")], default='unspecified', update=_marker_fit_changed)
    use_for_plane: BoolProperty(name="Use observed cranial point for plane", default=True)
    marker_notes: StringProperty(name="Placement / direction notes")
    side: IntProperty(default=0)
    bone_empty: PointerProperty(type=bpy.types.Object)
    target_empty: PointerProperty(type=bpy.types.Object)
    peg_object: PointerProperty(type=bpy.types.Object)
    # V13: override manual al vertexului GNM pentru acest landmark (-1 = fara
    # override; se foloseste lantul de precedenta V12 > JSON). Se seteaza cu
    # operatorul gnm.pick_gnm_vertex (click pe mesh-ul GNM din panoul drept).
    gnm_vertex_override: IntProperty(default=-1, min=-1)

    @property
    def is_placed(self) -> bool:
        return self.bone_empty is not None and self.target_empty is not None

# -----------------------------------------------------------------------
# OPERATORI
# -----------------------------------------------------------------------
class GNM_OT_import_setup(Operator):
    bl_idname = "gnm.import_setup"
    bl_label = "1. Import & Calibrate Skull (.stl/.obj)"
    bl_options = {"REGISTER", "UNDO"}
    filepath: StringProperty(subtype="FILE_PATH")
    source_units: EnumProperty(name="Source coordinates", items=[
        ('mm', "Millimetres", "1 source coordinate = 1 mm"),
        ('cm', "Centimetres", "1 source coordinate = 10 mm"),
        ('m', "Metres", "1 source coordinate = 1000 mm")], default='mm')

    frame_mode: EnumProperty(name="Acquisition frame", items=[
        ('SHARED', "Shared acquisition", "Keep the relative positions of files from the same scan"),
        ('ACTIVE', "Use active bone as reference", "Adopt the recorded frame of the selected imported bone"),
        ('INDEPENDENT', "Center independently", "Center this separate acquisition for subsequent alignment")],
        default='SHARED')

    def draw(self, context):
        self.layout.prop(self, "source_units")
        self.layout.prop(self, "frame_mode")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        return _core_module('blender_acquisition').import_bones(self, context, _register_bone_source)


class GNM_OT_init_markers(Operator):
    bl_idname = "gnm.init_markers"
    bl_label = "Add Missing Markers"
    bl_description = ("Add the missing catalogue markers, unplaced and without depth, while preserving "
                      "existing placements, entered values and manual vertices")
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        scene = context.scene
        # Compared by catalog ID: a marker kept under an older spelling is never added a second time.
        canonical = _core_module('catalog').canonical_label
        existing = {canonical(item.label) for item in scene.gnm_markers}
        added = 0
        for label in _MARKER_DATA.LANDMARK_ORDER:
            if label in existing:
                continue
            _add_marker(scene, label)
            added += 1
        scene.gnm_marker_active_index = min(scene.gnm_marker_active_index, max(0, len(scene.gnm_markers) - 1))
        self.report({'INFO'}, f"Added {added}; {len(scene.gnm_markers)} markers. Existing case data preserved.")
        return {'FINISHED'}


class GNM_OT_apply_tissue_table(Operator):
    bl_idname = 'gnm.apply_tissue_table'
    bl_label = 'Replace Selected Depths from Table'
    bl_description = 'Replace selected placed markers, including manual depths; bones stay fixed; direction follows selected policy. Undo restores values'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.gnm_settings.tissue_table != 'NONE' and
                    any(m.adjust_depth_selected for m in context.scene.gnm_markers))

    def execute(self, context):
        settings = context.scene.gnm_settings
        try:
            source = _core_module('blender_tissue').selected_table_path(settings)
            directions = None
            if settings.tissue_axis_mode == 'SOURCE':
                if not settings.tissue_directions_path:
                    raise ValueError('Select a reviewed direction manifest JSON')
                directions = bpy.path.abspath(settings.tissue_directions_path)
            count = _core_module('blender_tissue').apply_selected_table(
                sys.modules[__name__], context, source, settings.tissue_axis_existing,
                directions, settings.tissue_source_reviewed)
        except (ValueError, OSError, RuntimeError) as exc:
            settings.tissue_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        policy = ('reviewed source directions applied' if directions else 'current axes retained, source directions not enforced')
        warnings, summary = _core_module('blender_tissue').latest_context_messages(context.scene)
        settings.tissue_status = f'Replaced {count} selected depths; {policy}. Undo restores values.\n' + summary
        self.report({'WARNING'} if warnings else {'INFO'}, '; '.join(warnings) if warnings else f'Replaced {count} selected depths')
        return {'FINISHED'}


class GNM_OT_select_depth_markers(Operator):
    bl_idname = 'gnm.select_depth_markers'
    bl_label = 'Select Markers for Depth Adjustment'
    bl_options = {'REGISTER', 'UNDO'}
    select: BoolProperty(default=True)

    def execute(self, context):
        for item in context.scene.gnm_markers:
            item.adjust_depth_selected = self.select
        return {'FINISHED'}


class GNM_OT_adjust_marker_depths(Operator):
    bl_idname = 'gnm.adjust_marker_depths'
    bl_label = 'Apply to Selected Depths'
    bl_description = 'Change checked marker depths and skin targets along their current axes. Manual scenario, not a BMI prediction. Undo restores the edit'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and any(m.adjust_depth_selected for m in context.scene.gnm_markers))

    def execute(self, context):
        settings = context.scene.gnm_settings
        try:
            count = _core_module('blender_marker_depths').apply_adjustment(
                sys.modules[__name__], context, settings.depth_adjust_percent, settings.depth_adjust_mode)
        except (ValueError, RuntimeError, TypeError, OverflowError) as exc:
            settings.depth_adjust_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        settings.depth_adjust_status = f'Updated {count} depths; current values are shown in the marker list. Undo restores the edit.'
        self.report({'INFO'}, settings.depth_adjust_status)
        return {'FINISHED'}


class GNM_OT_place_marker(Operator):
    bl_idname = "gnm.place_marker"
    bl_label = "Place Marker"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if not context.scene.gnm_markers: return {"CANCELLED"}
        if not _is_mm_scene(context.scene):
            self.report({"ERROR"}, "Set scene scale to 0.001 (1 Blender unit = 1 mm) before placing markers")
            return {"CANCELLED"}
        self._show_symmetry_ghost(context)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type == "MOUSEMOVE": return {"PASS_THROUGH"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            result = self._place(context, event)
            if result != {"RUNNING_MODAL"}:
                self._clear_symmetry_ghost()
            return result
        if event.type in {"RIGHTMOUSE", "ESC"}:
            self._clear_symmetry_ghost()
            return {"CANCELLED"}
        return {"PASS_THROUGH"}

    def _show_symmetry_ghost(self, context):
        """Daca marker-ul activ are o pereche (Dr/St) deja plasata si putem
        calcula planul medio-sagital din markerii mediani, aratam o pozitie-
        fantoma oglindita, ca reper vizual pentru unde ar trebui plasat."""
        self._clear_symmetry_ghost()

        scene = context.scene
        idx = scene.gnm_marker_active_index
        item = scene.gnm_markers[idx]

        pair_label = _pair_label(item.label)
        if pair_label is None:
            return  # marker median, nu are pereche

        pair_item = next((m for m in scene.gnm_markers if m.label == pair_label), None)
        if (item.label in _MARKER_DATA.MANDIBULAR_LANDMARKS
                and not scene.gnm_settings.mandible_aligned):
            return
        if pair_item is None or pair_item.bone_empty is None:
            return  # perechea nu e inca plasata

        plane = _fit_midsagittal_plane(scene)
        if plane is None:
            return  # inca nu sunt destui markeri mediani pentru un plan

        plane_co, normal, _ = plane
        pair_pos = pair_item.bone_empty.matrix_world.translation
        d = (pair_pos - plane_co).dot(normal)
        ghost_pos = pair_pos - 2.0 * d * normal

        ghost = bpy.data.objects.new("GNM_GHOST_PREVIEW", None)
        ghost.empty_display_type = 'CIRCLE'
        ghost.empty_display_size = scene.gnm_settings.marker_size_mm * 1.6
        ghost.location = ghost_pos
        context.collection.objects.link(ghost)

    def _clear_symmetry_ghost(self):
        old = bpy.data.objects.get("GNM_GHOST_PREVIEW")
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    def _place(self, context, event):
        scene = context.scene
        idx = scene.gnm_marker_active_index
        item = scene.gnm_markers[idx]

        region = context.region
        rv3d = context.region_data
        coord = (event.mouse_region_x, event.mouse_region_y)
        ray_origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)
        ray_dir = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)

        depsgraph = context.evaluated_depsgraph_get()
        # V13: in workflow-ul live, capul GNM (piele) coexista cu craniul in
        # aceeasi lume si il invaluie; sarim peste obiectele GNM live ca sa
        # lovim intotdeauna craniul (ray-marching, vezi _ray_cast_skull).
        result, location, normal, hit_object, face_index = _ray_cast_skull(
            scene, depsgraph, ray_origin, ray_dir, return_face=True)

        if not result: return {"RUNNING_MODAL"}

        try:
            record = _place_marker_at(context, item, location, hit_object, face_index)
        except (ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
            scene.gnm_settings.normal_status = str(exc)
            self.report({'WARNING'}, str(exc))
            return {'RUNNING_MODAL'}
        self.report({'WARNING'} if record['warnings'] else {'INFO'}, scene.gnm_settings.normal_status)
        scene.gnm_marker_active_index = (idx + 1) % len(scene.gnm_markers)
        return {"FINISHED"}


def _place_marker_at(context, item, location, hit_object, face_index=None):
    """Calculate before replacing a placement; no mesh modification or vertex snap."""
    scene = context.scene
    if not _is_mm_scene(scene):
        raise ValueError('Marker placement requires Metric scale 0.001')
    module = _core_module('blender_marker_normals')
    record = module.calculate(scene, hit_object, location, context.evaluated_depsgraph_get(),
                              seed_polygon=face_index)
    # A placement without depth from this version must never read as an old default depth:
    # an old scene is migrated first, then stamped.
    _core_module('blender_catalog_migration').ensure_current(scene)
    for obj in (item.bone_empty, item.target_empty, item.peg_object):
        if obj:
            bpy.data.objects.remove(obj, do_unlink=True)
    display = _core_module('blender_marker_display')
    for attr, prefix in (('bone_empty', 'GNM_OS_'), ('target_empty', 'GNM_PIELE_')):
        obj = display.new_point(scene, prefix+item.label, location, scene.gnm_settings.marker_size_mm)
        setattr(item, attr, obj)
    _record_marker_surface(item, hit_object, geometry_digest=record['source_geometry_sha256'])
    if 'face_origin' in record:
        record['face_origin']['point_mm']=list(item.bone_empty.location)
        if record['face_origin']['origin']!='original':
            item.bone_empty['gnm_repaired_face']=True
        item.bone_empty['gnm_face_origin_at_placement'] = json.dumps(record['face_origin'],allow_nan=False,sort_keys=True)
    mesh = bpy.data.meshes.new('Peg')
    bm = bmesh.new()
    try:
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=1., radius2=1., depth=1.)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    peg = bpy.data.objects.new('GNM_BAT_'+item.label, mesh)
    scene.collection.objects.link(peg)
    item.peg_object = peg
    # Update newly created world matrices before setting the peg and skin target.
    context.view_layer.update()
    module.set_direction(item, record['normal'], scene.gnm_settings.peg_thickness_mm)
    module.record_application(item, record)
    _core_module('blender_workflow').apply_target(item)
    module.clear_preview(scene)
    scene.gnm_settings.normal_status = module.status(record)
    _refresh_marker_objects(scene)
    _request_refit(scene)
    return record


class GNM_OT_marker_normal(Operator):
    bl_idname = 'gnm.marker_normal'
    bl_label = 'Marker Normal'
    bl_description = 'Preview or apply the selected normal, preserving bone point and tissue depth; never modifies skull geometry'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[('PREVIEW', 'Preview', ''), ('APPLY', 'Reorient Selected', ''),
                               ('CLEAR', 'Hide Preview', '')], default='PREVIEW')

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return (context.mode == 'OBJECT' and bool(scene.gnm_markers)
                and 0 <= scene.gnm_marker_active_index < len(scene.gnm_markers)
                and scene.gnm_markers[scene.gnm_marker_active_index].is_placed)

    def execute(self, context):
        scene = context.scene
        module = _core_module('blender_marker_normals')
        module.clear_preview(scene)
        if self.action == 'CLEAR':
            scene.gnm_settings.normal_status = 'Preview hidden'
            return {'FINISHED'}
        try:
            if not _is_mm_scene(scene):
                raise ValueError('Marker orientation requires Metric scale 0.001')
            item = scene.gnm_markers[scene.gnm_marker_active_index]
            source = module.marker_source(scene, item)
            record = module.calculate(scene, source, item.bone_empty.matrix_world.translation,
                                      context.evaluated_depsgraph_get(), previous=item.bone_empty)
            if self.action == 'PREVIEW':
                module.show_preview(scene, item, record)
            else:
                module.set_direction(item, record['normal'], scene.gnm_settings.peg_thickness_mm)
                module.record_application(item, record)
                item.bone_empty['gnm_source_sha256_at_placement'] = record['source_geometry_sha256']
                _core_module('blender_workflow').apply_target(item)
                _refresh_marker_objects(scene)
                _request_refit(scene)
            prefix = 'Preview snapshot. ' if self.action == 'PREVIEW' else 'Applied. '
            scene.gnm_settings.normal_status = prefix+module.status(record)
            self.report({'WARNING'} if record['warnings'] else {'INFO'}, scene.gnm_settings.normal_status)
            return {'FINISHED'}
        except (ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
            scene.gnm_settings.normal_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class GNM_OT_next_unplaced(Operator):
    bl_idname = "gnm.next_unplaced"
    bl_label = "Next Unplaced Marker"
    bl_description = "Jump directly to the first marker in the list that has not been placed yet"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        markers = scene.gnm_markers
        n = len(markers)
        if n == 0:
            return {"CANCELLED"}

        current = scene.gnm_marker_active_index
        for offset in range(1, n + 1):
            idx = (current + offset) % n
            if not markers[idx].is_placed:
                scene.gnm_marker_active_index = idx
                return {"FINISHED"}

        self.report({"INFO"}, "All markers are already placed!")
        return {"FINISHED"}

class GNM_OT_toggle_plane_preview(Operator):
    bl_idname = "gnm.toggle_plane_preview"
    bl_label = "Show/Hide Midsagittal Plane"
    bl_description = (
        "Shows the computed midsagittal plane as a reference grid (wireframe, "
        "visible through the skull), so you can verify its position before "
        "reconstruction. Press again to hide it"
    )
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        existing = bpy.data.objects.get("GNM_PLAN_PREVIEW")
        if existing:
            bpy.data.objects.remove(existing, do_unlink=True)
            return {"FINISHED"}

        scene = context.scene
        plane = _fit_midsagittal_plane(scene)
        if plane is None:
            self.report({"ERROR"}, "At least 3 placed midline markers are required.")
            return {"CANCELLED"}
        plane_co, normal, rms = plane

        ref_obj = context.active_object
        if ref_obj is not None and ref_obj.type == 'MESH':
            radius = max(ref_obj.dimensions) * 0.7
        else:
            radius = 100.0  # fallback rezonabil (mm) daca nu exista un obiect activ

        mesh = bpy.data.meshes.new("GNM_PlanPreviewMesh")
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=10, y_segments=10, size=radius)
        bm.to_mesh(mesh)
        bm.free()

        obj = bpy.data.objects.new("GNM_PLAN_PREVIEW", mesh)
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = normal.to_track_quat("Z", "Y")
        obj.location = plane_co
        obj.display_type = 'WIRE'
        obj.show_in_front = True
        context.collection.objects.link(obj)

        self.report({"INFO"},
                    f"Plane shown (fit RMS error: {rms:.3f} mm). Run again to hide it.")
        return {"FINISHED"}

class GNM_OT_recenter_on_plane(Operator):
    bl_idname = "gnm.recenter_on_plane"
    bl_label = "Recenter on Midsagittal Plane"
    bl_description = (
        "Moves the skull and ALL already-placed markers together, so that the "
        "center of the computed midsagittal plane ends up at the scene origin "
        "(0,0,0). Useful for partial/asymmetric skulls, where the automatic "
        "bounding-box centering at import does not match the real anatomic center"
    )
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == 'MESH'

    def execute(self, context):
        scene = context.scene
        src_obj = context.active_object
        if src_obj is None or src_obj.type != 'MESH':
            self.report({"ERROR"}, "Select the skull (mesh object) before recentering.")
            return {"CANCELLED"}

        plane = _fit_midsagittal_plane(scene)
        if plane is None:
            self.report({"ERROR"}, "At least 3 placed midline markers are required to compute the center.")
            return {"CANCELLED"}
        plane_co, normal, rms = plane

        offset = -plane_co

        registered = [row.source_object for row in scene.gnm_bone_sources
                      if row.source_object and row.source_object.name in scene.objects]
        if (registered and src_obj not in registered) or _core_module('blender_sources').generated_surface(src_obj):
            self.report({'ERROR'}, 'Select an observed skull or fragment to recenter this case')
            return {'CANCELLED'}
        to_move = [src_obj, *registered]
        to_move.extend(point.bone_empty for point in scene.gnm_cranial_points if point.bone_empty)
        for item in scene.gnm_markers:
            for o in (item.bone_empty, item.target_empty, item.peg_object):
                if o is not None:
                    to_move.append(o)

        for name in ("GNM_PLAN_PREVIEW",):
            extra = scene.objects.get(name)
            if extra is not None:
                to_move.append(extra)
        for suffix in ("_PreviewOglindit", "_Intact", "_Oglindit", "_Reconstruit"):
            extra = scene.objects.get(f"{src_obj.name}{suffix}")
            if extra is not None and extra not in to_move:
                to_move.append(extra)

        for row in scene.gnm_restoration_regions:
            to_move.extend(o for o in (row.source_object, row.result_object, row.plane_object) if o is not None)
        if scene.gnm_settings.restoration_plane_object:
            to_move.append(scene.gnm_settings.restoration_plane_object)
        to_move = list(dict.fromkeys(to_move))
        transforms = {o: o.matrix_world.copy() for o in to_move}
        # Apply world transforms parent-first, from an unchanged snapshot.
        def parent_depth(obj):
            depth = 0
            while obj.parent is not None:
                depth += 1
                obj = obj.parent
            return depth
        acquisition = _core_module('blender_acquisition')
        metadata_updates = {}
        try:
            next_frame = None
            if acquisition.FRAME_KEY in scene:
                next_frame = Matrix.Translation(offset) @ acquisition.read_matrix(scene[acquisition.FRAME_KEY])
            for obj in to_move:
                if obj.get('gnm_region_patch') and obj.get('gnm_restoration_metadata'):
                    metadata = json.loads(obj['gnm_restoration_metadata'])
                    if 'plane_origin_mm' in metadata:
                        metadata['plane_origin_mm'] = list(Vector(metadata['plane_origin_mm']) + offset)
                    previous = Vector(metadata.get('post_generation_translation_mm', (0, 0, 0)))
                    metadata['post_generation_translation_mm'] = list(previous + offset)
                    metadata_updates[obj] = json.dumps(metadata)
        except (TypeError, ValueError, AttributeError) as exc:
            self.report({'ERROR'}, f'Invalid case transform metadata: {exc}')
            return {'CANCELLED'}
        translation = Matrix.Translation(offset)
        placement = _core_module('blender_placement')
        normal_key = _core_module('blender_workflow').normal_key
        source_evidence = placement.translation_sources(scene)
        reviewed = {m.label for m in scene.gnm_markers if m.is_placed and m.wf_normal_review == normal_key(m)}
        for obj in sorted(to_move, key=parent_depth):
            if obj.parent:
                context.view_layer.update()
            obj.matrix_world = translation @ transforms[obj]
        for obj, raw in metadata_updates.items():
            obj['gnm_restoration_metadata'] = raw
        if next_frame is not None:
            scene[acquisition.FRAME_KEY] = acquisition.flatten(next_frame)
        context.view_layer.update()
        placement.translate_receipts(scene, source_evidence, transforms, offset, normal_key, reviewed)
        _source_changed(None, context)
        _LIVE.skull = None
        scene.workflow.diagnostic = ''

        self.report({"INFO"},
                    f"Recentering complete: {len(to_move)} objects moved by "
                    f"{offset.length:.2f} mm (plane RMS error: {rms:.3f} mm).")
        return {"FINISHED"}

class GNM_OT_asymmetry_report(Operator):
    bl_idname = "gnm.asymmetry_report"
    bl_label = "Generate Bilateral Asymmetry Report"
    bl_description = (
        "For each placed R/L pair, computes each side's distance to the "
        "midsagittal plane and the difference between the two sides"
    )
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        plane = _fit_midsagittal_plane(scene)
        if plane is None:
            self.report({"ERROR"}, "Use at least 3 non-collinear observed cranial midline markers, or a manual reference plane.")
            return {"CANCELLED"}
        plane_co, normal, rms = plane

        rows = _compute_asymmetry_rows(scene, plane_co, normal)
        if not rows:
            self.report({"WARNING"}, "There is no complete R/L pair (both sides placed) yet.")
            return {"CANCELLED"}

        n_midline = len(_plane_markers(scene))
        lines = []
        lines.append("=== Bilateral Asymmetry Report (GNM) ===")
        lines.append(f"Midsagittal plane: fit RMS error = {rms:.3f} mm ({n_midline} midline markers)")
        lines.append("")
        lines.append(f"{'Landmark':22s}  {'Dist. R (mm)':>14s}  {'Dist. L (mm)':>14s}  {'Difference (mm)':>15s}")
        lines.append("-" * 72)
        for base_name, d_dr, d_st, diff in rows:
            lines.append(f"{base_name:22s}  {d_dr:14.2f}  {d_st:14.2f}  {diff:15.2f}")

        avg_diff = sum(r[3] for r in rows) / len(rows)
        max_diff = max(r[3] for r in rows)
        max_label = next(r[0] for r in rows if r[3] == max_diff)
        lines.append("-" * 72)
        lines.append(f"Mean difference: {avg_diff:.2f} mm  |  Max difference: {max_diff:.2f} mm ({max_label})")
        lines.append("")
        lines.append(
            "Note: some asymmetry is biologically normal. Large, consistent "
            "differences across several pairs may indicate either a marker "
            "placement error or a real asymmetry/deformation of the specimen."
        )

        text_name = "GNM_Asymmetry_Report"
        existing_text = bpy.data.texts.get(text_name)
        if existing_text:
            bpy.data.texts.remove(existing_text)
        text_block = bpy.data.texts.new(text_name)
        text_block.write("\n".join(lines))

        self.report({"INFO"},
                    f"Report generated ({len(rows)} pairs) - see Text Editor > {text_name}. "
                    f"Mean difference: {avg_diff:.2f} mm, max: {max_diff:.2f} mm ({max_label}).")
        return {"FINISHED"}

class GNM_OT_session_report(Operator):
    bl_idname = "gnm.session_report"
    bl_label = "Generate Session Report"
    bl_description = (
        "Generates a complete summary of the current session (placed markers, "
        "tissue depths used, plane quality, asymmetry, reconstruction), useful "
        "as supplementary material in a publication or project report"
    )
    bl_options = {"REGISTER", "UNDO"}
    filepath: StringProperty(subtype='FILE_PATH', options={'SKIP_SAVE'})
    check_existing: BoolProperty(default=True, options={'HIDDEN'})
    filter_glob: StringProperty(default='*.txt', options={'HIDDEN'})

    def invoke(self, context, event):
        paths = _core_module('blender_export_paths')
        try:
            self.filepath = str(paths.export_file(context.scene, self.filepath, 'GNM_Session_Report.txt'))
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, paths.error_message(exc))
            return {'CANCELLED'}
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        scene = context.scene
        settings = scene.gnm_settings

        lines = []
        lines.append("=== GNM Session Report ===")
        lines.append(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Addon version: {'.'.join(str(v) for v in bl_info['version'])}")
        if settings.sursa_fisier:
            lines.append(f"Source file (skull): {settings.sursa_fisier}")
        lines.append("")

        placed = [m for m in scene.gnm_markers if m.is_placed]
        unplaced = [m for m in scene.gnm_markers if not m.is_placed]
        lines.append(f"Markers placed: {len(placed)}/{len(scene.gnm_markers)}")
        if unplaced:
            lines.append("Not placed yet: " + ", ".join(m.label for m in unplaced))
        lines.append("")

        lines.append("Tissue depths: no defaults; only depths entered by the operator are used in the fit.")
        lines.append("Tissue depth sources (operator-recorded; not independently verified):")
        adapter = _core_module('blender_workflow')
        for marker in scene.gnm_markers:
            legacy = adapter.legacy_depth(marker)
            depth = (f"{marker.wf_depth:.2f} mm" if marker.is_property_set('wf_depth') else
                     "not entered" if legacy is None else f"legacy value, unconfirmed: {legacy:.2f} mm")
            lines.append(f"  {marker.label}: {depth}; source: {marker.tissue_source!r}")
        lines.append("")

        plane = _fit_midsagittal_plane(scene)
        if plane is None:
            lines.append("Midsagittal plane: cannot be computed (insufficient stable, observed cranial references; use a manual plane).")
        else:
            plane_co, normal, rms = plane
            n_midline = len(_plane_markers(scene))
            lines.append(f"Midsagittal plane: {n_midline} midline markers, RMS error = {rms:.3f} mm")

            rows = _compute_asymmetry_rows(scene, plane_co, normal)
            if rows:
                avg_diff = sum(r[3] for r in rows) / len(rows)
                max_diff = max(r[3] for r in rows)
                max_label = next(r[0] for r in rows if r[3] == max_diff)
                lines.append(
                    f"Bilateral asymmetry ({len(rows)} complete pairs): "
                    f"mean {avg_diff:.2f} mm, max {max_diff:.2f} mm ({max_label})"
                )
            else:
                lines.append("Bilateral asymmetry: no complete R/L pair yet.")
        lines.append("")

        reconstructed = [o for o in scene.objects if o.get("gnm_reconstructed_via_mirroring")]
        if reconstructed:
            lines.append("Mirroring reconstruction:")
            for obj in reconstructed:
                lines.append(
                    f"  '{obj.name}' - intact side: {obj.get('gnm_mirror_intact_side', '?')}, "
                    f"plane RMS error: {float(obj.get('gnm_mirror_rms_mm', float('nan'))):.3f} mm, "
                    f"source: {obj.get('gnm_mirror_source', '?')}"
                )
        else:
            lines.append("Mirroring reconstruction: not used in this session.")
        lines.append("")

        if settings.ultim_export_csv:
            lines.append(f"Last CSV export: {settings.ultim_export_csv} ({settings.ultim_export_timestamp})")
        else:
            lines.append("CSV export: none yet in this session.")

        articulation = _core_module('blender_articulation').snapshot(scene)
        if articulation is not None:
            lines.extend(['', 'Mandibular articulation (operator assumption):', json.dumps(articulation, indent=2, ensure_ascii=False)])
        text_name = "GNM_Session_Report"
        contents = "\n".join(lines)
        text_block = bpy.data.texts.get(text_name) or bpy.data.texts.new(text_name)
        text_block.clear()
        text_block.write(contents)

        if self.filepath:
            paths = _core_module('blender_export_paths')
            try:
                path = paths.export_file(scene, self.filepath, 'GNM_Session_Report.txt')
                with _core_module('export').atomic_text(path) as out:
                    out.write(contents)
            except (OSError, ValueError) as exc:
                self.report({'ERROR'}, paths.error_message(exc, self.filepath))
                return {'CANCELLED'}
            self.report({'INFO'}, f'Session report saved: {path}')
            return {'FINISHED'}

        self.report({"INFO"}, f"Session report generated - see Text Editor > {text_name}.")
        return {"FINISHED"}

def _render_documentation_still():
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Image render cancelled')


class GNM_OT_capturi_standardizate(Operator):
    bl_idname = "gnm.capturi_standardizate"
    bl_label = "Generate Standardized Captures (Front/3-4/Profile)"
    bl_description = (
        "Creates an orthographic camera and a fixed light, positioned relative "
        "to the skull's estimated axes (not global coordinates), and renders 3 "
        "consistent captures: front, 3/4 and profile. With the explicit reference "
        "frame switch, uses reviewed Frankfort axes; otherwise requires Glabella "
        "or Nasion plus both Eurion_Right and Eurion_Left markers"
    )
    bl_options = {"REGISTER", "UNDO"}
    directory: StringProperty(subtype="DIR_PATH", options={'SKIP_SAVE'})
    filter_folder: BoolProperty(default=True, options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == 'MESH'

    def invoke(self, context, event):
        paths = _core_module('blender_export_paths')
        try:
            self.directory = os.path.join(paths.export_folder(context.scene, self.directory), '')
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, paths.error_message(exc))
            return {'CANCELLED'}
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def _get_or_create_sun(self, context, name, position, target, energy):
        light_data = bpy.data.lights.get(name)
        if light_data is None:
            light_data = bpy.data.lights.new(name, type='SUN')
        light_data.energy = energy

        light_obj = bpy.data.objects.get(name)
        if light_obj is None:
            light_obj = bpy.data.objects.new(name, light_data)
            context.collection.objects.link(light_obj)

        look_dir = target - position
        light_obj.location = position
        light_obj.rotation_mode = "QUATERNION"
        light_obj.rotation_quaternion = look_dir.to_track_quat('-Z', 'Y')
        return light_obj

    def execute(self, context):
        scene = context.scene
        src_obj = context.active_object
        if src_obj is None or src_obj.type != 'MESH':
            self.report({"ERROR"}, "Select the skull (mesh object) before generating captures.")
            return {"CANCELLED"}
        frame = None
        if scene.gnm_reference_frame.use_for_captures:
            try:
                frame = _core_module('blender_reference_frame').current_record(scene)
                right, forward, up = np.asarray(frame['geometry']['axes_world']).T
                axes = (Vector(frame['geometry']['origin_mm']), Vector(right), Vector(up), Vector(forward))
            except (ValueError, TypeError, KeyError, OSError) as exc:
                self.report({'ERROR'}, str(exc))
                return {'CANCELLED'}
        else:
            axes = _estimate_facial_axes(scene)
        if axes is None:
            self.report({"ERROR"},
                        "Cannot estimate face orientation - place at least Glabella or "
                        "Nasion, plus both Eurion_Right and Eurion_Left markers.")
            return {"CANCELLED"}
        center, right_axis, up_axis, forward_axis = axes
        paths = _core_module('blender_export_paths')
        try:
            folder = paths.export_folder(scene, self.directory)
            staging = tempfile.TemporaryDirectory(dir=folder, prefix='.gnm-captures-')
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, paths.error_message(exc, self.directory))
            return {'CANCELLED'}

        max_dim = max(src_obj.dimensions)
        if frame is not None:
            max_dim = 2 * max((src_obj.matrix_world @ Vector(corner) - center).length
                              for corner in src_obj.bound_box)
        cam_distance = max_dim * 3.0
        light_distance = max_dim * 4.0

        cam_data = bpy.data.cameras.get("GNM_Camera_Documentare")
        if cam_data is None:
            cam_data = bpy.data.cameras.new("GNM_Camera_Documentare")
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = max_dim * 1.4
        if frame is not None:
            cam_data.clip_end = cam_distance + max_dim

        cam_obj = bpy.data.objects.get("GNM_Camera_Documentare")
        if cam_obj is None:
            cam_obj = bpy.data.objects.new("GNM_Camera_Documentare", cam_data)
            context.collection.objects.link(cam_obj)

        original_camera = scene.camera
        scene.camera = cam_obj

        key_dir = (forward_axis * 0.6 + right_axis * 0.6 + up_axis * 1.0).normalized()
        fill_dir = (forward_axis * 0.6 - right_axis * 0.6 + up_axis * 0.6).normalized()
        self._get_or_create_sun(context, "GNM_Lumina_Principala", center + key_dir * light_distance, center, energy=3.0)
        self._get_or_create_sun(context, "GNM_Lumina_Umplere", center + fill_dir * light_distance, center, energy=1.0)

        render = scene.render
        previous_settings = (render.filepath, render.resolution_x, render.resolution_y, render.image_settings.file_format)
        render.resolution_x = 1200
        scene.render.resolution_y = 1200
        scene.render.image_settings.file_format = 'PNG'

        views = [
            ("front", forward_axis),
            ("3quarter", (forward_axis + right_axis).normalized()),
            ("profile", right_axis),
        ]

        if frame is not None:
            cam_obj['gnm_reference_frame_json'] = json.dumps(frame, sort_keys=True, allow_nan=False)
        elif 'gnm_reference_frame_json' in cam_obj:
            del cam_obj['gnm_reference_frame_json']
        try:
            with staging as temporary:
                filenames = []
                for suffix, direction in views:
                    cam_obj.location = center + direction * cam_distance
                    look_dir = center - cam_obj.location
                    cam_obj.rotation_mode = "QUATERNION"
                    cam_obj.rotation_quaternion = (Matrix(_core_module('reference_frame').camera_basis(frame, suffix).tolist()).to_quaternion()
                        if frame is not None else look_dir.to_track_quat('-Z', 'Y'))
                    filename = f"{paths.image_stem(src_obj.name)}_{suffix}.png"
                    image = Path(temporary) / filename
                    render.filepath = str(image)
                    _render_documentation_still()
                    if not image.is_file() or image.stat().st_size == 0:
                        raise RuntimeError(f'Blender did not write the image {filename}')
                    filenames.append(filename)
                paths.publish_captures(Path(temporary), folder, filenames)
        except (OSError, RuntimeError, ValueError) as exc:
            detail = paths.error_message(exc, folder)
            self.report({'ERROR'}, f'{folder}: {detail}')
            return {'CANCELLED'}
        finally:
            render.filepath, render.resolution_x, render.resolution_y, render.image_settings.file_format = previous_settings
            scene.camera = original_camera

        self.report({"INFO"}, f"3 captures saved in {folder} (front/three-quarter/profile).")
        return {"FINISHED"}

class GNMRestorationRegion(PropertyGroup):
    uid: StringProperty()
    donor_reference: PointerProperty(type=bpy.types.Object)
    name: StringProperty(name='Region', default='Preserved fragment')
    enabled: BoolProperty(default=True)
    source_object: PointerProperty(name='Preserved source', type=bpy.types.Object,
                                  poll=lambda self, obj: obj.type == 'MESH')
    vertex_group: StringProperty(name='Donor vertex group', description='Blank uses the entire object; only complete faces with all vertex weights > 0.5 are copied')
    anatomy: EnumProperty(name='Anatomy', items=[('CRANIUM', 'Cranium', ''),
        ('MANDIBLE', 'Mandible', ''), ('NASAL', 'Nasal / central', ''), ('OTHER', 'Other', '')])
    action: EnumProperty(name='Action', items=[('KEEP', 'Keep preserved', 'Protect this original fragment without mirroring'),
        ('MIRROR', 'Mirror selected region', 'Generate an inferred patch on the opposite side; originals remain untouched'),
        ('DONOR', 'External donor copy', 'Created by Copy Aligned External Donor Region')], default='KEEP')
    donor_side: EnumProperty(name='Anatomical donor side', items=[('DR', 'Right', ''), ('ST', 'Left', '')])
    plane_object: PointerProperty(name='Region reference plane', type=bpy.types.Object,
        description='Optional local XY plane; required for an unarticulated mandible')
    result_object: PointerProperty(type=bpy.types.Object)
    notes: StringProperty(name='Restoration / articulation notes')


def _region_plane(scene, region):
    if region.plane_object is not None:
        return _core_module('blender_restoration').object_plane(region.plane_object)
    if region.anatomy == 'MANDIBLE' and not scene.gnm_settings.mandible_aligned:
        raise ValueError(f'{region.name}: use a mandibular reference plane or confirm reviewed articulation with the cranium')
    plane = _fit_midsagittal_plane(scene)
    if plane is None:
        raise ValueError('Set a reference-plane object or at least three non-collinear, observed cranial midline points enabled for the plane')
    if plane[2] > 1.5:
        raise ValueError('Plane RMS exceeds 1.5 mm. Review references or set an explicit plane before restoration')
    return plane


def _restoration_records(scene):
    import json
    records = []
    for item in scene.gnm_restoration_regions:
        record = dict(region=item.name, enabled=item.enabled, anatomy=item.anatomy,
                      action=item.action, donor_side=item.donor_side,
                      source=item.source_object.name if item.source_object else None,
                      vertex_group=item.vertex_group, notes=item.notes,
                      mandible_articulated=scene.gnm_settings.mandible_aligned)
        if item.result_object and item.result_object.get('gnm_region_patch') == item.uid:
            record['generated_patch'] = json.loads(item.result_object.get('gnm_restoration_metadata', '{}'))
            if item.result_object.data.get('gnm_origin_kind'):
                record['region_id'] = item.uid
                record['face_origin'] = item.result_object.data['gnm_origin_kind']
        records.append(record)
    return records


class GNM_OT_region_add(Operator):
    bl_idname = 'gnm.region_add'
    bl_label = 'Add Active Fragment'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and context.active_object is not None and context.active_object.type == 'MESH'

    def execute(self, context):
        import uuid
        if context.active_object.get('gnm_region_patch'):
            self.report({'ERROR'}, 'Select preserved bone, not a generated patch')
            return {'CANCELLED'}
        row = context.scene.gnm_restoration_regions.add()
        row.uid = uuid.uuid4().hex
        row.name = context.active_object.name
        row.source_object = context.active_object
        context.scene.gnm_restoration_active_index = len(context.scene.gnm_restoration_regions) - 1
        return {'FINISHED'}


class GNM_OT_region_remove(Operator):
    bl_idname = 'gnm.region_remove'
    bl_label = 'Remove Region and Its Generated Patch'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.gnm_restoration_regions)

    def execute(self, context):
        scene = context.scene
        index = scene.gnm_restoration_active_index
        row = scene.gnm_restoration_regions[index]
        if row.result_object and row.result_object.get('gnm_region_patch') == row.uid:
            bpy.data.objects.remove(row.result_object, do_unlink=True)
        scene.gnm_restoration_regions.remove(index)
        scene.gnm_restoration_active_index = min(index, max(0, len(scene.gnm_restoration_regions) - 1))
        return {'FINISHED'}


class GNM_OT_mirror_reconstruct(Operator):
    """Compatibility operator ID now generates separate, region-specific patches."""
    bl_idname = 'gnm.mirror_reconstruct'
    bl_label = 'Generate / Update Region Patches'
    bl_description = 'Mirror explicitly selected donors; regenerate managed patches; preserve every original fragment without cutting, joining or welding it'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(context.scene.gnm_restoration_regions)

    def execute(self, context):
        import json
        scene = context.scene
        settings = scene.gnm_settings
        geometry = _core_module('blender_restoration')
        rows = [row for row in scene.gnm_restoration_regions if row.enabled and row.action == 'MIRROR']
        try:
            if scene.unit_settings.system != 'METRIC' or abs(scene.unit_settings.scale_length - 0.001) > 1e-8:
                raise ValueError('Restoration requires world millimetres: Metric scale 0.001')
            if not rows:
                raise ValueError('Choose Mirror selected region for at least one donor; keep nasal/central anatomy as Keep preserved')
            sources = list({row.source_object for row in scene.gnm_restoration_regions if row.source_object})
            signatures = set()
            for row in rows:
                geometry.check_source(row.source_object)
                if row.result_object and row.result_object.get('gnm_region_patch') != row.uid:
                    raise ValueError('Result pointer does not refer to this region\'s generated patch')
                signature = (row.source_object.as_pointer(), row.vertex_group)
                if signature in signatures:
                    raise ValueError('Duplicate donor region: the same source/group is scheduled more than once')
                signatures.add(signature)
            protected = geometry.protected_surface(sources)
            prepared = []
            # Complete preflight and geometry before changing any output object.
            for row in rows:
                vertices, faces, metadata = geometry.build_patch(row.source_object, row.vertex_group,
                    _region_plane(scene, row), protected, settings.restoration_tolerance_mm)
                metadata.update(region=row.name, anatomy=row.anatomy, donor_side=row.donor_side,
                    notes=row.notes, preserved_objects=[obj.name for obj in sources],
                    plane_reference=(row.plane_object.name if row.plane_object else
                        settings.restoration_plane_object.name if settings.restoration_plane_object else
                        'observed cranial landmarks'))
                prepared.append((row, vertices, faces, metadata))
            for row, vertices, faces, metadata in prepared:
                obj = row.result_object
                if not faces and obj is None:
                    continue
                mesh = bpy.data.meshes.new('GNM_Inferred_' + row.name)
                mesh.from_pydata(vertices, [], faces)
                mesh.update()
                if scene.gnm_tag_mirrors or (obj is not None and obj.data.get('gnm_origin_kind')=='mirrored'):
                    _core_module('blender_surface_origin').tag(mesh,'mirrored')
                    metadata['origin']='mirrored'
                if obj is None:
                    obj = bpy.data.objects.new('GNM_Inferred_' + row.name, mesh)
                    scene.collection.objects.link(obj)
                    row.result_object = obj
                else:
                    old_mesh = obj.data
                    obj.data = mesh
                    if old_mesh.users == 0:
                        bpy.data.meshes.remove(old_mesh)
                obj.parent = None
                obj.matrix_world = Matrix.Identity(4)
                obj.hide_set(not bool(faces))
                obj['gnm_region_patch'] = row.uid
                obj['gnm_reconstructed_via_mirroring'] = True
                obj['gnm_mirror_source'] = row.source_object.name
                obj['gnm_mirror_intact_side'] = row.donor_side
                obj['gnm_mirror_rms_mm'] = metadata['plane_rms_mm']
                obj['gnm_restoration_metadata'] = json.dumps(metadata)
                if settings.aplica_materiale_distincte:
                    mesh.materials.append(_get_or_create_material('GNM_Inferred_Bone', (0.3, 0.55, 0.85, 1.0)))
            total = sum(len(faces) for _, _, faces, _ in prepared)
            contact = sum(meta['partial_contact_faces'] for _, _, _, meta in prepared)
            settings.restoration_status = f'{len(prepared)} regions; {total} inferred faces; {contact} faces near preserved surfaces. Inspect seams; originals retained.'
            self.report({'INFO'}, settings.restoration_status)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            settings.restoration_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class GNM_OT_audit_landmarks(Operator):
    bl_idname = 'gnm.audit_landmarks'
    bl_label = 'Audit Landmark Duplicates'

    def execute(self, context):
        scene = context.scene
        rows = [item for item in scene.gnm_markers if item.is_placed and _marker_terms(scene,item)[0]]
        bones = {item.label: item.bone_empty.matrix_world.translation[:] for item in rows}
        result = _core_module('marker_audit').audit_landmarks(
            [item.label for item in rows], [_resolve_vertex(item) for item in rows],
            [item.target_empty.matrix_world.translation[:] for item in rows], bones)
        missing = [item.label for item in rows if _resolve_vertex(item) is None]
        if missing:
            result['errors'].append('Unmapped: ' + ', '.join(missing))
        lines = ['GNM landmark audit', f"Included, placed: {result['included_count']}",
                 f"Unique model vertices: {result['unique_vertex_count']}"]
        lines.extend('ERROR: ' + entry for entry in result['errors'])
        lines.extend('REVIEW: ' + entry for entry in result['warnings'])
        lines.append(f'Registry: {len(_MARKER_DATA.LANDMARK_ORDER)} distinct labels and model vertices. Within 2 mm: Nasospinale/Acanthion (1.50 mm) and Midphiltrum/Subspinale (1.97 mm) candidates; review their distinct bone definitions. Proximity alone is not duplication.')
        text = bpy.data.texts.get('GNM_Landmark_Audit') or bpy.data.texts.new('GNM_Landmark_Audit')
        text.clear()
        text.write('\n'.join(lines))
        self.report({'WARNING'} if result['errors'] else {'INFO'},
                    f"Audit: {len(result['errors'])} errors, {len(result['warnings'])} proximity warnings. See GNM_Landmark_Audit")
        return {'FINISHED'}


class GNM_OT_export_csv(Operator):
    bl_idname = "gnm.export_csv"
    bl_label = "Export reviewed markers CSV"
    filepath: StringProperty(subtype="FILE_PATH", default="markers_v3.csv")
    check_existing: BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        paths = _core_module('blender_export_paths')
        try:
            self.filepath = str(paths.export_file(context.scene, self.filepath, 'markers_v3.csv'))
        except (ValueError, OSError) as exc:
            self.report({'ERROR'}, paths.error_message(exc))
            return {'CANCELLED'}
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        try:
            state = _core_module("blender_workflow").checked_state(context.scene)
            paths = _core_module('blender_export_paths')
            path = paths.export_file(context.scene, self.filepath, 'markers_v3.csv')
            _export_markers(context.scene, str(path), workflow_state=state)
        except (ValueError, OSError, ImportError) as exc:
            self.report({"ERROR"}, _core_module('blender_export_paths').error_message(exc, self.filepath))
            return {"CANCELLED"}

        context.scene.gnm_settings.ultim_export_csv = path.name
        context.scene.gnm_settings.ultim_export_timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        self.report({"INFO"}, "Export complete!")
        return {"FINISHED"}

# =======================================================================
# SECTIUNEA V13 - RECONSTRUCTIE GNM LIVE (DOUA VIEWPORT-URI)
# =======================================================================
# Ipoteze documentate (cerute explicit pentru livrabil):
#
# 1. ORIENTARE/UNITATI. Modelul GNM Head v3.0 (gnm_head.npz) este in METRI,
#    cu +X = stanga anatomica, +Y = sus, +Z = anterior. cranio.backend il
#    converteste in milimetri; aici il incarcam direct in float32 (vezi
#    _load_gnm_model) cu aceeasi conversie (x1000), pentru a injumatati
#    memoria (basis ~54 MB in loc de ~108 MB) si varful de incarcare.
#    Craniul din scena Blender e in mm (V12 forteaza scale_length=0.001).
#    Fitul este complet frame-agnostic: Umeyama recupereaza rotatie+scala+
#    translatie intre spatiul modelului si world-ul craniului, deci NU
#    presupunem nicio orientare a craniului. Singura conventie cosmetica:
#    inainte de primul fit, template-ul GNM (Y-up) e rotit cu +90 deg pe X
#    ca sa apara "in picioare" intr-o lume Blender Z-up; dupa >=3 markeri,
#    transformarea estimata suprascrie complet matrix_world obiectului.
#
# 2. TINTA FITULUI. Ca si exportul CSV offline, fitul foloseste
#    target_empty (pozitia PE PIELE = os + adancimea tesutului de-a lungul
#    normalei), nu bone_empty. GNM Head este un model al suprafetei pielii.
#
# 3. SPLIT-UL. "Split orizontal" din specificatie este implementat ca
#    bpy.ops.screen.area_split(direction='VERTICAL'): linia de taiere este
#    verticala, deci cele doua panouri rezulta alaturate ORIZONTAL
#    (stanga/dreapta). Ambele viewport-uri arata ACEEASI scena (in Blender
#    scena e proprietate de window, deci doua scene in aceeasi fereastra nu
#    se poate); izolarea vizuala se face cu local-view per area:
#    stanga = toate obiectele scenei EXCEPTAND cele GNM-live, dreapta =
#    doar obiectele GNM-live. Butonul "Setup / Repara Layout" reconstruieste
#    idempotent ambele local-view-uri (util daca utilizatorul iese din
#    local view cu Numpad-/).
#
# 4. EXECUTION. Preview snapshots and numerical fits run serially on the
#    main-thread timer. Heavy previews can pause Blender; final fitting uses
#    the external process below. Preview, finalization and the CLI call the
#    same solver (cranio.solver.solve) with the same observations and chords.
#
# 5. CORRESPONDENCE. Manual vertex selection takes precedence over an
#    explicitly selected reviewed map, then the catalogue vertex. These
#    skin-vertex candidates require independent anatomical review.
#
# 6. PRIORS. The identity prior has one fixed multiplier (prior_strength,
#    default 1); an optional demographic prior is an inherited heuristic.
#    Each marker brings its own declared sigma; none is assumed.
# -----------------------------------------------------------------------

GNM_LIVE_COLLECTION = "GNM_Live"
GNM_MESH_NAME = "GNM_HEAD_LIVE"
GNM_GHOST_PREFIX = "GNM_LM_"

# The nose and eye constructions (Gerasimov among them) are drawn by cranio.blender_constructions
# from the preview worker's Construction.as_dict() rows; diagnostic only, never in the fit.
_GERASIMOV = 'nose_gerasimov_ullrich_stephan_2011'
# The cyan Gerasimov ghost of add-ons before the construction layer, removed on model load.
_LEGACY_GERASIMOV_GHOST = 'GNM_PRONASALE_GERASIMOV'
_PRONASALE_VID = 12296  # iBUG 30 = varful nasului (nu e in LABEL_TO_VERTEX)


class _LiveState:
    """Stare globala a modulului live (singleton _LIVE).

    Tinuta la nivel de modul (nu in scena): modelul numpy supravietuieste
    schimbarii de fisier .blend, iar thread-ul/timerul se opresc curat la
    unregister / reload (F8).
    """

    def __init__(self):
        self.case_token = None
        self.geometry_epoch = 0
        self.reviewed_map = {}
        self.model_hash = None
        self.model = None          # FaceModelData (mu/basis float32, mm)
        self.label_to_vertex = None  # dict din cranio.backend (sau fallback)
        self.json_map = None       # harta revizuita aleasa explicit de utilizator (json_path)
        self.enabled = False       # modul live pornit/oprit
        self.worker = None         # legacy state slot; no Python thread is started
        self.stop_event = threading.Event()
        self.pending = None        # snapshot de fit (latest-wins)
        self.refit_requested_at = None  # debounce before reading evaluated geometry
        self.pending_lock = threading.Lock()
        self.result = None         # ultimul rezultat de fit gata de aplicat
        self.result_lock = threading.Lock()
        self.fingerprints = {}     # nume_scena -> fingerprint markeri
        # The solver settings of cranio.preview.fit_preview, mirrored by the timer.
        self.cfg = {"identity_subspace": "all", "prior_strength": 1.0, "prior_weight": 1.0}
        self.last_c = None         # ultimii coeficienti (pt. picking)
        self.prior = None          # {"mean","scale"} npz demografic (sau None)
        # Sampled registered bone surface: Gerasimov profile points only.
        self.skull = None          # {"points","normals","tree","seed","sources"}


_LIVE = _LiveState()

# Cache de importuri lenes din pachetul cranio (acelasi cod ca offline-ul).
_CRANIO = {}


def _repo_root_from_npz(npz_path):
    """Radacina repo-ului dedusa din calea npz:
    <root>/gnm/shape/data/versions/v3_0/gnm_head.npz"""
    return os.path.abspath(os.path.join(
        os.path.dirname(npz_path), "..", "..", "..", "..", ".."))



def _ensure_cranio(npz_path):
    try:
        _core_module("solver")
        _core_module("preview")
        _core_module("constructions.nose")
        _core_module("constructions.eyes")
        backend = _core_module("backend")
        _CRANIO.update({
            "LABEL_TO_VERTEX": backend.GNMBackend().landmark_vertex_map,
        })
        return True, ""
    except ImportError as exc:
        return False, f"Install the complete gnm_cranio ZIP: {exc}"


def _load_gnm_model(npz_path):
    digest = _core_module("validation").sha256_file(npz_path)
    if digest != _core_module("backend.gnm_backend").OFFICIAL_V3_SHA256:
        raise ValueError("This add-on's built-in landmark map requires the reviewed GNM Head v3 asset; run gnm-doctor")
    return _core_module("backend").GNMBackend(npz_path).load(dtype=np.float32)
def _label_to_vertex_map():
    """Catalogue label-to-skin-vertex candidates; review anatomically.

    Prefera LABEL_TO_VERTEX din cranio.backend (sursa unica de adevar);
    fallback: acelasi tabel din catalog, citit direct din gnm_backend."""
    if _CRANIO.get("LABEL_TO_VERTEX"):
        return _CRANIO["LABEL_TO_VERTEX"]
    return _VERTEX_DATA.LABEL_TO_VERTEX


def _marker_item(scene, label):
    for m in scene.gnm_markers:
        if m.label == label:
            return m
    return None


@lru_cache(maxsize=8)
def _saved_vertices(encoded):
    return json.loads(encoded)


def _case_vertices(scene):
    if scene.workflow.verified_path:
        return _saved_vertices(scene.workflow.verified_vertices)
    if _LIVE.case_token == (int(scene.as_pointer()), scene.gnm_settings.case_id):
        return _LIVE.reviewed_map
    return {}


def _resolve_vertex(item, reviewed_map=None):
    """Resolve a case override, then the loaded correspondence map, then the built-in candidate."""
    if item.gnm_vertex_override >= 0:
        vertex = int(item.gnm_vertex_override)
        return vertex if vertex < _MAPPING.GNM_V3_VERTEX_COUNT else None
    if reviewed_map is None:
        reviewed_map = _case_vertices(item.id_data)
    # A legacy label not yet migrated resolves like its catalog ID, as it did when saved.
    label = _CATALOG.canonical_label(item.label)
    for key in (item.label, label):
        if reviewed_map and key in reviewed_map:
            return reviewed_map[key]
    vid = _label_to_vertex_map().get(label)
    if vid is not None:
        return int(vid)
    return None


def _gnm_live_row_status(item):
    """(icon, text) pentru coloana de status GNM din UIList."""
    if item.gnm_vertex_override >= 0:
        return "PINNED", "M"
    if _resolve_vertex(item) is None:
        return "ERROR", "!"
    if not item.mapping_reviewed:
        return "QUESTION", "~"
    return "LINKED", ""


def _weight_of(label, item=None, *, legacy_confidence=False):
    """The explicit fit multiplier w: the marker's own fit_weight when set (> 0), otherwise 1.

    Catalog confidence weights never reach the fit; uncertainty comes from the marker's sigma.
    legacy_confidence gives the default that add-ons before 22.0 used instead of 1; only the frozen
    donor state of a signed guided case asks for it (blender_workflow.snapshot), so that the case
    keeps its input digest and donor_fit replays it exactly as signed.
    """
    if item is not None and item.fit_weight > 0:
        return float(item.fit_weight)
    if legacy_confidence:
        return _core_module('workflow').legacy_confidence(label)
    return 1.0


# -----------------------------------------------------------------------
# V13: obiecte scena (colectie, mesh GNM, ghost-uri)
# -----------------------------------------------------------------------
def _case_name(base, scene=None):
    scene = scene or bpy.context.scene
    _case_token(scene)
    return base + '_' + scene.gnm_settings.case_id[:12]


def _gnm_collection():
    coll = bpy.data.collections.get(_case_name(GNM_LIVE_COLLECTION))
    if coll is None:
        coll = bpy.data.collections.new(_case_name(GNM_LIVE_COLLECTION))
        bpy.context.scene.collection.children.link(coll)
    return coll


def _gnm_live_objects():
    """Setul obiectelor vizibile doar in viewport-ul drept (mesh + ghost)."""
    objs = set()
    preview = bpy.context.scene.workflow.preview_object
    if preview is not None:
        objs.add(preview)
    obj = bpy.context.scene.objects.get(_case_name(GNM_MESH_NAME))
    if obj is not None:
        objs.add(obj)
    # The construction layer belongs to the right viewport too, with the fitted face.
    prefixes = (GNM_GHOST_PREFIX, _core_module('blender_constructions').PREFIX)
    for o in bpy.context.scene.objects:
        if o.name.startswith(prefixes):
            objs.add(o)
    return objs


def _ensure_gnm_mesh_object(context):
    """Creeaza (o singura data) obiectul mesh GNM.

    Vertecsii sunt tinuti in SPATIUL MODELULUI (mm); transformarea de
    similaritate estimata de fit se aplica prin obj.matrix_world, deci la
    fiecare update rescriem doar pozitiile (foreach_set), nu si topologia.
    """
    model = _LIVE.model
    obj = bpy.context.scene.objects.get(_case_name(GNM_MESH_NAME))
    if obj is not None:
        # La re-incarcare: rescriem template-ul si resetam poza cosmetica
        # (un eventual fit vechi nu mai corespunde noului model).
        obj.data.vertices.foreach_set("co", model.mu.ravel())
        if 'gnm_fit_state' in obj:
            del obj['gnm_fit_state']
        obj.data.update()
        obj.matrix_world = Matrix.Rotation(np.deg2rad(90.0), 4, 'X')
        return obj
    me = bpy.data.meshes.new(GNM_MESH_NAME + "_MESH")
    n = model.vertex_count
    me.vertices.add(n)
    me.vertices.foreach_set("co", model.mu.ravel())
    tris = model.triangles
    nloops = int(tris.size)
    me.loops.add(nloops)
    me.loops.foreach_set("vertex_index", tris.ravel())
    nf = int(tris.shape[0])
    me.polygons.add(nf)
    me.polygons.foreach_set(
        "loop_start", np.arange(0, nloops, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(nf, 3, dtype=np.int32))
    me.update()
    me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(nf, dtype=np.bool_))

    obj = bpy.data.objects.new(_case_name(GNM_MESH_NAME), me)
    obj['gnm_generated'] = True
    # Cosmetic pre-fit: modelul e Y-up, lumea Blender Z-up (vezi ipoteza 1).
    obj.rotation_euler = (np.deg2rad(90.0), 0.0, 0.0)
    obj.color = (0.76, 0.57, 0.42, 1.0)
    _gnm_collection().objects.link(obj)
    mat = _get_or_create_material("GNM_Piele_Live", (0.76, 0.57, 0.42, 1.0))
    me.materials.append(mat)
    return obj


def _refresh_marker_objects(scene):
    """Coloreaza obiectele markerilor plasati (os/piele/bat) cu aceeasi
    schema de culori ca ghost-urile (vezi legenda din panou).

    Spre deosebire de ghost-uri (care se ascund cand landmark-ul nu are
    correspondenta GNM), batul ramane vizibil si in cazul rosu - el sta
    pe craniu (viewport-ul stang), nu pe capul GNM."""
    adapter = _core_module('blender_workflow')
    adapter.sync_colours(scene, adapter.blender_placement.source_hashes(scene))


def _refresh_ghosts(scene, *, colours_synced=False):
    """Sincronizeaza culorile/vizibilitatea ghost-urilor cu starea curenta.

    Ghost-urile sunt sfere mesh cu material de status (blender_marker_display):
    un Empty nu arata obj.color in viewport.
    """
    show = scene.gnm_live.show_ghosts
    size = scene.gnm_settings.marker_size_mm * 1.3
    display = _core_module('blender_marker_display')
    for lbl in _MARKER_DATA.LANDMARK_ORDER:
        obj = scene.objects.get(_case_name(GNM_GHOST_PREFIX + lbl, scene))
        if obj is None:
            continue
        item = _marker_item(scene, lbl)
        unmapped = (item is None or _resolve_vertex(item) is None)
        obj.hide_set((not show) or unmapped)
        display.resize(obj, size)
    # Betele/empties-urile markerilor (viewport-ul stang) urmeaza aceeasi
    # schema de culori.
    if not colours_synced:
        _refresh_marker_objects(scene)


def _ensure_ghosts(context):
    """Creeaza ghost-urile (cate unul per eticheta V12) si le initializeaza
    la pozitiile din template (prin matrix_world curent al mesh-ului GNM)."""
    scene = context.scene
    coll = _gnm_collection()
    mesh_obj = bpy.context.scene.objects.get(_case_name(GNM_MESH_NAME))
    m_world = (np.array(mesh_obj.matrix_world, dtype=np.float64)
               if mesh_obj is not None else np.eye(4))
    model = _LIVE.model
    for item in scene.gnm_markers:
        lbl = item.label
        name = _case_name(GNM_GHOST_PREFIX + lbl, scene)
        obj = bpy.data.objects.get(name)
        if obj is None:
            obj = _core_module('blender_marker_display').new_point(
                scene, name, (0., 0., 0.), scene.gnm_settings.marker_size_mm * 1.3, coll)
        obj.show_in_front = True
        obj.hide_render = True
        item = _marker_item(scene, lbl)
        vid = (_resolve_vertex(item) if item is not None
               else _label_to_vertex_map().get(lbl))
        if vid is not None and model is not None:
            p = model.mu[vid].astype(np.float64)
            obj.location = m_world[:3, :3] @ p + m_world[:3, 3]
        elif mesh_obj is not None:
            obj.location = mesh_obj.matrix_world.translation
    # The Gerasimov estimate is now drawn by the construction layer.
    legacy = scene.objects.get(_case_name(_LEGACY_GERASIMOV_GHOST, scene))
    if legacy is not None and legacy.type == 'EMPTY':
        bpy.data.objects.remove(legacy, do_unlink=True)
    _refresh_ghosts(scene)


def _update_ghosts_from_fit(scene, v_model, scale, rot, trans):
    """Muta ghost-urile la pozitiile landmark-urilor GNM dupa un fit."""
    idx_labels = []
    idxs = []
    for item in scene.gnm_markers:
        vid = _resolve_vertex(item)
        if vid is None:
            continue
        idx_labels.append(item.label)
        idxs.append(vid)
    if not idxs:
        return
    vw = scale * (v_model[np.asarray(idxs)] @ rot.T) + trans
    for k, lbl in enumerate(idx_labels):
        obj = scene.objects.get(_case_name(GNM_GHOST_PREFIX + lbl, scene))
        if obj is not None:
            obj.location = vw[k]


def _show_constructions(scene, res):
    """Draw a preview result's construction rows; clear every method it has none for. MAIN thread."""
    layer = _core_module('blender_constructions')
    rows = res.get('constructions') or []
    layer.draw(scene, rows, local_view_of=scene.objects.get(_case_name(GNM_MESH_NAME, scene)))
    drawn = {row['method'] for row in rows}
    for method in layer.METHODS:
        if method not in drawn:
            layer.clear(scene, method)
    scene.gnm_constructions.status = layer.status_text(rows, res.get('construction_reasons'),
                                                       res.get('construction_report'))


# -----------------------------------------------------------------------
# V13: raycast filtrat (craniul sta "in interiorul" capului GNM)
# -----------------------------------------------------------------------
def _record_marker_surface(item, hit_object, geometry_digest=None):
    scene = bpy.context.scene
    inferred = hit_object is not None and bool(hit_object.get('gnm_reconstructed_via_mirroring') or hit_object.get('gnm_external_donor'))
    source = next((r for r in _bone_sources(scene) if r.source_object == hit_object), None)
    if not inferred and source is None:
        raise ValueError('Marker source is not registered observed bone')
    item.bone_status = 'reconstructed' if inferred else 'observed'
    if item.bone_empty is not None:
        item.bone_empty['gnm_bone_source_id'] = source.uid if source else str(hit_object.get('gnm_region_patch', 'inferred'))
        if geometry_digest:
            item.bone_empty['gnm_source_sha256_at_placement'] = geometry_digest
        elif source:
            _, _, digest, _ = _core_module('blender_sources').source_geometry(hit_object, bpy.context.evaluated_depsgraph_get(), source.flip_normals)
            item.bone_empty['gnm_source_sha256_at_placement'] = digest
    if inferred:
        item.use_for_fit = False
        item.use_for_plane = False
        item.marker_notes = 'Placed on inferred bone; review before inclusion. ' + item.marker_notes


def _ray_cast_skull(scene, depsgraph, origin, direction, max_hops=32, return_object=False, return_face=False):
    """Ray-march through non-bone objects; accept explicitly registered surfaces."""
    sources = {r.source_object: r for r in _bone_sources(scene)}
    inferred = {r.result_object for r in scene.gnm_restoration_regions if r.enabled and r.result_object is not None}
    o = origin.copy()
    for _ in range(max_hops):
        hit, location, normal, face_index, obj, _ = scene.ray_cast(depsgraph, o, direction)
        if not hit:
            break
        obj = getattr(obj, 'original', obj)
        if obj in sources or obj in inferred:
            if obj in sources and sources[obj].flip_normals:
                normal = -normal
            if return_face:
                return True, location, normal, obj, face_index
            return (True, location, normal, obj) if return_object else (True, location, normal)
        o = location + direction*.05
    if return_face:
        return False, None, None, None, None
    return (False, None, None, None) if return_object else (False, None, None)


# -----------------------------------------------------------------------
# Registered bone samples (Gerasimov profile points)
# -----------------------------------------------------------------------
# The dense skull constraints and the markerless ICP alignment were retired
# with the unified statistical solver: the face is fitted to markers with a
# declared sigma and to bone chords only. Prepared bone samples feed the
# Gerasimov diagnostic.


def _push_worker_result(res):
    """Scrie un rezultat intermediar pe canalul normal (latest-wins)."""
    with _LIVE.result_lock:
        _LIVE.result = res


class GNM_OT_prepare_skull(Operator):
    """Prepare all enabled preserved sources, including visible modifiers."""
    bl_idname = 'gnm.prepare_skull'
    bl_label = 'Prepare Registered Bones'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        scene = context.scene
        try:
            if not _is_mm_scene(scene):
                raise ValueError('Scene must use world-mm coordinates (metric scale .001)')
            _bind_case(scene)
            sources = _bone_sources(scene, True)
            if not sources:
                raise ValueError('Register preserved bone sources first')
            data, areas = [], []
            for row in sources:
                if not row.normals_reviewed:
                    raise ValueError('Review exterior normals for every dense source')
                if row.anatomy in ('MANDIBLE', 'MIXED') and not scene.gnm_settings.mandible_aligned:
                    raise ValueError('Classify bones and review mandibular articulation before dense fitting')
                points, triangles, _, _ = _core_module('blender_sources').source_geometry(row.source_object, context.evaluated_depsgraph_get(), row.flip_normals)
                tri = points[triangles]
                areas.append(np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1).sum())
                data.append((points, triangles))
            rng, samples, normals = np.random.default_rng(42), [], []
            for (points, triangles), area in zip(data, areas):
                count = max(32, int(60000*area/max(sum(areas), 1e-12)))
                sampled, normal = _core_module('blender_sources').sample_surface(points, triangles, count, rng)
                samples.append(sampled)
                normals.append(normal)
            points, normals = np.concatenate(samples), np.concatenate(normals)
            kd = kdtree.KDTree(len(points))
            for i, point in enumerate(points):
                kd.insert(point, i)
            kd.balance()
            _LIVE.geometry_epoch += 1
            _LIVE.skull = dict(points=points, normals=normals, tree=kd, seed=42,
                sources=[r for r in _source_manifest(scene, context.evaluated_depsgraph_get()) if r['use_dense']])
            scene.gnm_live.skull_status = f'{len(points)} points from {len(sources)} observed objects'
            return {'FINISHED'}
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


# -----------------------------------------------------------------------
# Preview snapshots, serial numerical work and result application
# -----------------------------------------------------------------------
def _fingerprint(scene):
    """Amprenta ieftina a pozitiilor markerilor (detecteaza add/move/delete,
    undo, schimbari de override) fara polling constant."""
    parts = []
    for item in scene.gnm_markers:
        if not item.is_placed:
            parts.append((item.label, item.gnm_vertex_override, 0))
            continue
        b = item.bone_empty.matrix_world.translation
        t = item.target_empty.matrix_world.translation
        parts.append((item.label, item.gnm_vertex_override, item.use_for_fit, item.fit_weight, 1,
                      item.is_property_set('wf_depth'),
                      item.mapping_reviewed, item.bone_status, item.tissue_source,
                      item.bone_empty.get('gnm_bone_source_id', ''), item.bone_empty.get('gnm_source_sha256_at_placement', ''),
                      round(b.x, 3), round(b.y, 3), round(b.z, 3),
                      round(t.x, 3), round(t.y, 3), round(t.z, 3), _marker_sigma(item)))
    if getattr(scene,'gnm_guide_active',''):
        parts.append(scene.gnm_guide_active)
    if getattr(scene,'gnm_origin_policy',''):
        parts.append(scene.gnm_origin_policy)
    parts.append(_core_module('blender_craniometry').fingerprint(scene))
    return tuple(parts)


def _marker_terms(scene, item, *, origin_factors=True, legacy_confidence=False):
    weight = _weight_of(item.label, item, legacy_confidence=legacy_confidence)
    terms = item.use_for_fit,weight,''
    if item.bone_empty and item.bone_empty.get('gnm_repaired_face') and item.bone_status!='reconstructed':
        return False,weight,'repaired face mislabelled; review provenance'
    if getattr(scene, 'gnm_guide_active', ''):
        try:
            spec = _core_module('blender_scenarios').active(scene)
        except ValueError:
            return False,weight,'stale guide; clear or reapply'
        terms = _core_module('scenarios').decision(spec,item.label,item.bone_status,*terms[:2])
    if origin_factors and getattr(scene,'gnm_origin_policy',''):
        return _core_module('blender_surface_origin').terms(scene,item,*terms)
    return terms


def _marker_sigma(item):
    """(sigma_n, sigma_t, constraint, surface normal) of a marker, as the CSV v4 columns hold them.

    A sigma of 0 is not entered: None, never a default. The normal is the bone-surface axis
    the guided state uses (blender_workflow.surface_axis), or None when the marker has none;
    the fit snapshot then applies observations.derive_normal, like the CLI reader.
    """
    axis = _core_module('blender_workflow').surface_axis(item)
    return (float(item.wf_sigma_n) if item.wf_sigma_n > 0 else None,
            float(item.wf_sigma_t) if item.wf_sigma_t > 0 else None,
            item.wf_constraint,
            tuple(float(c) for c in axis) if axis.length >= .5 else None)


def _included_fit_markers(scene):
    """Cheap eligibility iterator shared by UI counts and fit snapshots.

    No evaluated meshes, disk access, provenance checks or RNA writes belong
    in panel drawing. Full validation remains in the actual fit/export path.
    Only depths the user entered (wf_depth set, 0.0 included) reach the fit.
    """
    for item in scene.gnm_markers:
        if (item.is_placed and item.use_for_fit and item.is_property_set('wf_depth')
                and _marker_terms(scene,item)[0]):
            vertex = _resolve_vertex(item)
            if vertex is not None:
                yield item, vertex


def _build_snapshot(scene, *, cached=False):
    """The fit inputs of cranio.preview.fit_preview: one row per included marker
    (label, vertex, skin target, explicit weight w, sigma_n, sigma_t, constraint,
    surface normal), the bone chords and the feature observations (the Guyomarc'h eyes)
    with their report rows. Ruleaza pe MAIN thread (citeste bpy).

    `cached` lets the case document reuse unchanged bone-source digests (_MANIFEST_CACHE);
    only the live timer passes it. Finalize, the offline fit and every other caller hash the
    current geometry of each source."""
    _core_module('blender_articulation').require_review(scene)
    if getattr(scene,'gnm_origin_policy',''):
        _core_module('blender_surface_origin').metadata(scene,None)
    if getattr(scene,'gnm_guide_active',''):
        _core_module('blender_scenarios').active(scene)
    labels, verts, tgts, ws = [], [], [], []
    sigma_n, sigma_t, constraints, normals = [], [], [], []
    derive_normal = _core_module('observations').derive_normal
    for item, vid in _included_fit_markers(scene):
        p = item.target_empty.matrix_world.translation
        labels.append(item.label)
        verts.append(vid)
        tgts.append((p.x, p.y, p.z))
        ws.append(_marker_terms(scene,item)[1])
        n_sigma, t_sigma, constraint, surface = _marker_sigma(item)
        sigma_n.append(n_sigma)
        sigma_t.append(t_sigma)
        constraints.append(constraint)
        # Without a surface normal, the bone-to-target direction: the CLI reader's rule exactly.
        normals.append(derive_normal(surface, tuple(item.bone_empty.matrix_world.translation),
                                     (p.x, p.y, p.z), float(item.tissue_depth_mm)))
    if not scene.gnm_settings.mandible_aligned and any(label in _MARKER_DATA.MANDIBULAR_LANDMARKS for label in labels):
        raise ValueError('Review mandibular articulation before using mandibular landmarks')
    _core_module('marker_audit').require_unique_landmarks(labels, verts, tgts)
    rows = dict(labels=labels, verts=verts, targets=tgts, weights=ws, sigma_n=sigma_n, sigma_t=sigma_t,
                constraints=constraints, normals=normals)
    craniometry = _core_module('blender_craniometry')
    # One case document for the chords and the eyes, with the scene's current bone-source
    # manifest; it is built only when an enabled chord row or the eyes can reach the fit.
    skull_follow = _core_module('blender_skull_follow')
    document = (craniometry.live_document(scene, cached=cached) if craniometry.chord_rows_enabled(scene)
                or craniometry.eyes_in_fit(scene) or skull_follow.enabled(scene) else None)
    # C6: chords resolve against the markers that become observations, as in the CLI and guided flow.
    chords, skipped_chords = craniometry.snapshot_chords(
        scene, *_core_module('preview').fitted_markers(rows), doc=document)
    # The Guyomarc'h eyes through cranio.eye_observations, as the CLI builds them.
    feature_observations, feature_rows = craniometry.snapshot_eyes(scene, document)
    # The BONE positions of the placed nasal markers (the constructions work on the skull, never
    # on the skin targets); _constructions_worker chooses which of them each method reads.
    nose = _core_module('constructions.nose')
    nose_codes = set(nose.GERASIMOV_CODES) | set(nose.RYNN_CODES) | set(nose.MIDLINE_CODES)
    bone = {}
    for item in scene.gnm_markers:
        if item.is_placed and item.bone_empty is not None and item.label in nose_codes:
            p = item.bone_empty.matrix_world.translation
            bone[item.label] = (p.x, p.y, p.z)
    snap = {
        "case_token": _case_token(scene), "geometry_epoch": _LIVE.geometry_epoch,
        "labels": labels,
        "verts": np.asarray(verts, dtype=np.int64),
        "targets": np.asarray(tgts, dtype=np.float64).reshape(-1, 3),
        "weights": np.asarray(ws, dtype=np.float64),
        "sigma_n": sigma_n, "sigma_t": sigma_t, "constraints": constraints, "normals": normals,
        "chords": chords, "chords_skipped": skipped_chords,
        "feature_observations": feature_observations, "feature_rows": feature_rows,
        "bone": bone,
        # The Guyomarc'h construction layer reads this document, only while the eyes are in the fit.
        "eye_document": document if craniometry.eyes_in_fit(scene) else None,
    }
    # Skin follows skull: only while on, so a snapshot without it is exactly as before.
    follow = skull_follow.snapshot_entry(scene, document)
    if follow is not None:
        snap['skull_follow'] = follow
    return snap


def _request_refit(scene):
    """Coalesce edits without building snapshots in RNA/depsgraph callbacks.

    The main-thread timer reads the latest positions once edits settle.
    No geometry/hash/solver work is done during dragging or property updates.
    """
    if not _LIVE.enabled or _LIVE.model is None or scene.name != getattr(_LIVE, "scene_name", scene.name):
        return
    _LIVE.refit_requested_at = time.monotonic()
    with _LIVE.pending_lock:
        _LIVE.pending = None


def _on_fit_settings_update(self, context):
    if context is not None:
        _request_refit(context.scene)


def _fit_settings(st):
    """The solver settings of the live panel, as fit_preview and finalize_snapshot take them."""
    return dict(identity_subspace=st.identity_subspace, prior_strength=float(st.prior_strength),
                prior_weight=float(st.prior_weight))


def _gerasimov_status(row, rot, trans, v_model):
    """The Gerasimov status line (V13.6 text) from its Construction.as_dict() row."""
    if not row['predicted']:
        reason = ('missing: ' + ', '.join(row['missing']) if row['missing']
                  else row['notes'][-1] if row['notes'] else 'no prediction')
        return f'Gerasimov: n/a - {reason[:90]}'
    tip = np.asarray(row['predicted']['pronasale'], dtype=np.float64)
    fitted = v_model[_PRONASALE_VID].astype(np.float64) @ rot.T + trans
    segments = {p['name']: np.asarray(p['coordinates'], dtype=np.float64) for p in row['primitives']}
    # The upper tangent starts at its anchor. Only the Nasion->Rhinion fallback (no skull samples,
    # or no usable nasal profile) anchors it at Rhinion itself, which then differs from the anchor
    # along the lateral axis alone.
    offset = segments['upper_tangent'][0] - segments['rhinion_pronasale'][0]
    fallback = all(abs(offset @ np.asarray(row['axes'][axis])) < 1e-6 for axis in ('superior', 'anterior'))
    measures = row['measures']
    return (f"Gerasimov: delta fit {np.linalg.norm(tip - fitted):.1f} mm | "
            f"Rhinion {measures['dist_rhinion_mm']:.1f} mm, {measures['angle_deg']:.0f} deg"
            + (" (no skull: N->R dir.)" if fallback else ""))


def _constructions_worker(snap, rot, trans, v_model):
    """The nose and eye constructions of a preview snapshot, as Construction.as_dict() rows. Numpy only.

    Diagnostic, never in the fit; blender_constructions.draw shows the rows on the main thread.
    - Nose, whenever one of a method's input points exists: Rynn 2010 and Tedeschi-Oliveira 2016
      from the bone positions of the markers in the fit, as the CLI; Gerasimov from the placed
      nasal markers and the prepared skull samples in the fitted pose frame, as before. Gerasimov
      needs the fitted pose: `rot` is None when the solver refused the snapshot.
    - Eyes: Guyomarc'h 2012 on the accepted craniometry points of the snapshot's document, only
      while the eyes are in the fit.
    A construction that fails is reported in the reasons, never raised into the fit.
    Returns (rows in the layer's method order, {method: reason} for a method with points but no
    row, the Gerasimov status line).
    """
    nose = _core_module('constructions.nose')
    eyes = _core_module('constructions.eyes')
    bone = {label: np.asarray(xyz, dtype=np.float64) for label, xyz in (snap.get('bone') or {}).items()}
    in_fit = set(snap.get('labels', ()))
    fitted = {label: xyz for label, xyz in bone.items() if label in in_fit}
    document = snap.get('eye_document')
    builds, reasons = [], {}
    if document is None:
        reasons['eyes_guyomarch_2012'] = 'eyes not enabled for the fit'
    else:
        accepted_points = _core_module('craniometry').accepted_points
        builds.append(('eyes_guyomarch_2012', lambda: eyes.guyomarch_2012(
            accepted_points(document, eyes.GUYOMARCH_CODES)[0])))
    if any(code in bone for code in nose.GERASIMOV_CODES):
        if rot is None:
            reasons[_GERASIMOV] = 'no fitted pose'
        else:
            skull = (_LIVE.skull or {}).get('points')
            # The BONE positions and skull samples in the pose-aligned anatomical axes, in mm.
            aligned = {label: (xyz - trans) @ rot for label, xyz in bone.items()}
            builds.append((_GERASIMOV, lambda: nose.gerasimov(
                aligned, None if skull is None else (skull - trans) @ rot, rot, trans)))
    if any(code in fitted for code in nose.RYNN_CODES):
        builds.append(('nose_rynn_2010', lambda: nose.rynn_2010(fitted)))
    if any(code in fitted for code in nose.MIDLINE_CODES):
        builds.append(('nose_tedeschi_oliveira_2016', lambda: nose.tedeschi_oliveira_2016(fitted)))
    rows, status = [], ''
    for method, build in builds:
        try:
            row = build().as_dict()
        except (ValueError, TypeError, KeyError) as exc:  # degenerate geometry or a malformed document
            reasons[method] = f'construction failed: {exc}'
            if method == _GERASIMOV:
                status = f'Gerasimov: n/a - construction failed: {str(exc)[:70]}'
            continue
        rows.append(row)
        if method == _GERASIMOV:
            status = _gerasimov_status(row, rot, trans, v_model)
    return rows, reasons, status


def _construction_report(rows, pronasale):
    """{method: {'source', 'deviation_mm'}} of a preview result, for the layer's status lines. Numpy only.

    The source label is the registry's as read at registration ('source verified' or 'source not
    verified'; None without a registry). `deviation_mm` is the fitted pronasale (vertex 12296 in
    world mm; None without a fit or outside the official topology) minus each nose prediction,
    total and on the construction's own axes, as in the CLI report rows.
    """
    sources = _core_module('blender_craniometry').rule_sources()
    deviation = _core_module('constructions.frames').deviation
    report = {method: dict(source=sources.get(method), deviation_mm=None)
              for method in _core_module('blender_constructions').METHODS}
    for row in rows:
        tip = row['predicted'].get('pronasale')
        if tip is not None and pronasale is not None:
            report[row['method']]['deviation_mm'] = deviation(pronasale, tip, row['axes'])
    return report


def _compute_fit(snap):
    """Preview through cranio.preview.fit_preview: the CLI's unified statistical solver.

    Markers without sigma are skipped with their reason. When the solver refuses the
    snapshot (for example fewer than three FULL markers with sigma), its message is the result.
    """
    model = _LIVE.model
    if model is None:
        return {'status': 'error', 'error': 'model not loaded'}
    preview = _core_module('preview')
    common = dict(chords_skipped=list(snap.get('chords_skipped', [])),
                  feature_rows=list(snap.get('feature_rows', [])),
                  case_token=snap.get('case_token'), geometry_epoch=snap.get('geometry_epoch'))
    try:
        solution, follow, skipped = preview.fit_snapshot(model, snap, _LIVE.cfg, _LIVE.prior, live=True)
        if follow is not None:
            common['skull_follow_status'] = _core_module('blender_skull_follow').live_status(follow.report)
    except ValueError as exc:
        # The constructions that need no fitted pose are still drawn.
        rows, reasons, _ = _constructions_worker(snap, None, None, None)
        return dict(status='error', error=str(exc), skipped=preview.observations_from_snapshot(snap)[1],
                    constructions=rows, construction_reasons=reasons,
                    construction_report=_construction_report(rows, None), **common)
    # Each eye in the fit: its fitted cornea and the residual on the Guyomarc'h axes, as the CLI
    # rows; copies, so the snapshot's adapter rows stay as eye_observations built them.
    eyes = _core_module('eye_observations')
    common['feature_rows'] = [dict(row) for row in common['feature_rows']]
    for row in common['feature_rows']:
        if row['status'] == 'in_fit':
            fitted = solution.vertices[eyes.CORNEA_VERTEX[row['side']]]
            row.update(fitted_mm=[float(v) for v in fitted], residual_axes_mm=eyes.residual_axes_mm(row, fitted))
    pronasale = solution.vertices[_PRONASALE_VID] if model.vertex_count == eyes.GNM_V3_VERTEX_COUNT else None
    rot, trans = solution.rotation, solution.translation
    # The live mesh holds model coordinates; its object matrix carries the fitted pose (s = 1).
    v_model = np.ascontiguousarray((solution.vertices - trans) @ rot, dtype=np.float32)
    _LIVE.last_c = solution.coefficients.copy()
    # Marker statistics exclude the eye observations, as the CLI report separates them;
    # each eye's residual is in its own panel line.
    eye_labels = _core_module('eye_observations').EYE_LABELS
    markers = [marker for marker in solution.markers if marker.label not in eye_labels] or list(solution.markers)
    residuals = np.array([marker.residual_mm for marker in markers])
    worst = int(residuals.argmax())
    rows, reasons, gerasimov_status = _constructions_worker(snap, rot, trans, v_model)
    return dict(status='ok', n=len(markers), rot=rot, trans=trans, v_model=v_model,
        c=solution.coefficients, rms=_core_module('validation').rmse(residuals),
        max_res=float(residuals[worst]), max_label=markers[worst].label,
        beta_norm=float(np.linalg.norm(solution.coefficients)), converged=solution.converged,
        iterations=solution.iterations, flagged=list(solution.flagged), skipped=skipped,
        chords=[dict(name=c.name, fitted_mm=c.fitted_mm, residual_mm=c.residual_mm, sigma_mm=c.sigma_mm)
                for c in solution.chords],
        solver=solution.to_dict(), constructions=rows, construction_reasons=reasons,
        construction_report=_construction_report(rows, pronasale), gerasimov_status=gerasimov_status, **common)


def _grouped(rows):
    """'A, B (reason); C (other reason)' for (name, reason) rows, reasons in first-seen order."""
    groups = {}
    for name, reason in rows:
        groups.setdefault(reason, []).append(name)
    return '; '.join(f"{', '.join(names)} ({reason})" for reason, names in groups.items())


def _fit_notes(res):
    """Flagged and skipped markers and skipped chords of a live result, one panel text."""
    notes = []
    eyes = _core_module('eye_observations')
    flagged = [label for label in res.get('flagged') or () if label not in eyes.EYE_LABELS]
    if flagged:
        notes.append('Flagged (C1), reposition or exclude with a reason: ' + ', '.join(flagged))
    flagged_eyes = [label for label in res.get('flagged') or () if label in eyes.EYE_LABELS]
    if flagged_eyes:
        notes.append(', '.join(flagged_eyes) + ': ' + eyes.EYE_FLAGGED_MESSAGE)
    if res.get('skipped'):
        notes.append(f"Skipped {len(res['skipped'])}: " + _grouped(res['skipped']))
    if res.get('chords_skipped'):
        notes.append('Chords skipped: ' + _grouped(res['chords_skipped']))
    return ' | '.join(notes)


def _apply_result(scene, res):
    """Aplica un rezultat de fit pe obiectele scenei. MAIN thread only."""
    if res.get('case_token') is not None and (res['case_token'] != _case_token(scene) or res.get('geometry_epoch') != _LIVE.geometry_epoch):
        return
    st = scene.gnm_live
    st.last_fit_ms = res.get("ms", 0.0)
    status = res.get("status")
    st.fit_notes = _fit_notes(res)
    st.eye_status = _core_module('blender_craniometry').eye_status(
        res.get('feature_rows', ()), (res.get('solver') or {}).get('markers', ()))
    if hasattr(scene, 'gnm_skull_follow'):
        scene.gnm_skull_follow.status = res.get('skull_follow_status', '')
    if status == "error":
        st.status_text = f"Fit failed: {res.get('error', '?')[:140]}"
        # No fitted pose: no Gerasimov layer or status (never a stale estimate); the
        # constructions that need no pose are drawn.
        _show_constructions(scene, res)
        st.gerasimov_status = ""
        return
    n = res.get("n", 0)
    st.n_fitted = n
    obj = bpy.context.scene.objects.get(_case_name(GNM_MESH_NAME))
    if obj is not None:
        me = obj.data
        me.vertices.foreach_set("co", res["v_model"].ravel())
        me.update()
        # world = v @ rot.T + trans  (conventie rand-vector din cranio, s = 1)
        # <=>  matrix_world = Translation(t) @ R, cu partea liniara R = rot.
        rot, t = res["rot"], res["trans"]
        rot4 = Matrix((
            (rot[0, 0], rot[0, 1], rot[0, 2], 0.0),
            (rot[1, 0], rot[1, 1], rot[1, 2], 0.0),
            (rot[2, 0], rot[2, 1], rot[2, 2], 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        obj.matrix_world = Matrix.Translation((t[0], t[1], t[2])) @ rot4
        if 'c' in res:
            _core_module('blender_postfit').stamp_fit(obj, res['c'], np.eye(4), _LIVE.model_hash,
                dict(method=_core_module('solver').SOLVER_REVISION, converged=res.get('converged'),
                     iterations=res.get('iterations'), marker_rms_mm=res.get('rms'),
                     flagged=res.get('flagged', []), identity_subspace=_LIVE.cfg.get('identity_subspace', 'all')))
        _update_ghosts_from_fit(scene, res["v_model"], 1., rot, t)
    st.rms_mm = res["rms"]
    chords = res.get('chords', [])
    scene.gnm_craniometry.last_fit = (f"Last fit: {len(chords)} chords, max |residual| "
        f"{max(abs(c['residual_mm']) for c in chords):.2f} mm" if chords else '')
    st.status_text = (
        f"Fit OK: {n} markers, RMS={res['rms']:.2f} mm, max={res['max_res']:.1f} ({res['max_label']}) "
        f"| |beta|={res.get('beta_norm', 0.0):.1f} | "
        + (f"converged in {res['iterations']} iterations" if res.get('converged')
           else f"not converged after {res.get('iterations')} iterations; review offline diagnostics"))
    # The construction layer and the Gerasimov status line, computed from its construction.
    # Diagnostic only - never touches the fit.
    _show_constructions(scene, res)
    st.gerasimov_status = res.get('gerasimov_status', '')
    screen = bpy.context.screen
    if screen is not None:
        for a in screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


def _live_timer_tick():
    """Timer main-thread: oglindeste setarile in _LIVE.cfg si aplica
    rezultatele gata. Returneaza intervalul urmator (sau None = stop)."""
    if not _LIVE.enabled:
        return None
    scene = bpy.data.scenes.get(getattr(_LIVE, "scene_name", ""))
    if scene is None or not hasattr(scene, "gnm_live"):
        return 0.5
    if _LIVE.case_token != _case_token(scene) or bpy.context.scene != scene:
        _stop_live()
        return None
    st = scene.gnm_live
    _LIVE.cfg.update(_fit_settings(st))
    with _LIVE.pending_lock:
        snap = _LIVE.pending
        _LIVE.pending = None
    if snap is not None:
        _LIVE.refit_requested_at = None
    elif _LIVE.refit_requested_at is not None:
        remaining = float(st.settle_delay) - (time.monotonic() - _LIVE.refit_requested_at)
        if remaining > 0:
            return min(remaining, 1.0 / max(float(st.update_hz), 0.1))
        _LIVE.refit_requested_at = None
        try:
            # The one caller of the manifest cache: an unchanged skull is not re-hashed per refit.
            snap = _build_snapshot(scene, cached=True)
        except (ValueError, TypeError) as exc:
            st.status_text = 'Cannot fit: ' + str(exc)
            scene.gnm_craniometry.status = st.status_text
    if snap is not None:
        started = time.perf_counter()
        try:
            result = _compute_fit(snap)
        except Exception as exc:
            result = {"status": "error", "error": str(exc)}
        result["ms"] = (time.perf_counter() - started) * 1000.0
        _push_worker_result(result)
    res = None
    with _LIVE.result_lock:
        res = _LIVE.result
        _LIVE.result = None
    if res is not None:
        try:
            _apply_result(scene, res)
        except Exception as exc:
            st.status_text = f"Error applying fit: {exc}"
    return 1.0 / max(float(st.update_hz), 0.1)


@bpy.app.handlers.persistent
def _gnm_live_on_depsgraph(scene, depsgraph):
    """Trigger de refit la adaugare/mutare/stergere markeri (fara polling):
    fingerprint pe pozitiile empty-urilor; ignora orice alta schimbare."""
    if not _LIVE.enabled or _LIVE.model is None:
        return
    if _LIVE.case_token != _case_token(scene):
        return
    sources = {row.source_object for row in _bone_sources(scene)}
    ids = {obj.as_pointer() for obj in sources} | {obj.data.as_pointer() for obj in sources}
    if any(getattr(update.id, 'original', update.id).as_pointer() in ids for update in depsgraph.updates):
        _source_changed(None, bpy.context)
    try:
        fp = _fingerprint(scene)
    except Exception:
        return
    if fp == _LIVE.fingerprints.get(scene.name):
        return
    _LIVE.fingerprints[scene.name] = fp
    _request_refit(scene)


@bpy.app.handlers.persistent
def _gnm_live_on_load_post(_dummy):
    """La deschiderea unui .blend nou, fingerprint-urile vechi nu mai au
    sens; modelul numpy si firul de lucru raman valabile."""
    _stop_live()
    _stop_offline()
    _core_module('blender_record').stop()
    _LIVE.__init__()
    _core_module('blender_marker_normals').clear_preview()
    _core_module('blender_craniometry').clear_segment()
    _migrate_scenes()


def _migrate_scenes():
    """Scenes saved before the unified catalog: catalog IDs and B1 legacy depths.

    Chord rows saved while sigma defaulted to 2 mm keep that value, unconfirmed.
    """
    migration = _core_module('blender_catalog_migration')
    for scene in bpy.data.scenes:
        if scene.library is not None:
            continue  # linked from another file: read-only here, migrated when that file opens
        if getattr(getattr(scene, 'workflow', None), 'refused', False):
            continue  # recorded before the nine-step workflow: refused on open, never migrated
        try:
            _core_module('blender_craniometry').keep_legacy_sigma(scene)
        except Exception:  # opening a file must never fail on one scene
            import traceback
            print(f'GNM chord sigma migration stopped for scene {scene.name!r}; it is retried on the next open')
            traceback.print_exc()
        try:
            counts = migration.migrate_scene(scene)
        except Exception:  # opening a file must never fail on one scene
            import traceback
            print(f'GNM catalog migration stopped for scene {scene.name!r}; its renames and digests '
                  'were rolled back and it is retried on the next open')
            traceback.print_exc()
            continue
        if any(counts.values()):
            print(f'GNM catalog migration, scene {scene.name!r}: {counts}')


def _add_live_handler():
    _remove_live_handler()
    bpy.app.handlers.depsgraph_update_post.append(_gnm_live_on_depsgraph)


def _remove_live_handler():
    for h in list(bpy.app.handlers.depsgraph_update_post):
        if getattr(h, "__name__", "") == "_gnm_live_on_depsgraph":
            bpy.app.handlers.depsgraph_update_post.remove(h)


def _start_live(scene):
    """Start the serial preview timer and handler (idempotent)."""
    _bind_case(scene)
    _assert_prepared_current(scene, bpy.context.evaluated_depsgraph_get())
    _LIVE.scene_name = scene.name
    _LIVE.stop_event = threading.Event()
    with _LIVE.result_lock:
        _LIVE.result = None  # golim rezultatele vechi (igiena la repornire)
    _LIVE.worker = None
    _LIVE.enabled = True
    if not bpy.app.timers.is_registered(_live_timer_tick):
        bpy.app.timers.register(
            _live_timer_tick, first_interval=0.1, persistent=True)
    _add_live_handler()
    _request_refit(scene)
    # Starting preview is explicit; only subsequent edits need the idle delay.
    _LIVE.refit_requested_at -= float(scene.gnm_live.settle_delay)


def _stop_live():
    """Opreste toate serviciile live (sigur la unregister/reload F8)."""
    _LIVE.enabled = False
    _LIVE.pending, _LIVE.result = None, None
    _LIVE.refit_requested_at = None
    _LIVE.stop_event.set()
    w = _LIVE.worker
    if w is not None and w.is_alive():
        w.join(timeout=1.0)
    _LIVE.worker = None
    # The construction layer is cleared on stop, as on unload.
    layer = _core_module('blender_constructions')
    for scene in bpy.data.scenes:
        if hasattr(scene, "gnm_live"):
            scene.gnm_live.live_active = False
        if hasattr(scene, 'gnm_constructions'):
            scene.gnm_constructions.status = ''
        if scene.library is None:
            layer.clear(scene)
    _remove_live_handler()
    if bpy.app.timers.is_registered(_live_timer_tick):
        bpy.app.timers.unregister(_live_timer_tick)


# -----------------------------------------------------------------------
# V13: viewport-uri (split + local-view per area)
# -----------------------------------------------------------------------
def _view3d_areas_sorted():
    screen = bpy.context.screen
    if screen is None:
        return []
    areas = [a for a in screen.areas if a.type == 'VIEW_3D']
    areas.sort(key=lambda a: (a.x, -a.y))
    return areas


def _sync_gnm_to_right_local_view(context):
    """Adauga obiectele GNM-live in local-view-ul din dreapta (daca layoutul
    dual e deja configurat); altfel, utilizatorul ruleaza Setup/Repara."""
    areas = _view3d_areas_sorted()
    if len(areas) < 2:
        return
    right = areas[-1]
    region = next((r for r in right.regions if r.type == 'WINDOW'), None)
    win = context.window
    if region is None or win is None:
        return
    gnm_objs = list(_gnm_live_objects())
    if not gnm_objs:
        return
    bpy.ops.object.select_all(action='DESELECT')
    for o in gnm_objs:
        try:
            o.select_set(True)
        except Exception:
            pass
    try:
        with context.temp_override(
                window=win, screen=win.screen, area=right, region=region):
            bpy.ops.view3d.localview_add_selected()
    except Exception:
        pass


class GNM_OT_setup_dual_viewports(Operator):
    """Split vertical al zonei in doua VIEW_3D (stanga=craniu, dreapta=GNM).

    Idempotent: la rerulare reconstruieste local-view-urile de la zero
    ("Repara Layout", ex. dupa ce utilizatorul a iesit din local view).
    """
    bl_idname = "gnm.setup_dual_viewports"
    bl_label = "Setup / Repair Dual Layout"
    bl_description = (
        "Splits the area into two side-by-side 3D viewports: left = skull + "
        "markers, right = live GNM mesh + ghosts (local-view per area, same "
        "scene). Run again to repair the layout")
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        win = context.window
        if win is None or win.screen is None:
            self.report({"ERROR"},
                        "Requires a Blender window (does not run in background).")
            return {"CANCELLED"}
        screen = win.screen
        areas = [a for a in screen.areas if a.type == 'VIEW_3D']
        if not areas:
            self.report({"ERROR"}, "There is no 3D viewport in the current screen.")
            return {"CANCELLED"}
        if len(areas) < 2:
            area = areas[0]
            region = next((r for r in area.regions if r.type == 'WINDOW'), None)
            try:
                with context.temp_override(
                        window=win, screen=screen, area=area, region=region):
                    bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
            except Exception as exc:
                self.report({"ERROR"}, f"area_split failed: {exc}")
                return {"CANCELLED"}
        areas = _view3d_areas_sorted()
        left, right = areas[0], areas[-1]

        saved_sel = list(context.selected_objects)
        saved_act = context.view_layer.objects.active
        gnm_objs = _gnm_live_objects()
        left_objs = [o for o in context.scene.objects if o not in gnm_objs]
        self._config_area(context, win, screen, left, left_objs)
        self._config_area(context, win, screen, right, list(gnm_objs))
        # Restauram selectia utilizatorului (setup-ul o modifica).
        bpy.ops.object.select_all(action='DESELECT')
        for o in saved_sel:
            try:
                o.select_set(True)
            except Exception:
                pass
        context.view_layer.objects.active = saved_act

        context.scene.gnm_live.layout_ok = True
        self.report({"INFO"},
                    "Dual layout: left=skull, right=GNM live. "
                    "Re-run to repair.")
        return {"FINISHED"}

    def _config_area(self, context, win, screen, area, objects):
        """Forteaza local-view-ul unei area sa contina exact `objects`."""
        region = next((r for r in area.regions if r.type == 'WINDOW'), None)
        space = area.spaces.active
        if region is None or space is None:
            return
        with context.temp_override(
                window=win, screen=screen, area=area, region=region):
            # Iesim dintr-un eventual local-view existent (revenire la
            # vederea globala), apoi intram din nou cu selectia dorita.
            try:
                if space.local_view:
                    bpy.ops.view3d.localview(frame_selected=False)
            except Exception:
                pass
            bpy.ops.object.select_all(action='DESELECT')
            n_sel = 0
            for o in objects:
                if o is not None and o.name in context.view_layer.objects:
                    try:
                        o.select_set(True)
                        n_sel += 1
                    except Exception:
                        pass
            if n_sel:
                try:
                    context.view_layer.objects.active = objects[0]
                except Exception:
                    pass
            try:
                bpy.ops.view3d.localview(frame_selected=False)
            except Exception as exc:
                print("GNM V13: localview esuat:", exc)
            try:
                if n_sel:
                    bpy.ops.view3d.view_selected()
                else:
                    bpy.ops.view3d.view_all()
            except Exception:
                pass
        try:
            space.shading.type = 'SOLID'
            # Necesar ca ghost-urile sa apara colorate dupa starea markerului.
            space.shading.color_type = 'OBJECT'
        except Exception:
            pass


class GNM_OT_toggle_skull_overlay(Operator):
    """Adauga/elimina obiectele GNM-live in/din local-view-ul STANG (overlay
    real craniu <-> cap GNM, posibil tocmai pentru ca impart aceeasi lume)."""
    bl_idname = "gnm.toggle_skull_overlay"
    bl_label = "Overlay GNM in Left Viewport"
    bl_description = (
        "Shows/hides the GNM head and ghosts in the left viewport too "
        "(direct overlay on the skull, for alignment verification)")
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        st = context.scene.gnm_live
        areas = _view3d_areas_sorted()
        if len(areas) < 2:
            self.report({"ERROR"},
                        "Set up the dual layout first (Setup / Repair).")
            return {"CANCELLED"}
        left = areas[0]
        region = next((r for r in left.regions if r.type == 'WINDOW'), None)
        win = context.window
        if region is None or win is None:
            return {"CANCELLED"}
        gnm_objs = list(_gnm_live_objects())
        if not gnm_objs:
            self.report({"ERROR"}, "Load the GNM model first.")
            return {"CANCELLED"}
        st.overlay_skull = not st.overlay_skull
        bpy.ops.object.select_all(action='DESELECT')
        for o in gnm_objs:
            try:
                o.select_set(True)
            except Exception:
                pass
        try:
            with context.temp_override(
                    window=win, screen=win.screen, area=left, region=region):
                if st.overlay_skull:
                    bpy.ops.view3d.localview_add_selected()
                else:
                    bpy.ops.view3d.localview_remove_selected()
        except Exception as exc:
            st.overlay_skull = not st.overlay_skull  # revert
            self.report({"ERROR"}, f"Overlay failed: {exc}")
            return {"CANCELLED"}
        bpy.ops.object.select_all(action='DESELECT')
        return {"FINISHED"}


# -----------------------------------------------------------------------
# V13: incarcarea modelului + servicii live
# -----------------------------------------------------------------------
def _autodetect_paths(scene):
    """Default-uri pentru npz/priori relativ la fisierul addon-ului
    (layoutul repo-ului de dezvoltare); utilizatorul le poate suprascrie.
    Harta revizuita (json_path) ramane o alegere explicita a utilizatorului."""
    st = scene.gnm_live
    root = os.path.dirname(os.path.abspath(__file__))
    if not st.npz_path and os.environ.get("GNM_MODEL_PATH"):
        st.npz_path = os.environ["GNM_MODEL_PATH"]
    if not st.npz_path:
        cand = os.path.join(root, "gnm", "shape", "data", "versions",
                            "v3_0", "gnm_head.npz")
        if os.path.isfile(cand):
            st.npz_path = cand
    if not st.prior_dir:
        st.prior_dir = os.path.join(root, "priors")


def _load_prior(scene):
    """Incarca npz-ul de prior demografic pentru combinatia sex/etnie aleasa.

    Ruleaza pe MAIN thread (fisier de cativa KB); workerul citeste doar
    _LIVE.prior (dictionar numpy sau None). Fisierele sunt generate offline
    cu make_demographic_prior.py (IdentitySampler necesita TensorFlow).
    """
    st = scene.gnm_live
    _LIVE.prior = None
    if st.prior_sex == 'NONE' or st.prior_ethnicity == 'NONE':
        st.prior_status = "inactive"
        return
    # Self-healing: priorul trece prin solverul unificat; ne asiguram ca
    # pachetul cranio importat e complet (vezi _ensure_cranio) chiar daca
    # sesiunea Blender e veche.
    ok, msg = _ensure_cranio(st.npz_path)
    if not ok:
        st.prior_status = f"cranio: {msg[:80]}"
        return
    _autodetect_paths(scene)
    path = _prior_path(scene)
    if not os.path.isfile(path):
        st.prior_status = "missing (run make_demographic_prior.py)"
        return
    try:
        _LIVE.prior = _core_module('prior').load_prior(path)
        n_sam = _LIVE.prior['n_samples']
        st.prior_status = (
            f"{st.prior_sex}/{st.prior_ethnicity}"
            + (f" (n={n_sam})" if n_sam else ""))
    except Exception as exc:
        _LIVE.prior = None
        st.prior_status = f"error: {exc}"


def _prior_path(scene):
    """The selected demographic prior file, or None when sex or ethnicity is unknown."""
    st = scene.gnm_live
    if st.prior_sex == 'NONE' or st.prior_ethnicity == 'NONE':
        return None
    return bpy.path.abspath(os.path.join(st.prior_dir, f"prior_{st.prior_sex}_{st.prior_ethnicity}.npz"))


def _on_prior_selection_update(self, context):
    """La schimbarea sexului/etniei: reincarcam priorul si refitam."""
    if context and getattr(context, "scene", None):
        _load_prior(context.scene)
        _request_refit(context.scene)


class GNM_OT_load_live_model(Operator):
    """Incarca gnm_head.npz (float32, mm) + harta revizuita optionala si
    creeaza obiectele din viewport-ul drept (mesh GNM + ghost-uri)."""
    bl_idname = "gnm.load_live_model"
    bl_label = "Load GNM Model & Map"
    bl_description = (
        "Loads the GNM Head model (npz) and an optional reviewed landmark->vertex map (JSON), "
        "then creates/updates the mesh in the right viewport")
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        _bind_case(scene)
        scene.workflow.verified_path = ''
        st = scene.gnm_live
        _autodetect_paths(scene)
        st.npz_path = bpy.path.abspath(st.npz_path)
        if not st.npz_path or not os.path.isfile(st.npz_path):
            self.report({"ERROR"},
                        "The path to gnm_head.npz is not set correctly.")
            return {"CANCELLED"}
        ok, msg = _ensure_cranio(st.npz_path)
        if not ok:
            self.report({"ERROR"}, msg)
            return {"CANCELLED"}
        t0 = time.perf_counter()
        try:
            _LIVE.model = _load_gnm_model(st.npz_path)
            _LIVE.model_hash = _core_module('validation').sha256_file(st.npz_path)
        except Exception as exc:
            self.report({"ERROR"}, f"Cannot load the npz: {exc}")
            return {"CANCELLED"}
        _LIVE.label_to_vertex = _label_to_vertex_map()
        if st.json_path:
            try:
                with open(bpy.path.abspath(st.json_path), "r", encoding="utf-8") as f:
                    _LIVE.json_map = json.load(f)
                _LIVE.reviewed_map = _core_module('mapping').reviewed_vertices(_LIVE.json_map, _LIVE.model_hash, _LIVE.model.vertex_count)
            except Exception as exc:
                _LIVE.json_map, _LIVE.reviewed_map = None, {}
                self.report({'ERROR'}, f'Map rejected: {exc}')
                return {'CANCELLED'}
        else:
            _LIVE.json_map, _LIVE.reviewed_map = None, {}
        _load_prior(scene)

        obj = _ensure_gnm_mesh_object(context)
        topology = _core_module('blender_postfit').topology(obj.data)
        if not np.array_equal(topology, _LIVE.model.triangles):
            scene.workflow.verified_path = ''
            self.report({'ERROR'}, 'GNM mesh topology differs from the verified model')
            return {'CANCELLED'}
        import hashlib
        scene.workflow.topology_hash = hashlib.sha256(topology.astype('<i4').tobytes()).hexdigest()
        if not _core_module('blender_mapping').topology_matches(obj, scene.workflow.topology_hash, force=True):
            self.report({'ERROR'}, 'Evaluated GNM mesh topology differs from the verified model')
            return {'CANCELLED'}
        scene.workflow.verified_path = st.npz_path
        scene.workflow.verified_map_path = st.json_path
        scene.workflow.verified_vertices = json.dumps(_LIVE.reviewed_map, sort_keys=True)
        _ensure_ghosts(context)
        _sync_gnm_to_right_local_view(context)

        n_json = len(_LIVE.json_map or {})
        st.model_status = (
            f"loaded ({_LIVE.model.vertex_count}v, "
            f"{time.perf_counter() - t0:.1f}s, JSON:{n_json})")
        # Daca live-ul e deja pornit, refitam cu noul model.
        _request_refit(scene)
        self.report({"INFO"}, f"GNM model loaded: {st.model_status}")
        return {"FINISHED"}


def _sigma_declarations(scene):
    """The scene's case-wide sigma declarations, oldest first, as plain dicts."""
    stored = scene.get('gnm_sigma_declaration')
    if stored is None:
        return []
    if hasattr(stored, 'to_dict'):  # one declaration stored before the list was kept
        return [stored.to_dict()]
    return [entry.to_dict() for entry in stored]


class GNM_OT_declare_sigma(Operator):
    """Declare one case-wide sigma for the placed, included markers that have none."""
    bl_idname = 'gnm.declare_sigma'
    bl_label = 'Declare Case Sigma'
    bl_description = ('Enter the normal and tangent sigma for every placed, included marker whose sigma is '
                      'still 0 (not entered). Entered values are kept; the declaration travels with the CSV')
    bl_options = {'REGISTER', 'UNDO'}
    sigma_n_mm: FloatProperty(name='Normal σ (mm)', default=0., min=0.,
        description='Uncertainty scale perpendicular to the bone surface; above 0')
    sigma_t_mm: FloatProperty(name='Tangent σ (mm)', default=0., min=0.,
        description='Uncertainty scale in the tangent plane of the bone surface; above 0')

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        if not (self.sigma_n_mm > 0 and self.sigma_t_mm > 0):
            self.report({'ERROR'}, 'Enter both sigmas above 0 mm; no sigma is assumed')
            return {'CANCELLED'}
        scene = context.scene
        filled = []
        for item in scene.gnm_markers:
            if not (item.is_placed and _marker_terms(scene, item)[0]):
                continue
            empty = [name for name in ('wf_sigma_n', 'wf_sigma_t') if getattr(item, name) == 0]
            for name in empty:
                setattr(item, name, self.sigma_n_mm if name == 'wf_sigma_n' else self.sigma_t_mm)
            if empty:
                filled.append(item.label)
        # Every declaration is kept, in order: later ones never rewrite what an earlier one filled.
        scene['gnm_sigma_declaration'] = _sigma_declarations(scene) + [dict(
            sigma_n_mm=float(self.sigma_n_mm), sigma_t_mm=float(self.sigma_t_mm), labels=filled)]
        _request_refit(scene)
        self.report({'INFO'}, f'Declared sigma filled {len(filled)} markers; entered values kept')
        return {'FINISHED'}


class GNM_OT_finalize_local(Operator):
    """Explicit case-bound statistical refit and independent neutral copy of the solver face."""
    bl_idname = 'gnm.finalize_local'
    bl_label = 'Finalize Local Fit (New Mesh)'
    bl_description = ('Refit current markers and chords with the unified solver and retain the solver face '
                      'as an independent world-mm mesh; flagged markers block, other criteria need review')
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        st = context.scene.gnm_live
        try:
            obj, record = _core_module('blender_finalize').create(context, sys.modules[__name__])
        except (OSError, TypeError, ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
            st.status_text = f'Finalize refused: {str(exc)[:140]}'
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        status = record['geometry_quality']['status']
        flags = record['acceptance']['flags']
        message = f'{obj.name}: {status}; full contact and bone clearance not assessed'
        if flags:
            message += ' | ' + ' | '.join(flags)
        st.status_text = 'Finalized ' + message
        skipped = _grouped(record['skipped'])
        st.fit_notes = f'Skipped: {skipped}' if skipped else ''
        self.report({'WARNING'} if status == 'needs_review' else {'INFO'}, message)
        return {'FINISHED'}


class GNM_OT_toggle_live(Operator):
    """Toggle serialized main-thread preview; use external fitting for long jobs."""
    bl_idname = "gnm.toggle_live"
    bl_label = "Start / Stop Preview (may pause UI)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        _bind_case(context.scene)
        st = context.scene.gnm_live
        if _LIVE.enabled:
            _stop_live()
            st.live_active = False
            st.status_text = "Live stopped."
            self.report({"INFO"}, "Live fitting stopped.")
        else:
            if _LIVE.model is None:
                self.report({"ERROR"},
                            "Load the GNM model first (button above).")
                return {"CANCELLED"}
            try:
                _start_live(context.scene)
            except ValueError as exc:
                self.report({'ERROR'}, str(exc))
                return {'CANCELLED'}
            st.live_active = True
            st.status_text = "Live started - move/add markers on the left."
            self.report({"INFO"}, "Live fitting started.")
        return {"FINISHED"}


class GNM_OT_delete_marker(Operator):
    """Sterge obiectele markerului activ (mutarea = re-plasare cu operatorul
    existent 'Plaseaza Marker')."""
    bl_idname = "gnm.delete_marker"
    bl_label = "Delete Active Marker"
    bl_description = (
        "Deletes the active marker's empties and peg from the list; to move "
        "it, use 'Place Marker' again (replaces the position)")
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.gnm_markers)

    def execute(self, context):
        scene = context.scene
        item = scene.gnm_markers[scene.gnm_marker_active_index]
        _core_module('blender_marker_normals').clear_preview(scene)
        for old in (item.bone_empty, item.target_empty, item.peg_object):
            if old is not None:
                bpy.data.objects.remove(old, do_unlink=True)
        item.bone_empty = None
        item.target_empty = None
        item.peg_object = None
        _request_refit(scene)
        self.report({"INFO"}, f"Marker deleted: {item.label}")
        return {"FINISHED"}


class GNM_OT_pick_gnm_vertex(Operator):
    """Picking manual de vertex pe mesh-ul GNM (panoul drept).

    Destinat landmark-urilor fara correspondenta in harta (ex. puncte de pe
    bolta craniana adaugate ulterior) sau corectarii fine a candidatilor cu
    corespondenta nerevizuita. Click stanga pe capul GNM -> cel mai apropiat vertex
    devine override-ul markerului activ. ESC/click-dreapta anuleaza.
    """
    bl_idname = "gnm.pick_gnm_vertex"
    bl_label = "Pick GNM Vertex (active marker)"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return (_LIVE.model is not None
                and _LIVE.case_token == (int(context.scene.as_pointer()), context.scene.gnm_settings.case_id)
                and bpy.context.scene.objects.get(_case_name(GNM_MESH_NAME)) is not None
                and bool(context.scene.gnm_markers))

    def invoke(self, context, event):
        scene = context.scene
        item = scene.gnm_markers[scene.gnm_marker_active_index]
        self._label = item.label
        self._gnm = bpy.context.scene.objects.get(_case_name(GNM_MESH_NAME))
        scene.gnm_live.status_text = (
            f"Picking '{item.label}': click on the GNM head (right); "
            f"ESC cancels.")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type in {"RIGHTMOUSE", "ESC"}:
            return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            try:
                vid = _core_module('blender_mapping').pick_in_view(context, event, self._gnm, _LIVE.model)
            except (ValueError, RuntimeError) as exc:
                self.report({'ERROR'}, str(exc))
                return {'CANCELLED'}
            if vid is None:
                return {"RUNNING_MODAL"}
            item = _marker_item(context.scene, self._label)
            if item is not None:
                item.gnm_vertex_override = vid
                item.mapping_reviewed = True
                _refresh_ghosts(context.scene)
                _request_refit(context.scene)
                self.report({"INFO"},
                            f"{self._label}: manual vertex #{vid} "
                            f"(override).")
            return {"FINISHED"}
        return {"PASS_THROUGH"}

class GNM_OT_clear_gnm_override(Operator):
    """Sterge override-ul manual de vertex al markerului activ (revine la
    lantul V12 > JSON)."""
    bl_idname = "gnm.clear_gnm_override"
    bl_label = "Clear Vertex Override"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.gnm_markers)

    def execute(self, context):
        scene = context.scene
        item = scene.gnm_markers[scene.gnm_marker_active_index]
        item.gnm_vertex_override = -1
        item.mapping_reviewed = False
        _refresh_ghosts(scene)
        _request_refit(scene)
        self.report({"INFO"}, f"{item.label}: override cleared (back to V12/JSON).")
        return {"FINISHED"}


class GNM_OT_export_landmark_json(Operator):
    """Scrie harta revizuita a utilizatorului (json_path), cu chei = ID-uri din catalog.

    Fiecare corespondenta revizuita devine o intrare reviewed=True, cu
    pozitia din TEMPLATE (spatiul modelului, mm). Etichetele vechi trec prin
    canonical_label. Fisierul existent primeste backup .bak inainte de rescriere.
    """
    bl_idname = "gnm.export_landmark_json"
    bl_label = "Export Updated JSON Map"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _LIVE.model is not None and bool(context.scene.gnm_markers)

    def execute(self, context):
        scene = context.scene
        st = scene.gnm_live
        if not st.json_path:
            self.report({"ERROR"}, "The JSON path is not set.")
            return {"CANCELLED"}
        model = _LIVE.model
        data = dict(schema_version=1, model_sha256=_LIVE.model_hash, landmarks={})
        for item in scene.gnm_markers:
            vertex = _resolve_vertex(item)
            if vertex is not None and item.mapping_reviewed:
                data['landmarks'][_CATALOG.canonical_label(item.label)] = dict(vertex_index=vertex, reviewed=True,
                    position_mm=model.mu[vertex].astype(float).tolist(), source='operator-reviewed-blender',
                    observer_id=scene.gnm_settings.observer_id)
        n_merged = len(data['landmarks'])
        try:
            reviewed = _core_module('mapping').reviewed_vertices(data, _LIVE.model_hash, model.vertex_count)
            if not reviewed:
                raise ValueError('Review correspondences or pick model vertices before export')
            map_path = bpy.path.abspath(st.json_path)
            if os.path.isfile(map_path):
                shutil.copy2(map_path, map_path+'.bak')
            with _core_module('export').atomic_text(map_path) as stream:
                json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        except (ValueError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        _LIVE.json_map, _LIVE.reviewed_map = data, reviewed
        if scene.workflow.verified_path:
            scene.workflow.verified_map_path = st.json_path
            scene.workflow.verified_vertices = json.dumps(reviewed, sort_keys=True)
        _refresh_ghosts(scene)
        self.report({"INFO"},
                    f"{n_merged} manual picks saved to "
                    f"{os.path.basename(st.json_path)} (.bak backup).")
        return {"FINISHED"}


# -----------------------------------------------------------------------
# V13: proprietati si panou
# -----------------------------------------------------------------------
def _on_show_ghosts_update(self, context):
    if context and context.scene:
        _refresh_ghosts(context.scene)


class GNMLiveSettings(PropertyGroup):
    """Setari si stare (read-only din UI) pentru reconstructia live."""
    npz_path: StringProperty(
        name="Path gnm_head.npz", subtype="FILE_PATH", default="",
        description="Path to gnm_head.npz (gnm/shape/data/versions/v3_0)")
    json_path: StringProperty(
        name="Reviewed landmark map JSON", subtype="FILE_PATH", default="",
        description="Optional reviewed landmark->vertex map written by Export Updated JSON Map; keys are catalogue IDs")
    live_active: BoolProperty(default=False)
    show_ghosts: BoolProperty(
        name="Show GNM Ghosts", default=True,
        update=_on_show_ghosts_update,
        description="Overlay of empties colored by marker status at the GNM "
                    "landmark positions (right viewport)")
    overlay_skull: BoolProperty(default=False)
    layout_ok: BoolProperty(default=False)
    update_hz: FloatProperty(
        name="Update Rate (Hz)", default=10.0, min=1.0, max=30.0,
        description="How many result applications per second (the fit itself "
                    "runs serially in the main-thread timer and may pause the UI)")
    settle_delay: FloatProperty(
        name="Refit after idle (s)", default=0.35, min=0.0, max=2.0,
        description="Wait after the last edit before collecting geometry and fitting; "
                    "keeps repeated calculations out of marker dragging")
    # Retired with the unified solver (lambda heuristics, LOO, clip, dense constraints): kept
    # registered so older scenes open, hidden from the UI and never read.
    lambda_base: FloatProperty(name="Lambda at 48 landmarks (retired)", default=1.0, min=0.05, max=1000.0,
                               options={'HIDDEN'})
    identity_subspace: EnumProperty(
        name="Identity fit", default='all', update=_on_fit_settings_update,
        items=[('all', 'All components (legacy)', 'Fit the full identity basis'),
               ('head', 'Head only', 'Fit 170 named head components; eyes/teeth fixed at zero, even with a prior')])
    lambda_min: FloatProperty(name="Lambda Min (retired)", default=0.3, min=0.01, options={'HIDDEN'})
    lambda_max: FloatProperty(name="Lambda Max (retired)", default=1000.0, min=1.0, options={'HIDDEN'})
    loo_auto: BoolProperty(name="Conditional LOO tuning (retired)", default=False, options={'HIDDEN'})
    prior_strength: FloatProperty(
        name="Prior strength", default=1.0, min=0.01, max=100.0, soft_max=10.0,
        update=_on_fit_settings_update,
        description="Multiplier of the identity prior rows (1 = the model's own prior); "
                    "the same value as --prior-strength offline")


    prior_sex: EnumProperty(
        name="Sex (prior)", default='NONE',
        items=[
            ('NONE', "Unknown", "No demographic prior"),
            ('FEMALE', "Female", "Prior on the female mean (IdentitySampler)"),
            ('MALE', "Male", "Prior on the male mean (IdentitySampler)"),
        ],
        update=_on_prior_selection_update,
        description="Demographic prior: shrink towards the chosen sex mean "
                    "(from IdentitySampler, precomputed offline)")
    prior_ethnicity: EnumProperty(
        name="Ethnicity (prior)", default='NONE',
        items=[
            ('NONE', "Unknown", "No demographic prior"),
            ('MIDDLE_EASTERN', "Middle Eastern", "Middle-Eastern prior"),
            ('ASIAN', "Asian", "Asian prior"),
            ('WHITE', "White / Caucasian", "White prior"),
            ('BLACK', "Black / African", "Black prior"),
        ],
        update=_on_prior_selection_update,
        description="Ethnicity for the demographic prior (the GNM CVAE "
                    "categories)")
    prior_weight: FloatProperty(
        name="Demographic prior weight", default=1.0, min=0.1, max=4.0,
        update=_on_fit_settings_update,
        description="Multiplier of the demographic prior precision, on top of the prior strength "
                    "(1.0 = specified diagonal penalty; >1 = stronger shrinkage "
                    "towards the demographic mean); --prior-weight offline")
    prior_dir: StringProperty(
        name="Priors Folder", subtype="DIR_PATH", default="",
        description="Folder with prior_<SEX>_<ETHNICITY>.npz files "
                    "(generated with make_demographic_prior.py)")
    prior_status: StringProperty(default="inactive")
    prior_justification: StringProperty(name='Prior rationale', default='',
        description='Operator rationale required for paired offline comparison; optional for ordinary prior fitting, not evidence of applicability')
    # Retired dense skull constraints and coefficient clip: registered for older scenes, never read.
    dense_enabled: BoolProperty(name="Dense on each refit (retired)", default=False, options={'HIDDEN'})
    dense_scalp_only: BoolProperty(name="Scalp only (retired)", default=False, options={'HIDDEN'})
    dense_strength: FloatProperty(name="Dense Strength (retired)", default=1.0, min=0.1, max=10.0,
                                  options={'HIDDEN'})
    dense_nose_weight: FloatProperty(name="Dense Nose Weight (retired)", default=0.7, min=0.0, max=2.0,
                                     options={'HIDDEN'})
    dense_max_rows: IntProperty(name="Max Dense Rows (retired)", default=1500, min=400, max=3000,
                                options={'HIDDEN'})
    clip_sigma: FloatProperty(name="Clip Sigma (retired)", default=3.0, min=2.5, max=4.0, options={'HIDDEN'})
    skull_status: StringProperty(default="not prepared")
    dense_status: StringProperty(default="")
    # Flagged and skipped markers and skipped chords of the last live fit or finalization.
    fit_notes: StringProperty(default="")
    # V13.6: linia de status a diagnosticului Gerasimov/Ullrich-Stephan
    gerasimov_status: StringProperty(default="")
    # One line per Guyomarc'h eye of the last live fit: in the fit with its residual, or why not.
    eye_status: StringProperty(default="", options={'SKIP_SAVE'})
    model_status: StringProperty(default="not loaded")
    status_text: StringProperty(default="")
    rms_mm: FloatProperty(default=0.0)
    n_fitted: IntProperty(default=0)
    last_fit_ms: FloatProperty(default=0.0)


def _draw_live_section(layout, context):
    _core_module("workflow_expert")._draw_live_section(layout, context)


def _is_mm_scene(scene):
    return scene.unit_settings.system == 'METRIC' and abs(scene.unit_settings.scale_length - 0.001) < 1e-8


def _export_markers(scene, path, *, workflow_state=None):
    _core_module('blender_articulation').require_review(scene, deep=True)
    _bind_case(scene)
    if not _is_mm_scene(scene):
        raise ValueError("Expected metric scene scale 0.001: 1 Blender coordinate = 1 mm")
    ok, message = _ensure_cranio(scene.gnm_live.npz_path)
    if not ok:
        raise ValueError(message)
    model_path = bpy.path.abspath(scene.gnm_live.npz_path)
    if not os.path.isfile(model_path):
        raise ValueError("Select the local gnm_head.npz before exporting")
    model_digest = _core_module('validation').sha256_file(model_path)
    if model_digest != _core_module('backend.gnm_backend').OFFICIAL_V3_SHA256:
        raise ValueError("The built-in marker map requires the reviewed GNM v3 asset")
    # Guided exports use the same in-scene correspondences as the reviewed fit.
    # An independent statistical export can read its map without changing the case.
    export_map = _case_vertices(scene)
    if workflow_state is None and scene.gnm_live.json_path:
        export_map = _MAPPING.read_reviewed_map(bpy.path.abspath(scene.gnm_live.json_path), model_digest,
                                                _MAPPING.GNM_V3_VERTEX_COUNT)
    manifest = _source_manifest(scene, bpy.context.evaluated_depsgraph_get())
    sources = {row['id']: row for row in manifest}
    rows = []
    unused_bones, legacy_depths = {}, {}
    adapter = _core_module('blender_workflow')
    for item in scene.gnm_markers:
        vid = _resolve_vertex(item, export_map)
        key = _MAPPING.correspondence_key(item.label, vid, model_digest)
        included, weight, _ = _marker_terms(scene,item)
        # A skin target exists only for an entered depth; a bone point alone travels in metadata.
        placed = item.is_placed and item.is_property_set('wf_depth')
        if item.is_placed and not placed:
            unused_bones[item.label] = list(item.bone_empty.matrix_world.translation)
            # B1: an unconfirmed legacy value travels with its source and target, still unconfirmed.
            legacy = adapter.legacy_depth(item)
            if legacy is not None:
                legacy_depths[item.label] = dict(depth_mm=legacy, source=item.tissue_source,
                                                 target_mm=list(item.target_empty.matrix_world.translation))
        sigma_n, sigma_t, constraint, normal = _marker_sigma(item)
        row = dict(label=item.label, vertex=vid if vid is not None else '',
                   placed=int(placed), x='', y='', z='', weight=weight,
                   tissue_source=item.tissue_source, use_for_fit=int(included),
                   bone_status=item.bone_status, mapping_reviewed=int(bool(key and item.mapping_receipt == key)),
                   mapping_source=('operator-selected' if item.gnm_vertex_override >= 0 else
                                   'reviewed-json-map' if item.label in export_map else _VERTEX_DATA.MAPPING_REVISION),
                   marker_notes=item.marker_notes,
                   # v4: an empty sigma or normal cell is not entered; the reader never fills it in.
                   sigma_n_mm='' if sigma_n is None else sigma_n, sigma_t_mm='' if sigma_t is None else sigma_t,
                   constraint=constraint, **dict(zip(('normal_x', 'normal_y', 'normal_z'), normal or ('', '', ''))))
        if placed:
            if vid is None:
                raise ValueError(f"No model correspondence: {item.label}")
            source_id = item.bone_empty.get('gnm_bone_source_id', '')
            row.update(bone_source_id=source_id, bone_source_geometry_sha256=item.bone_empty.get('gnm_source_sha256_at_placement', ''),
                       bone_anatomy=sources.get(source_id, {}).get('anatomy', ''), articulation_reviewed=int(scene.gnm_settings.mandible_aligned))
            bone = item.bone_empty.matrix_world.translation
            target = item.target_empty.matrix_world.translation
            if abs((target - bone).length - item.tissue_depth_mm) > 0.05:
                raise ValueError(f"{item.label}: target distance differs from tissue depth; review or re-place marker")
            row.update(x=target.x, y=target.y, z=target.z,
                       bone_x=bone.x, bone_y=bone.y, bone_z=bone.z,
                       tissue_depth_mm=item.tissue_depth_mm)
        rows.append(row)
    _case_token(scene)
    meta = {'acquisition_posture': scene.gnm_settings.acquisition_posture or None,
            'case_id': scene.gnm_settings.case_id, 'observer_id': scene.gnm_settings.observer_id,
            'protocol_id': scene.gnm_settings.protocol_id, 'bone_sources': manifest,
            'mandible_articulation_reviewed': scene.gnm_settings.mandible_aligned, "addon_version": '.'.join(map(str, bl_info['version'])),
            "blender_version": bpy.app.version_string,
            "model_sha256": model_digest,
            "skull_source": scene.gnm_settings.sursa_fisier,
            "scene_scale_length": scene.unit_settings.scale_length,
            "requested_identity_subspace": scene.gnm_live.identity_subspace,
            "marker_count": len(scene.gnm_markers),
            "unused_bones_mm": unused_bones,
            "legacy_depths": legacy_depths,
            # Entered depths whose source alone would leave them unconfirmed (B1): an automatic
            # legacy source, or no source. Entered again on import and fitted offline.
            "confirmed_legacy_depths": [item.label for item in scene.gnm_markers
                                        if item.is_placed and item.is_property_set('wf_depth')
                                        and (_CATALOG.auto_depth_source(item.tissue_source)
                                             or _CATALOG.placeholder_source(item.tissue_source))],
            "marker_depth_adjustments": {item.label: _core_module('blender_marker_depths').history(item)
                                         for item in scene.gnm_markers if item.depth_adjustment_history != '[]'},
            "marker_orientation": {item.label: _core_module('blender_marker_normals').export_record(item)
                                   for item in scene.gnm_markers if item.is_placed},
            "mapping_revision": _VERTEX_DATA.MAPPING_REVISION,
            "cranial_modification": scene.gnm_settings.cranial_modification,
            "case_notes": scene.gnm_settings.case_notes,
            "plane_marker_labels": [item.label for item in _plane_markers(scene)],
            "restoration_regions": _restoration_records(scene),
            "target_construction": "bone plus operator-reviewed depth/direction; local normal is initial heuristic"}
    if workflow_state is not None:
        meta['workflow'] = workflow_state
        for row in rows:
            manual = workflow_state['markers'][row['label']]
            if manual['source']:
                row['tissue_source'] = manual['source']
    meta.update(_core_module('blender_surface_origin').metadata(scene,manifest))
    meta.update(_core_module('blender_scenarios').metadata(scene))
    meta.update(_core_module('blender_proposal_review').export_receipts(scene))
    meta.update(_core_module('blender_tissue').export_age_metadata(scene))
    articulation = _core_module('blender_articulation').snapshot(scene)
    if articulation is not None:
        meta['mandible_pose'] = articulation
    craniometry_sha256 = None
    fitted_document = (workflow_state or {}).get('skull', {}).get('craniometry')
    if fitted_document is not None:
        # A guided solver state carries the document its chords came from: the CSV holds that same one,
        # plus the reference-frame snapshot the state leaves out (R19; validate_exchange ignores that key).
        document = json.loads(json.dumps(fitted_document))
        if hasattr(scene, 'gnm_reference_frame'):
            # The frame references are checked against every exported bone source, as the full document was.
            checked = dict(document, bone_sources=manifest)
            _core_module('blender_reference_frame').attach_snapshot(scene, checked)
            if 'reference_frame' in checked:
                document['reference_frame'] = checked['reference_frame']
        meta['craniometry'] = document
    elif scene.gnm_cranial_points or _core_module('blender_skull_follow').enabled(scene):
        meta['craniometry'] = _core_module('blender_craniometry').document(scene, manifest, model_digest)
    if 'craniometry' in meta:
        craniometry_sha256 = _core_module('craniometry').document_sha256(meta['craniometry'])
    declarations = _sigma_declarations(scene)
    if declarations:
        meta['sigma_declaration'] = declarations
    # C6: the settings that belong to "the same inputs"; the CLI warns when its own differ.
    if workflow_state is not None and workflow_state['method'] == _core_module('workflow').SOLVER_METHOD:
        # The guided fit's own prior settings, not those of the live panel.
        meta['fit_settings'] = dict(_core_module('guided_solver').FIT_SETTINGS, craniometry_sha256=craniometry_sha256)
    else:
        prior_path = _prior_path(scene)
        settings = _fit_settings(scene.gnm_live)
        prior_sha256 = (_core_module('validation').sha256_file(prior_path)
                        if prior_path and os.path.isfile(prior_path) else None)
        # The prior weight multiplies the strength only with a demographic prior (solver.build_prior).
        meta['fit_settings'] = dict(prior_strength=settings['prior_strength'],
                                    prior_weight=settings['prior_weight'] if prior_sha256 else None,
                                    identity_subspace=settings['identity_subspace'],
                                    prior_sha256=prior_sha256, craniometry_sha256=craniometry_sha256)
        follow = _core_module('blender_skull_follow').block(scene)
        if follow is not None:
            meta['fit_settings']['skull_follow'] = follow    # recorded only while on
    _core_module('io_csv').write_marker_csv_v4(path, rows, meta)
    # The shared writer validates the closed temporary before publishing it.


_OFFLINE = {"process": None, "log": None, "scene": None, "folder": None, "inputs": ""}


def _stop_offline():
    process = _OFFLINE.get('process')
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except Exception:
            process.kill()
            process.wait(timeout=2)
    if _OFFLINE.get('log') is not None:
        _OFFLINE['log'].close()
    _OFFLINE.update(process=None, log=None)
    if bpy.app.timers.is_registered(_offline_poll):
        bpy.app.timers.unregister(_offline_poll)


def _offline_poll():
    from pathlib import Path
    process = _OFFLINE.get('process')
    if process is None:
        return None
    code = process.poll()
    if code is None:
        return 0.5
    _OFFLINE['log'].close()
    _OFFLINE.update(process=None, log=None)
    scene = bpy.data.scenes.get(_OFFLINE['scene'])
    if scene is None:
        return None
    folder = Path(_OFFLINE['folder'])
    if code != 0:
        scene.gnm_settings.offline_status = f"Failed ({code}); see {folder / 'run.log'}"
        return None
    try:
        if _OFFLINE.get('prior_compare', False):
            _core_module('blender_prior_audit').import_comparison(scene, folder / 'face_prior_compare')
            return None
        report = json.loads((folder / 'face_report.json').read_text(encoding='utf-8'))
        if report.get('status') != 'completed':
            raise ValueError('Incomplete run report')
        if report['outputs']['output']['sha256'] != _core_module('validation').sha256_file(folder / 'face.obj'):
            raise ValueError('Output checksum mismatch')
        qc_summary = _core_module('report').offline_qc_summary(report)
        status = f"Completed; {qc_summary} · marker RMSE {report['metrics']['final_fit']['rmse_mm']:.2f} mm"
        summary = json.dumps(dict(_core_module('report').offline_summary(report), folder=folder.name,
                                  inputs=_OFFLINE['inputs']), allow_nan=False)
        # Our OBJ writer uses world-mm v/f records; do not invoke an importer
        # whose axis/unit defaults may silently rotate or rescale the result.
        vertices, faces = [], []
        with (folder / 'face.obj').open(encoding='utf-8') as stream:
            for line in stream:
                parts = line.split()
                if parts and parts[0] == 'v':
                    vertices.append(tuple(map(float, parts[1:4])))
                elif parts and parts[0] == 'f':
                    faces.append(tuple(int(x) - 1 for x in parts[1:4]))
        mesh = bpy.data.meshes.new('GNM Offline Result')
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new('GNM_Offline_' + folder.name, mesh)
        obj['gnm_report'] = str(folder / 'face_report.json')
        scene.collection.objects.link(obj)
        scene.gnm_settings.offline_status = status
        scene.gnm_settings.offline_summary = summary
    except Exception as exc:
        scene.gnm_settings.offline_status = f"Result import failed: {exc}"
    return None


def _selected_python(scene):
    selection = os.path.expandvars(os.path.expanduser(scene.gnm_settings.python_executable.strip().strip('"')))
    return bpy.path.abspath(selection) if selection.startswith('//') else selection


def _check_external_python(scene):
    info = _core_module('external_python').inspect_python(_selected_python(scene))
    scene.gnm_settings.python_executable = info['executable']
    version = '.'.join(map(str, info['version']))
    scene.gnm_settings.python_status = f"Python {version}, {info['bits']}-bit; numpy/scipy/trimesh OK"
    return info


class GNM_OT_check_python(Operator):
    bl_idname = 'gnm.check_python'
    bl_label = 'Check Python Environment'

    def execute(self, context):
        try:
            _check_external_python(context.scene)
            self.report({'INFO'}, context.scene.gnm_settings.python_status)
            return {'FINISHED'}
        except ValueError as exc:
            context.scene.gnm_settings.python_status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def _profile_offline_arguments(scene):
    """Explicit offline-only option; reject incompatible settings before export."""
    settings = scene.gnm_settings
    if not settings.profile_enabled:
        return []
    if (settings.offline_dense or _core_module('blender_craniometry').chord_rows_enabled(scene)
            or _prior_path(scene) is not None):
        raise ValueError('Profile refinement requires marker-only fitting without prior, registered bones or bone chords')
    if not settings.profile_path:
        raise ValueError('Select the reviewed profile JSON manifest')
    path = bpy.path.abspath(settings.profile_path)
    if not os.path.isfile(path):
        raise ValueError('Profile JSON not found: ' + path)
    return ['--profile-constraint', path]


class GNM_OT_run_offline(Operator):
    bl_idname = 'gnm.run_offline'
    bl_label = 'Run Offline Fit and Import'
    prior_compare: BoolProperty(default=False, options={'SKIP_SAVE'},
        description='Run the existing offline neutral/prior audit; requires an explicit rationale')

    @classmethod
    def poll(cls, context):
        return (_OFFLINE.get('process') is None and
                sum(item.is_placed and item.is_property_set('wf_depth') and _marker_terms(context.scene,item)[0]
                    for item in context.scene.gnm_markers) >= 4)

    def execute(self, context):
        import uuid
        from pathlib import Path
        scene = context.scene
        settings = scene.gnm_settings
        try:
            if not settings.python_executable or not settings.case_directory:
                raise ValueError('Select the external Python executable and case output folder')
            # Fail before creating a case folder or launching the fit. In
            # particular, .py/ELF files cannot be executed by Windows.
            profile_arguments = _profile_offline_arguments(scene)
            _load_prior(scene)
            selected_prior = _LIVE.prior
            reason = scene.gnm_live.prior_justification or None
            if self.prior_compare and settings.profile_enabled:
                raise ValueError('Prior comparison does not combine with profile refinement')
            if scene.gnm_live.prior_sex != 'NONE' and scene.gnm_live.prior_ethnicity != 'NONE' and selected_prior is None:
                raise ValueError('Selected prior unavailable: ' + scene.gnm_live.prior_status)
            if self.prior_compare and selected_prior is None:
                raise ValueError('Select an explicit experimental prior before comparison')
            _core_module('prior').validate_justification(reason, required=self.prior_compare)
            if reason is not None and selected_prior is None:
                raise ValueError('Prior rationale requires a selected prior; clear it for a neutral-only run')
            info = _check_external_python(scene)
            _build_snapshot(scene)
            root = Path(__file__).resolve().parent
            folder = Path(bpy.path.abspath(settings.case_directory)) / (
                datetime.datetime.now().strftime('%Y%m%dT%H%M%S') + '_' + uuid.uuid4().hex[:8])
            folder.mkdir(parents=True, exist_ok=False)
            _export_markers(scene, str(folder / 'markers.csv'))
            # After the export, which reads a chosen age file: the state then holds what this fit uses.
            adapter = _core_module('blender_workflow')
            try:
                inputs = adapter.offline_inputs(scene, adapter.snapshot(scene, verify_placements=True))
            except Exception:
                inputs = ''     # the fit still runs; the panel then says nothing about its inputs
            # The CSV v4 carries every marker's sigma; the fit settings match the live preview.
            arguments = ['--input', str(folder / 'markers.csv'),
                       '--npz', bpy.path.abspath(scene.gnm_live.npz_path),
                       '--output', str(folder / 'face.obj'),
                       '--prior-strength', repr(float(scene.gnm_live.prior_strength)),
                       '--identity-subspace', scene.gnm_live.identity_subspace]
            if profile_arguments:
                # Preserve the exact manifest beside the exported case for replay.
                profile_copy = folder / 'profile_constraint.json'
                shutil.copy2(profile_arguments[1], profile_copy)
                arguments += ['--profile-constraint', str(profile_copy)]
            skull_follow = _core_module('blender_skull_follow')
            bone_path = None
            if skull_follow.enabled(scene):
                # Skin follows skull: every enabled bone source, as the preview and Finalize use them;
                # the case document block in the CSV switches the feature on in the CLI.
                bone_path = folder / 'observed_bones.obj'
                skull_follow.export_bones(scene, str(bone_path), context.evaluated_depsgraph_get())
                arguments += ['--skull', str(bone_path), '--skull-normals-reviewed']
            elif settings.offline_dense:
                # Registered bones check the marker-skull distance and skin-bone QC; no dense rows.
                bone_path = folder / 'observed_bones.obj'
                _export_registered_bones(scene, str(bone_path), context.evaluated_depsgraph_get())
                arguments += ['--skull', str(bone_path), '--skull-normals-reviewed']
            if selected_prior is not None:
                prior_path = folder / 'selected_prior.npz'
                shutil.copy2(selected_prior['path'], prior_path)
                if _core_module('validation').sha256_file(prior_path) != selected_prior['sha256']:
                    raise ValueError('Selected prior changed during export; retry with a stable source')
                arguments += ['--prior', str(prior_path), '--prior-weight', repr(float(scene.gnm_live.prior_weight))]
                if reason is not None:
                    arguments += ['--prior-justification', reason]
            if self.prior_compare:
                arguments.append('--prior-compare')
            log = (folder / 'run.log').open('w', encoding='utf-8')
            try:
                process = _core_module('external_python').start_pipeline(
                    info, root / 'gnm_reconstruct.py', arguments, log)
            except Exception:
                log.close()
                raise
            _OFFLINE.update(process=process, log=log, folder=str(folder), scene=scene.name,
                            prior_compare=bool(self.prior_compare), inputs=inputs)
            settings.offline_status, settings.offline_summary = 'Running; ' + str(folder), ''
            bpy.app.timers.register(_offline_poll, first_interval=0.5)
            return {'FINISHED'}
        except (ValueError, OSError, ImportError) as exc:
            settings.offline_status = 'Cannot start: ' + str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class GNM_OT_cancel_offline(Operator):
    bl_idname = 'gnm.cancel_offline'
    bl_label = 'Cancel Offline Fit'

    @classmethod
    def poll(cls, context):
        return _OFFLINE.get('process') is not None

    def execute(self, context):
        _stop_offline()
        context.scene.gnm_settings.offline_status = 'Cancelled; partial files retained in case folder'
        return {'FINISHED'}


_classes = (
    GNMSettings, GNMMarkerItem, GNMRestorationRegion, GNMBoneSource, GNM_OT_register_bone_sources,
    GNM_OT_region_add, GNM_OT_region_remove, GNM_OT_audit_landmarks,
    GNM_OT_import_setup, GNM_OT_init_markers,
    GNM_OT_place_marker, GNM_OT_marker_normal, GNM_OT_next_unplaced, GNM_OT_toggle_plane_preview,
    GNM_OT_recenter_on_plane, GNM_OT_asymmetry_report, GNM_OT_session_report,
    GNM_OT_capturi_standardizate, GNM_OT_mirror_reconstruct, GNM_OT_export_csv,
    GNM_OT_run_offline, GNM_OT_cancel_offline,
    GNM_OT_check_python, GNM_OT_apply_tissue_table,
    GNM_OT_select_depth_markers, GNM_OT_adjust_marker_depths,
    # V13:
    GNMLiveSettings, GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay,
    GNM_OT_load_live_model, GNM_OT_toggle_live, GNM_OT_finalize_local, GNM_OT_delete_marker,
    GNM_OT_pick_gnm_vertex, GNM_OT_clear_gnm_override,
    GNM_OT_export_landmark_json,
    # V13.2:
    GNM_OT_prepare_skull,
    GNM_OT_declare_sigma,
)

def register():
    for cls in _classes: bpy.utils.register_class(cls)
    bpy.types.Scene.gnm_settings = PointerProperty(type=GNMSettings)
    bpy.types.Scene.gnm_markers = CollectionProperty(type=GNMMarkerItem)
    bpy.types.Scene.gnm_marker_active_index = IntProperty(default=0, update=_normal_settings_changed)
    bpy.types.Scene.gnm_live = PointerProperty(type=GNMLiveSettings)
    bpy.types.Scene.gnm_bone_sources = CollectionProperty(type=GNMBoneSource)
    bpy.types.Scene.gnm_restoration_regions = CollectionProperty(type=GNMRestorationRegion)
    bpy.types.Scene.gnm_restoration_active_index = IntProperty(default=0)
    _core_module('blender_workflow').register(sys.modules[__name__])
    _core_module('blender_craniometry').register(sys.modules[__name__])
    _core_module('blender_skull_follow').register(sys.modules[__name__])
    _core_module('blender_marker_diagnosis').register(sys.modules[__name__])
    _core_module('blender_constructions').register(sys.modules[__name__])
    _core_module('blender_reference_frame').register(sys.modules[__name__])
    _core_module('blender_features').register(sys.modules[__name__])
    _core_module('blender_articulation').register(sys.modules[__name__])
    _core_module('blender_sensitivity').register(sys.modules[__name__])
    _core_module('blender_postfit').register(sys.modules[__name__])
    _core_module('blender_rules').register(sys.modules[__name__])
    _core_module('blender_atlas').register()
    _core_module('blender_proposals').register(sys.modules[__name__])
    _core_module('blender_proposal_review').register()
    _core_module('blender_repeatability').register(sys.modules[__name__])
    _core_module('blender_scenarios').register(sys.modules[__name__])
    _core_module('blender_surface_origin').register(sys.modules[__name__])
    _core_module('blender_record').register(sys.modules[__name__])
    # V13: reset fingerprint-uri la incarcarea unui .blend (persistent +
    # dedup, pentru a supravietui reload-ului F8 fara dubluri).
    for h in list(bpy.app.handlers.load_post):
        if getattr(h, "__name__", "") == "_gnm_live_on_load_post":
            bpy.app.handlers.load_post.remove(h)
    bpy.app.handlers.load_post.append(_gnm_live_on_load_post)
    _remove_manifest_handlers()
    _MANIFEST_CACHE.clear()
    for kind, handler in _MANIFEST_HANDLERS:
        getattr(bpy.app.handlers, kind).append(handler)
    # Scenes already open when the add-on is enabled never pass through load_post.
    # At startup bpy.data is still restricted; load_post then follows for the file.
    if isinstance(bpy.data, bpy.types.BlendData):
        _migrate_scenes()

def unregister():
    # Stop the external process, preview timer and handlers first.
    _stop_offline()
    _core_module('blender_record').unregister()
    _core_module('blender_surface_origin').unregister()
    _core_module('blender_scenarios').unregister()
    _core_module('blender_repeatability').unregister()
    _core_module('blender_proposal_review').unregister()
    _core_module('blender_proposals').unregister()
    _core_module('blender_atlas').unregister()
    _core_module('blender_rules').unregister()
    _core_module('blender_postfit').unregister()
    _core_module('blender_sensitivity').unregister()
    _core_module('blender_articulation').unregister()
    _core_module('blender_features').unregister()
    _core_module('blender_reference_frame').unregister()
    _core_module('blender_constructions').unregister()
    _core_module('blender_marker_diagnosis').unregister()
    _core_module('blender_skull_follow').unregister()
    _core_module('blender_craniometry').unregister()
    _core_module('blender_workflow').unregister()
    _core_module('blender_marker_normals').clear_preview()
    try:
        _stop_live()
    except Exception:
        pass
    for h in list(bpy.app.handlers.load_post):
        if getattr(h, "__name__", "") == "_gnm_live_on_load_post":
            bpy.app.handlers.load_post.remove(h)
    _remove_manifest_handlers()
    _MANIFEST_CACHE.clear()
    if hasattr(bpy.types.Scene, "gnm_live"):
        del bpy.types.Scene.gnm_live
    _LIVE.__init__()
    del bpy.types.Scene.gnm_bone_sources
    del bpy.types.Scene.gnm_restoration_regions
    del bpy.types.Scene.gnm_restoration_active_index
    for cls in reversed(_classes): bpy.utils.unregister_class(cls)
    del bpy.types.Scene.gnm_settings
    del bpy.types.Scene.gnm_markers
    del bpy.types.Scene.gnm_marker_active_index

if __name__ == "__main__":
    register()
