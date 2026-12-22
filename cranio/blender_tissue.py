"""Main-thread Blender adapter; uses the same target planner as the offline fit."""
import json
from pathlib import Path
import numpy as np
from .io_csv import MarkerTarget
from .tissue import load_table, parse_table
from .tissue_application import apply_table
from .blender_marker_depths import _apply_changes


def selected_table_path(settings):
    """Only the user's own table files; no table is bundled with the add-on."""
    if settings.tissue_table != 'FILE':
        raise ValueError('Select a tissue table')
    import bpy
    if not settings.tissue_table_path.strip():
        raise ValueError('Select a local tissue table JSON file')
    return Path(bpy.path.abspath(settings.tissue_table_path)).expanduser()


def apply_selected_table(addon, context, source, axis_acknowledged=False, direction_source=None, source_acknowledged=False):
    """Explicit placed-marker replacement, preserving unselected case data and undo.

    Values from the user's table become entered depths (blender_workflow.set_entered_depth).
    """
    if direction_source is not None and not source_acknowledged:
        raise ValueError('Review the source direction manifest and frame explicitly before Apply')
    if direction_source is None and not axis_acknowledged:
        raise ValueError('Accept existing marker axes explicitly; source directions are not enforced')
    selected = [m for m in context.scene.gnm_markers if m.adjust_depth_selected]
    if not selected:
        raise ValueError('Select at least one marker using the depth adjustment checkboxes')
    targets, records, unaxed = [], {}, set()
    source_digests = {}  # Per-transaction only: evaluate each selected surface once.
    for i, item in enumerate(selected):
        if not item.is_placed:
            raise ValueError(f'{item.label}: place bone and skin endpoints first')
        if direction_source is not None and item.bone_empty.get('gnm_source_sha256_at_placement'):
            normals = addon._core_module('blender_marker_normals')
            obj = normals.marker_source(context.scene, item)
            source_row = next((s for s in context.scene.gnm_bone_sources if s.enabled and s.source_object == obj), None)
            flip = source_row.flip_normals if source_row else False
            key = (obj.as_pointer(), bool(flip))
            if key not in source_digests:
                source_digests[key] = addon._core_module('blender_sources').evaluated_geometry(
                    obj, context.evaluated_depsgraph_get(), flip)[2]
            digest = source_digests[key]
            if digest != item.bone_empty['gnm_source_sha256_at_placement']:
                raise ValueError(f'{item.label}: source changed since placement; review/re-place before applying directions')
        bone = np.asarray(item.bone_empty.matrix_world.translation, dtype=float)
        point = np.asarray(item.target_empty.matrix_world.translation, dtype=float)
        planned_point = point
        if direction_source is None and np.linalg.norm(point - bone) < 1e-9:
            # No skin axis yet (no depth entered): the existing axis is the marker's recorded
            # normal, the same fallback the depth transaction uses. The planner sees it as a unit offset.
            normal = np.asarray(item.bone_empty.get('gnm_normal', (0., 0., 0.)), dtype=float)
            if normal.shape != (3,) or not np.isfinite(normal).all() or np.linalg.norm(normal) < 1e-12:
                raise ValueError(f'{item.label}: missing marker direction; re-place it first')
            planned_point = bone + normal / np.linalg.norm(normal)
            unaxed.add(item.label)
        targets.append(MarkerTarget(item.label, i, planned_point, 1.))
        records[item.label] = dict(bone_xyz_mm=bone.tolist(), target_xyz_mm=point.tolist(),
            tissue_depth_mm=float(item.tissue_depth_mm), tissue_source=item.tissue_source,
            bone_source_geometry_sha256=item.bone_empty.get('gnm_source_sha256_at_placement', ''))
    directions = None
    if direction_source is not None:
        from .tissue_directions import load_directions
        directions = load_directions(direction_source)
    metadata = dict(version=3, marker_records=records, acquisition_posture=context.scene.gnm_settings.acquisition_posture)
    metadata.update(scene_age_metadata(context.scene))
    _, _, plan = apply_table(targets, metadata, load_table(source),
                            [m.label for m in selected], 'source' if directions else 'existing', directions)
    by_label = {r['label']: r for r in plan['replacements']}
    for label in unaxed:
        # Audit the real starting point, not the planner's unit offset.
        by_label[label].update(before_target_mm=records[label]['target_xyz_mm'], before_axis_length_mm=0.,
                               axis_from='recorded marker normal; no previous skin axis')
    shared = {k: v for k, v in plan.items() if k != 'replacements'}
    json.dumps(shared, allow_nan=False)
    def audit_for(row, timestamp):
        planned = by_label[row['item'].label]
        return dict(utc=timestamp, method='explicit_tissue_table',
            before_mm=row['old_depth'], after_mm=float(row['item'].tissue_depth_mm),
            previous_tissue_source=row['old_source'], application=shared, replacement=planned), planned['tissue_source']
    return _apply_changes(addon, context, selected, lambda item: by_label[item.label]['after_mm'],
                          audit_for, record_unchanged=True,
                          direction_for=(lambda item: by_label[item.label]['axis_world']) if directions else None)


