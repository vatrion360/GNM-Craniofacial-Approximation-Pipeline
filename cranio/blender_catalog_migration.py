"""Open-time migration of scenes saved before the unified landmark catalog.

Called for every scene by the add-on's load_post handler. Marker labels, and the
scene keys that refer to them, become catalog IDs; a review that was valid before
the rename stays valid (spec 5.6). Depths filled automatically by older versions
stay visible but unconfirmed until the user confirms them (B1, spec 5.4c). No
value is deleted. Running it again changes nothing and returns only zeros.
"""
import json

import bpy

from . import blender_workflow as adapter, workflow
from .backend.gnm_backend import OFFICIAL_V3_SHA256
from .catalog import REVISION, canonical_label, placeholder_source
from .mapping import correspondence_key

# Scenes written by catalog-aware code carry this stamp. Only an unstamped scene can
# hold depths and sources that older versions filled in automatically.
STAMP = 'gnm_landmark_catalog'
# Values a never-written marker property had in the versions before the catalog.
LEGACY_DEFAULT_DEPTH_MM = 5.0
LEGACY_DEFAULT_SOURCE = 'legacy-unvalidated'
_MARKER_OBJECTS = (('bone_empty', 'GNM_OS_'), ('target_empty', 'GNM_PIELE_'), ('peg_object', 'GNM_BAT_'))
# Exceptions that mean "the stored review state cannot be read", never a reason to stop opening a file.
_UNREADABLE = (ValueError, TypeError, KeyError, AttributeError, IndexError, RuntimeError, ReferenceError)


def mark_current(scene):
    """Record that this scene is written by catalog-aware code (no automatic legacy depths)."""
    if scene.get(STAMP) != REVISION:
        scene[STAMP] = REVISION


def ensure_current(scene):
    """Before this version writes into a scene: migrate it if it was never migrated.

    Stamping alone would silence the legacy steps of an old scene for good, for
    example one appended from another file or open before the add-on was enabled.
    """
    if STAMP in scene:
        return None
    try:
        return migrate_scene(scene)
    except Exception as exc:  # reported by the calling operator; the scene was rolled back
        raise ValueError(f'Scene {scene.name!r} could not be brought to the landmark catalog: {exc}') from exc


class _Journal:
    """Every write of steps 2 to 4, so a failure puts the scene back exactly as saved."""

    def __init__(self):
        self._entries = []

    def set(self, owner, name, value):
        self._entries.append((owner, name, getattr(owner, name)))
        setattr(owner, name, value)

    def undo(self):
        """Restore every entry, newest first; one that fails does not stop the others.

        Returns the failures. The caller re-raises the error that started the rollback.
        """
        failures = []
        for owner, name, value in reversed(self._entries):
            try:
                setattr(owner, name, value)
            except Exception as exc:  # keep restoring the rest
                failures.append(f'could not restore {name!r}: {type(exc).__name__}: {exc}')
                print(f'GNM catalog migration: {failures[-1]}')
        self._entries.clear()
        return failures


class _DryRun:
    """A journal that records nothing: counts what step 3 would rename."""

    def set(self, owner, name, value):
        pass


def migrate_scene(scene) -> dict:
    """Bring one scene to catalog IDs and apply B1; idempotent (a second run returns zeros).

    Retryable: a failure in steps 2 to 4 restores every label, key and digest, and the
    scene stays unstamped, so the next run (or the next open) starts again from step 1.
    Steps 5 and 6 only complete what an earlier run left; they are safe to repeat.
    A stamped scene with nothing to rename skips steps 1 to 5 and their snapshots.
    """
    counts = dict(renamed=0, auto_entered=0, legacy_unconfirmed=0, digests_rewritten=0, tissue_table_reset=0)
    legacy = STAMP not in scene
    if not legacy and not _needs_rename(scene):
        counts['tissue_table_reset'] = _reset_tissue_table(scene)  # 6
        return counts
    before = _review_state(scene)                                   # 1
    journal = _Journal()
    try:
        kept, objects = _rename_markers(scene, counts, journal)     # 2

        def rename(label):
            return label if label in kept else canonical_label(label)
        counts['renamed'] += _rename_stores(scene, rename, objects, journal)  # 3
        counts['digests_rewritten'] = _rewrite_digests(scene, before, rename, journal)  # 4
    except BaseException as exc:
        # The original error is raised again; entries the rollback could not restore are noted on it.
        failures = journal.undo()
        if failures and hasattr(exc, 'add_note'):
            for failure in failures:
                exc.add_note('Rollback ' + failure)
        raise
    if legacy:                                                      # 5 (B1)
        _restore_legacy_defaults(scene)
        for item in scene.gnm_markers:
            if not item.is_placed or item.is_property_set('wf_depth'):
                continue
            if adapter.legacy_depth(item) is not None:
                counts['legacy_unconfirmed'] += 1
            elif not placeholder_source(item.tissue_source):
                adapter.set_entered_depth(item, item.tissue_depth_mm)
                counts['auto_entered'] += 1
            # No source ('' or 'unspecified', as older code wrote placeholders) is never entered
            # here: 0.0 mm stays "not entered"; a value above 0 is already unconfirmed legacy.
    counts['tissue_table_reset'] = _reset_tissue_table(scene)      # 6
    mark_current(scene)
    return counts


