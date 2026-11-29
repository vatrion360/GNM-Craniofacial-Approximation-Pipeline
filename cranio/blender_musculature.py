"""Blender side of the musculature step (spec 5.1-5.3): register a case muscle set, show its layers,
run the zonal check on the face Finalize would store, and hand the set to the offline CLI.

The muscles are a generic atlas transferred onto this skull: estimated, never observed bone and
never part of the fit. Every panel line and object carries that label.
"""
import json
from pathlib import Path
import shutil
import textwrap

import bpy
from bpy.props import BoolProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup
import numpy as np

from . import workflow

_api = None
LAYER_COLOURS = {'01_Masticatie': (.47, .09, .075), '02_Mimica_profunda': (.62, .15, .12),
                 '03_Mimica_superficiala': (.72, .23, .19), '04_Scalp': (.61, .19, .16)}
LAYER_PROPS = {'01_Masticatie': 'show_01', '02_Mimica_profunda': 'show_02',
               '03_Mimica_superficiala': 'show_03', '04_Scalp': 'show_04'}
PREFIX = 'GNM_MUSCLE_'


def _core(name):
    return _api._core_module(name)


def _case(scene):
    return scene.gnm_settings.case_id or 'case'


def _collection_name(scene, layer=None):
    return f'{PREFIX}{layer}_{_case(scene)}' if layer else f'{PREFIX}{_case(scene)}'


def _visibility_changed(self, context):
    if context is not None and context.scene is not None:
        apply_visibility(context.scene)


class GNMMusculatureSettings(PropertyGroup):
    set_path: StringProperty(name='Muscle set', subtype='FILE_PATH',
        description='muscle_set.json of this case (tools/muscle_set_from_transfer.py)')
    registered_sha256: StringProperty(default='')
    show_01: BoolProperty(name='01 Masticatie', default=True, update=_visibility_changed)
    show_02: BoolProperty(name='02 Mimica profunda', default=True, update=_visibility_changed)
    show_03: BoolProperty(name='03 Mimica superficiala', default=True, update=_visibility_changed)
    show_04: BoolProperty(name='04 Scalp', default=True, update=_visibility_changed)
    status: StringProperty(default='', options={'SKIP_SAVE'})
    report: StringProperty(default='', options={'SKIP_SAVE'})


def registered(scene):
    settings = getattr(scene, 'gnm_musculature', None)
    return settings is not None and bool(settings.registered_sha256) and bool(settings.set_path)


def load(scene):
    """The registered set, hash-checked again; refuses a manifest changed since registration."""
    settings = scene.gnm_musculature
    muscle_set = _core('musculature.manifest').load_muscle_set(bpy.path.abspath(settings.set_path))
    if muscle_set.sha256 != settings.registered_sha256:
        raise ValueError('The muscle set changed since it was registered; register it again')
    return muscle_set


def bone_mesh(scene, depsgraph):
    """The canonical mesh of every enabled registered bone source (reviewed normals), as the CLI bone."""
    rows = _api._bone_sources(scene)
    if not rows:
        raise ValueError('Register and enable the preserved bone sources first')
    if any(not row.normals_reviewed for row in rows):
        raise ValueError('Review the exterior normals of every enabled bone source first')
    sources = _core('blender_sources')
    vertices, faces, offset = [], [], 0
    for row in rows:
        points, triangles, _, _ = sources.source_geometry(row.source_object, depsgraph, row.flip_normals)
        vertices.append(np.asarray(points, dtype=np.float64))
        faces.append(np.asarray(triangles, dtype=np.int64) + offset)
        offset += len(points)
    return np.concatenate(vertices), np.concatenate(faces)


def _clear(scene):
    for obj in [o for o in scene.objects if o.get('gnm_muscle')]:
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for name in [_collection_name(scene, layer) for layer in LAYER_COLOURS] + [_collection_name(scene)]:
        coll = bpy.data.collections.get(name)
        if coll is not None and not coll.objects and not coll.children:
            bpy.data.collections.remove(coll)


