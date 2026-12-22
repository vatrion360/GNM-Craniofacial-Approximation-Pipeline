"""Blender-only craniometry UI. Numeric definitions and fit policy live in craniometry.

All geometry reads and RNA access occur on Blender's main thread. Exported
documents/snapshots contain plain JSON values. No scan is modified.
"""
import json
import os
import textwrap
import bpy
import numpy as np
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty,
                       FloatVectorProperty, IntProperty, PointerProperty, StringProperty)
from bpy.types import Operator, Panel, PropertyGroup, UIList
from bpy_extras import view3d_utils
from . import craniometry as core
from .constructions.eyes import SAGITTAL_NOTE
from .eye_observations import RULE_ID as EYE_RULE_ID, eye_observations
from .landmarks import LANDMARK_ORDER, ORBIT_REFERENCE_EXTENSIONS
from .mapping import GNM_V3_VERTEX_COUNT
from .export import atomic_text
from .rules import load_registry, source_labels
from .rules.engine import readiness
from . import workflow

_api = None
_draw_handle = None
# The bundled rule registry, the eye rule's readiness and each rule's source label, read once at
# registration: the live snapshot, the preview worker and the panel never read the registry file.
_rules = dict(registry=None, readiness=None, error='Rule registry not loaded', sources={})
EXTENDED_POINTS = {**core.POINTS, **core.BONE_REFERENCE_EXTENSIONS, **ORBIT_REFERENCE_EXTENSIONS}
PUBLISHED_SEE_TEXT = 'Published SEE (reference only): AP 2.3 mm, SI 1.4 mm, ML 1.3 mm'


def changed(self, context):
    if _api is not None and context and context.scene:
        # Enabled bindings and donor distances are chords of every fit. Bone-only annotations
        # do not affect the face while no chord row is enabled and the eyes are out of the fit;
        # a chord row edit, including switching it off, still needs a refit.
        if (isinstance(self, (GNMCranialBinding, GNMDonorDistance)) or chord_rows_enabled(context.scene)
                or eyes_in_fit(context.scene)):
            _api._request_refit(context.scene)


def eyes_changed(self, context):
    # The toggle and both sigmas are fit inputs, also when the eyes are switched off.
    if _api is not None and context and context.scene:
        _api._request_refit(context.scene)


def sigma_changed(self, context):
    # Entering a sigma, also the old 2 mm default again, confirms it for the fit.
    self.sigma_confirmed = True
    changed(self, context)


def binding_enabled(self, context):
    # A row whose target was never chosen has, while it is ticked, the only one the fit accepts. The default
    # itself stays, and comes back with the untick: it is part of the document, so another one would change
    # the digest of the cases already reviewed.
    if self.enabled and not self.is_property_set('target_mode'):
        self.target_mode = 'reviewed_prediction'
        self.mode_from_tick = True      # after the assignment, whose own update clears it
    elif not self.enabled and self.mode_from_tick:
        self.property_unset('target_mode')
        self.mode_from_tick = False
    changed(self, context)


def mode_chosen(self, context):
    self.mode_from_tick = False
    changed(self, context)


def definition_changed(self, context):
    # Editing an anatomical definition/source invalidates the previous case review.
    self.definition_reviewed = False
    changed(self, context)


class GNMCranialPoint(PropertyGroup):
    code: StringProperty()
    bone_empty: PointerProperty(type=bpy.types.Object)
    linked_marker: StringProperty()
    copied_marker: StringProperty()
    case_marker: EnumProperty(name='Step 4 bone counterpart',
        items=[('CATALOG', 'Use catalogue', '')] + [(label, label, '') for label in LANDMARK_ORDER])
    source_id: StringProperty()
    source_sha256: StringProperty()
    bone_status: EnumProperty(name='Bone status', items=[('observed', 'Observed', ''),
        ('reconstructed', 'Reconstructed / inferred', ''), ('unspecified', 'Unspecified', '')],
        default='unspecified', update=changed)
    definition_reviewed: BoolProperty(default=False)
    definition_text: StringProperty(name='Case landmark definition', update=definition_changed)
    definition_source: StringProperty(name='Definition source / protocol', update=definition_changed)
    review_xyz: FloatVectorProperty(size=3)
    notes: StringProperty(name='Localization / construction notes', update=changed)
    skin_vertex: IntProperty(name='Reviewed GNM skin vertex', default=-1, min=-1, max=17820)
    skin_depth_mm: FloatProperty(name='Reviewed tissue depth (mm)', default=0., min=0.)
    tissue_source: StringProperty(name='Tissue source / method')


class GNMCranialBinding(PropertyGroup):
    measurement: StringProperty()
    enabled: BoolProperty(name='Use skin-distance control', default=False, update=binding_enabled)
    marker_a: StringProperty(name='Skin marker A', update=changed)
    marker_b: StringProperty(name='Skin marker B', update=changed)
    target_mode: EnumProperty(name='Skin target', items=[
        ('skin_markers', 'Distance between reviewed skin targets (refused by the fit)',
         'Dependent on the existing marker observations'),
        ('reviewed_prediction', 'Documented skin-distance prediction', 'Enter a case-specific skin prediction and its method')],
        default='skin_markers', update=mode_chosen)
    mode_from_tick: BoolProperty(default=False, options={'HIDDEN'})     # never in the document
    target_mm: FloatProperty(name='Predicted skin distance (mm)', default=0., min=0., update=changed)
    # 0 = not entered: the chord is skipped. Rows saved with the old 2 mm default keep it unconfirmed.
    sigma_mm: FloatProperty(name='Tolerance σ (mm)', default=0., min=0., update=sigma_changed)
    sigma_confirmed: BoolProperty(name='Tolerance entered', default=False, options={'HIDDEN'})
    influence: FloatProperty(name='Relative influence', default=1., min=.001, max=100., update=changed)
    method: StringProperty(name='Bone-to-skin method / reference', update=changed)
    mapping_reviewed: BoolProperty(name='Bone-to-skin mapping reviewed', default=False, update=changed)


class GNMDonorDistance(PropertyGroup):
    enabled: BoolProperty(name='Use in fit', default=True, update=changed)
    # Retired: every enabled distance is a chord of the fit. Kept for older scenes, never read.
    statistical: BoolProperty(name='Use in statistical fit (retired)', default=False, options={'HIDDEN'})
    point_a: StringProperty(name='Bone point A', update=changed)
    point_b: StringProperty(name='Bone point B', update=changed)
    vertex_a: IntProperty(name='Donor vertex A', default=-1, min=-1, max=GNM_V3_VERTEX_COUNT-1, update=changed)
    vertex_b: IntProperty(name='Donor vertex B', default=-1, min=-1, max=GNM_V3_VERTEX_COUNT-1, update=changed)
    offset_mm: FloatProperty(name='Bone-to-skin length adjustment (mm)', default=0., update=changed)
    # 0 = not entered: the chord is skipped. Rows saved with the old 2 mm default keep it unconfirmed.
    sigma_mm: FloatProperty(name='Distance tolerance σ (mm)', default=0., min=0., update=sigma_changed)
    sigma_confirmed: BoolProperty(name='Tolerance entered', default=False, options={'HIDDEN'})


