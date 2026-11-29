"""Blender side of "skin follows skull" (spec 5.1, 5.7): case settings, panel, bone mesh, snapshot.

The case document block comes from the panel; the bone mesh is the canonical (export_obj-rounded)
mesh of every enabled registered bone source at the current manifest, so the CLI reading the
exported observed_bones.obj gets the same bits (C6). The live preview runs step 1; Finalize runs
steps 1-3 through cranio.finalize.
"""
import textwrap

import bpy
from bpy.props import BoolProperty, FloatProperty, PointerProperty, StringProperty
from bpy.types import Panel, PropertyGroup
import numpy as np

from . import workflow

_api = None
# The last canonical bone mesh, keyed by the manifest rows it was built from, so the live preview
# reuses one BoneMesh object (and its cached closest-point index) while the bones do not change.
_BONE_CACHE = {}
_TABLE_CACHE = {}       # (path, size, mtime) -> background block; read once, never from a panel draw
NEEDS_RADIUS = 'Enter the field radius R (mm), or turn Skin follows skull off'


def _changed(self, context):
    if context is not None and context.scene is not None:
        _api._request_refit(context.scene)


class GNMSkullFollowSettings(PropertyGroup):
    enabled: BoolProperty(name='Skin follows skull', default=False, update=_changed,
        description='Field observations from the case markers, a sigma-smoothed out-of-model correction and a '
                    'final no-skin-in-bone projection (Finalize); the live preview runs the field step only')
    radius_mm: FloatProperty(name='Field radius R (mm)', default=0.0, min=0.0, update=_changed,
        description='A marker feeds the tissue depth field within R of its bone point; 0 = not entered, no default')
    background_path: StringProperty(name='Background tissue table', subtype='FILE_PATH', update=_changed,
        description='Optional tissue table (sex and BMI class) whose depths form a population surface (radius 2 R) '
                    'that continues the field between and beyond the case markers; near a case marker the case '
                    'alone sets the depth. Empty = case markers only')
    status: StringProperty(default='', options={'SKIP_SAVE'})
    report: StringProperty(default='', options={'SKIP_SAVE'})


def enabled(scene):
    settings = getattr(scene, 'gnm_skull_follow', None)
    return settings is not None and settings.enabled


def block(scene):
    """The case document block, or None: written only while on and with R entered, so the
    document (and its SHA-256) of a case that never used the feature stays the same."""
    if not enabled(scene) or scene.gnm_skull_follow.radius_mm <= 0:
        return None
    from .skull_follow.settings import validate_block
    out = {'enabled': True, 'radius_mm': float(scene.gnm_skull_follow.radius_mm)}
    background = background_block(scene)
    if background is not None:
        out['background'] = background
    return validate_block(out)


def background_block(scene):
    """The skull_follow.background block of the chosen tissue table, or None when no table is set.
    The table is read once per file version (path, size, modification time)."""
    path = scene.gnm_skull_follow.background_path.strip()
    if not path:
        return None
    from pathlib import Path
    file = Path(bpy.path.abspath(path))
    if not file.is_file():
        raise ValueError(f'Background tissue table not found: {file}')
    stat = file.stat()
    key = (str(file), stat.st_size, stat.st_mtime_ns)
    if key not in _TABLE_CACHE:
        from .skull_follow.background import background_block as build
        from . import tissue
        raw = file.read_bytes()
        document = tissue.import_csv(file) if file.suffix.lower() == '.csv' else tissue.parse_table(raw).document
        _TABLE_CACHE.clear()
        _TABLE_CACHE[key] = build(document, raw)
    return _TABLE_CACHE[key]


def require_ready(scene):
    """Raise when the feature is on but cannot run: R not entered or bone normals unreviewed."""
    if not enabled(scene):
        return
    if scene.gnm_skull_follow.radius_mm <= 0:
        raise ValueError(NEEDS_RADIUS)
    rows = _api._bone_sources(scene)
    if not rows:
        raise ValueError('Skin follows skull needs registered, enabled bone sources')
    if any(not row.normals_reviewed for row in rows):
        raise ValueError('Skin follows skull: review the exterior normals of every enabled bone source')


def bone_geometry(scene, depsgraph):
    """(vertices, triangles) of every enabled registered bone source, world mm, in registry order."""
    require_ready(scene)
    sources = _api._core_module('blender_sources')
    vertices, faces, offset = [], [], 0
    for row in _api._bone_sources(scene):
        points, triangles, _, _ = sources.source_geometry(row.source_object, depsgraph, row.flip_normals)
        vertices.append(np.asarray(points, dtype=np.float64))
        faces.append(np.asarray(triangles, dtype=np.int64) + offset)
        offset += len(points)
    return np.concatenate(vertices), np.concatenate(faces)