def register_set(scene):
    """Import the set's meshes as estimated muscle objects, one collection per layer."""
    settings = scene.gnm_musculature
    muscle_set = _core('musculature.manifest').load_muscle_set(bpy.path.abspath(settings.set_path))
    _clear(scene)
    parent = bpy.data.collections.new(_collection_name(scene))
    scene.collection.children.link(parent)
    label = _core('musculature.manifest').LABEL
    for layer, colour in LAYER_COLOURS.items():
        coll = bpy.data.collections.new(_collection_name(scene, layer))
        parent.children.link(coll)
        material = bpy.data.materials.get(f'{PREFIX}{layer}') or bpy.data.materials.new(f'{PREFIX}{layer}')
        material.diffuse_color = (*colour, 1.0)
        for m in (x for x in muscle_set.muscles if x.layer == layer):
            mesh = bpy.data.meshes.new(f'{PREFIX}{m.fma}_{m.name}')
            mesh.from_pydata(m.mesh.vertices.tolist(), [], m.mesh.triangles.tolist())
            mesh.materials.append(material)
            obj = bpy.data.objects.new(f'{PREFIX}{m.fma}_{m.name}', mesh)
            obj['gnm_muscle'] = True
            obj['gnm_muscle_fma'], obj['gnm_muscle_layer'] = m.fma, m.layer
            obj['gnm_muscle_sha256'], obj['gnm_muscle_status'] = m.sha256, 'estimated_generic'
            obj['gnm_muscle_label'] = label
            obj.hide_select = True
            coll.objects.link(obj)
    settings.registered_sha256 = muscle_set.sha256
    apply_visibility(scene)
    status = set_state(scene, muscle_set)
    return muscle_set, status


def apply_visibility(scene):
    settings = scene.gnm_musculature
    for layer, prop in LAYER_PROPS.items():
        coll = bpy.data.collections.get(_collection_name(scene, layer))
        if coll is not None:
            coll.hide_viewport = coll.hide_render = not getattr(settings, prop)


def set_state(scene, muscle_set=None):
    """Panel status: current, stale (other bone) or blocked, against the enabled bone sources."""
    settings = scene.gnm_musculature
    try:
        muscle_set = muscle_set or load(scene)
        vertices, triangles = bone_mesh(scene, bpy.context.evaluated_depsgraph_get())
        bone = _core('skull_follow.mesh').canonical_bone_mesh(vertices, triangles)
        status = _core('musculature.manifest').set_status(muscle_set, bone)
        settings.status = '\n'.join([f"Muscle set: {status['state']} ({len(muscle_set.muscles)} muscles)"]
                                    + status['reasons'] + status['warnings'])
        return status
    except (OSError, ValueError) as exc:
        settings.status = f'Muscle set blocked: {exc}'
        return {'state': 'blocked', 'reasons': [str(exc)], 'warnings': []}


def _records(scene):
    """What the CSV export writes for each included fit marker (Python floats, read back exactly)."""
    records = {}
    for item, _vertex in _api._included_fit_markers(scene):
        bone, target = item.bone_empty.matrix_world.translation, item.target_empty.matrix_world.translation
        records[item.label] = dict(use_for_fit=True, bone_status=item.bone_status,
                                   tissue_depth_mm=item.tissue_depth_mm,
                                   bone_xyz_mm=[bone.x, bone.y, bone.z], target_xyz_mm=[target.x, target.y, target.z])
    return records


def run_check(context):
    """The zonal check on the face Finalize would store (steps 1-3 when skin follows skull is on)."""
    scene = context.scene
    live = _api._LIVE
    if live.model is None or live.case_token != _api._case_token(scene):
        raise ValueError('Load the GNM model for this case first')
    muscle_set = load(scene)
    snap = _api._build_snapshot(scene)
    settings = _api._fit_settings(scene.gnm_live)
    prior_path = _api._prior_path(scene)
    prior = None if prior_path is None else _core('prior').load_prior(Path(prior_path), live.model.identity_dim)
    solution, follow, _ = _core('preview').fit_snapshot(live.model, snap, settings, prior, live=False)
    face = solution.vertices if follow is None else follow.final_vertices
    vertices, triangles = bone_mesh(scene, context.evaluated_depsgraph_get())
    bone = _core('skull_follow.mesh').canonical_bone_mesh(vertices, triangles)
    labels = _core('preview').fitted_markers(snap)[0]
    report, gap = _core('musculature.check').muscle_check(live.model, face, bone, muscle_set, _records(scene), labels)
    safe = _core('skull_follow.run').json_safe(report)
    name = f'GNM_Musculature_{_case(scene)}'
    text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    text.clear()
    text.write(json.dumps(safe, indent=1, ensure_ascii=False))
    scene.gnm_musculature.report = summary_text(report)
    return report, gap, face


