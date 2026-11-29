"""Marker objects the viewport can colour: small sphere meshes with a status material.

Blender draws an Empty in its theme colour whatever its obj.color, so a marker's bone point, skin
target and GNM ghost are sphere meshes. The status colour goes to obj.color (Solid, Color = Object)
and to a shared status material (Solid, Color = Material, Blender's default, and renders), so it
shows without any viewport setting. The spheres are generated surfaces: never registered as bone.
"""
import bmesh
import bpy

DISPLAY_KEY = 'gnm_marker_display'
RADIUS_KEY = 'gnm_marker_radius_mm'
MATERIAL_PREFIX = 'GNM_Status_'


def _sphere_mesh(name, radius):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=radius)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return mesh


def new_point(scene, name, location, radius, collection=None):
    """A marker sphere of ``radius`` mm at ``location``, linked to ``collection`` (default: the scene's)."""
    obj = bpy.data.objects.new(name, _sphere_mesh(name, radius))
    obj[DISPLAY_KEY] = True
    obj[RADIUS_KEY] = float(radius)
    obj.location = location
    (collection or scene.collection).objects.link(obj)
    return obj


def is_point(obj):
    return obj is not None and obj.type == 'MESH' and bool(obj.get(DISPLAY_KEY))


def resize(obj, radius):
    """Rebuild a marker sphere at ``radius`` mm (an Empty from an older scene gets its display size)."""
    if obj is None:
        return
    if obj.type == 'EMPTY':
        obj.empty_display_size = radius
        return
    if not is_point(obj) or abs(float(obj.get(RADIUS_KEY, 0.)) - radius) < 1e-9:
        return
    old = obj.data
    mesh = _sphere_mesh(old.name, radius)
    for material in old.materials:
        mesh.materials.append(material)
    obj.data = mesh
    obj[RADIUS_KEY] = float(radius)
    if not old.users:
        bpy.data.meshes.remove(old)


def status_material(colour):
    """The shared material of one status colour (opaque; obj.color keeps the alpha)."""
    rgb = tuple(float(c) for c in colour[:3])
    name = MATERIAL_PREFIX + ''.join(f'{round(255 * c):02x}' for c in rgb)
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*rgb, 1.)
        material.use_nodes = True
        shader = material.node_tree.nodes.get('Principled BSDF')
        if shader is not None:
            shader.inputs['Base Color'].default_value = (*rgb, 1.)
    return material


def paint(obj, colour):
    """Show ``colour`` on a marker object: obj.color always, the status material on a mesh."""
    if obj is None:
        return
    if any(abs(a - b) > 1e-6 for a, b in zip(obj.color, colour)):
        obj.color = colour
    if obj.type != 'MESH':
        return
    material = status_material(colour)
    materials = obj.data.materials
    if not len(materials):
        materials.append(material)
    elif materials[0] != material:
        materials[0] = material