def _needs_rename(scene):
    """Whether steps 2 to 4 would change anything, found without a snapshot (M2)."""
    labels = {item.label for item in scene.gnm_markers}
    if any(canonical_label(label) != label and canonical_label(label) not in labels for label in labels):
        return True
    # Every old label left has its catalog ID beside it: step 2 keeps it unchanged.
    kept = {label for label in labels if canonical_label(label) != label}

    def rename(label):
        return label if label in kept else canonical_label(label)
    return bool(_rename_stores(scene, rename, {}, _DryRun()))


def _state(scene, method=None):
    """The workflow state exactly as diagnose() records it.

    Placement hashes are recomputed: load_post has just emptied their cache, so a plain
    snapshot would read every placement as 'Checking placement source'. A scene that is
    not the active one is evaluated in its own depsgraph. The depsgraph is evaluated
    first: load_post runs before Blender first evaluates the opened file, when object
    matrices are not yet current (they read the origin), so the known length and the
    bone-source matrices would differ from the ones the saved diagnostic recorded.
    method: the kind of state (blender_workflow.snapshot); None detects a signed donor case.
    """
    if bpy.context.scene == scene:
        bpy.context.evaluated_depsgraph_get()
        return adapter.snapshot(scene, verify_placements=True, method=method)
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        bpy.context.evaluated_depsgraph_get()
        return adapter.snapshot(scene, verify_placements=True, method=method)


def _review_state(scene):
    """Step 1: which stored digests were valid for the scene as it was saved, and for which kind of state.

    A signed donor case is current for its donor state; after the rename it no longer matches
    its old digest, so step 4 rebuilds that same kind of state (a solver state would move the case).
    """
    w = scene.workflow
    if not w.diagnostic:
        return None
    try:
        diag = json.loads(w.diagnostic)
        state = _state(scene)
        current = isinstance(diag, dict) and diag.get('inputs') == workflow.input_digest(state)
        if not current:
            return None
        signed = workflow.digest(diag)
        return dict(diag=diag, method=state['method'], accepted=w.accepted_report == signed,
                    exported=w.export_key == signed,
                    reviewer=w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement]))
    except _UNREADABLE:
        return None


def _rename_markers(scene, counts, journal):
    """Step 2: labels, correspondence receipts and marker object names.

    Returns the old labels left unchanged and the object renames {old name: new name}.
    """
    addon = adapter.addon
    labels = {item.label for item in scene.gnm_markers}
    case = scene.gnm_settings.case_id[:12]
    kept, objects = set(), {}
    for item in scene.gnm_markers:
        old = item.label
        new = canonical_label(old)
        if new == old:
            continue
        if new in labels:
            # Both spellings in one scene: renaming would merge two rows; keep this one as is.
            kept.add(old)
            print(f'GNM catalog migration: {scene.name!r} has {old!r} and {new!r}; {old!r} left unchanged')
            continue
        vertex = addon._resolve_vertex(item)
        receipt_ok = bool(item.mapping_receipt) and item.mapping_receipt == correspondence_key(
            old, vertex, OFFICIAL_V3_SHA256)
        if receipt_ok:
            journal.set(item, 'mapping_receipt', correspondence_key(new, vertex, OFFICIAL_V3_SHA256))
        journal.set(item, 'label', new)
        journal.set(item, 'name', new)
        labels.discard(old)
        labels.add(new)
        for attr, prefix in _MARKER_OBJECTS:
            _rename_object(getattr(item, attr), prefix + old, prefix + new, objects, journal)
        if case:
            suffix = '_' + case
            for obj in list(scene.objects):
                _rename_object(obj, addon.GNM_GHOST_PREFIX + old + suffix,
                               addon.GNM_GHOST_PREFIX + new + suffix, objects, journal)
        counts['renamed'] += 1
    return kept, objects


