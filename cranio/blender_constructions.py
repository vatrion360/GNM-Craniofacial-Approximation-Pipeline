"""Blender layer of the nose and eye constructions: one collection per method, diagnostic only.

Main thread only. draw() takes Construction.as_dict() rows (world mm, the marker and skull
space). Each scene has its own layer, named per case with the add-on's _case_name convention
like the other live objects: the collection GNM_CONSTR_<method>_<case> holds one object per
primitive, GNM_CONSTR_<method>_<primitive>_<case>:
- a point is a sphere empty of 1 mm;
- a segment is a mesh with one edge;
- a plane is the 60 x 60 mm square centred at its origin, perpendicular to its normal.

A scene's layer is found among that scene's own child collections by its custom properties,
never by a file-wide name, so drawing, clearing or toggling one scene does not touch the layer
of another scene that has its own collections (a separate case, or a Full Copy of a scene).
Scenes that share collections (a Linked Copy) also share the layer: a draw or clear in one
shows in the other. A layer collection the user nests inside another collection is not found
as the scene's layer, so the next draw adds a new one beside it.

The square is an outline without a face, and the meshes have only edges, so a construction
never occludes a ray cast that picks bone. Construction objects never enter the fit, the face
export or the bone-source geometry (blender_sources excludes the GNM_CONSTR_ prefix).
"""
import bpy
import numpy as np
from bpy.props import BoolProperty, PointerProperty, StringProperty
from bpy.types import PropertyGroup
from mathutils import Matrix

PREFIX = 'GNM_CONSTR_'
METHODS = ('eyes_guyomarch_2012', 'nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010',
           'nose_tedeschi_oliveira_2016')
TITLES = {'eyes_guyomarch_2012': "Eyes: Guyomarc'h 2012",
          'nose_gerasimov_ullrich_stephan_2011': 'Nose: Gerasimov (Ullrich & Stephan 2011)',
          'nose_rynn_2010': 'Nose: Rynn 2010',
          'nose_tedeschi_oliveira_2016': 'Nose: Tedeschi-Oliveira 2016'}
COLOURS = {'eyes_guyomarch_2012': (0.95, 0.75, 0.2, 1.0),
           'nose_gerasimov_ullrich_stephan_2011': (0.2, 0.9, 0.95, 1.0),  # the former cyan ghost
           'nose_rynn_2010': (0.9, 0.35, 0.8, 1.0),
           'nose_tedeschi_oliveira_2016': (0.45, 0.9, 0.35, 1.0)}
POINT_SIZE_MM = 1.0
PLANE_SIDE_MM = 60.0
_VERTICES = {'segment': 2, 'plane': 4}
_EDGES = {'segment': ((0, 1),), 'plane': ((0, 1), (1, 2), (2, 3), (3, 0))}
_METHOD_KEY, _PRIMITIVE_KEY = 'gnm_construction', 'gnm_construction_primitive'
_api = None  # the add-on module, set by register()


# Blender before 5.0 keeps 63 bytes of an ID name. _case_name appends '_' and up to 12 case-ID
# characters, so the base keeps 50 bytes; a longer one keeps its start plus a hash of the whole,
# deterministic and distinct, so the case suffix is never cut off.
NAME_BASE_BYTES = 50


def fit_name(base):
    """``base`` when it fits NAME_BASE_BYTES, else its first 41 characters, '~' and an 8-hex hash."""
    if len(base.encode('utf-8')) <= NAME_BASE_BYTES:
        return base
    import hashlib
    return base[:41] + '~' + hashlib.sha1(base.encode('utf-8')).hexdigest()[:8]


def collection_name(scene, method):
    """GNM_CONSTR_<method>_<case>, through the add-on's _case_name (see fit_name)."""
    return _api._case_name(fit_name(PREFIX + method), scene)


def object_name(scene, method, primitive):
    """GNM_CONSTR_<method>_<primitive>_<case>, through the add-on's _case_name (see fit_name)."""
    return _api._case_name(fit_name(f'{PREFIX}{method}_{primitive}'), scene)


def layer_collection(scene, method):
    """The scene's own collection of one method's layer, or None."""
    return next((c for c in scene.collection.children if c.get(_METHOD_KEY) == method), None)


def plane_corners(origin, normal, side_mm=PLANE_SIDE_MM):
    """The corners, in order, of the square of `side_mm` centred at `origin`, perpendicular to `normal`."""
    n = np.asarray(normal, dtype=np.float64)
    n = n / np.linalg.norm(n)
    u = np.cross(n, np.eye(3)[int(np.argmin(np.abs(n)))])
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    return np.asarray(origin, dtype=np.float64) + side_mm / 2 * np.array([-u - v, u - v, u + v, -u + v])