class GNMCranialSettings(PropertyGroup):
    active_point: IntProperty(default=0)
    active_measurement: IntProperty(default=0)
    active_distance: IntProperty(default=0)
    new_point: StringProperty(name='Case point name')
    # Retired: chords carry their own sigma; kept for older scenes, hidden and never read.
    weight: FloatProperty(name='Skin-distance strength (retired)', default=0., min=0., max=100., options={'HIDDEN'})
    export_path: StringProperty(name='Craniometry JSON', subtype='FILE_PATH', default='//craniometry.json')
    overwrite: BoolProperty(name='Replace existing JSON', default=False)
    show_new_skin: BoolProperty(name='Create a custom skin control', default=False)
    status: StringProperty(default='No chords resolved yet')
    last_fit: StringProperty(default='')


class GNMEyeSettings(PropertyGroup):
    """Guyomarc'h 2012 eyes in the fit. A sigma of 0 is not entered: the document records null."""
    in_fit: BoolProperty(name='Eyes in the fit', default=False, update=eyes_changed,
        description="Add one observation per eye at the Guyomarc'h 2012 eyeball apex to the fit")
    sigma_ap_mm: FloatProperty(name='σ anteroposterior (mm)', default=0.0, min=0.0, update=eyes_changed,
        description='Case tolerance along the anterior axis; 0 = not entered, the eyes stay out of the fit')
    sigma_frontal_mm: FloatProperty(name='σ frontal plane (mm)', default=0.0, min=0.0, update=eyes_changed,
        description='Case tolerance in the frontal plane; 0 = not entered, the eyes stay out of the fit')


def initialize(scene, *, extended=False, features=False):
    """Idempotently add registry entries without replacing existing case work."""
    for marker in scene.gnm_markers:
        marker.name = marker.label
    codes = core.ALL_POINTS if features else EXTENDED_POINTS if extended else core.POINTS
    for code in codes:
        if not any(point.code == code for point in scene.gnm_cranial_points):
            point = scene.gnm_cranial_points.add()
            point.name = point.code = code
            entry = core.REFERENCE_EXTENSIONS.get(code)
            if entry is not None:
                point.definition_text = entry['definition_text'] or ''
                point.definition_source = entry['definition_source'] or ''
    for spec in core.MEASUREMENTS:
        if not any(row.measurement == spec.key for row in scene.gnm_cranial_bindings):
            row = scene.gnm_cranial_bindings.add()
            row.name = row.measurement = spec.key
            _store_unentered_sigma(row)


def _store_unentered_sigma(row):
    """A new chord row stores sigma 0 (not entered), so keep_legacy_sigma never mistakes it for an old row."""
    row['sigma_mm'] = 0.


def keep_legacy_sigma(scene):
    """Rows saved while sigma_mm defaulted to 2 mm and never edited stored no value: store that 2 mm.

    The value stays unconfirmed (sigma_confirmed False), so resolve_chords skips the chord until
    the user enters a sigma. Rows created since store 0, so only old rows are unset.
    """
    for row in (*getattr(scene, 'gnm_cranial_bindings', ()), *getattr(scene, 'gnm_donor_distances', ())):
        if not row.is_property_set('sigma_mm'):
            row['sigma_mm'] = core.LEGACY_CHORD_SIGMA_MM


def chord_rows_enabled(scene):
    """True when an enabled binding or donor distance can add a chord to the fit (no geometry read)."""
    return (any(row.enabled for row in scene.gnm_cranial_bindings)
            or any(row.enabled for row in scene.gnm_donor_distances))


def eyes_in_fit(scene):
    """True when the case asks for the Guyomarc'h eyes in the fit (no geometry read)."""
    settings = getattr(scene, 'gnm_eyes', None)
    return settings is not None and settings.in_fit


def feature_rules(scene):
    """The document's feature_rules block, or None while the eye settings are the defaults.

    A sigma of 0 is not entered and is written as null. With the defaults (eyes out of the fit,
    no sigma) the document omits the block, so a case that never used the eyes keeps exactly its
    earlier document and SHA-256.
    """
    settings = scene.gnm_eyes
    if not settings.in_fit and settings.sigma_ap_mm <= 0 and settings.sigma_frontal_mm <= 0:
        return None
    return {EYE_RULE_ID: dict(in_fit=bool(settings.in_fit),
                              sigma_ap_mm=float(settings.sigma_ap_mm) if settings.sigma_ap_mm > 0 else None,
                              sigma_frontal_mm=float(settings.sigma_frontal_mm) if settings.sigma_frontal_mm > 0 else None)}


def selected_point(scene):
    if not scene.gnm_cranial_points:
        raise ValueError('Initialize cranial measurements first')
    return scene.gnm_cranial_points[min(scene.gnm_craniometry.active_point, len(scene.gnm_cranial_points)-1)]


def _xyz(scene, point):
    obj = point.bone_empty
    return None if obj is None or obj.name not in scene.objects else list(obj.matrix_world.translation)


def counterpart(point):
    return core.BONE_EQUIVALENTS.get(point.code) if point.case_marker == 'CATALOG' else point.case_marker


def fill_endpoint(scene, point, item):
    if not item or not item.bone_empty or not point.bone_empty:
        return
    bone = item.bone_empty
    if (not point.source_sha256 or bone.get('gnm_bone_source_id') != point.source_id
            or bone.get('gnm_source_sha256_at_placement') != point.source_sha256
            or (bone.matrix_world.translation - point.bone_empty.matrix_world.translation).length >= core.ANCHOR_LIMIT_MM):
        return
    for row in scene.gnm_cranial_bindings:
        spec = core.BY_KEY[row.measurement]
        if spec.skin_control_allowed and not row.mapping_reviewed:
            if point.code == spec.a and not row.marker_a:
                row.marker_a = item.label
            if point.code == spec.b and not row.marker_b:
                row.marker_b = item.label


def _review_current(scene, point):
    if point.code in core.REFERENCE_EXTENSIONS:
        try:
            core.require_reference_definition(point.code, dict(
                definition_text=point.definition_text, definition_source=point.definition_source))
        except ValueError:
            return False
    xyz = _xyz(scene, point)
    return bool(xyz is not None and point.definition_reviewed and np.linalg.norm(np.asarray(xyz)-point.review_xyz) < 1e-4)