def summary_text(report):
    lines = [report['label']]
    if report['status']['state'] != 'current':
        return '\n'.join(lines + ['Not measured: ' + '; '.join(report['status']['reasons'])])
    c = report['marker_counts']
    lines.append(f"Markers: {c['consistent']} consistent, {c['muscle_exceeds_depth']} muscle > depth, "
                 f"{c['muscle_outside_skin']} muscle outside skin, {c['no_muscle']} no muscle")
    for m in sorted(report['muscles'], key=lambda m: -m['outside_fraction'])[:4]:
        lines.append(f"{m['name']}: {100 * m['outside_fraction']:.0f}% outside skin (max {m['outside_max_mm']:.1f} mm)")
    return '\n'.join(lines)


def export_for_offline(scene, folder, depsgraph, bone_path=None):
    """Copy the registered set into the offline package; returns the CLI arguments it adds.

    When no bone OBJ was written for the run yet, the enabled bone sources are written as
    observed_bones.obj (the bone the check compares the set with)."""
    muscle_set = load(scene)
    target = Path(folder) / 'muscle_set'
    target.mkdir()
    shutil.copyfile(muscle_set.path, target / 'muscle_set.json')
    for m in muscle_set.muscles:
        (target / m.file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(muscle_set.path.parent / m.file, target / m.file)
    arguments = ['--muscles', str(target / 'muscle_set.json')]
    if bone_path is None:
        bone_path = Path(folder) / 'observed_bones.obj'
        vertices, triangles = bone_mesh(scene, depsgraph)
        _core('export').export_obj(str(bone_path), vertices, triangles)
        arguments += ['--skull', str(bone_path), '--skull-normals-reviewed']
    return arguments


class GNM_OT_register_muscle_set(Operator):
    bl_idname = 'gnm.register_muscle_set'
    bl_label = 'Register Muscle Set'
    bl_description = 'Import the case muscle set (a generic atlas transferred onto this skull) as estimated layers'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            muscle_set, status = register_set(context.scene)
            self.report({'INFO'}, f"{len(muscle_set.muscles)} muscles registered; set {status['state']}")
            return {'FINISHED'}
        except (OSError, ValueError) as exc:
            context.scene.gnm_musculature.status = f'Muscle set blocked: {exc}'
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class GNM_OT_check_musculature(Operator):
    bl_idname = 'gnm.check_musculature'
    bl_label = 'Check Musculature'
    bl_description = 'Zonal check of the face Finalize would store against the muscle set (diagnostic only)'

    def execute(self, context):
        try:
            report, _, _ = run_check(context)
            self.report({'INFO'}, report['status']['state'])
            return {'FINISHED'}
        except (OSError, ValueError) as exc:
            context.scene.gnm_musculature.report = f'Check failed: {exc}'
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class GNM_PT_musculature(Panel):
    bl_parent_id = workflow.panel_id('musculature')
    bl_label = 'Musculature (generic atlas)'
    bl_idname = 'GNM_PT_musculature'
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'GNM Markers'

    @classmethod
    def poll(cls, context):
        return workflow.at_step(context, 'musculature')

    def draw(self, context):
        """RNA fields and the last results only; no geometry or file read."""
        settings, layout = context.scene.gnm_musculature, self.layout
        layout.label(text=_core('musculature.manifest').LABEL, icon='INFO')
        layout.prop(settings, 'set_path')
        layout.operator('gnm.register_muscle_set')
        row = layout.row(align=True)
        for prop in LAYER_PROPS.values():
            row.prop(settings, prop, toggle=True, text=prop[-2:])
        layout.operator('gnm.check_musculature')
        for line in settings.status.splitlines() + settings.report.splitlines():
            for part in textwrap.wrap(line, width=48):
                layout.label(text=part)


CLASSES = (GNMMusculatureSettings, GNM_OT_register_muscle_set, GNM_OT_check_musculature, GNM_PT_musculature)


def register(addon):
    global _api
    _api = addon
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.gnm_musculature = PointerProperty(type=GNMMusculatureSettings)


def unregister():
    if hasattr(bpy.types.Scene, 'gnm_musculature'):
        del bpy.types.Scene.gnm_musculature
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
