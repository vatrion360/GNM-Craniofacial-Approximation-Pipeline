"""Source evidence for manual workflow placements. No mesh reads while drawing panels."""
import json

import bpy
import numpy as np

from . import blender_sources
from .blender_marker_normals import receipt, vector3
from .blender_surface_origin import lineage


_hashes = {}


@bpy.app.handlers.persistent
def reset(*_args):
    _hashes.clear()


def bindings(scene):
    candidates = []
    for row in scene.gnm_bone_sources:
        obj = row.source_object
        if row.enabled and obj and scene.objects.get(obj.name) == obj and not blender_sources.generated_surface(obj):
            candidates.append((row.uid, obj, row.flip_normals))
    for row in scene.gnm_restoration_regions:
        obj = row.result_object
        if row.enabled and obj and scene.objects.get(obj.name) == obj and obj.get('gnm_region_patch') == row.uid:
            candidates.append((row.uid, obj, False))
    sources, ambiguous = {}, set()
    for uid, obj, flip in candidates:
        if uid in sources:
            ambiguous.add(uid)
        sources[uid] = (obj, flip)
    return {uid: row for uid, row in sources.items() if uid and uid not in ambiguous}


def invalidate(graph):
    if not _hashes:
        return
    changed = {update.id.original.as_pointer() for update in graph.updates
               if update.is_updated_geometry or update.is_updated_transform}
    for key in list(_hashes):
        if key[1] in changed or key[2] in changed:
            del _hashes[key]


def needed_sources(scene):
    """Source IDs the workflow checks: those of placed markers, of enabled donor distance endpoints
    and, while the eyes are in the fit, of the Guyomarc'h bone points."""
    needed = {m.bone_empty.get('gnm_bone_source_id') for m in scene.gnm_markers if m.is_placed}
    if hasattr(scene, 'gnm_donor_distances'):
        codes = {code for row in scene.gnm_donor_distances if row.enabled for code in (row.point_a, row.point_b)}
        if getattr(scene, 'gnm_eyes', None) is not None and scene.gnm_eyes.in_fit:
            from .constructions.eyes import GUYOMARCH_CODES
            codes.update(GUYOMARCH_CODES)
        needed.update(point.source_id for point in scene.gnm_cranial_points if point.code in codes)
    return needed


def source_hashes(scene, *, refresh=False, force=False):
    needed = needed_sources(scene) if refresh or force else None
    result = {}
    changed = False
    for uid, (obj, flip) in bindings(scene).items():
        if needed is not None and uid not in needed:
            continue
        key = (scene.as_pointer(), obj.as_pointer(), obj.data.as_pointer(), flip)
        if force or (refresh and key not in _hashes):
            previous = _hashes.get(key)
            try:
                _hashes[key] = blender_sources.evaluated_geometry(obj, bpy.context.evaluated_depsgraph_get(), flip)[2]
            except (ValueError, RuntimeError):
                _hashes[key] = ''
            changed |= previous != _hashes[key]
        result[uid] = _hashes.get(key)
    if changed and bpy.context.screen:
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    return result


def placement_issue(item, hashes):
    bone = item.bone_empty
    uid = bone.get('gnm_bone_source_id', '')
    if uid not in hashes:
        return 'Placement source missing or disabled'
    if hashes[uid] is None:
        return 'Checking placement source'
    placed_hash = bone.get('gnm_source_sha256_at_placement', '')
    if not placed_hash:
        return 'Reorient on the recorded bone or place the marker again'
    if hashes[uid] != placed_hash:
        return 'Bone surface changed; place the marker again'
    record = receipt(bone.get('gnm_normal_record', '{}'))
    if (record.get('source_id') != uid or record.get('source_geometry_sha256') != placed_hash
            or vector3(record.get('normal')) is None):
        return 'Reorient on the recorded bone or place the marker again'
    if list(bone.matrix_world.translation) != record.get('point_mm'):
        return 'Marker moved; reorient on the surface or place it again'
    return ''


