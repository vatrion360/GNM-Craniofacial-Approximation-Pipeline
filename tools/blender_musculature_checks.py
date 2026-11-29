"""The musculature step in the real add-on: register, layers, bone refusal, stale set, the zonal check
against the CLI (C6) and the staged captures. Synthetic geometry only; engineering checks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import bpy
import numpy as np

from blender_skull_follow_checks import _icosphere, _skull_case

RUNTIME_TOLERANCE_MM = .001


def _shell(centre, radii, direction, angle_deg, thickness, subdivisions=4):
    """A closed shell patch over an ellipsoid: inner surface on it, outer `thickness` mm above."""
    unit, faces = _icosphere(subdivisions)
    d = np.asarray(direction, float) / np.linalg.norm(direction)
    keep = unit @ d > np.cos(np.radians(angle_deg))
    ids = np.flatnonzero(keep)
    remap = -np.ones(len(unit), int)
    remap[ids] = np.arange(len(ids))
    inner = np.asarray(centre) + unit[ids] * radii
    normal = unit[ids] / np.asarray(radii)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    outer = inner + thickness * normal
    tri = np.array([remap[list(f)] for f in faces if keep[list(f)].all()])
    return np.concatenate([inner, outer]), np.concatenate([tri[:, ::-1], tri + len(ids)])


def _slab(point, half, thickness, base=.3):
    """A closed square plate over ``point`` along +z, from base to base + thickness mm."""
    c = np.asarray(point, float)
    v = [c + [a, b, h] for h in (base, base + thickness) for a in (-half, half) for b in (-half, half)]
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tris = []
    for a, b, c_, d in quads:
        tris += [[a, b, c_], [a, c_, d]]
    return np.array(v), np.array(tris)


def _write_set(addon, folder, bone, muscles):
    manifest, export = addon._core_module('musculature.manifest'), addon._core_module('export')
    folder.mkdir(parents=True)
    (folder / 'meshes').mkdir()
    rows = []
    for (fma, name, side, layer), (v, f) in muscles.items():
        file = f'meshes/{fma}_{name}.obj'
        export.export_obj(str(folder / file), v, f)
        rows.append(dict(fma=fma, name=name, side=side, layer=layer, file=file,
                         sha256=manifest.sha256_file(folder / file), review=dict(reviewed=False, note='')))
    manifest.write_manifest(folder / 'muscle_set.json',
                            atlas=dict(name='Synthetic atlas', version='0', license='test only', citation='fixture'),
                            transfer=dict(tool='synthetic', method='fixture', contact_corrected=True),
                            bone=bone, muscles=rows)
    return folder / 'muscle_set.json'


def _scene_bone(addon, scene):
    module = addon._core_module('blender_musculature')
    v, t = module.bone_mesh(scene, bpy.context.evaluated_depsgraph_get())
    return addon._core_module('skull_follow.mesh').canonical_bone_mesh(v, t)


def check_register_layers_and_stale(addon, directory):
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Musculature register')
    bpy.context.window.scene = scene
    module = addon._core_module('blender_musculature')
    try:
        scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', .001
        scene.gnm_settings.case_id = 'musc'
        unit, faces = _icosphere(3)
        mesh = bpy.data.meshes.new('Musculature bone')
        mesh.from_pydata((unit * [70., 80., 90.]).tolist(), [], faces)
        bone = bpy.data.objects.new('Musculature bone', mesh)
        scene.collection.objects.link(bone)
        row = addon._register_bone_source(scene, bone)
        row.anatomy, row.normals_reviewed = 'CRANIUM', True
        bpy.context.view_layer.update()
        muscles = {('T1', 'right_test_temporalis', 'right', '01_Masticatie'):
                   _shell([0, 0, 0], [70., 80., 90.], [1, 0, .3], 20, 4.),
                   ('T2', 'left_test_frontalis', 'left', '04_Scalp'):
                   _shell([0, 0, 0], [70., 80., 90.], [0, .4, 1], 15, 1.5)}
        path = _write_set(addon, Path(directory) / 'musc-register', _scene_bone(addon, scene), muscles)
        scene.gnm_musculature.set_path = str(path)
        assert bpy.ops.gnm.register_muscle_set() == {'FINISHED'}, scene.gnm_musculature.status
        objs = [o for o in scene.objects if o.get('gnm_muscle')]
        assert len(objs) == 2 and all(o['gnm_muscle_status'] == 'estimated_generic' for o in objs)
        assert scene.gnm_musculature.status.startswith('Muscle set: current'), scene.gnm_musculature.status
        coll = bpy.data.collections[module._collection_name(scene, '04_Scalp')]
        scene.gnm_musculature.show_04 = False
        assert coll.hide_viewport and coll.hide_render
        scene.gnm_musculature.show_04 = True
        assert not coll.hide_viewport
        try:
            addon._register_bone_source(scene, objs[0])
        except ValueError:
            pass
        else:
            raise AssertionError('a muscle object was accepted as observed bone')
        bone.location.z += 1.0
        bpy.context.view_layer.update()
        assert module.set_state(scene)['state'] == 'stale', scene.gnm_musculature.status
        bone.location.z -= 1.0
        bpy.context.view_layer.update()
        assert module.set_state(scene)['state'] == 'current'
        print('BLENDER_MUSCULATURE_REGISTER_PASS: estimated layers, toggles, never bone, stale after a bone move')
    finally:
        bpy.context.window.scene = previous
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for coll in list(bpy.data.collections):
            if coll.name.startswith('GNM_MUSCLE_') and not coll.users:
                bpy.data.collections.remove(coll)
        bpy.data.scenes.remove(scene)


def check_zonal_check_c6(addon, directory, path):
    """run_check in Blender equals muscle_check on the exported package in Blender's runtime; the
    external CLI with --muscles agrees within 0.001 mm (GNM_EXTERNAL_PYTHON)."""
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new('Musculature check')
    bpy.context.window.scene = scene
    module = addon._core_module('blender_musculature')
    try:
        model = _skull_case(addon, scene, path)
        scene.gnm_skull_follow.enabled = False
        bone_obj = next(o for o in scene.objects if o.name.startswith('Skull follow ellipsoid'))
        mu = model.mu.astype(float)
        centre = (mu.max(axis=0) + mu.min(axis=0)) / 2
        radii = .42 * (mu.max(axis=0) - mu.min(axis=0))
        assert bone_obj is not None
        # Plates on two marker rays (bone 5 mm under the target, along +z): one inside the entered
        # depth, one thicker than it and than the skin; plus a shell on the bone.
        bones = {m.label: np.array(m.bone_empty.matrix_world.translation) for m in scene.gnm_markers}
        muscles = {('T1', 'right_test_temporalis', 'right', '01_Masticatie'): _shell(centre, radii, [1, 0, .2], 25, 6.),
                   ('T2', 'test_glabella_plate', 'midline', '04_Scalp'): _slab(bones['Glabella'], 3., 2.),
                   ('T3', 'test_pogonion_plate', 'midline', '02_Mimica_profunda'): _slab(bones['Pogonion'], 3., 8.)}
        set_path = _write_set(addon, Path(directory) / 'musc-check', _scene_bone(addon, scene), muscles)
        scene.gnm_musculature.set_path = str(set_path)
        assert bpy.ops.gnm.register_muscle_set() == {'FINISHED'}, scene.gnm_musculature.status
        start = time.perf_counter()
        report, gap, face = module.run_check(bpy.context)
        seconds = time.perf_counter() - start
        assert report['status']['state'] == 'current' and gap is not None
        rows = {r['label']: r for r in report['markers']}
        assert rows['Glabella']['status'] == 'consistent' and abs(rows['Glabella']['muscle_mm'] - 2.3) < 1e-6, rows['Glabella']
        assert rows['Pogonion']['status'] in ('muscle_exceeds_depth', 'muscle_outside_skin'), rows['Pogonion']
        assert scene.gnm_musculature.report.startswith(report['label'])
        assert f'GNM_Musculature_{scene.gnm_settings.case_id}' in bpy.data.texts
        package = Path(directory) / 'musc-package'
        package.mkdir()
        csv = package / 'markers.csv'
        addon._export_markers(scene, str(csv))
        args = module.export_for_offline(scene, package, bpy.context.evaluated_depsgraph_get())
        assert args[0] == '--muscles' and '--skull' in args
        io_csv, observations = addon._core_module('io_csv'), addon._core_module('observations')
        targets, _, meta = io_csv.read_marker_csv(csv, {}, {})
        obs, _, _ = observations.from_csv(targets, meta)
        package_set = addon._core_module('musculature.manifest').load_muscle_set(package / 'muscle_set' / 'muscle_set.json')
        bone = addon._core_module('skull_follow.mesh').read_bone_obj(package / 'observed_bones.obj')
        cli_like, cli_gap = addon._core_module('musculature.check').muscle_check(
            model, face, bone, package_set, meta['marker_records'], [o.label for o in obs])
        assert cli_like['markers'] == report['markers'], 'marker rows differ from the package read'
        assert cli_like['muscles'] == report['muscles'] and np.array_equal(cli_gap, gap, equal_nan=True)
        runtimes = 'external CLI NOT TESTED: set GNM_EXTERNAL_PYTHON'
        python = os.environ.get('GNM_EXTERNAL_PYTHON')
        if python:
            out = Path(directory) / 'musc-cli'
            process = subprocess.run(
                [python, str(Path(addon.__file__).with_name('gnm_reconstruct.py')), '--input', str(csv), '--npz', path,
                 '--output', str(out / 'face.obj'), *args[2:], *args[:2]], capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=900, **addon._core_module('external_python').process_options())
            assert process.returncode == 0, process.stdout + process.stderr
            other = json.loads((out / 'face_report.json').read_text(encoding='utf-8'))['musculature']
            assert other['status']['state'] == 'current'
            assert [r['status'] for r in other['markers']] == [r['status'] for r in report['markers']]
            gap_mm = max([abs(a['muscle_mm'] - b['muscle_mm']) for a, b in zip(other['markers'], report['markers'])] + [0.])
            assert gap_mm <= RUNTIME_TOLERANCE_MM, gap_mm
            runtimes = f'external CLI: same statuses, max muscle-layer difference {gap_mm:.3g} mm'
        print(f"BLENDER_MUSCULATURE_CHECK_PASS: {report['marker_counts']} in {seconds:.1f} s; the package read as "
              f"the CLI reads it gives the same rows and gap map; {runtimes}")
    finally:
        bpy.context.window.scene = previous
        addon._stop_live()
        addon._LIVE.__init__()
        owned = {o.data for o in scene.objects if o.type == 'MESH'}
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for coll in list(bpy.data.collections):
            if coll.name.startswith('GNM_MUSCLE_') and not coll.users:
                bpy.data.collections.remove(coll)
        bpy.data.scenes.remove(scene)
        for mesh in owned:
            if mesh.name in bpy.data.meshes and not mesh.users:
                bpy.data.meshes.remove(mesh)


def run_stage_capture_checks(addon, scene, directory, source_folder):
    """The opt-in stage series renders 7 stages x 3 views from the saved run's pinned skull and set."""
    record, exporter = addon._core_module('record'), addon._core_module('review_export')
    rf, cm, manifest = addon._core_module('reference_frame'), addon._core_module('craniometry'), \
        addon._core_module('musculature.manifest')
    stages = addon._core_module('musculature.stages')
    module = addon._core_module('blender_record')
    settings = scene.gnm_record
    fields = ('report_path', 'capture_bundle_path', 'output_parent', 'capture_resolution', 'capture_bar_mm',
              'capture_samples', 'capture_stages')
    original = {key: getattr(settings, key) for key in fields}
    fixture = Path(directory) / 'stage capture fixture'
    shutil.copytree(source_folder, fixture)
    report_path = fixture / 'face_report.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    lines, _ = exporter.geometry_lines((fixture / 'face.obj').read_bytes())
    positions = np.array([[float(v) for v in row.split()[1:]] for row in lines if row.startswith('v ')])
    centre = (positions.min(axis=0) + positions.max(axis=0)) / 2
    radii = .35 * (positions.max(axis=0) - positions.min(axis=0))
    offsets = dict(po_R=[50, 0, 0], po_L=[-50, 0, 0], or_L=[-25, 60, 0], n=[0, 60, 30], b=[0, 0, 80], op=[0, -65, 10])
    doc = cm.empty_document('Synthetic capture references, not anatomical evidence')
    doc['bone_sources'] = [dict(id='fixture', geometry_sha256='a' * 64)]
    doc['points'] = [dict(code=code, xyz_mm=(centre + xyz).tolist(), status='observed', definition_reviewed=True,
                          source_id='fixture', source_geometry_sha256='a' * 64, definition_text='Synthetic definition',
                          definition_source='Synthetic software fixture') for code, xyz in offsets.items()]
    config = dict(schema_version=1, orbitale='or_L', superior_code='b', midline_codes=['n', 'b', 'op'],
                  source='Synthetic software fixture', placement_error=None)
    doc['reference_frame'] = rf.compute_frame(doc, config)
    report['marker_metadata']['craniometry'] = doc
    unit, faces = _icosphere(3)
    skull_v, skull_t = centre + unit * radii, np.array(faces)
    skull = fixture / 'stage_skull.obj'
    addon._core_module('export').export_obj(str(skull), skull_v, skull_t)
    bone = addon._core_module('skull_follow.mesh').read_bone_obj(skull)
    set_path = _write_set(addon, fixture / 'stage_set', bone, {
        ('T1', 'test_temporalis', 'right', '01_Masticatie'): _shell(centre, radii, [1, 0, .2], 25, 6.),
        ('T2', 'test_buccinator', 'left', '02_Mimica_profunda'): _shell(centre, radii, [-1, .3, 0], 20, 3.),
        ('T3', 'test_zygomaticus', 'left', '03_Mimica_superficiala'): _shell(centre, radii, [-.6, .8, 0], 12, 2.),
        ('T4', 'test_frontalis', 'midline', '04_Scalp'): _shell(centre, radii, [0, .5, 1], 20, 1.5)})
    report['inputs']['skull'] = dict(path=str(skull), sha256=manifest.sha256_file(skull))
    report['inputs']['muscles'] = dict(path=str(set_path), sha256=manifest.sha256_file(set_path))
    report['musculature'] = {'status': {'state': 'current', 'reasons': [], 'warnings': []}}
    report_path.write_bytes(record.canonical_bytes(report))
    policy = Path(directory) / 'stage-capture-policy.json'
    policy.write_text(json.dumps(addon._core_module('check_policy').empty_policy()), encoding='utf-8')
    bundle = Path(directory) / 'stage-capture-bundle'
    exporter.export_bundle(report_path, bundle, mode='scientific', check_policy_path=policy,
                           check_override='Synthetic stage capture smoke only; not scientific approval')
    try:
        settings.report_path = str(report_path)
        settings.capture_bundle_path = str(bundle / 'export_decision.json')
        settings.output_parent = str(Path(directory) / 'stage captures')
        settings.capture_resolution, settings.capture_bar_mm, settings.capture_samples = 128, 50., 1
        settings.capture_stages = True
        assert bpy.ops.gnm.capture_saved_bundle() == {'FINISHED'}, settings.status
        folder = Path(module._JOB['folder'])
        deadline = time.monotonic() + 600
        while module._JOB['process'] is not None and time.monotonic() < deadline:
            module.poll_job()
            time.sleep(.05)
        log = (folder / 'run.log').read_text(encoding='utf-8', errors='replace')
        assert module._JOB['process'] is None, log
        if bpy.app.timers.is_registered(module.poll_job):
            bpy.app.timers.unregister(module.poll_job)
        assert settings.status.startswith('Captures completed;'), (settings.status, log)
        result = json.loads(Path(settings.result_path).read_text(encoding='utf-8'))
        assert result['stages'] is True and result['musculature_stages']['label'] == manifest.LABEL
        expected = {f'{s}_{v}.png' for s in stages.STAGES for v in ('front', '3quarter', 'profile')}
        assert set(result['files']) == expected, sorted(result['files'])
        means = {}
        for stage in ('00_craniu', '04_Scalp', '06_piele'):
            image = bpy.data.images.load(str(Path(settings.result_path).parent / f'{stage}_front.png'),
                                         check_existing=False)
            try:
                pixels = np.empty(128 * 128 * 4, dtype=np.float32)
                image.pixels.foreach_get(pixels)
                means[stage] = pixels.reshape(128, 128, 4)[:, :, :3]
            finally:
                bpy.data.images.remove(image)
        red = {k: float((v[:, :, 0] - v[:, :, 1]).max()) for k, v in means.items()}
        assert red['04_Scalp'] > red['00_craniu'] + .1, red      # muscle colour appears with the layers
        assert np.abs(means['06_piele'] - means['00_craniu']).max() > .1
        print(f'BLENDER_MUSCULATURE_STAGE_CAPTURE_PASS: {len(expected)} images (7 stages x 3 views) from the '
              f'pinned skull and muscle set; muscle stages carry the generic-atlas label')
    finally:
        module.stop()
        for key, value in original.items():
            setattr(settings, key, value)


def run_musculature_checks(addon, directory):
    check_register_layers_and_stale(addon, directory)
    path = os.environ.get('GNM_MODEL_PATH')
    if not path:
        print('MUSCULATURE CHECK/C6 NOT TESTED: set GNM_MODEL_PATH')
        return
    check_zonal_check_c6(addon, directory, path)