def _geometry(primitive):
    """(object location, vertices relative to it or None for an empty) of one primitive."""
    kind = primitive['kind']
    coordinates = np.asarray(primitive['coordinates'], dtype=np.float64)
    if kind == 'point':
        return coordinates[0], None
    if kind == 'segment':
        centre = coordinates.mean(axis=0)
        return centre, coordinates - centre
    if kind == 'plane':
        return coordinates[0], plane_corners(coordinates[0], coordinates[1]) - coordinates[0]
    raise ValueError(f'Unknown construction primitive kind {kind!r}')


def _fits(obj, primitive):
    """True when an existing object can show the primitive: an empty, or a mesh with its vertex count."""
    if primitive['kind'] == 'point':
        return obj.type == 'EMPTY'
    return obj.type == 'MESH' and len(obj.data.vertices) == _VERTICES[primitive['kind']]


def _new_object(scene, collection, method, primitive, local):
    name = object_name(scene, method, primitive['name'])
    if local is None:
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_type = 'SPHERE'
        obj.empty_display_size = POINT_SIZE_MM
    else:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in local], _EDGES[primitive['kind']], [])
        obj = bpy.data.objects.new(name, mesh)
    obj[_METHOD_KEY] = method
    obj[_PRIMITIVE_KEY] = primitive['name']
    obj['gnm_construction_role'] = primitive['role']
    obj['gnm_generated'] = True
    obj.color = COLOURS[method]
    obj.show_in_front = True
    obj.hide_render = True
    collection.objects.link(obj)
    return obj


def _place(obj, centre, local):
    obj.matrix_world = Matrix.Translation(tuple(float(c) for c in centre))
    if local is not None:
        obj.data.vertices.foreach_set('co', np.ascontiguousarray(local, dtype=np.float32).ravel())
        obj.data.update()


def _join_local_views(objects, reference):
    """Show new objects in each local view that shows `reference` (the fitted face)."""
    manager = bpy.context.window_manager
    if not objects or reference is None or manager is None:
        return
    spaces = [area.spaces.active for window in manager.windows for area in window.screen.areas
              if area.type == 'VIEW_3D' and area.spaces.active.local_view
              and reference.local_view_get(area.spaces.active)]
    if not spaces:
        return
    # A newly linked object has no view-layer base until the view layer is synced.
    bpy.context.view_layer.update()
    for space in spaces:
        for obj in objects:
            obj.local_view_set(space, True)


def _remove(obj):
    mesh = obj.data if obj.type == 'MESH' else None
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh is not None and not mesh.users:
        bpy.data.meshes.remove(mesh)


def _collection(scene, method):
    """The scene's collection of one method, created and linked under the scene when missing."""
    collection = layer_collection(scene, method)
    if collection is None:
        collection = bpy.data.collections.new(collection_name(scene, method))
        collection[_METHOD_KEY] = method
        scene.collection.children.link(collection)
    return collection


def draw(scene, constructions, *, local_view_of=None):
    """Draw each Construction.as_dict() row in its method's collection, updating objects in place.

    A row without primitives clears its method; methods without a row are left as they are. A
    method switched off in scene.gnm_constructions keeps its collection hidden. New objects join
    the local views that show `local_view_of`. MAIN thread.
    """
    settings = scene.gnm_constructions
    created, seen = [], set()
    for row in constructions:
        method = row['method']
        if method not in METHODS:
            raise ValueError(f'Unknown construction method {method!r}')
        if method in seen:
            raise ValueError(f'Two construction rows for {method}')
        seen.add(method)
        if not row['primitives']:
            clear(scene, method)
            continue
        collection = _collection(scene, method)
        existing = {}
        for obj in list(collection.objects):
            if obj.get(_METHOD_KEY) != method:
                continue  # an object of the user's, left alone
            if obj.get(_PRIMITIVE_KEY) in existing:
                _remove(obj)
            else:
                existing[obj.get(_PRIMITIVE_KEY)] = obj
        for primitive in row['primitives']:
            centre, local = _geometry(primitive)
            obj = existing.pop(primitive['name'], None)
            if obj is not None and not _fits(obj, primitive):
                _remove(obj)
                obj = None
            if obj is None:
                obj = _new_object(scene, collection, method, primitive, local)
                created.append(obj)
            _place(obj, centre, local)
        for obj in existing.values():
            _remove(obj)
        collection.hide_viewport = not getattr(settings, method)
    _join_local_views(created, local_view_of)