def distance_rows(scene, hashes):
    rows = []
    for control in scene.gnm_donor_distances:
        if not control.enabled:
            continue
        codes = (control.point_a, control.point_b)
        row = dict(name=' – '.join(codes), vertices=[control.vertex_a, control.vertex_b],
                   offset_mm=control.offset_mm, sigma_mm=control.sigma_mm,
                   sigma_confirmed=bool(control.sigma_confirmed), bone_mm=None, endpoints=[])
        for code in codes:
            point = scene.gnm_cranial_points.get(code)
            if point is None or not _review_current(scene, point) or point.bone_status != 'observed':
                row['issue'] = f'{code}: place and confirm the observed bone point'
                break
            if not point.source_sha256 or point.source_sha256 != hashes.get(point.source_id):
                row['issue'] = f'{code}: check the recorded bone surface and placement'
                break
            row['endpoints'].append(dict(code=code, xyz_mm=_xyz(scene, point), source_id=point.source_id,
                                         source_geometry_sha256=point.source_sha256))
        else:
            a, b = (e['xyz_mm'] for e in row['endpoints'])
            row['bone_mm'] = float(np.linalg.norm(np.asarray(a) - b))
        rows.append(row)
    return rows


def document(scene, manifest=None, model_hash=None, *, include_frame=True):
    """Current points plus preserved placement hashes; moved points lose review."""
    if not _api._is_mm_scene(scene):
        raise ValueError('Craniometry requires Metric scale 0.001 (1 coordinate = 1 mm)')
    _api._case_token(scene)
    doc = core.empty_document(scene.gnm_settings.case_id)
    doc.update(observer_id=scene.gnm_settings.observer_id, protocol_id=scene.gnm_settings.protocol_id)
    doc['bone_sources'] = manifest if manifest is not None else _api._source_manifest(scene, bpy.context.evaluated_depsgraph_get())
    if model_hash is None:
        path = bpy.path.abspath(scene.gnm_live.npz_path)
        model_hash = _api._core_module('validation').sha256_file(path) if os.path.isfile(path) else ''
    doc['model_sha256'] = model_hash
    articulation = _api._core_module('blender_articulation').snapshot(scene)
    if articulation is not None:
        doc['mandible_pose'] = articulation
    for point in scene.gnm_cranial_points:
        xyz = _xyz(scene, point)
        status = point.bone_status if xyz is not None else 'missing'
        linked = _api._marker_item(scene, point.linked_marker)
        if linked and linked.bone_empty == point.bone_empty:
            status = 'reconstructed' if linked.bone_status in ('reconstructed', 'inferred') else linked.bone_status
            if xyz is None:
                status = 'missing'
        doc['points'].append(dict(code=point.code, xyz_mm=xyz, status=status,
            definition_reviewed=_review_current(scene, point), notes=point.notes,
            source_id=point.source_id, source_geometry_sha256=point.source_sha256))
        if point.code in core.REFERENCE_EXTENSIONS:
            entry = core.REFERENCE_EXTENSIONS[point.code]
            doc['points'][-1].update(definition_text=point.definition_text,
                definition_source=point.definition_source, catalog_revision=entry['revision'],
                skin_correspondent=entry['skin_correspondent'], reference_frame_only=entry['reference_frame_only'],
                existing_marker=entry['existing_marker'], mapping_status=entry['mapping_status'], fit_target=False)
    fields = ('measurement', 'enabled', 'marker_a', 'marker_b', 'target_mode', 'target_mm',
              'sigma_mm', 'sigma_confirmed', 'influence', 'method', 'mapping_reviewed')
    doc['bindings'] = [{name: getattr(row, name) for name in fields} for row in scene.gnm_cranial_bindings]
    distances = distance_rows(scene, {r['id']: r['geometry_sha256'] for r in doc['bone_sources']})
    if distances:
        doc['donor_distances'] = distances
    rules = feature_rules(scene)
    if rules is not None:
        doc['feature_rules'] = rules
    follow = _api._core_module('blender_skull_follow').block(scene)
    if follow is not None:
        doc['skull_follow'] = follow
    core.measure(doc)
    if include_frame and hasattr(scene, "gnm_reference_frame"):
        _api._core_module("blender_reference_frame").attach_snapshot(scene, doc)
    return doc


def _skin_marker_record(item):
    """Read only the endpoint metadata needed for the shared review check."""
    return dict(mapping_reviewed=item.mapping_reviewed, bone_status=item.bone_status,
                tissue_source=item.tissue_source)


def _live_model(scene):
    """The in-memory model of this case's live session, or None."""
    live = _api._LIVE
    return live.model if live.model is not None and live.case_token == _api._case_token(scene) else None


def live_document(scene, *, cached=False):
    """The case document of a fit snapshot, with the scene's current bone-source manifest.

    Uses the provenance of the loaded in-memory model, not a repeated 53 MB disk read.
    `cached` (the live timer only) takes the add-on's cached source digests, which every
    geometry or transform update and every frame change drops, so an unchanged skull is not
    re-hashed on each refit; every other snapshot (finalize, the offline fit) hashes each source.
    Standalone exports still hash the current model file too.
    """
    manifest = _api._source_manifest(scene, bpy.context.evaluated_depsgraph_get(), cached=cached)
    return document(scene, manifest=manifest,
                    model_hash=_api._LIVE.model_hash if _live_model(scene) is not None else None)


def snapshot_chords(scene, labels, vertices, targets, doc=None):
    """The fit's chords through craniometry.resolve_chords, the resolver of the offline CLI.

    Returns (chords, skipped [(name, reason)]). Only a case with an enabled binding or donor
    distance builds the document, which reads the source geometry; `doc` is a live_document
    already built for this snapshot.
    """
    if not chord_rows_enabled(scene):
        scene.gnm_craniometry.status = 'No chords: no enabled skin-distance binding or donor distance'
        return [], []
    if doc is None:
        doc = live_document(scene)
    records, bones = {}, {}
    for item in scene.gnm_markers:
        if not item.is_placed:
            continue
        records[item.label] = dict(_skin_marker_record(item),
            bone_source_id=item.bone_empty.get('gnm_bone_source_id', ''),
            bone_source_geometry_sha256=item.bone_empty.get('gnm_source_sha256_at_placement', ''))
        bones[item.label] = list(item.bone_empty.matrix_world.translation)
    chords, skipped = core.resolve_chords(doc, labels, vertices, targets, records, bones, doc['model_sha256'])
    scene.gnm_craniometry.status = (f'{len(chords)} chords in the fit; {len(skipped)} skipped'
                                    + ''.join(f' | {name}: {reason}' for name, reason in skipped))
    return chords, skipped


def rule_registry():
    """The bundled rule registry read at registration, or None (the engine then reads it itself)."""
    return _rules['registry']


def rule_sources():
    """Rule id -> 'source verified' / 'source not verified' of the registry read at registration."""
    return dict(_rules['sources'])


