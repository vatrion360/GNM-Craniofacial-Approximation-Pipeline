"""GNM-side picking on the evaluated surface visible in the clicked viewport."""
import hashlib
import bpy
import numpy as np
from bpy_extras import view3d_utils

from .blender_postfit import topology
from .mapping import GNM_V3_VERTEX_COUNT


_topologies = {}


@bpy.app.handlers.persistent
def reset(*_args):
    _topologies.clear()


def invalidate(graph):
    if _topologies:
        updated = {entry.id.original.as_pointer() for entry in graph.updates if entry.is_updated_geometry}
        for key in list(_topologies):
            if key[0] in updated or key[1] in updated:
                del _topologies[key]


def topology_matches(obj, expected_hash, *, refresh=False, force=False):
    if obj is None or obj.type != 'MESH':
        return False
    key = (obj.as_pointer(), obj.data.as_pointer(), bpy.context.view_layer.as_pointer())
    if force or (refresh and key not in _topologies):
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        actual = ''
        if len(mesh.vertices) == GNM_V3_VERTEX_COUNT:
            try:
                faces = topology(mesh)
                actual = hashlib.sha256(faces.astype('<i4', copy=False).tobytes()).hexdigest()
            except ValueError:
                pass  # The evaluated mesh contains non-triangular faces.
        previous = _topologies.get(key)
        _topologies[key] = actual
        if actual != previous and bpy.context.screen:
            for area in bpy.context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    return bool(expected_hash and _topologies.get(key) == expected_hash)


def pick_vertex(obj, graph, origin, direction, model):
    evaluated = obj.evaluated_get(graph)
    world = evaluated.matrix_world
    inverse = world.inverted()
    hit, local, _, face = evaluated.ray_cast(inverse @ origin, inverse.to_3x3() @ direction)
    if not hit:
        return None
    mesh = evaluated.data
    if len(mesh.vertices) != model.vertex_count or not np.array_equal(topology(mesh), model.triangles):
        raise ValueError('Reload the verified donor topology')
    point = world @ local
    return min(mesh.polygons[face].vertices,
               key=lambda index: ((world @ mesh.vertices[index].co - point).length_squared, index))


def pick_in_view(context, event, obj, model):
    for area in context.window.screen.areas:
        if area.type != 'VIEW_3D' or not obj.visible_get(view_layer=context.view_layer, viewport=area.spaces.active):
            continue
        for region in area.regions:
            xy = (event.mouse_x - region.x, event.mouse_y - region.y)
            if region.type != 'WINDOW' or not (0 <= xy[0] < region.width and 0 <= xy[1] < region.height):
                continue
            with context.temp_override(area=area, region=region):
                view = context.region_data
                if view is None:
                    return None
                origin = view3d_utils.region_2d_to_origin_3d(region, view, xy)
                direction = view3d_utils.region_2d_to_vector_3d(region, view, xy)
                return pick_vertex(obj, context.evaluated_depsgraph_get(), origin, direction, model)
    return None