AGE_RECORD = 'gnm_age_declaration'


def scene_age_metadata(scene):
    """Read optional age metadata on an explicit main-thread action only.

    The scene keeps what was read, with the file it came from, for the live fit
    (declared_age_range); a failed or empty read leaves no declaration.
    """
    path = scene.gnm_settings.age_context_path
    scene.pop(AGE_RECORD, None)
    if not path.strip():
        return {}
    import bpy
    from .age_context import KEY, load_case_age
    absolute = bpy.path.abspath(path)
    metadata = load_case_age(absolute)
    scene[AGE_RECORD] = json.dumps(dict(path=absolute, estimate=metadata[KEY]), allow_nan=False)
    return metadata


def export_age_metadata(scene):
    """The age metadata of the marker CSV: the chosen age file or, without one, the years typed at the
    Case step. These are a fit input of the eye rule alone, so they are written only with the eyes in the fit."""
    from .age_context import KEY
    from .blender_craniometry import eyes_in_fit
    metadata = scene_age_metadata(scene)
    if scene.gnm_settings.age_context_path.strip() or not eyes_in_fit(scene):
        return metadata
    estimate = _declared_estimate(scene)
    return metadata if estimate is None else {KEY: estimate}


def _file_record(scene):
    """What was last read from the age file the scene names now, or None while that file is unread."""
    raw = scene.get(AGE_RECORD)
    if not raw:
        return None
    import bpy
    record = json.loads(raw)
    return record if record.get('path') == bpy.path.abspath(scene.gnm_settings.age_context_path) else None


def _declared_estimate(scene):
    """A chosen age file decides alone, read or not; without one, the years typed at the Case step."""
    if scene.gnm_settings.age_context_path.strip():
        return (_file_record(scene) or {}).get('estimate')
    from .age_context import step_estimate
    case = getattr(scene, 'workflow', None)
    return None if case is None else step_estimate(case.age_range)


def declared_age_range(scene):
    """(lower, upper) years the eye rule uses, or None. Reads no file.

    They come from the age file that Apply, diagnostics or the marker export last read, while the scene
    still names that file; with no file chosen, from the text of the Case step.
    """
    estimate = _declared_estimate(scene)
    bounds = None if estimate is None else estimate.get('range_years')
    return None if bounds is None else tuple(bounds)


def declared_age_reviewed(scene):
    """The `reviewed` flag of the declaration declared_age_range reads, or None. Reads no file."""
    estimate = _declared_estimate(scene)
    if estimate is None or estimate.get('range_years') is None:
        return None
    return estimate.get('reviewed')


def eye_age_text(scene):
    """The age the eye rule uses and where it comes from, or what is missing. Reads no file.

    Translated here, because the panel wraps the text and Blender would look up each line on its own.
    """
    import bpy
    from .age_context import years_text
    tr = bpy.app.translations.pgettext_iface
    age, chosen = declared_age_range(scene), scene.gnm_settings.age_context_path.strip()
    if age is not None:
        return tr('Age for the eyes: {years} years (age file)' if chosen else
                  'Age for the eyes: {years} years (Case step)').format(years=years_text(age))
    if not chosen:
        return tr('Age for the eyes: enter the years at the Case step (30 or 30-35)')
    return tr('Age for the eyes: age file not read; run diagnostics' if _file_record(scene) is None
              else 'Age for the eyes: the age file has no range')


def latest_context_messages(scene):
    """Read the just-applied audit, without file I/O or recomputing a fit."""
    from .blender_marker_depths import history
    from .tissue_context import context_text
    for item in scene.gnm_markers:
        if item.adjust_depth_selected:
            entries = history(item)
            if entries:
                context = entries[-1].get('application', {}).get('context')
                if context:
                    return context['warnings'], context_text(context, compact=True)
    return [], ''