def snapshot_eyes(scene, doc=None):
    """The Guyomarc'h eye observations of the fit through cranio.eye_observations, as in the CLI.

    Returns (observations, rows). Only a case with the eyes in the fit builds the document, with
    the scene's current bone-source manifest; `doc` is a live_document already built for this
    snapshot. The age is blender_tissue.declared_age_range: the declaration last read from the age
    file or the years typed at the Case step, so no file is read here.
    """
    if not eyes_in_fit(scene):
        # Rows only ('eyes not enabled for the fit'); the topology is checked for enabled eyes only.
        return eye_observations(None, None, vertex_count=None)
    # Without a loaded model no fit runs; the add-on's official GNM v3 topology is assumed.
    model = _live_model(scene)
    tissue = _api._core_module('blender_tissue')
    return eye_observations(live_document(scene) if doc is None else doc, tissue.declared_age_range(scene),
                            vertex_count=GNM_V3_VERTEX_COUNT if model is None else model.vertex_count,
                            registry=rule_registry(), age_reviewed=tissue.declared_age_reviewed(scene))


def fingerprint(scene):
    """Cheap change key of every chord and eye input; empty when neither can reach the fit."""
    chords, eyes = chord_rows_enabled(scene), eyes_in_fit(scene)
    if not chords and not eyes:
        return ()
    key = (tuple((d.enabled, d.point_a, d.point_b, d.vertex_a, d.vertex_b, d.offset_mm, d.sigma_mm,
                  d.sigma_confirmed) for d in scene.gnm_donor_distances),
        tuple((p.code, tuple(_xyz(scene, p) or ()), p.bone_status, p.definition_reviewed,
               tuple(p.review_xyz), p.source_id, p.source_sha256, p.notes) for p in scene.gnm_cranial_points),
        tuple((b.measurement, b.enabled, b.marker_a, b.marker_b, b.target_mode, b.target_mm,
               b.sigma_mm, b.sigma_confirmed, b.influence, b.method, b.mapping_reviewed)
              for b in scene.gnm_cranial_bindings))
    if eyes:
        settings, tissue = scene.gnm_eyes, _api._core_module('blender_tissue')
        key += ((settings.sigma_ap_mm, settings.sigma_frontal_mm, tissue.declared_age_range(scene),
                 tissue.declared_age_reviewed(scene)),)
    return key


def _detach(point):
    obj = point.bone_empty
    point.bone_empty = None
    point.linked_marker = ''
    point.copied_marker = ''
    point.definition_reviewed = False
    # Never delete a borrowed bone marker, nor a point borrowed by a skin control.
    borrowed = obj is not None and any(m.bone_empty == obj for scene in bpy.data.scenes
                                      if hasattr(scene, 'gnm_markers') for m in scene.gnm_markers)
    if obj is not None and obj.get('gnm_craniometry_point') and not borrowed:
        bpy.data.objects.remove(obj, do_unlink=True)


def place_point(context, point, location, source_object):
    """Place bone-only reference, with no tissue peg and no automatic mirroring."""
    scene = context.scene
    if not _api._is_mm_scene(scene):
        raise ValueError('Craniometry requires Metric scale 0.001')
    original = getattr(source_object, 'original', source_object)
    source = next((s for s in _api._bone_sources(scene) if s.source_object == original), None)
    if source is None:
        # The picker can hit explicitly enabled inferred regions. Keep that distinction.
        if not original.get('gnm_region_patch'):
            raise ValueError('Select a registered bone surface or an enabled inferred patch')
        status, source_id, digest = 'reconstructed', '', ''
    else:
        _, _, digest, _ = _api._core_module('blender_sources').source_geometry(original,
            context.evaluated_depsgraph_get(), source.flip_normals)
        status, source_id = 'observed', source.uid
    _detach(point)
    obj = _api._core_module('blender_marker_display').new_point(
        scene, 'GNM_CRANIAL_'+point.code, location, scene.gnm_settings.marker_size_mm)
    obj['gnm_craniometry_point'] = True
    obj['gnm_generated'] = True
    obj.show_name = True
    point.bone_empty = obj
    point.source_id, point.source_sha256, point.bone_status = source_id, digest, status
    context.view_layer.update()
    changed(None, context)


def place_reference(context, point, location, source_object, face_index=None):
    """Copy a measured bone site into the canonical marker, retaining independent observations."""
    scene = context.scene
    label = counterpart(point)
    item = _api._marker_item(scene, label) if label else None
    previous = _xyz(scene, point)
    owns_placement = bool(item and item.bone_empty and previous is not None
        and point.copied_marker == label
        and item.bone_empty.get('gnm_bone_source_id') == point.source_id
        and np.linalg.norm(np.asarray(previous) - item.bone_empty.matrix_world.translation) < 1e-4)
    place_point(context, point, location, source_object)
    if not label:
        return ''
    if item and item.bone_empty and not owns_placement:
        if (item.bone_empty.get('gnm_bone_source_id') == point.source_id and
                item.bone_empty.get('gnm_source_sha256_at_placement') == point.source_sha256 and
                (item.bone_empty.matrix_world.translation - point.bone_empty.matrix_world.translation).length < core.ANCHOR_LIMIT_MM):
            fill_endpoint(scene, point, item)
            return ''
        return f'{label}: existing step 4 placement retained'
    return copy_bone_marker(context, point, source_object, face_index)