def clear(scene, method=None):
    """Remove the objects, meshes and collection of one method's layer in `scene`, or of every
    method. MAIN thread. Other scenes' layers are never touched.

    Without a method, construction objects moved out of their collection in `scene` go too. An
    object of the user's linked into a layer collection is kept in `scene`.
    """
    if method is not None and method not in METHODS:
        raise ValueError(f'Unknown construction method {method!r}')
    methods = METHODS if method is None else (method,)
    for name in methods:
        collection = layer_collection(scene, name)
        if collection is None:
            continue
        for obj in list(collection.objects):
            if obj.get(_METHOD_KEY) == name:
                _remove(obj)
            elif len(obj.users_collection) == 1:
                scene.collection.objects.link(obj)
        bpy.data.collections.remove(collection)
    if method is None:
        for obj in [o for o in scene.objects if o.get(_METHOD_KEY) in METHODS and o.library is None]:
            _remove(obj)


def status_text(constructions, reasons=None, report=None):
    """One line per method of a preview result: drawn, its missing points, or why it has no layer.

    `report` ({method: {'source', 'deviation_mm'}}, the add-on's _construction_report) adds the
    source label to each method's line and, for a nose prediction on a fitted face, a line with the
    fitted pronasale (vertex 12296) minus the prediction, total and on the construction's own axes,
    as in the CLI report.
    """
    reasons, report = reasons or {}, report or {}
    rows = {row['method']: row for row in constructions}
    lines = []
    for method in METHODS:
        row = rows.get(method)
        if row is None:
            state = reasons.get(method)
            if state is None:
                continue  # none of its input points exists
        elif row['primitives']:
            state = 'drawn' + (f"; missing {', '.join(row['missing'])}" if row['missing'] else '')
        elif row['missing']:
            state = 'missing ' + ', '.join(row['missing'])
        else:
            state = row['notes'][-1] if row['notes'] else 'no construction'
        entry = report.get(method) or {}
        source = f" [{entry['source']}]" if entry.get('source') else ''
        lines.append(f'{TITLES[method]}{source}: {state}')
        deviation = entry.get('deviation_mm') if row is not None else None
        if deviation is not None:
            parts = ', '.join(f'{name} {value:+.1f}' for name, value in deviation['axes'].items())
            lines.append(f"  fitted pronasale (vertex 12296) minus prediction: {deviation['norm']:.1f} mm ({parts})")
    return '\n'.join(lines)


def draw_panel(layout, scene):
    """The per-method toggles and the last preview's state of each layer; RNA only."""
    settings = scene.gnm_constructions
    layout.label(text='Constructions (diagnostic; never in the fit or the face export):')
    for method in METHODS:
        layout.prop(settings, method)
    for line in settings.status.splitlines():
        layout.label(text=line[:170])


def _visibility_changed(self, context):
    """Hide or show the layer collections of the scene that owns these settings."""
    for method in METHODS:
        collection = layer_collection(self.id_data, method)
        if collection is not None:
            collection.hide_viewport = not getattr(self, method)


class GNMConstructionSettings(PropertyGroup):
    eyes_guyomarch_2012: BoolProperty(
        name=TITLES['eyes_guyomarch_2012'], default=True, update=_visibility_changed,
        description="Show the Guyomarc'h 2012 eyeball construction; computed only while the eyes are in the fit")
    nose_gerasimov_ullrich_stephan_2011: BoolProperty(
        name=TITLES['nose_gerasimov_ullrich_stephan_2011'], default=True, update=_visibility_changed,
        description='Show the Gerasimov tangents and pronasale estimate; diagnostic, never in the fit')
    nose_rynn_2010: BoolProperty(
        name=TITLES['nose_rynn_2010'], default=True, update=_visibility_changed,
        description='Show the Rynn 2010 planes, PA/PV and pronasale estimate; diagnostic, never in the fit')
    nose_tedeschi_oliveira_2016: BoolProperty(
        name=TITLES['nose_tedeschi_oliveira_2016'], default=True, update=_visibility_changed,
        description='Show the Tedeschi-Oliveira 2016 triangle and pronasale estimate; diagnostic, never in the fit')
    # One line per method of the last preview result (status_text).
    status: StringProperty(default='')


CLASSES = (GNMConstructionSettings,)


def register(addon):
    global _api
    _api = addon
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.gnm_constructions = PointerProperty(type=GNMConstructionSettings)


def unregister():
    # The layer is cleared on unload, as on stopping the preview.
    if isinstance(bpy.data, bpy.types.BlendData):
        for scene in bpy.data.scenes:
            if scene.library is None:
                clear(scene)
    del bpy.types.Scene.gnm_constructions
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