def bone_mesh(scene, depsgraph, manifest):
    """The canonical BoneMesh, reused while the manifest digests (and flips) are unchanged."""
    from .skull_follow.mesh import canonical_bone_mesh
    key = (scene.as_pointer(),) + tuple((row['id'], row['geometry_sha256'], row['explicit_normal_flip'])
                                        for row in manifest)
    entry = _BONE_CACHE.get('last')
    if entry is not None and entry[0] == key:
        return entry[1]
    vertices, triangles = bone_geometry(scene, depsgraph)
    mesh = canonical_bone_mesh(vertices, triangles)
    _BONE_CACHE['last'] = (key, mesh)
    return mesh


def export_bones(scene, path, depsgraph):
    """observed_bones.obj for the offline CLI: the same sources and rounding as bone_mesh."""
    vertices, triangles = bone_geometry(scene, depsgraph)
    _api._core_module('export').export_obj(path, vertices, triangles)


def snapshot_entry(scene, document):
    """The snapshot key `skull_follow` (cranio.preview.fit_snapshot), or None while off.

    The records hold what the CSV export writes for each included fit marker (Python floats,
    written with repr and read back exactly): bone status, entered depth and bone point.
    """
    if not enabled(scene):
        return None
    require_ready(scene)
    if document is None or document.get('skull_follow') is None:
        raise ValueError(NEEDS_RADIUS)
    records, bones = {}, {}
    for item, _vertex in _api._included_fit_markers(scene):
        bone = item.bone_empty.matrix_world.translation
        xyz = [bone.x, bone.y, bone.z]
        records[item.label] = dict(use_for_fit=True, bone_status=item.bone_status,
                                   tissue_depth_mm=item.tissue_depth_mm, bone_xyz_mm=xyz)
        bones[item.label] = xyz
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return dict(bone=bone_mesh(scene, depsgraph, document['bone_sources']),
                radius_mm=float(document['skull_follow']['radius_mm']), records=records, bone_positions=bones,
                background=document['skull_follow'].get('background'))


def live_status(report):
    rows = report['field_rows']
    return (f"Live step 1: {report['field_marker_count']} field markers, {rows['normal']} field rows "
            f"(sample {report['field_sample']}); Finalize runs the correction and the projection")


def final_status(report):
    step2, step3, oom = report['step2'], report['step3'], report['out_of_model']
    lines = [f"C2 {step3['c2_before']} -> {step3['c2_after']} skin vertices inside the bone",
             f"Correction: {step2['reason']}; out-of-model max {oom['max_mm']:.1f} mm, mean {oom['mean_mm']:.1f} mm",
             f"{oom['percent_skin_moved']:.0f}% of skin moved; {len(step3['conflicts'])} marker conflicts"]
    flagged = [row['label'] for row in report['c1_after'] if row['flagged']]
    if flagged:
        lines.append('C1 after correction: ' + ', '.join(flagged))
    return '\n'.join(lines)


class GNM_PT_skull_follow(Panel):
    bl_parent_id = workflow.panel_id('gnm_fit')
    bl_label = 'Skin follows skull'
    bl_idname = 'GNM_PT_skull_follow'
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'GNM Markers'

    @classmethod
    def poll(cls, context):
        return workflow.at_step(context, 'gnm_fit')

    def draw(self, context):
        """RNA fields and the last results only; no geometry or file read."""
        settings, layout = context.scene.gnm_skull_follow, self.layout
        layout.prop(settings, 'enabled')
        row = layout.row()
        row.enabled = settings.enabled
        row.prop(settings, 'radius_mm')
        row = layout.row()
        row.enabled = settings.enabled
        row.prop(settings, 'background_path')
        cached = next(iter(_TABLE_CACHE.values()), None)
        if settings.enabled and settings.background_path.strip() and cached is not None:
            layout.label(text=f"Table {cached['table_id']}: {len(cached['rows'])} marker depths")
        if settings.enabled and settings.radius_mm <= 0:
            layout.label(text=NEEDS_RADIUS, icon='ERROR')
        text = ('Depth field from this case\'s markers (observed bone, entered depth, face zones), continued by '
                'the background table where set. Unzoned skin (vault, nape) only keeps out of the bone.')
        for part in textwrap.wrap(text, width=48):
            layout.label(text=part)
        for line in (settings.status.splitlines() + settings.report.splitlines()):
            for part in textwrap.wrap(line, width=48):
                layout.label(text=part)


CLASSES = (GNMSkullFollowSettings, GNM_PT_skull_follow)


def register(addon):
    global _api
    _api = addon
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.gnm_skull_follow = PointerProperty(type=GNMSkullFollowSettings)


def unregister():
    _BONE_CACHE.clear()
    _TABLE_CACHE.clear()
    if hasattr(bpy.types.Scene, 'gnm_skull_follow'):
        del bpy.types.Scene.gnm_skull_follow
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