def copy_bone_marker(context, point, source_object, face_index=None):
    scene = context.scene
    label = counterpart(point)
    item = _api._marker_item(scene, label)
    location = point.bone_empty.matrix_world.translation.copy()
    created = item is None
    if created:
        # Same unplaced catalogue row as Add Missing Markers: no depth, no source.
        item = _api._add_marker(scene, label)
    try:
        _api._place_marker_at(context, item, location, source_object, face_index)
    except (ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
        if created and not item.bone_empty:
            scene.gnm_markers.remove(len(scene.gnm_markers)-1)
        return f'Bone point saved. {label}: {exc}'
    item.wf_normal_review = ''
    point.copied_marker = label
    fill_endpoint(scene, point, item)
    return ''


def copy_recorded_point(context, point):
    scene = context.scene
    label = counterpart(point)
    if not label or _xyz(scene, point) is None:
        raise ValueError('Place a bone point and select a step 4 counterpart')
    item = _api._marker_item(scene, label)
    if item and item.bone_empty == point.bone_empty:
        return
    source = next((s for s in _api._bone_sources(scene) if s.uid == point.source_id), None)
    if (not source or _api._core_module('blender_sources').source_geometry(source.source_object,
            context.evaluated_depsgraph_get(), source.flip_normals)[2] != point.source_sha256):
        raise ValueError(f'{point.code}: bone surface changed. Place the reference again')
    warning = copy_bone_marker(context, point, source.source_object)
    if warning:
        raise ValueError(warning)


class GNM_OT_craniometry(Operator):
    bl_idname = 'gnm.craniometry'
    bl_label = 'Cranial Measurements'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[(x, x, '') for x in ('INIT', 'INIT_EXTENDED', 'INIT_FEATURES', 'LINK', 'REVIEW', 'CLEAR', 'EXPORT', 'SKIN', 'SEGMENT', 'ADD_POINT', 'ADD_DISTANCE', 'REMOVE_DISTANCE', 'COPY_MARKER', 'SYNC')])

    def execute(self, context):
        scene = context.scene
        try:
            if self.action in ('INIT', 'INIT_EXTENDED', 'INIT_FEATURES'):
                initialize(scene, extended=self.action == 'INIT_EXTENDED', features=self.action == 'INIT_FEATURES')
            elif self.action == 'SEGMENT':
                toggle_segment()
            elif self.action == 'SYNC':
                count, errors = 0, []
                for point in scene.gnm_cranial_points:
                    label = counterpart(point)
                    if not label or _xyz(scene, point) is None:
                        continue
                    item = _api._marker_item(scene, label)
                    if item and item.bone_empty:
                        fill_endpoint(scene, point, item)
                        continue
                    try:
                        copy_recorded_point(context, point)
                        count += 1
                    except (ValueError, RuntimeError) as exc:
                        errors.append(str(exc))
                self.report({'WARNING'} if errors else {'INFO'},
                            f'Placed {count} missing step 4 markers. ' + ' | '.join(errors))
            elif self.action == 'ADD_POINT':
                settings = scene.gnm_craniometry
                code = 'case:' + settings.new_point.strip()
                if not core.case_reference(code) or code in scene.gnm_cranial_points:
                    raise ValueError('Enter a unique case point name')
                point = scene.gnm_cranial_points.add()
                point.name = point.code = code
                settings.active_point = len(scene.gnm_cranial_points)-1
                settings.new_point = ''
            elif self.action == 'ADD_DISTANCE':
                settings = scene.gnm_craniometry
                spec = core.BY_KEY[scene.gnm_cranial_bindings[settings.active_measurement].measurement]
                row = scene.gnm_donor_distances.add()
                _store_unentered_sigma(row)
                row.point_a, row.point_b = spec.a, spec.b
                for code, field in ((spec.a, 'vertex_a'), (spec.b, 'vertex_b')):
                    point = scene.gnm_cranial_points.get(code)
                    label = (counterpart(point) or point.linked_marker) if point else ''
                    marker = _api._marker_item(scene, label) if label else None
                    if marker and marker.mapping_reviewed:
                        vertex = _api._resolve_vertex(marker)
                        if vertex is not None:
                            setattr(row, field, vertex)
                settings.active_distance = len(scene.gnm_donor_distances)-1
            elif self.action == 'REMOVE_DISTANCE':
                settings = scene.gnm_craniometry
                scene.gnm_donor_distances.remove(settings.active_distance)
                settings.active_distance = min(settings.active_distance, max(0, len(scene.gnm_donor_distances)-1))
            elif self.action == 'EXPORT':
                doc = document(scene)
                doc['measurements'] = core.measure(doc)
                path = bpy.path.abspath(scene.gnm_craniometry.export_path)
                if not path.lower().endswith('.json'):
                    raise ValueError('Choose a .json filename for craniometry')
                inputs = [bpy.data.filepath, bpy.path.abspath(scene.gnm_live.npz_path), scene.gnm_settings.sursa_fisier,
                          bpy.path.abspath(scene.gnm_live.json_path)]
                inputs += [source.get('acquisition_path', '') for source in doc['bone_sources']]
                _api._core_module('validation').validate_outputs(inputs,
                    [path], scene.gnm_craniometry.overwrite)
                with atomic_text(path) as stream:
                    json.dump(doc, stream, indent=2, ensure_ascii=False, allow_nan=False)
                self.report({'INFO'}, 'Exported 14 bone measurements: '+path)
            else:
                point = selected_point(scene)
                if self.action == 'CLEAR':
                    _detach(point)
                elif self.action == 'COPY_MARKER':
                    copy_recorded_point(context, point)
                elif self.action == 'LINK':
                    if not scene.gnm_markers:
                        raise ValueError('Select an existing bone marker in the main panel')
                    item = scene.gnm_markers[min(scene.gnm_marker_active_index, len(scene.gnm_markers)-1)]
                    entry = core.REFERENCE_EXTENSIONS.get(point.code)
                    if entry is not None and item.label != entry['existing_marker']:
                        raise ValueError('This reference can link only its catalogued existing marker; '
                                         'otherwise place it as a separate bone reference')
                    if item.bone_empty is None:
                        raise ValueError('Selected marker has no bone placement')
                    _detach(point)
                    point.bone_empty, point.linked_marker = item.bone_empty, item.label
                    point.source_id = item.bone_empty.get('gnm_bone_source_id', '')
                    point.source_sha256 = item.bone_empty.get('gnm_source_sha256_at_placement', '')
                    point.bone_status = 'reconstructed' if item.bone_status in ('inferred', 'reconstructed') else item.bone_status
                    fill_endpoint(scene, point, item)
                elif self.action == 'REVIEW':
                    xyz = _xyz(scene, point)
                    if xyz is None or point.bone_status == 'unspecified':
                        raise ValueError('Place the reference and record its bone status first')
                    if point.code == 'ns' and not point.notes.strip():
                        raise ValueError('Document the nasospinale construction / protocol variant')
                    core.require_reference_definition(point.code, dict(
                        definition_text=point.definition_text, definition_source=point.definition_source))
                    # Review confirms anatomy at this position; it does not rewrite a stale source hash.
                    point.review_xyz, point.definition_reviewed = xyz, True
                elif self.action == 'SKIN':
                    create_skin_control(context, point)
                changed(None, context)
            return {'FINISHED'}
        except (ValueError, OSError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def create_skin_control(context, point):
    """Explicit custom marker; no inherited vertex/depth is assigned to new anatomy."""
    scene = context.scene
    if point.code in core.REFERENCE_EXTENSIONS:
        raise ValueError('Extended references do not create new skin markers. '
                         'Use the existing marker list when a catalogued counterpart is available.')
    if point.code in ('ba', 'o') or not _review_current(scene, point) or point.bone_status != 'observed':
        raise ValueError('Custom skin controls need reviewed preserved external bone anatomy')
    if point.skin_vertex < 0 or point.skin_depth_mm <= 0 or not point.tissue_source.strip():
        raise ValueError('Supply a reviewed GNM vertex, positive tissue depth and its source')
    label = 'Cranio_'+point.code
    if _api._marker_item(scene, label) is not None:
        raise ValueError('This custom marker already exists; edit it in the main marker panel')
    source = next((s for s in _api._bone_sources(scene) if s.uid == point.source_id), None)
    if source is None:
        raise ValueError('The bone reference has no enabled registered source')
    # Normal estimation is completed before appending a marker, avoiding partial mutation on failure.
    normal = _api._core_module('blender_marker_normals').calculate(scene, source.source_object,
        point.bone_empty.matrix_world.translation, context.evaluated_depsgraph_get())
    if normal['source_geometry_sha256'] != point.source_sha256:
        raise ValueError('Bone source changed; re-place and review the reference')
    item = scene.gnm_markers.add()
    item.name = item.label = label
    item.use_for_fit = False
    item.use_for_plane = False
    item.gnm_vertex_override = point.skin_vertex
    item.gnm_index = _api._encode_index(point.skin_vertex, True)
    # The reviewed depth typed for this point is the marker's entered depth.
    _api._core_module('blender_workflow').set_entered_depth(item, point.skin_depth_mm)
    item.tissue_source = point.tissue_source
    item.bone_status, item.bone_empty = 'observed', point.bone_empty
    item.bone_empty['gnm_bone_source_id'] = point.source_id
    item.bone_empty['gnm_source_sha256_at_placement'] = point.source_sha256
    target = _api._core_module('blender_marker_display').new_point(
        scene, 'GNM_PIELE_'+label, np.asarray(_xyz(scene, point))+point.skin_depth_mm*np.asarray(normal['normal']),
        scene.gnm_settings.marker_size_mm)
    item.target_empty = target
    point.linked_marker = label
    scene.gnm_marker_active_index = len(scene.gnm_markers)-1
    context.view_layer.update()
    _api._core_module('blender_marker_normals').set_direction(item, normal['normal'], scene.gnm_settings.peg_thickness_mm)
    _api._core_module('blender_marker_normals').record_application(item, normal)


class GNM_OT_place_cranial_point(Operator):
    bl_idname = 'gnm.place_cranial_point'
    bl_label = 'Place Bone Reference'
    bl_options = {'REGISTER', 'UNDO'}

    def invoke(self, context, event):
        if not _api._is_mm_scene(context.scene) or not context.scene.gnm_cranial_points:
            self.report({'ERROR'}, 'Initialize measurements and use Metric scale 0.001')
            return {'CANCELLED'}
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type in {'RIGHTMOUSE', 'ESC'}:
            return {'CANCELLED'}
        if event.type != 'LEFTMOUSE' or event.value != 'PRESS':
            return {'PASS_THROUGH'}
        hit = False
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
                    hit, location, _, obj, face = _api._ray_cast_skull(context.scene,
                        context.evaluated_depsgraph_get(), origin, direction, return_face=True)
        if not hit:
            return {'RUNNING_MODAL'}
        try:
            warning = place_reference(context, selected_point(context.scene), location, obj, face)
            if warning:
                self.report({'WARNING'}, warning)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def clear_segment():
    global _draw_handle
    if _draw_handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handle, 'WINDOW')
        _draw_handle = None


