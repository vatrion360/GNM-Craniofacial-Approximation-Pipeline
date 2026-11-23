"""Import observed bones into a persistent acquisition frame, in world millimetres."""
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .validation import sha256_file


UNITS = {'mm': 1., 'cm': 10., 'm': 1000.}
FRAME_KEY = 'gnm_acquisition_mm_to_world'


def flatten(matrix):
    return [float(value) for row in matrix for value in row]


def read_matrix(values):
    array = np.asarray(values, dtype=float)
    if array.size != 16 or not np.isfinite(array).all():
        raise ValueError('Invalid acquisition transform')
    return Matrix(array.reshape(4, 4).tolist())


def source_frame(obj):
    """Recover a pre-v21 acquisition frame from an explicitly imported bone."""
    original = read_matrix(obj.get('gnm_import_object_matrix'))
    factor = UNITS.get(obj.get('gnm_acquisition_units'))
    if factor is None:
        raise ValueError('The reference bone has no recorded source units')
    return obj.matrix_world @ original.inverted() @ Matrix.Scale(1. / factor, 4)


def frame_before_import(context, mode):
    scene = context.scene
    if mode == 'INDEPENDENT':
        return None
    if mode == 'SHARED' and FRAME_KEY in scene:
        return read_matrix(scene[FRAME_KEY])
    sources = [row.source_object for row in scene.gnm_bone_sources if row.source_object
               and row.source_object.name in scene.objects and 'gnm_import_object_matrix' in row.source_object]
    if mode == 'ACTIVE':
        if context.active_object not in sources:
            raise ValueError('Select a registered bone with a recorded acquisition transform')
        sources = [context.active_object]
    else:
        sources = [obj for obj in sources if obj.get('gnm_acquisition_mode') != 'INDEPENDENT']
    if not sources:
        return None
    frame = source_frame(sources[0])
    if any(not np.allclose(frame, source_frame(obj), rtol=0, atol=1e-5) for obj in sources[1:]):
        raise ValueError('Existing imports have different frames. Select a reference bone or import independently')
    rotation = np.asarray(frame)[:3, :3]
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-5) or np.linalg.det(rotation) < 0:
        raise ValueError('The reference bone has a changed scale or handedness')
    return frame


def import_bones(operator, context, register_source):
    scene = context.scene
    path = Path(bpy.path.abspath(operator.filepath)).resolve()
    previous = set(scene.objects)
    row_count = len(scene.gnm_bone_sources)
    try:
        frame = frame_before_import(context, operator.frame_mode)
        digest = sha256_file(path)
        loaders = {'.obj': bpy.ops.wm.obj_import, '.stl': bpy.ops.wm.stl_import}
        if path.suffix.lower() not in loaders:
            raise ValueError('Choose an OBJ or STL file')
        result = loaders[path.suffix.lower()](filepath=str(path), forward_axis='Y', up_axis='Z')
        if 'FINISHED' not in result:
            raise ValueError('Blender could not import the selected file')
        context.view_layer.update()
        meshes = [obj for obj in scene.objects if obj not in previous and obj.type == 'MESH']
        originals = {obj: obj.matrix_world.copy() for obj in meshes}
        points = np.asarray([originals[obj] @ v.co for obj in meshes for v in obj.data.vertices])
        if not points.size or not np.isfinite(points).all():
            raise ValueError('Import produced empty or non-finite mesh coordinates')
        factor = UNITS[operator.source_units]
        if frame is None:
            centre_mm = (points.min(axis=0) + points.max(axis=0)) * (factor / 2.)
            frame = Matrix.Translation(Vector(-centre_mm))
        calibration = frame @ Matrix.Scale(factor, 4)
        for obj in meshes:
            obj.matrix_world = calibration @ originals[obj]
            obj['gnm_acquisition_path'] = str(path)
            obj['gnm_acquisition_sha256'] = digest
            obj['gnm_acquisition_units'] = operator.source_units
            obj['gnm_acquisition_mode'] = operator.frame_mode
            obj['gnm_acquisition_to_world'] = flatten(calibration)
            obj['gnm_import_object_matrix'] = flatten(originals[obj])
            register_source(scene, obj)
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        while len(scene.gnm_bone_sources) > row_count:
            scene.gnm_bone_sources.remove(len(scene.gnm_bone_sources) - 1)
        for obj in set(scene.objects) - previous:
            bpy.data.objects.remove(obj, do_unlink=True)
        operator.report({'ERROR'}, str(exc))
        return {'CANCELLED'}
    if operator.frame_mode != 'INDEPENDENT':
        scene[FRAME_KEY] = flatten(frame)
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .001
    scene.unit_settings.length_unit = 'MILLIMETERS'
    scene.gnm_settings.sursa_fisier = path.name
    context.view_layer.objects.active = meshes[0]
    context.view_layer.update()
    operator.report({'INFO'}, f'{len(meshes)} observed objects imported in mm. Review normals and articulation')
    return {'FINISHED'}