def _rename_object(obj, old_name, new_name, objects, journal):
    if obj is None:
        return
    name = obj.name
    if name == old_name or name.startswith(old_name + '.'):
        journal.set(obj, 'name', new_name + name[len(old_name):])
        objects[name] = obj.name


def _rename_stores(scene, rename, objects, journal):
    """Step 3: every other scene value keyed by, or holding, a marker label."""
    count = 0
    # The case's saved reviewed vertex map (_case_vertices).
    w = scene.workflow
    stored = _loads(w.verified_vertices)
    if isinstance(stored, dict):
        moved = {rename(k): v for k, v in stored.items()}
        if len(moved) == len(stored) and moved != stored:
            journal.set(w, 'verified_vertices', json.dumps(moved, sort_keys=True))
            count += sum(rename(k) != k for k in stored)
    # Craniometry: step 4 links and skin-distance endpoints. case_marker is an enum
    # stored by position; the old order is a prefix of the catalog order.
    for point in getattr(scene, 'gnm_cranial_points', ()):
        for name in ('linked_marker', 'copied_marker'):
            count += _rename_attr(point, name, rename, journal)
    for binding in getattr(scene, 'gnm_cranial_bindings', ()):
        for name in ('marker_a', 'marker_b'):
            count += _rename_attr(binding, name, rename, journal)
    # Proposal review queue rows (the frozen proposal text is resolved when read).
    queue = getattr(scene, 'gnm_proposal_queue', None)
    for row in queue.rows if queue is not None else ():
        count += _rename_attr(row, 'label', rename, journal)
    count += _rename_json(scene, 'gnm_repeat_state', lambda state: _repeat(state, rename),
                          dict(allow_nan=False, sort_keys=True), journal)
    for name in ('gnm_guide_preview', 'gnm_guide_active'):
        count += _rename_json(scene, name, lambda spec: _guide(spec, rename),
                              dict(sort_keys=True, allow_nan=False), journal)
    # A recorded mandibular pose names the marker objects it moved.
    articulation = getattr(scene, 'gnm_articulation', None)
    if articulation is not None and objects:
        style = dict(sort_keys=True, ensure_ascii=False, allow_nan=False)
        count += _rename_json(articulation, 'history', lambda events: _pose_history(events, objects), style, journal)
        count += _rename_json(articulation, 'record', lambda record: _pose_record(record, objects), style, journal)
    return count


def _loads(text):
    try:
        return json.loads(text) if text else None
    except ValueError:
        return None


def _rename_attr(owner, name, rename, journal):
    value = getattr(owner, name)
    if value and rename(value) != value:
        journal.set(owner, name, rename(value))
        return 1
    return 0


def _rename_json(owner, name, transform, style, journal):
    """Rewrite one JSON string property through transform(document) -> (document, changes)."""
    if not hasattr(owner, name):
        return 0
    document = _loads(getattr(owner, name))
    if document is None:
        return 0
    try:
        document, changes = transform(document)
    except _UNREADABLE:
        return 0
    if changes:
        journal.set(owner, name, json.dumps(document, **style))
    return changes


def _rekey(mapping, rename):
    moved = {rename(k): v for k, v in mapping.items()}
    if len(moved) != len(mapping):
        return mapping, 0
    return moved, sum(rename(k) != k for k in mapping)


def _repeat(state, rename):
    changes = 0
    for key in ('A', 'B'):
        session = state.get(key)
        if not isinstance(session, dict):
            continue
        labels = session.get('labels')
        if isinstance(labels, list):
            session['labels'] = [rename(label) for label in labels]
            changes += sum(rename(label) != label for label in labels)
        if isinstance(session.get('points'), dict):
            session['points'], moved = _rekey(session['points'], rename)
            changes += moved
    return state, changes