def _draw_segment():
    import gpu
    from gpu_extras.batch import batch_for_shader
    scene = bpy.context.scene
    if not hasattr(scene, 'gnm_cranial_bindings') or not scene.gnm_cranial_bindings:
        return
    index = min(scene.gnm_craniometry.active_measurement, len(scene.gnm_cranial_bindings)-1)
    spec = core.BY_KEY[scene.gnm_cranial_bindings[index].measurement]
    points = {p.code: _xyz(scene, p) for p in scene.gnm_cranial_points}
    ends = [points.get(spec.a), points.get(spec.b)]
    if any(p is None for p in ends):
        return
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    shader.bind()
    shader.uniform_float('color', (1., .65, .05, 1.))
    batch_for_shader(shader, 'LINES', {'pos': ends}).draw(shader)


def toggle_segment():
    global _draw_handle
    if _draw_handle is not None:
        clear_segment()
    else:
        _draw_handle = bpy.types.SpaceView3D.draw_handler_add(_draw_segment, (), 'WINDOW', 'POST_VIEW')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


class GNM_UL_cranial_points(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0):
        title = item.code+'  '+core.ALL_POINTS[item.code][0] if item.code in core.ALL_POINTS else item.code
        layout.label(text=title,
                     icon='CHECKMARK' if _review_current(context.scene, item) else 'QUESTION')
        layout.label(text='missing' if _xyz(context.scene, item) is None else item.bone_status)
        entry = core.REFERENCE_EXTENSIONS.get(item.code)
        if entry is not None and entry['existing_marker'] is None:
            layout.label(text='! no skin mapping', icon='INFO')


class GNM_UL_cranial_measurements(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0):
        spec = core.BY_KEY[item.measurement]
        points = {p.code: _xyz(context.scene, p) for p in context.scene.gnm_cranial_points}
        a, b = points.get(spec.a), points.get(spec.b)
        value = 'unavailable' if a is None or b is None else f'{np.linalg.norm(np.asarray(a)-b):.2f} mm'
        layout.label(text=spec.key)
        layout.label(text=value)
        layout.label(text='skin control' if item.enabled else '')


def draw_endpoint_review(layout, scene, binding):
    """Expose the actual marker fields; never hash files or build a fit snapshot."""
    box = layout.box()
    box.label(text='Endpoint marker review')
    for endpoint, label in (('A', binding.marker_a), ('B', binding.marker_b)):
        item = _api._marker_item(scene, label) if label else None
        if item is None:
            box.label(text=f'Select skin marker {endpoint}', icon='INFO')
            continue
        marker_box = box.box()
        marker_box.label(text=f'{endpoint}: {item.label}')
        spec = core.BY_KEY[binding.measurement]
        point = scene.gnm_cranial_points.get(spec.a if endpoint == 'A' else spec.b)
        if point and point.bone_empty and item.bone_empty:
            gap = (point.bone_empty.matrix_world.translation - item.bone_empty.matrix_world.translation).length
            marker_box.label(text=f'Δ {gap:.4f} mm  (< 1 mm)', icon='ERROR' if gap >= core.ANCHOR_LIMIT_MM else 'INFO')
        if not item.is_placed:
            marker_box.label(text='Marker is not placed', icon='ERROR')
        if not item.use_for_fit:
            marker_box.label(text='Excluded from fit; this pair will be skipped', icon='INFO')
        marker_box.prop(item, 'bone_status')
        marker_box.prop(item, 'mapping_reviewed')
        marker_box.prop(item, 'tissue_source')
        for issue in core.skin_marker_issues(_skin_marker_record(item)):
            for line in textwrap.wrap(issue, width=48):
                marker_box.label(text=line, icon='ERROR')
    box.label(text='Reference position and pair review are separate')
    box.label(text='Source geometry and anchors are checked at fit')


class GNM_UL_donor_distances(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0):
        layout.prop(item, 'enabled', text='')
        layout.label(text=f'{item.point_a} – {item.point_b}')


