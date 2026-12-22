import numpy as np
from cranio.quality import (triangles_contact, self_contacts, geometry_quality,
                            sampled_bone_clearance, donor_surface_contacts)


def test_contact_sweep_matches_exhaustive_triangle_test():
    rng = np.random.default_rng(105)
    vertices = rng.normal(size=(240, 3)) + [4321, -5654, 3000]
    triangles = rng.permutation(len(vertices)).reshape(-1, 3)
    left, right = np.triu_indices(len(triangles), k=1)
    tri = vertices[triangles]
    hits = triangles_contact(tri[left], tri[right])
    expected = np.column_stack((left[hits], right[hits])).tolist()
    result = self_contacts(vertices, triangles)
    assert result['complete'] and expected and result['pairs'] == expected


def test_manual_contact_scope_baseline_budget_and_full_mesh_face_ids():
    triangle = np.array([[0., 0, 0], [1., 0, 0], [0, 1., 0]])
    vertices = np.vstack([triangle, triangle, triangle + [0, 0, 2], triangle])
    faces = np.arange(len(vertices)).reshape(-1, 3)
    exterior = np.ones(len(vertices), dtype=bool)
    exterior[0] = False
    final = vertices.copy()
    final[6:9, 2] = 0
    report = donor_surface_contacts(vertices, final, faces, exterior)
    assert report['status'] == 'assessed' and report['exterior_faces'] == 3
    assert report['donor']['pairs_found'] == 1 and report['result']['pairs_found'] == 3
    assert report['new_face_pairs'] == [[1, 2], [2, 3]]
    partial = donor_surface_contacts(vertices, final, faces, exterior, candidate_limit=1)
    assert partial['status'] == 'partial' and partial['new_face_pairs'] is None
    assert partial['donor']['complete'] and not partial['result']['complete']
    assert partial['result']['candidates_tested'] == 1
    final[6:9] = [2, 2, 2]
    partial = donor_surface_contacts(vertices, final, faces, exterior)
    assert partial['status'] == 'partial' and partial['comparable_faces'] == 2
    assert partial['new_face_pairs'] == []
    exterior[:] = False
    absent = donor_surface_contacts(vertices, final, faces, exterior)
    assert absent['status'] == 'not_assessed' and absent['new_face_pairs'] is None


def test_triangle_contact_coplanar_crossing_and_separated():
    a = np.array([[[0., 0, 0], [2, 0, 0], [0, 2, 0]]]*3)
    b = np.array([[[.2, .2, 0], [1, .2, 0], [.2, 1, 0]],
        [[.2, .2, -1], [.2, .2, 1], [.8, .8, 1]], [[3, 3, 0], [4, 3, 0], [3, 4, 0]]])
    assert triangles_contact(a, b).tolist() == [True, True, False]


def test_tiny_displacement_can_still_create_new_contacts():
    v = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0], [.1, .1, .01], [.8, .1, .01], [.1, .8, .01]])
    ts = np.array([[0, 1, 2], [3, 4, 5]])
    final = v.copy()
    final[3:, 2] = 0
    report = geometry_quality(v, v, final, ts, 'full')
    assert report['status'] == 'needs_review' and report['final']['new_contact_face_pairs'] == [[0, 1]]
    assert not self_contacts(final, ts, candidate_limit=0)['complete']
    assert self_contacts(v, np.array([[0, 1, 2], [0, 2, 3]]))['pairs'] == []


def test_reversed_triangle_normal_is_reported():
    v = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0]])
    report = geometry_quality(v, v, v[[0, 2, 1]], np.array([[0, 1, 2]]))
    assert report['status'] == 'needs_review' and report['final']['normal_reversed_faces'] == [0]


def test_clearance_detects_inward_surface():
    skin = np.array([[0., 0, 5], [10, 0, 5], [0, 10, 5]])
    ts, points, normals = np.array([[0, 1, 2]]), np.array([[1., 1, 0]]), np.array([[0., 0, 1]])
    assert sampled_bone_clearance(skin, ts, points, normals)['minimum_outward_clearance_mm'] == 5
    skin[:, 2] = -2
    assert sampled_bone_clearance(skin, ts, points, normals)['negative_clearance_count'] == 1


def test_full_checks_require_observed_bone_and_report_scope():
    from cranio.report import offline_qc_summary
    skin = np.array([[0., 0., 5.], [4., 0., 5.], [0., 4., 5.]])
    triangles = np.array([[0, 1, 2]])
    qc = geometry_quality(skin, skin, skin, triangles, mode='full')
    assert qc['status'] == 'incomplete_checks'
    assert qc['final']['bone_clearance']['status'] == 'not_assessed'
    report = dict(geometry_quality=qc, solver=dict(converged=True), warnings=[])
    assert 'QC: incomplete' in offline_qc_summary(report)
    # Earlier builds could attach a success label even when clearance was explicitly absent.
    qc['status'] = 'passed_full_checks'
    assert 'QC: incomplete' in offline_qc_summary(report)
    report['geometry_quality'] = geometry_quality(skin, skin, skin, triangles, 'full',
        skull_points=np.array([[1., 1., 0.]]), skull_normals=np.array([[0., 0., 1.]]))
    assert report['geometry_quality']['status'] == 'passed_full_checks'
    assert 'sample count: 1' in offline_qc_summary(report)
    report['solver']['converged'] = False
    assert 'QC: needs review' in offline_qc_summary(report) and 'did not converge' in offline_qc_summary(report)


def test_the_summary_says_how_much_skin_is_in_the_bone():
    from cranio.report import offline_qc_summary
    skin = np.array([[0., 0., 5.], [4., 0., 5.], [0., 4., 5.]])
    triangles = np.array([[0, 1, 2]])
    report = dict(geometry_quality=geometry_quality(skin, skin, skin, triangles), solver=dict(converged=True),
                  warnings=[])
    # A report written before the count keeps its text.
    assert offline_qc_summary(report) == 'QC: basic checks only · bone clearance not assessed'
    report['skin_in_bone'] = dict(count=1, reason=None, tolerance_mm=.05, within_mm=30.)
    assert offline_qc_summary(report) == 'QC: basic checks only · skin in bone: 1'
    report['skin_in_bone'].update(count=0)
    assert offline_qc_summary(report) == 'QC: basic checks only · skin in bone: 0'
    report['skin_in_bone'].update(count=None, reason='no bone supplied (--skull)')
    assert offline_qc_summary(report) == 'QC: basic checks only · skin in bone: not assessed'
    # The sampled clearance of a full check stays beside it.
    report['geometry_quality'] = geometry_quality(skin, skin, skin, triangles, 'full',
        skull_points=np.array([[1., 1., 0.]]), skull_normals=np.array([[0., 0., 1.]]))
    report['skin_in_bone'].update(count=2, reason=None)
    assert offline_qc_summary(report) == ('QC: passed full checks · bone clearance sample count: 1 '
                                          '· skin in bone: 2')