def _guide(spec, rename):
    custom = spec.get('custom')
    if not isinstance(custom, dict):
        return spec, 0
    changes = 0
    if isinstance(custom.get('exclude'), list):
        exclude = custom['exclude']
        custom['exclude'] = [rename(label) for label in exclude]
        changes += sum(rename(label) != label for label in exclude)
    if isinstance(custom.get('weights'), dict):
        custom['weights'], moved = _rekey(custom['weights'], rename)
        changes += moved
    return spec, changes


def _pose_history(events, objects):
    changes = 0
    for event in events:
        for key in ('before', 'after'):
            event[key], moved = _rekey(event[key], lambda name: objects.get(name, name))
            changes += moved
        for review in event.get('reviews', []):
            changes += _pose_record(review, objects)[1]
    return events, changes


def _pose_record(record, objects):
    if not isinstance(record, dict) or not isinstance(record.get('current_signature'), dict):
        return record, 0
    record['current_signature'], moved = _rekey(record['current_signature'], lambda name: objects.get(name, name))
    return record, moved


def _rewrite_digests(scene, before, rename, journal):
    """Step 4: a diagnostic current before the rename stays current, with its signatures."""
    if before is None:
        return 0
    diag = before['diag']
    new = dict(diag)
    if isinstance(diag.get('findings'), list):
        new['findings'] = [dict(f, label=rename(f['label'])) if isinstance(f, dict) and f.get('label') else f
                           for f in diag['findings']]
    for key in ('markers', 'protected_markers'):
        if isinstance(diag.get(key), dict):
            new[key] = _rekey(diag[key], rename)[0]
    if isinstance(diag.get('pairs'), dict):
        new['pairs'] = {rename(label): (dict(pair, partner=rename(pair['partner']))
                                        if isinstance(pair, dict) and isinstance(pair.get('partner'), str) else pair)
                        for label, pair in diag['pairs'].items()}
    try:
        new['inputs'] = workflow.input_digest(_state(scene, before['method']))
    except _UNREADABLE:
        return 0
    if new == diag:
        return 0
    w = scene.workflow
    journal.set(w, 'diagnostic', json.dumps(new, sort_keys=True, allow_nan=False))
    signed, count = workflow.digest(new), 1
    if before['accepted']:
        journal.set(w, 'accepted_report', signed)
        count += 1
    if before['reviewer']:
        journal.set(w, 'reviewed_inputs', workflow.digest([w.reviewer, new, w.acknowledgement]))
        count += 1
    if before['exported']:
        journal.set(w, 'export_key', signed)
        count += 1
    return count


def _restore_legacy_defaults(scene):
    """Before B1: a never-written depth or source of a placed marker held the old default.

    A never-written depth was the automatic 5.0 mm default: it stays an unconfirmed
    legacy value whatever source was typed (legacy_default_depth), and is never
    entered automatically. A never-written source was 'legacy-unvalidated'. No source
    ('' or 'unspecified') with a depth above 0 is unconfirmed legacy too (final review
    C1: older code wrote such placeholders); with 0.0 mm it stays not entered.
    Written without moving any object: the saved target already sits at that depth.
    The depth is written last, so a run stopped halfway still sees it as never written.
    """
    addon = adapter.addon
    batch, addon._MARKER_DEPTH_BATCH = addon._MARKER_DEPTH_BATCH, True
    try:
        for item in scene.gnm_markers:
            if not item.is_placed or item.is_property_set('wf_depth'):
                continue
            default_depth = not item.is_property_set('tissue_depth_mm')
            if not item.is_property_set('tissue_source'):
                item.tissue_source = LEGACY_DEFAULT_SOURCE
            elif default_depth or (placeholder_source(item.tissue_source) and item.tissue_depth_mm > 0):
                # The user's source is kept; only the depth is marked as unconfirmed legacy.
                item.legacy_default_depth = True
            if default_depth:
                item.tissue_depth_mm = LEGACY_DEFAULT_DEPTH_MM
    finally:
        addon._MARKER_DEPTH_BATCH = batch


def _reset_tissue_table(scene):
    """Step 6: a removed bundled table (former values 1 and 2) opens as 'NONE' (Review focus 4)."""
    settings = scene.gnm_settings
    stored = settings.get('tissue_table')
    valid = {item.value for item in settings.bl_rna.properties['tissue_table'].enum_items}
    if stored is None or stored in valid:
        return 0
    settings.tissue_table = 'NONE'
    return 1