class GNM_OT_pick_distance_vertex(Operator):
    bl_idname = 'gnm.pick_distance_vertex'
    bl_label = 'Pick Donor Vertex'
    bl_options = {'UNDO'}
    endpoint: EnumProperty(items=[('vertex_a', 'A', ''), ('vertex_b', 'B', '')])

    def invoke(self, context, event):
        scene = context.scene
        self._index = scene.gnm_craniometry.active_distance
        try:
            _api._core_module('blender_workflow').loaded_model(scene)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type in {'ESC', 'RIGHTMOUSE'}:
            return {'CANCELLED'}
        if event.type != 'LEFTMOUSE' or event.value != 'PRESS':
            return {'PASS_THROUGH'}
        scene = context.scene
        try:
            donor = scene.objects.get(_api._case_name(_api.GNM_MESH_NAME, scene))
            if not donor or self._index >= len(scene.gnm_donor_distances):
                raise ValueError('Load the GNM donor and select a distance')
            model = _api._core_module('blender_workflow').loaded_model(scene)
            index = _api._core_module('blender_mapping').pick_in_view(context, event, donor, model)
            if index is None:
                return {'RUNNING_MODAL'}
            setattr(scene.gnm_donor_distances[self._index], self.endpoint, index)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def draw_sigma_note(layout, row):
    """Why a chord with this tolerance is still outside the fit (craniometry.resolve_chords), if it is."""
    if row.sigma_mm <= 0:
        layout.label(text='Enter the tolerance σ; skipped until then', icon='INFO')
    elif row.sigma_mm == core.LEGACY_CHORD_SIGMA_MM and not row.sigma_confirmed:
        layout.label(text='Old 2 mm default: enter σ again to confirm', icon='ERROR')


def draw_donor_distances(layout, scene):
    settings = scene.gnm_craniometry
    box = layout.box()
    box.label(text='Distance constraints without tissue markers')
    box.operator('gnm.craniometry', text='Add distance from selected measurement').action = 'ADD_DISTANCE'
    if not scene.gnm_donor_distances:
        return
    box.template_list('GNM_UL_donor_distances', '', scene, 'gnm_donor_distances', settings, 'active_distance', rows=3)
    control = scene.gnm_donor_distances[settings.active_distance]
    box.prop(control, 'enabled')
    for side in ('a', 'b'):
        box.prop_search(control, 'point_'+side, scene, 'gnm_cranial_points')
        row = box.row(align=True)
        row.prop(control, 'vertex_'+side)
        row.operator('gnm.pick_distance_vertex', text='Pick on donor').endpoint = 'vertex_'+side
    box.prop(control, 'offset_mm')
    box.prop(control, 'sigma_mm')
    draw_sigma_note(box, control)
    points = [scene.gnm_cranial_points.get(code) for code in (control.point_a, control.point_b)]
    if all(p and _xyz(scene, p) is not None for p in points):
        length = float(np.linalg.norm(np.array(_xyz(scene, points[0])) - _xyz(scene, points[1])))
        tr = bpy.app.translations.pgettext_iface
        box.label(text=f"{tr('Bone')} {length:.2f} mm   ·   {tr('Donor target')} {length + control.offset_mm:.2f} mm")
    box.operator('gnm.craniometry', text='Remove distance').action = 'REMOVE_DISTANCE'


class GNM_PT_craniometry(Panel):
    bl_parent_id = workflow.panel_id('craniometry')
    bl_label = 'Cranial Measurements (Table 3)'
    bl_idname = 'GNM_PT_craniometry'
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'GNM Markers'

    @classmethod
    def poll(cls, context):
        return workflow.at_step(context, 'craniometry')

    def draw(self, context):
        scene, layout = context.scene, self.layout
        settings = scene.gnm_craniometry
        layout.operator('gnm.craniometry', text='Add 22 Bone References / 14 Measurements').action = 'INIT'
        layout.operator('gnm.craniometry', text=f'Add Extended Bone References (+{len(EXTENDED_POINTS) - len(core.POINTS)})'
                        ).action = 'INIT_EXTENDED'
        layout.operator('gnm.craniometry', text=f'Add Feature Bone References ({len(core.ALL_POINTS)} total)'
                        ).action = 'INIT_FEATURES'
        if scene.gnm_cranial_points:
            layout.operator('gnm.craniometry', text='Add missing counterpart markers').action = 'SYNC'
        if not _api._is_mm_scene(scene):
            layout.label(text='Set Metric scale 0.001 to measure in mm', icon='ERROR')
            return
        if not scene.gnm_cranial_points:
            return
        row = layout.row(align=True)
        row.prop(settings, 'new_point')
        row.operator('gnm.craniometry', text='Add case point').action = 'ADD_POINT'
        layout.template_list('GNM_UL_cranial_points', '', scene, 'gnm_cranial_points', settings, 'active_point', rows=5)
        point = selected_point(scene)
        hint = core.ALL_POINTS.get(point.code, ('', 'Case-specific bone point'))[1]
        for line in textwrap.wrap(hint, width=48):
            layout.label(text=line)
        entry = core.REFERENCE_EXTENSIONS.get(point.code)
        if entry is not None:
            layout.label(text='Definition requires expert review')
            layout.prop(point, 'definition_text')
            layout.prop(point, 'definition_source')
            if entry['existing_marker']:
                layout.label(text='Existing marker: '+entry['existing_marker'])
            else:
                layout.label(text='! No GNM mapping or tissue depth configured')
        if point.code not in core.BONE_EQUIVALENTS:
            layout.prop(point, 'case_marker')
        equivalent = counterpart(point)
        if equivalent:
            layout.label(text=bpy.app.translations.pgettext_iface('Step 4 bone marker')+' · '+equivalent)
            item = _api._marker_item(scene, equivalent)
            if point.bone_empty and point.source_id and (not item or not item.bone_empty or
                    (point.bone_empty.matrix_world.translation - item.bone_empty.matrix_world.translation).length > 1e-4
                    or point.source_id != item.bone_empty.get('gnm_bone_source_id')):
                layout.operator('gnm.craniometry', text='Apply this position to step 4').action = 'COPY_MARKER'
        row = layout.row(align=True)
        row.operator('gnm.place_cranial_point')
        row.operator('gnm.craniometry', text='Link Selected Marker').action = 'LINK'
        layout.prop(point, 'bone_status')
        layout.prop(point, 'notes')
        row = layout.row(align=True)
        row.operator('gnm.craniometry', text='Confirm Definition / Position').action = 'REVIEW'
        row.operator('gnm.craniometry', text='Clear').action = 'CLEAR'
        if entry is None:
            layout.prop(settings, 'show_new_skin')
        if entry is None and settings.show_new_skin:
            box = layout.box()
            box.prop(point, 'skin_vertex'); box.prop(point, 'skin_depth_mm'); box.prop(point, 'tissue_source')
            box.operator('gnm.craniometry', text='Create Skin Marker (Excluded Until Reviewed)').action = 'SKIN'
        layout.separator()
        layout.template_list('GNM_UL_cranial_measurements', '', scene, 'gnm_cranial_bindings', settings, 'active_measurement', rows=7)
        if scene.gnm_cranial_bindings:
            binding = scene.gnm_cranial_bindings[min(settings.active_measurement, len(scene.gnm_cranial_bindings)-1)]
            spec = core.BY_KEY[binding.measurement]
            for line in textwrap.wrap(spec.name, width=48):
                layout.label(text=line)
            layout.operator('gnm.craniometry', text='Show / Hide Selected Chord').action = 'SEGMENT'
            draw_donor_distances(layout, scene)
            if spec.skin_control_allowed:
                layout.prop(binding, 'enabled')
                if binding.enabled:
                    box = layout.box()
                    box.label(text='Skin target requires documented correspondence')
                    box.prop_search(binding, 'marker_a', scene, 'gnm_markers', text=spec.a+' skin marker')
                    box.prop_search(binding, 'marker_b', scene, 'gnm_markers', text=spec.b+' skin marker')
                    box.prop(binding, 'target_mode')
                    if binding.target_mode == 'reviewed_prediction':
                        box.prop(binding, 'target_mm')
                    else:
                        box.label(text='Refused by the fit: it counts the markers twice', icon='ERROR')
                    box.prop(binding, 'sigma_mm'); box.prop(binding, 'influence')
                    draw_sigma_note(box, binding)
                    box.prop(binding, 'method'); box.prop(binding, 'mapping_reviewed')
                    draw_endpoint_review(box, scene, binding)
            else:
                layout.label(text='Statistical marker-pair control unavailable')
        layout.label(text='Fit uses observed, reviewed endpoints only')
        for line in textwrap.wrap(settings.status, width=48):
            layout.label(text=line)
        for line in textwrap.wrap(settings.last_fit, width=48):
            layout.label(text=line)
        layout.prop(settings, 'export_path'); layout.prop(settings, 'overwrite')
        layout.operator('gnm.craniometry', text='Export Measurements JSON').action = 'EXPORT'