def translation_sources(scene):
    """Fingerprint only meshes referenced by existing placements or cranial points."""
    needed = {m.bone_empty.get('gnm_bone_source_id') for m in scene.gnm_markers if m.bone_empty}
    needed.update(p.source_id for p in scene.gnm_cranial_points if p.bone_empty)
    result = {}
    for uid, (obj, flip) in bindings(scene).items():
        if uid in needed:
            try:
                _, _, world, matrix, _, local = blender_sources.evaluated_geometry(
                    obj, bpy.context.evaluated_depsgraph_get(), flip, with_local_hash=True)
            except (ValueError, RuntimeError):
                continue
            result[uid] = (world, np.asarray(matrix), local, lineage(obj))
    return result


def translate_receipts(scene, before, transforms, offset, normal_key, reviews):
    """Carry evidence through a verified translation. Stale receipts stay stale."""
    after = translation_sources(scene)
    verified = {}
    for uid in before.keys() & after.keys():
        old_hash, matrix, local, old_lineage = before[uid]
        new_hash, current, new_local, new_lineage = after[uid]
        expected = matrix.copy()
        expected[:3, 3] += offset
        if (local == new_local and np.array_equal(current[:3, :3], matrix[:3, :3])
                and np.allclose(current[:3, 3], expected[:3, 3], atol=1e-5, rtol=0)):
            verified[uid] = (old_hash, new_hash, old_lineage, new_lineage)
    for item in scene.gnm_markers:
        bone = item.bone_empty
        if not item.is_placed or bone not in transforms:
            continue
        uid = bone.get('gnm_bone_source_id', '')
        if uid not in verified:
            continue
        old, new, old_lineage, new_lineage = verified[uid]
        previous = transforms[bone].translation
        current = bone.matrix_world.translation
        if (bone.get('gnm_source_sha256_at_placement') != old
                or (current - (previous + offset)).length > 1e-5):
            continue
        record = receipt(bone.get('gnm_normal_record', ''))
        if (record.get('source_id') != uid or record.get('source_geometry_sha256') != old
                or record.get('point_mm') != list(previous) or vector3(record.get('normal')) is None
                or not isinstance(record.get('case_translations', []), list)):
            continue
        # Only transfer a face-origin receipt which matched before the command.
        origin = None
        if 'gnm_face_origin_at_placement' in bone:
            origin = receipt(bone['gnm_face_origin_at_placement'])
            if (origin.get('source_id') != uid or origin.get('geometry_sha256') != old
                    or origin.get('point_mm') != list(previous) or origin.get('lineage_sha256') != old_lineage):
                continue
            origin.update(geometry_sha256=new, point_mm=list(current), lineage_sha256=new_lineage)
            record['face_origin'] = origin
        record.setdefault('case_translations', []).append(dict(previous_geometry_sha256=old,
            previous_point_mm=list(previous), translation_mm=list(offset), geometry_sha256=new))
        record.update(source_geometry_sha256=new, point_mm=list(current))
        try:
            updated = json.dumps(record, allow_nan=False)
        except (ValueError, TypeError):
            continue
        if origin is not None:
            bone['gnm_face_origin_at_placement'] = json.dumps(origin, sort_keys=True)
        bone['gnm_normal_record'] = updated
        bone['gnm_source_sha256_at_placement'] = new
        for key in ('gnm_manual_anchor', 'gnm_manual_target'):
            if key in bone:
                cached = vector3(bone[key])
                if cached is not None:
                    bone[key] = list(cached + offset)
        if item.label in reviews:
            item.wf_normal_review = normal_key(item)
    for point in scene.gnm_cranial_points:
        obj = point.bone_empty
        if obj not in transforms or point.source_id not in verified:
            continue
        old, new, _, _ = verified[point.source_id]
        if point.source_sha256 == old and (obj.matrix_world.translation - (transforms[obj].translation + offset)).length <= 1e-5:
            point.source_sha256 = new
            if point.definition_reviewed and list(point.review_xyz) == list(transforms[obj].translation):
                point.review_xyz = obj.matrix_world.translation