def rule_status():
    """The eye rule's state from engine.readiness: verified, or why the fit refuses it."""
    row = _rules['readiness']
    if row is None:
        return f"Rule: {_rules['error']}"
    verification = row['verification']
    reasons = [reason for ok, reason in (
        (row['execution_status'] == 'available', f"execution {row['execution_status']}"),
        (verification['source']['status'] == 'verified', 'source not verified'),
        (verification['implementation']['status'] == 'tested', 'implementation not tested')) if not ok]
    return ('Rule: source verified, implementation tested' if not reasons
            else 'Rule refused for the fit: ' + '; '.join(reasons))


def eye_status(rows, markers=()):
    """One line per eye of a preview result, then the construction's anomaly notes.

    An eye in the fit shows its residual, split on superoinferior / mediolateral / anteroposterior
    when the row carries `residual_axes_mm` (as the CLI report), and its z; an eye out of the fit
    shows why. The notes (an orbit outside the article sample, an unreviewed or old age) follow
    once each; the fixed sagittal-orientation interpretation is left to the report.
    """
    fitted = {marker['label']: marker for marker in markers}
    lines, notes = [], []
    for row in rows:
        side = 'Left' if row['side'] == 'L' else 'Right'
        marker = fitted.get(row['label'])
        if row['status'] != 'in_fit':
            lines.append(f"{side} eye: not in the fit ({row['reason']})")
        elif marker is None:
            lines.append(f'{side} eye: observation ready; no fit result')
        else:
            axes = row.get('residual_axes_mm')
            split = ('' if not axes else ' (SI {superoinferior:+.2f}, ML {mediolateral:+.2f}, '
                     'AP {anteroposterior:+.2f})'.format(**axes))
            lines.append(f"{side} eye: in the fit, residual {marker['residual_mm']:.2f} mm{split}, "
                         f"z {marker['z']:.2f}" + (', flagged (C1)' if marker['flagged'] else ''))
        for note in row.get('notes', ()):
            if note != SAGITTAL_NOTE and note not in notes:
                notes.append(note)
    return '\n'.join(lines + [f'Note: {note}' for note in notes])


class GNM_PT_eyes(Panel):
    bl_parent_id = 'GNM_PT_craniometry'
    bl_label = "Eyes (Guyomarc'h 2012)"
    bl_idname = 'GNM_PT_eyes'
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'GNM Markers'

    @classmethod
    def poll(cls, context):
        return GNM_PT_craniometry.poll(context)

    def draw(self, context):
        """RNA fields, the cached rule readiness and the last preview result; no geometry or file read."""
        scene, layout = context.scene, self.layout
        settings = scene.gnm_eyes
        layout.prop(settings, 'in_fit')
        layout.prop(settings, 'sigma_ap_mm')
        layout.prop(settings, 'sigma_frontal_mm')
        layout.label(text=PUBLISHED_SEE_TEXT)
        for line in textwrap.wrap(rule_status(), width=48):
            layout.label(text=line)
        lines = [_api._core_module('blender_tissue').eye_age_text(scene)]
        for line in lines + (scene.gnm_live.eye_status.splitlines() or ['Eyes: no preview result yet']):
            for part in textwrap.wrap(line, width=48):
                layout.label(text=part)


CLASSES = (GNMCranialPoint, GNMCranialBinding, GNMDonorDistance, GNMCranialSettings, GNMEyeSettings,
           GNM_OT_craniometry, GNM_UL_donor_distances, GNM_OT_pick_distance_vertex,
           GNM_OT_place_cranial_point, GNM_UL_cranial_points, GNM_UL_cranial_measurements, GNM_PT_craniometry,
           GNM_PT_eyes)


def _load_rules():
    """Read the bundled registry once; a malformed registry is shown in the panel, not raised here."""
    try:
        registry = load_registry()
        _rules.update(registry=registry, readiness=readiness(registry, EYE_RULE_ID)['rules'][0], error=None,
                      sources=source_labels(registry))
    except (OSError, ValueError) as exc:
        _rules.update(registry=None, readiness=None, error=f'rule registry unavailable: {exc}', sources={})


def register(addon):
    global _api
    _api = addon
    _load_rules()
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.gnm_cranial_points = CollectionProperty(type=GNMCranialPoint)
    bpy.types.Scene.gnm_donor_distances = CollectionProperty(type=GNMDonorDistance)
    bpy.types.Scene.gnm_cranial_bindings = CollectionProperty(type=GNMCranialBinding)
    bpy.types.Scene.gnm_craniometry = PointerProperty(type=GNMCranialSettings)
    bpy.types.Scene.gnm_eyes = PointerProperty(type=GNMEyeSettings)


def unregister():
    clear_segment()
    for name in ('gnm_eyes', 'gnm_craniometry', 'gnm_donor_distances', 'gnm_cranial_bindings', 'gnm_cranial_points'):
        delattr(bpy.types.Scene, name)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    _rules.update(registry=None, readiness=None, error='Rule registry not loaded', sources={})
