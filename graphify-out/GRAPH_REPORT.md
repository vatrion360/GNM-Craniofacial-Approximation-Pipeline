# Graph Report - v21  (2026-11-23)

## Corpus Check
- 360 files · ~302,009 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4244 nodes · 12566 edges · 169 communities (155 shown, 14 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 518 edges (avg confidence: 0.87)
- Token cost: 1,058,368 input · 0 output

## Graph Freshness
- Built from commit: `d1550d76`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- GNM Model Backend
- Pipeline Integration Tests
- test_quality.py
- Tissue Table Selection
- Blender Craniometry Placement
- pipeline.py
- test_identity_subspace.py
- Uncertainty Ensemble Export
- Age & Tissue Context
- Validity Domain Checks
- test_tissue_directions.py
- Saved-Report Check Policy
- Approximation Record Builder
- Uncertainty Calibration
- pathlib
- Postfit Consistency Summary
- Standardized Capture Plan
- Anatomical Rule Engine
- Marker CSV I/O
- Saved-Fit Review Export
- Addon Fit & ICP Core
- Bone Coverage & Anomaly
- json
- test_fit_contract.py
- Validation Case Inventory
- Blender Postfit Mapping
- Blender Workflow Preview
- Linear Uncertainty (A2.3)
- Sagittal Profile Refinement
- tps.py
- Workflow UI Panels
- blender_reference_frame.py
- Rule Registry CLI
- test_provenance.py
- test_catalog.py
- Tissue Direction & Uncertainty Docs
- Marker Normals & Placement
- Fragment Proposal Review
- craniometry.py
- Scientific Basis Docs
- pytest
- Install & Release Gates
- Tissue Table Validation
- blender_smoke.py
- Addon Mesh & Vertex Picking
- Blender Articulation & Occlusion
- Rule Comparison API
- compute
- Local Spline (TPS) Backend
- _live_timer_tick
- Local Correction Preparation
- Changelog & Marker Sets
- Blender Record Capture Jobs
- Postfit Evaluation
- Record Job Runner
- TASK A4.1: Extended Bone References and Definition Review
- Workflow Readiness Registry
- Monte Carlo Identity Uncertainty
- Bone References & Frame Docs
- _core_module
- _request_refit
- atomic_text
- External Python Jobs
- Craniometry Tests
- Depth Weighting
- Craniometry & Romanian Guide
- Addon Setup & Tissue Operators
- Anatomical Rules Docs
- Approximation Record Docs
- Marker Depth Adjustment Docs
- Mesh Coherence Docs
- Audit & Local Correction Docs
- Rule Comparison CLI
- Marker Restoration & Lambda
- Cranial Features & Pose Docs
- FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda
- Addon Symmetry & Midsagittal
- Surface Normal Estimation
- canonical_label
- Placement Repeatability (Blender)
- blender_catalog_checks.py
- Approximation Record Tasks
- Bone-Skin Coherence
- TASK A4.3: Protocol-Defined Cranial Measurements
- test_workflow_menu.py
- blender_catalog_migration.py
- _gnm_live_on_load_post
- Surface Origin Tracking
- Profile Error Tests
- V21 Workflow Docs (RO)
- Presentation & Baseline Docs
- test_tissue_context.py
- Blender Performance Checks
- Blender Rule & Frame Checks
- Placement Atlas Rendering
- Marker Depth Adjustment
- Local Spline Docs
- Marker Protocol & Atlas Docs
- Saved-Fit Export Docs
- Tissue SD & Error Tasks
- NotConfigured
- Dental Consistency
- Marker Normals Docs
- Local Correction Core
- measurement_fit.py
- Directional Thickness Tests
- Bone Reference Registry Docs
- numpy
- Blender Rule Panel
- Bone Coverage Tests
- V19 Review & Lambda Fix
- test_label_aliases.py
- dense_correspondences
- A2 Uncertainty Tasks
- Regression Suite Manifest
- Blender Workflow Checks
- Addon Dual Viewports
- Blender Features Panel
- Offline Pipeline Docs
- anomaly.py
- Anomaly & Check Policy Docs
- Numerical Contract Docs
- Blender Articulation Checks
- Mandible Articulation Docs
- Preview Performance Docs
- Identity Subspace Docs
- test_extended_references.py
- Export Paths
- Rule Evidence Registry Docs
- Addon Dense Skull ICP
- blender_tissue_checks.py
- Fragment Proposals Docs
- Blender Restoration Patches
- A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty)
- Dental Consistency Docs
- Linear Uncertainty Docs
- Addon Standardized Captures
- Bone Acquisition Import
- Blender Mapping Invalidation
- Blender Hardening Checks
- Addon Mirror Reconstruct
- optimize.py
- Sagittal Profile Docs
- 5. Decizii
- blender_prior_audit.py
- fit_contract.py
- Articulation Panel
- cranio/__init__.py
- Project Metadata
- conftest.py
- fit_identity
- Compare Neutral / Selected Prior Blender operator
- test_preview_performance.py
- run_baseline.py
- GNM_OT_pick_distance_vertex
- donor_distances.py
- build_landmark_map.py
- GUIDED_SCENARIOS.md: Guided marker scenarios (B3)
- GNM_UL_cranial_measurements
- PropertyGroup
- GNM_PT_postfit
- GNM_UL_postfit
- GNM_PT_sensitivity
- offline_weight_table
- pose
- lock_runtime.py
- GNM_PT_craniometry
- control_residuals

## God Nodes (most connected - your core abstractions)
1. `sha256_file()` - 134 edges
2. `run_pipeline()` - 123 edges
3. `finite_array()` - 108 edges
4. `PipelineConfig` - 103 edges
5. `_json()` - 84 edges
6. `read_marker_csv()` - 82 edges
7. `atomic_text()` - 79 edges
8. `canonical_bytes()` - 78 edges
9. `GNMBackend` - 73 edges
10. `fit_identity()` - 62 edges

## Surprising Connections (you probably didn't know these)
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `5.3 Ce se elimină` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `Task 8b: Add-onul — migrarea scenelor vechi și confirmarea adâncimilor vechi (B1)` --references--> `_included_fit_markers()`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_export_landmark_json`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py

## Import Cycles
- 2-file cycle: `cranio/blender_workflow.py -> cranio/workflow_ui.py -> cranio/blender_workflow.py`
- 2-file cycle: `cranio/check_policy.py -> cranio/record.py -> cranio/check_policy.py`
- 2-file cycle: `cranio/record.py -> cranio/record_uncertainty.py -> cranio/record.py`
- 2-file cycle: `cranio/record.py -> cranio/validity_domain.py -> cranio/record.py`
- 3-file cycle: `cranio/blender_workflow.py -> cranio/workflow_ui.py -> cranio/workflow_expert.py -> cranio/blender_workflow.py`

## Hyperedges (group relationships)
- **A2 ensemble -> spread export -> empirical calibration chain** — docs_uncertainty_marker_error_propagation, docs_uncertainty_exports_spread_rms_mm, docs_uncertainty_calibration_empirical_radial_error_limit, cranio_uncertainty, cranio_uncertainty_export, cranio_calibration [EXTRACTED 1.00]
- **A2 Uncertainty Propagation, Export, Covariance and Calibration Chain** — docs_task_a2_1_monte_carlo_ensemble, docs_task_a2_2_ensemble_mean_sd_export, docs_task_a2_3_gaussian_posterior_covariance, docs_task_a2_4_spread_multiplier [EXTRACTED 1.00]
- **C1 descriptive bone screen scores** — docs_anomaly_screen_axis_obliquity, docs_anomaly_screen_vault_breadth_length, docs_anomaly_screen_vault_side_difference, docs_anomaly_screen_jaw_transverse_offset, docs_anomaly_screen_anterior_mandible_chord, docs_anomaly_screen_absent_reviewed_sites [EXTRACTED 1.00]
- **connected-area-pca-v1 normal estimation stages** — docs_marker_normals_connected_area_pca_v1, docs_marker_normals_connectivity_barriers, docs_marker_normals_area_weighted_quadrature, docs_marker_normals_huber_reweighting, docs_marker_normals_seed_winding_sign, docs_marker_normals_support_rejection_rules [EXTRACTED 1.00]
- **CSV v3 optional provenance metadata extensions** — docs_markers_marker_orientation, docs_markers_marker_depth_adjustments, docs_markers_craniometry_metadata, docs_markers_reference_frame_snapshot, docs_markers_feature_bone_references [EXTRACTED 1.00]
- **T0.3 bone-skin coherence diagnostics** — docs_mesh_coherence_skin_in_bone, docs_mesh_coherence_bone_without_skin_coverage, docs_mesh_coherence_regional_thickness, docs_mesh_coherence_profile_error [EXTRACTED 1.00]
- **Saved-fit Gated Export and Standardized Capture Flow** — docs_saved_fit_export_scientific_mode, docs_saved_fit_export_export_decision_json, docs_standardized_captures_frankfort_frame, docs_standardized_captures_orthographic_views, docs_standardized_captures_capture_manifest [EXTRACTED 1.00]
- **Implemented Numerical Fitting Stages** — docs_science_weighted_similarity_alignment, docs_science_ridge_identity_fitting, docs_science_conditional_loo_regularisation, docs_science_dense_constraints, docs_science_local_correction, docs_science_nasal_tangent_diagnostic [EXTRACTED 1.00]
- **A1 versioned tissue-table workflow (schema, replacement, SD weighting, source directions, posture)** — docs_tissue_tables_howto_tissue_table_schema, docs_tissue_scenarios_existing_axis_replacement, docs_tissue_scenarios_sd_weighting, docs_tissue_directions_source_direction_mode, docs_tissue_context_acquisition_posture [INFERRED 0.85]
- **Anatomical Rule Stack (A3.2-A3.4)** — cranio_rules_contracts, cranio_rules_engine, cranio_rules_comparison, cranio_blender_rules [INFERRED 0.85]
- **Approximation Record Export Chain (A5.1/A7.1)** — docs_task_a7_1_derived_approximation_record, docs_task_a7_1_links_monte_carlo_evidence_association, docs_task_a7_1_blender_saved_fit_record_panel, docs_task_a5_1_check_policy_gate [INFERRED 0.85]
- **Bone evidence provenance labelling (original / mirrored / donor / repaired / missing)** — docs_face_origin_gnm_bone_origin, docs_fragment_restoration_digitally_repaired_provenance, docs_craniometry_preservation_status, docs_dental_consistency_site_states, docs_guided_scenarios_guided_skull_scenario [INFERRED 0.85]
- **Fragmentary skull restoration workflow (regions, provenance, articulation, proposals)** — docs_fragment_restoration_region_patches, docs_fragment_restoration_mandibular_plane, docs_mandible_articulation_explicit_articulation, docs_fragment_proposals_landmark_proposals, docs_face_origin_face_provenance_panel [INFERRED 0.85]
- **Opt-in local correction stack (kernel, NumPy backend, B1.2 preparation, caps, Blender finalize)** — changelog_local_polyharmonic_correction, readme_numpy_local_spline, readme_local_correction_preparation, docs_audit_local_correction_caps, docs_blender_local_finalize_finalize_local_fit [INFERRED 0.85]
- **Mandibular Pose Review Workflow (A4.3-A4.6)** — docs_task_a4_3_mandibular_review_gate, docs_task_a4_5_reviewed_pose, docs_task_a4_6_reviewed_articulation_gate, docs_task_a4_6_pose_sensitivity_engine [INFERRED 0.85]
- **Saved-fit evidence and export chain** — readme_face_report_json, docs_approximation_record_derived_approximation_record, docs_check_policy_a5_1_saved_report_checks, readme_saved_fit_mesh_export_modes, readme_standardized_captures, readme_saved_fit_consistency, docs_blender_approximation_record_approximation_record_panel [INFERRED 0.85]
- **Explicit saved-fit external actions reusing the record/Blender job lifecycle** — docs_task_a7_2, docs_task_a7_3_1_scientific_export_mode, docs_task_a7_3_2_standardized_orthographic_captures, docs_task_b4_1_saved_fit_consistency_diagnostics, cranio_record_job, cranio_blender_record [INFERRED 0.85]
- **Case records embedded in marker CSV v3 metadata** — docs_craniometry_marker_csv_v3, docs_fragment_proposals_proposal_reviews_at_placement, docs_mandible_articulation_pose_event_record, docs_face_origin_origin_weight_policy, docs_guided_scenarios_guided_skull_scenario, docs_extended_bone_references_export_compatibility, docs_fragment_restoration_digitally_repaired_provenance [INFERRED 0.95]

## Communities (169 total, 14 thin omitted)

### Community 0 - "GNM Model Backend"
Cohesion: 0.06
Nodes (16): FaceModelBackend, FaceModelData, default_npz_path(), GNMBackend, main(), main(), main(), _fit_record() (+8 more)

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.04
Nodes (57): PipelineConfig, run_pipeline(), main(), test_invalid_age_fails_before_mesh_export(), test_fit_actions_reports_and_default_mesh_parity(), run(), test_offline_preserves_pose_record_and_does_not_rearticulate(), bundle() (+49 more)

### Community 2 - "test_quality.py"
Cohesion: 0.16
Nodes (15): deformation_metrics(), donor_surface_contacts(), geometry_quality(), _overlapping_boxes(), sampled_bone_clearance(), self_contacts(), triangles_contact(), offline_qc_summary() (+7 more)

### Community 3 - "Tissue Table Selection"
Cohesion: 0.08
Nodes (31): apply_selected_table(), scene_age_metadata(), MarkerTarget, apply_table(), empty_table(), load_table(), write_table(), table() (+23 more)

### Community 4 - "Blender Craniometry Placement"
Cohesion: 0.10
Nodes (29): changed(), clear_segment(), copy_bone_marker(), copy_recorded_point(), counterpart(), create_skin_control(), definition_changed(), _detach() (+21 more)

### Community 5 - "pipeline.py"
Cohesion: 0.04
Nodes (44): load_policy(), report_text(), check_landmark_consistency(), flag_outliers(), landmark_holdout(), export_heatmap_ply(), _heat_color(), finalize_snapshot() (+36 more)

### Community 6 - "test_identity_subspace.py"
Cohesion: 0.17
Nodes (13): validate_active_components(), stability_warnings(), names(), problem(), test_all_default_remains_exact_and_clip_counts_only_active_components(), test_backend_rejects_inconsistent_identity_metadata(), test_bad_subspace_is_rejected(), test_cli_defaults_to_all_and_accepts_head() (+5 more)

### Community 7 - "Uncertainty Ensemble Export"
Cohesion: 0.06
Nodes (45): export_obj(), export_bundle(), export_spread_ply(), main(), region_indices(), replay_vertices(), representative_indices(), _sample() (+37 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.14
Nodes (19): _case(), describe_age(), empty_estimate(), is_declared(), load_case_age(), main(), resolve(), validate_estimate() (+11 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (40): _hash(), assess(), case_template(), _count(), empty_domain(), _keys(), main(), _number() (+32 more)

### Community 10 - "test_tissue_directions.py"
Cohesion: 0.11
Nodes (20): DirectionManifest, load_directions(), main(), make_template(), _object(), resolve_direction(), _review(), test_bad_directions_fail_without_mutating_first_planned_row() (+12 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.06
Nodes (41): assess(), _configured(), empty_policy(), _geometry(), main(), _number(), _row(), _text() (+33 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.07
Nodes (41): build_record(), compile_record(), empty_limitations(), main(), _text(), _fit(), _strings(), summarize_link() (+33 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.10
Nodes (35): coverage_metrics(), empty_manifest(), evaluate_calibration(), fit_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys() (+27 more)

### Community 14 - "pathlib"
Cohesion: 0.09
Nodes (8): run_craniometry_checks(), run_feature_checks(), obj_record(), run_finalize_checks(), run_normal_checks(), run_postfit_checks(), run_queue_checks(), run_surface_origin_checks()

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.10
Nodes (35): build_summary(), validate(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize() (+27 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.08
Nodes (34): prepare_request(), read_result(), start(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings() (+26 more)

### Community 17 - "Anatomical Rule Engine"
Cohesion: 0.16
Nodes (14): predict(), _predict(), readiness(), _rows(), RuleRegistry, altered_registry(), test_ear_is_unused_not_an_assessed_inapplicable_case(), test_invalid_or_ambiguous_result() (+6 more)

### Community 18 - "Marker CSV I/O"
Cohesion: 0.09
Nodes (34): load_csv_targets(), read_marker_csv(), write_marker_csv_v2(), write_marker_csv_v3(), main(), Atomic marker export and source attribution, test_tissue_comparison_retains_same_age_audit(), _row() (+26 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.13
Nodes (33): canonical_bytes(), prepare_export_request(), export_bundle(), write(), validate(), main(), _read(), read_result() (+25 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.06
Nodes (25): _adaptive_lambda(), _check_external_python(), _compute_fit(), _dense_rows(), _draw_live_section(), _gerasimov_worker(), GNM_OT_check_python, GNMBoneSource (+17 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.12
Nodes (21): documented(), _clip_height(), _facet_areas(), _facet_ids(), measure_coverage(), _classify(), _selection(), barycentric_point() (+13 more)

### Community 22 - "json"
Cohesion: 0.06
Nodes (39): load_document(), main(), result_text(), unchanged(), validate_justification(), frozen_from_report(), _is_sha256(), main() (+31 more)

### Community 23 - "test_fit_contract.py"
Cohesion: 0.15
Nodes (9): normalized_dense_weights(), model_winding_flip(), PointQueryAdapter, sphere_problem(), test_normal_orientation_is_explicit(), test_preview_and_offline_match_nontrivial_dense_fit(), test_replicated_dense_rows_do_not_change_objective(), test_restricted_identity_retains_dense_objective_and_full_coefficient_order() (+1 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.12
Nodes (28): _csv(), distances(), _file(), _folder(), freeze(), _ids(), initialize(), inventory() (+20 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.10
Nodes (20): pick_in_view(), pick_vertex(), topology_matches(), apply_preview(), asset_for(), assign_uv(), checked_preview(), coordinates() (+12 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.07
Nodes (38): set_direction(), source_hashes(), apply_target(), assign_values(), checked_state(), confirm_legacy(), _edit(), _follow_entered_depth() (+30 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.11
Nodes (25): _covariance_config(), covariance_crosscheck(), fixed_pose_design(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error() (+17 more)

### Community 28 - "Sagittal Profile Refinement"
Cohesion: 0.11
Nodes (24): empty_manifest(), main(), _number(), prepare(), refine(), Profile Non-Worsening Acceptance Gates, Profile Manifest, Optional Profile Bone-Normal Targets (+16 more)

### Community 29 - "tps.py"
Cohesion: 0.25
Nodes (5): _kernel(), B1.1 NumPy polyharmonic solver and shared bounded correction (task record), Keyword-only spline backend selector (SciPy default), BLENDER_NUMPY_SPLINE_PARITY_PASS check, NumPy vs SciPy spline benchmark (700 centres, 17,821 vertices)

### Community 30 - "Workflow UI Panels"
Cohesion: 0.09
Nodes (31): legacy_depth(), bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, restoration(), tissue(), action() (+23 more)

### Community 31 - "blender_reference_frame.py"
Cohesion: 0.09
Nodes (16): attach_snapshot(), compute(), current_record(), GNM_OT_reference_frame, GNM_PT_reference_frame, GNMReferenceFrameSettings, camera_basis(), compute_frame() (+8 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.14
Nodes (21): empty_registry(), empty_rule(), load_registry(), validate_registry(), main(), test_readiness_is_deterministic_and_does_not_mutate_registry(), error_fixture(), reviewed_fixture() (+13 more)

### Community 33 - "test_provenance.py"
Cohesion: 0.13
Nodes (12): create(), _markers(), _publish(), bilateral_pairs(), _existing(), read_reviewed_map(), reviewed_vertices(), test_all_orbital_pairs_are_audited() (+4 more)

### Community 34 - "test_catalog.py"
Cohesion: 0.05
Nodes (43): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register() (+35 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.10
Nodes (31): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json) (+23 more)

### Community 36 - "Marker Normals & Placement"
Cohesion: 0.09
Nodes (16): calculate(), clear_preview(), export_record(), marker_source(), normal_frame(), receipt(), record_application(), show_preview() (+8 more)

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.06
Nodes (27): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+19 more)

### Community 38 - "craniometry.py"
Cohesion: 0.14
Nodes (16): _bool(), case_reference(), control_protocol(), measure(), Measurement, require_reference_definition(), resolve_controls(), _sha() (+8 more)

### Community 39 - "Scientific Basis Docs"
Cohesion: 0.09
Nodes (28): Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method, Gietzen et al. (2019) Dense Statistics of Soft Tissue Thickness, Google GNM Parametric Head Model (+20 more)

### Community 40 - "pytest"
Cohesion: 0.12
Nodes (22): diagnose(), deform(), _cross_matrix(), fit_pose(), weighted_umeyama(), test_official_asset_has_dental_anatomical_masks(), test_weighted_rank_accepts_planarity_but_rejects_effective_collinearity(), test_degenerate_alignment_fails() (+14 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.13
Nodes (19): Acceptance checks (pytest, build_addon, blender_smoke), T-FINAL release candidate (5.1.0rc1 / add-on 20.0.0), Release candidate verification procedure, GNM Scientific Markers Blender add-on (20.0.0), Release artifacts (gnm_cranio-5.1.0rc1.zip, wheel, sdist), T0.2 baseline comparison snapshot (baseline/5.0.0rc10), TASKS.md to Implementation Matrix, Validation and release gates (+11 more)

### Community 42 - "Tissue Table Validation"
Cohesion: 0.10
Nodes (28): export_csv(), import_csv(), main(), parse_table(), TissueTable, _validate(), validate_table(), test_user_tissue_table_and_direction_manifest_with_old_keys() (+20 more)

### Community 43 - "blender_smoke.py"
Cohesion: 0.04
Nodes (21): run_atlas_checks(), run_capture_checks(), run_dental_pick(), run_saved_dental(), run_depth_checks(), run_depth_undo_checks(), expect_cancel(), run_fragment_checks() (+13 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.10
Nodes (15): _case_name(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _gnm_collection(), _gnm_live_row_status(), GNM_OT_export_landmark_json, GNM_OT_pick_gnm_vertex, _label_to_vertex_map() (+7 more)

### Community 45 - "Blender Articulation & Occlusion"
Cohesion: 0.13
Nodes (26): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNMArticulationSettings, _json() (+18 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.14
Nodes (20): compare_prediction(), measure_and_compare(), _finite(), Prediction, RuleResult, Signed Scalar and Vector Residuals, cuts(), run() (+12 more)

### Community 47 - "compute"
Cohesion: 0.07
Nodes (47): compute_features(), definition_hash(), empty_config(), evaluate_geometry(), _length(), needs_frame(), _required(), units() (+39 more)

### Community 48 - "Local Spline (TPS) Backend"
Cohesion: 0.15
Nodes (20): bounded_tps_correction(), LinearPolyharmonic3D, sample(), scipy_field(), test_affine_reproduction_and_zero_field(), test_bad_chunk_sizes(), test_bad_evaluation_points(), test_chunking_empty_queries_and_detached_state() (+12 more)

### Community 49 - "_live_timer_tick"
Cohesion: 0.12
Nodes (14): _add_live_handler(), _apply_result(), _assert_prepared_current(), _bind_case(), _case_token(), _fingerprint(), _gnm_live_on_depsgraph(), _live_timer_tick() (+6 more)

### Community 50 - "Local Correction Preparation"
Cohesion: 0.18
Nodes (20): prepare_local_correction(), fixture(), legacy(), test_degenerate_selected_centres_fail_without_synthesizing_anatomy(), test_dense_region_labels_are_not_guessed(), test_detached_snapshot_and_repeat_apply_never_accumulate(), test_exact_legacy_selection_and_default_scipy_output(), test_exclusion_is_at_statistical_marker_not_target_and_strict_boundary() (+12 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.10
Nodes (28): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Guided skull scenarios, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261) (+20 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.10
Nodes (10): GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, poll_job(), _scene() (+2 more)

### Community 53 - "Postfit Evaluation"
Cohesion: 0.12
Nodes (16): evaluate(), load_asset(), pose_eyes(), PresentationAsset, rotation(), similarity_matrix(), asset(), call() (+8 more)

### Community 54 - "Record Job Runner"
Cohesion: 0.16
Nodes (16): _digest(), prepare_request(), read_result(), start_record(), test_bad_request_rejected_before_launch(), test_changed_result_not_displayed(), test_diagnostic_only_result_stays_diagnostic(), test_external_cli_uses_checkout_and_safe_unicode_paths() (+8 more)

### Community 55 - "TASK A4.1: Extended Bone References and Definition Review"
Cohesion: 0.18
Nodes (5): TASK A4.1: Extended Bone References and Definition Review, 12-Position Bone-Reference Catalogue, Marker CSV v3 Format, Definition Review Invalidation, run_extended_reference_checks()

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.14
Nodes (19): correspondence_key(), _carries_values(), case_checks(), diagnostic_checks(), digest(), donor_checks(), input_digest(), Issue (+11 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.13
Nodes (19): placement_config(), _truncated_depths(), test_placement_json_with_old_keys_is_keyed_by_new_ids(), run(), test_auto_lambda_is_refitted_in_every_sample(), test_cli_input_change_refuses_publication(), test_cli_reproducibility_safe_outputs_and_config_errors(), test_config_typo_and_unknown_marker_rejected() (+11 more)

### Community 58 - "Bone References & Frame Docs"
Cohesion: 0.10
Nodes (17): EXTENDED_BONE_REFERENCES.md: A4.1 optional extended bone-reference catalogue, Add Extended Bone References (+12, 34 positions), Add Feature Bone References (A4.3: Prosthion, Pogonion, Gonion; 38 rows), Marker CSV v3 (MARKERS.md), craniometry metadata (extended bone references), Marker CSV reader and pipeline validation, Feature bone references (pr, pg, go_R, go_L), Legacy v1/v2 CSV (gnm_landmark_index,x,y,z) (+9 more)

### Community 59 - "_core_module"
Cohesion: 0.11
Nodes (21): _autodetect_paths(), _bone_sources(), _build_snapshot(), _core_module(), _ensure_cranio(), _export_markers(), _export_registered_bones(), GNM_OT_export_csv (+13 more)

### Community 60 - "_request_refit"
Cohesion: 0.12
Nodes (7): GNM_OT_clear_gnm_override, GNM_OT_delete_marker, _on_dense_param_update(), _on_fit_settings_update(), _on_prior_selection_update(), _request_refit(), _update_tissue_depth()

### Community 61 - "atomic_text"
Cohesion: 0.10
Nodes (15): GNM_OT_sensitivity, GNMSensitivitySettings, atomic_text(), main(), _verified(), _angle(), empty_config(), geometry_frame() (+7 more)

### Community 62 - "External Python Jobs"
Cohesion: 0.14
Nodes (20): clean_environment(), executable_path(), inspect_python(), launch_error(), process_options(), start_pipeline(), start_consistency(), start_export() (+12 more)

### Community 63 - "Craniometry Tests"
Cohesion: 0.24
Nodes (15): case(), problem(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit(), test_endpoint_metadata_diagnostic_reports_only_the_failed_field(), test_final_scale_retains_distance_control_even_without_deformation_basis() (+7 more)

### Community 64 - "Depth Weighting"
Cohesion: 0.13
Nodes (17): marker_weights(), multiply_weights(), precision_factors(), region_factors(), parse_args(), expected_tps(), test_bad_effective_weight_is_not_silently_dropped(), test_cli_sd_preserves_case_targets_and_tps_confidence() (+9 more)

### Community 65 - "Craniometry & Romanian Guide"
Cohesion: 0.11
Nodes (30): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), --measurement-weight / --craniometry CLI options (+22 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.06
Nodes (15): GNM_OT_adjust_marker_depths, GNM_OT_apply_tissue_table, GNM_OT_audit_landmarks, GNM_OT_finalize_local, GNM_OT_import_setup, GNM_OT_load_live_model, GNM_OT_marker_normal, GNM_OT_next_unplaced (+7 more)

### Community 67 - "Anatomical Rules Docs"
Cohesion: 0.12
Nodes (22): Post-fit presentation copy (GNM UV, expressions, teeth, eyes), A3.2 rule contracts and unavailable-rule handling, Six bundled bibliographic leads (needs_verification), cranio.rules.engine.predict, Anatomical-rule evidence registry (A3.1), Guyomarc'h & Stephan (2012), NotConfigured, Prediction contract (+14 more)

### Community 68 - "Approximation Record Docs"
Cohesion: 0.12
Nodes (27): Nonadjacent exterior skin triangle contact check, 5.1.0rc1 T-FINAL release candidate (add-on 20.0.0), Explicit A2.1 Monte Carlo association (linked_uncalibrated_analysis), Derived approximation record (A7.1), Derived status (diagnostic_only / recorded_not_validated), Output SHA-256 integrity check, cranio.record build, approximation_record.json / approximation_record.txt / provenance.json (+19 more)

### Community 69 - "Marker Depth Adjustment Docs"
Cohesion: 0.10
Nodes (21): Percentage tissue-depth adjustment (18.1.0), Manual tissue-depth scenarios (MARKER_DEPTH_ADJUSTMENT.md), Depth adjustment selection checkboxes, Apply to Selected Depths operator, Depth adjustment audit history, Bone landmark columns (bone_x, bone_y, bone_z), Bone source provenance fields (bone_source_id, bone_source_geometry_sha256, articulation_reviewed), bone_status (observed/reconstructed/inferred/unspecified) (+13 more)

### Community 70 - "Mesh Coherence Docs"
Cohesion: 0.10
Nodes (19): Bone-skin coherence measurement T0.3 (MESH_COHERENCE.md), Barycentric triangle site specification, gnm.bone-coverage-review.v1 review file, Bone surface without skin coverage, Coherence inventory command (file hashes and mesh angles), gnm.coherence-review.v1 review file, Face mesh minimum triangle angle, Profile error against withheld skin reference (+11 more)

### Community 71 - "Audit & Local Correction Docs"
Cohesion: 0.12
Nodes (21): External Python executable check, Proper-rotation Umeyama alignment, Fit entry points (live preview, Finalize, Run Offline, CLI), Global scale estimation (weighted Umeyama), Historical repository audit (2026-09-25, b72fb73), Local correction displacement caps (8 mm / 15 mm scalp, 0.25 protected damping), Nasospinale_BazaNas / Acanthion 1.5 mm proximity pair, Limitations recorded in September 2026 (+13 more)

### Community 72 - "Rule Comparison CLI"
Cohesion: 0.10
Nodes (16): _protected_inputs(), _snapshot(), empty_map(), _fields(), main(), _model(), _triangles(), validate_map() (+8 more)

### Community 73 - "Marker Restoration & Lambda"
Cohesion: 0.20
Nodes (11): audit_landmarks(), duplicate_groups(), donor_half(), fit_reference_plane(), plane_values(), reflect_points(), test_count_based_regularization(), test_degenerate_plane_and_mixed_side_donor_are_rejected() (+3 more)

### Community 74 - "Cranial Features & Pose Docs"
Cohesion: 0.12
Nodes (18): jaw_transverse_offset score, A4.3 protocol-defined cranial features, anb_angle (A-N-B), Conditional placement intervals (conditional_uncalibrated), Feature configuration contract (ten feature rows), cranio.features template / compute, Feature geometry kinds (distance, ratio, angle, signed_angle, ...), gnathic_ratio (Ba-Pr / Ba-N) (+10 more)

### Community 75 - "FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda"
Cohesion: 0.24
Nodes (8): FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda, Audit Landmark Duplicates (GNM_Landmark_Audit), Caple (2018) Elliptical Fourier analysis of lateral skull profiles (thesis), Conditional LOO tuning, Digitally repaired marker provenance, Global half-skull mirroring (replaced), Landmark audit (48 registry labels / 48 distinct skin vertices), Observed bone sources registry (add-on 17)

### Community 76 - "Addon Symmetry & Midsagittal"
Cohesion: 0.10
Nodes (10): _compute_asymmetry_rows(), _fit_midsagittal_plane(), GNM_OT_asymmetry_report, GNM_OT_place_marker, GNM_OT_recenter_on_plane, GNM_OT_session_report, GNM_OT_toggle_plane_preview, _pair_label() (+2 more)

### Community 77 - "Surface Normal Estimation"
Cohesion: 0.21
Nodes (14): _closest_points(), estimate_normal(), grid(), near(), test_broken_edge_warns_but_does_not_invent_missing_surface(), test_invalid_or_unsupported_inputs_fail_explicitly(), test_narrow_fragment_cannot_supply_a_stable_plane(), test_nearby_disconnected_fragments_are_not_averaged() (+6 more)

### Community 78 - "canonical_label"
Cohesion: 0.05
Nodes (33): build_index_to_label(), encode_index(), canonical_label(), canonicalize_keys(), Landmark, load_catalog(), _row(), _unique_object() (+25 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.15
Nodes (13): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+5 more)

### Community 80 - "blender_catalog_checks.py"
Cohesion: 0.12
Nodes (25): check_depth_writers(), check_export_reimport(), check_fit_needs_entered_depth(), check_initialisation(), check_legacy_csv_import(), check_load_post(), check_migration_legacy_depths(), check_migration_rename_only() (+17 more)

### Community 81 - "Approximation Record Tasks"
Cohesion: 0.13
Nodes (9): Canonical A7 Record Consolidation (Pending), TASK A7.1: Derived Approximation Record, TASK A7.1 Increment 3: Blender Saved-Fit Record Export, Scene/File/Unregister Cleanup Hooks, TASK A7.1 Increment 2: Monte Carlo Evidence Association, A2.1 CLI Uncertainty Ensemble, Shared Model/CSV Hash and Prior-State Matching, Paired --uncertainty / --uncertainty-scenario Options (+1 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.28
Nodes (13): measure(), _surface_mesh(), saved_obj_mesh(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json(), test_invalid_ply_solid_declines_volume_score() (+5 more)

### Community 83 - "TASK A4.3: Protocol-Defined Cranial Measurements"
Cohesion: 0.07
Nodes (20): Official GNM Model SHA-256 Checksum, TASK A4.2: Reference Frame and Standardized Orientation, Capture Camera Restoration on Render Failure, Three-Point Frankfort Reference Frame, TASK A4.3: Protocol-Defined Cranial Measurements, A2 Per-Coordinate SD Contract, Bigonial Width, TASK A4.4: Reviewed Segmented Sagittal Profile Refinement (+12 more)

### Community 84 - "test_workflow_menu.py"
Cohesion: 0.12
Nodes (25): depth_entered(), evaluate(), is_used(), require_ready(), review_checks(), validate_exchange(), Task 6: Fluxul ghidat — catalogul e un meniu (A1), 5.4b Ce trebuie să acopere un caz [autor: „doar cei folosiți”] (+17 more)

### Community 85 - "blender_catalog_migration.py"
Cohesion: 0.13
Nodes (19): _guide(), _loads(), mark_current(), migrate_scene(), rename(), _pose_history(), _pose_record(), _rekey() (+11 more)

### Community 86 - "_gnm_live_on_load_post"
Cohesion: 0.15
Nodes (9): _case_vertices(), _gnm_live_on_load_post(), GNM_OT_cancel_offline, _normal_settings_changed(), register(), _saved_vertices(), _stop_offline(), unregister() (+1 more)

### Community 87 - "Surface Origin Tracking"
Cohesion: 0.11
Nodes (14): GNM_OT_dental_consistency, pick(), check(), _decode(), donor(), GNM_OT_surface_origin, metadata(), tag() (+6 more)

### Community 88 - "Profile Error Tests"
Cohesion: 0.30
Nodes (15): anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor(), test_documented_reference_access(), test_hash_mismatch_no_partial_cli_output() (+7 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.17
Nodes (17): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), Independent donor distance control (bone chord + signed adjustment), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package) (+9 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.10
Nodes (15): benchmark_numpy_spline.json local spline benchmark, Replaying an offline fit baseline (OFFLINE_BASELINE.md), Baseline snapshot 5.0.0rc10, environment.json numerical environment record, Baseline record mode (--record), Regression suite (examples/regression/suite.json), Blender preview benchmark (tools/blender_benchmark.py), performance_v18.json measurements (+7 more)

### Community 91 - "test_tissue_context.py"
Cohesion: 0.11
Nodes (16): age_text(), latest_context_messages(), table_source(), case_posture(), context_text(), describe_context(), normalized_posture(), test_context_absence_and_rendering() (+8 more)

### Community 93 - "Blender Rule & Frame Checks"
Cohesion: 0.15
Nodes (4): TASK A3.4: Blender Anatomical-Rule Inspection Panel, Shared-Core Parity Check, Layout, run_rule_checks()

### Community 94 - "Placement Atlas Rendering"
Cohesion: 0.15
Nodes (12): active_label(), clear(), draw(), GNM_OT_atlas_refresh, _key(), _reference(), reference_object(), register() (+4 more)

### Community 95 - "Marker Depth Adjustment"
Cohesion: 0.18
Nodes (7): adjusted_depth(), apply_adjustment(), audit_for(), _apply_changes(), history(), test_invalid_depth_change_is_rejected(), test_manual_percentage()

### Community 96 - "Local Spline Docs"
Cohesion: 0.17
Nodes (12): LOCAL_CORRECTION_PREPARATION.md: B1.2 shared preparation of local correction, Bounded local correction solver (tanh cap, protected damping; SciPy/NumPy backends), Integer face-cap truncation fix, marker_metadata.local_correction_preparation report record, B1.2 shared local-correction preparation (plan.apply / plan.record), B1.1 NumPy local-correction backend (NUMPY_LOCAL_SPLINE.md), B1 reversible Blender Finalize operator (pending), SciPy RBFInterpolator default backend (+4 more)

### Community 97 - "Marker Protocol & Atlas Docs"
Cohesion: 0.10
Nodes (23): Add Missing Markers operator, PDF-based marker protocol (PDF_PROTOCOL.md), Apply Table 2 Tissue Depths operator, Dense surface constraint regional offsets, Gerasimov nasal diagnostic (experimental), GNM skin vertex candidate map for added sites, Marker sets: Extended 48, Paper 32, Legacy 27, Rangel-de Lazaro et al. (2026) A face from the pre-Columbian Caribbean, Virtual Archaeology Review 17(34) (+15 more)

### Community 98 - "Saved-Fit Export Docs"
Cohesion: 0.15
Nodes (18): Reviewed Sagittal Plane, A7.3.1 Gated Labelled Saved-fit Mesh Export, Export Labelled Saved-fit Mesh (Blender), Check Override Reason (--allow-blocked / --check-override), Saved-fit Export Exit Codes (0 / 3 held / 2 invalid), export_decision.json Decision Marker, Illustrative Export Mode (ILLUSTRATIVE - NOT VALIDATED), Saved-fit Mesh Bundle Contract (face.obj, face.mtl, README, record) (+10 more)

### Community 99 - "Tissue SD & Error Tasks"
Cohesion: 0.27
Nodes (8): A1.4 Optional Tissue SD Weighting (Task Report), Inverse-SD-square Depth Weighting (--depth-weighting sd), Tissue Migration Regression Replay (seed 1902), A1.5 Selected-marker Tissue Measurement Directions (Task Report), Atomic Tissue Application Planner with Rollback, Reviewed Tissue Direction Manifest, A1.6 Tissue Estimator and Posture Metadata (Task Report), Supplied Tissue Estimator Audit (shorth / 75-shormax)

### Community 100 - "NotConfigured"
Cohesion: 0.11
Nodes (8): NotConfigured, predict(), predict(), predict(), predict(), TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure, Needs-Verification Bibliographic Leads, Pending Numerical A3.2 Formulas

### Community 101 - "Dental Consistency"
Cohesion: 0.19
Nodes (9): _asset(), compare(), _metric(), _obj(), run(), _save(), template(), geometry_lines() (+1 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.15
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "Local Correction Core"
Cohesion: 0.13
Nodes (8): _indices(), _near_markers(), _positive(), PreparedCorrection, B1.2 Shared local-correction preparation (task record), BLENDER_LOCAL_PREPARATION_PASS check, Base-vs-branch byte-identical end-to-end comparison, Fractional scalp cap preservation (integer-array truncation fix)

### Community 104 - "measurement_fit.py"
Cohesion: 0.36
Nodes (4): differences(), linear_rows(), prepare(), test_distance_jacobian_matches_finite_differences_at_nonunit_scale()

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.15
Nodes (17): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Shared acquisition frame (+9 more)

### Community 107 - "numpy"
Cohesion: 0.09
Nodes (17): closed_manifold(), point_distances(), rigid_delta(), check_surfaces(), _inside(), _gaussian(), nearest(), Out (+9 more)

### Community 108 - "Blender Rule Panel"
Cohesion: 0.12
Nodes (5): draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines()

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "V19 Review & Lambda Fix"
Cohesion: 0.16
Nodes (13): Adaptive Lambda clip(base * 48 / n_used), --strict Provenance Check, TASKS.md Analysis and Revised Plan (V19 Review), Adaptive Lambda Reported as fixed, Revised Definition of Done, Empty Tissue Source Accepted in Strict Mode, Head-only Identity Subspace (A4.7), Non-atomic CSV Export Before Validation (+5 more)

### Community 111 - "test_label_aliases.py"
Cohesion: 0.18
Nodes (14): _reviewed(), _row(), test_old_and_new_spelling_give_identical_targets(), test_reviewed_map_with_old_keys_resolves_to_new_ids(), test_same_marker_under_old_and_new_label_rejected(), test_unknown_label_passes_through(), test_v3_old_labels_read_as_new_ids(), test_workflow_exchange_is_validated_on_the_original_labels() (+6 more)

### Community 112 - "dense_correspondences"
Cohesion: 0.17
Nodes (9): dense_fit_weights(), compute_vertex_normals(), dense_correspondences(), solve(), LossConfig, fit_preview(), Shared Preview/Offline Fit Objective, test_dense_precision_follows_sampling_and_does_not_renormalize() (+1 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.17
Nodes (16): A2.1 Seeded Marker-error Propagation (Task Report), Seeded Monte Carlo Marker-error Ensemble, Paired Prior Scenarios, Uncertainty Benchmark (200 draws, synthetic 0.2 mm SD), A2.2 Ensemble Mean, SD Fields and Representative Samples (Task Report), Ensemble Mean OBJ and Coordinate-SD PLY Export, Representative Sample Selection (beta centroid / farthest-point), Staged Export Publication with Hash Rechecks (+8 more)

### Community 114 - "Regression Suite Manifest"
Cohesion: 0.13
Nodes (14): cases, protocol, alignment_protocol, error_definition, fit_settings_sha256, model_sha256, pooling, prediction_kind (+6 more)

### Community 115 - "Blender Workflow Checks"
Cohesion: 0.19
Nodes (7): offline(), blocked(), check_case_geometry(), check_marker_guidance(), operator(), check_viewport_status(), run()

### Community 116 - "Addon Dual Viewports"
Cohesion: 0.19
Nodes (5): _gnm_live_objects(), GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay, _sync_gnm_to_right_local_view(), _view3d_areas_sorted()

### Community 117 - "Blender Features Panel"
Cohesion: 0.15
Nodes (3): GNM_OT_features, GNM_PT_features, GNMFeatureSettings

### Community 118 - "Offline Pipeline Docs"
Cohesion: 0.15
Nodes (16): Head-only identity subspace (--identity-subspace head), Tissue-source placeholder rejection, Demographic prior activation, Dense facial offsets and scalp depth, Experimental demographic-prior NPZs, Dense skull constraints (experimental), Identity-prior audit (A6, --prior-compare), Conditional linear covariance diagnostic (cranio.linear_uncertainty) (+8 more)

### Community 119 - "anomaly.py"
Cohesion: 0.19
Nodes (15): _dentition(), _geometry(), _number(), screen(), template(), _validate(), inputs(), rule() (+7 more)

### Community 120 - "Anomaly & Check Policy Docs"
Cohesion: 0.22
Nodes (10): absent_reviewed_sites score, Anomaly policy (--anomaly-policy: flag / reduce / exclude), anterior_mandible_chord score, axis_obliquity score, C1 descriptive bone screens, dentition_observation case metadata, vault_breadth_length score, vault_side_difference score (+2 more)

### Community 121 - "Numerical Contract Docs"
Cohesion: 0.17
Nodes (9): Weighted Ridge Identity Fitting with Radial Huber Reweighting, Numerical Contract and Scientific Traceability (5.0.0rc4), Geometry QC (--geometry-qc basic / full), Experimental Markerless ICP, Observed Bone Sources Registry, Reviewed Landmark Map (schema_version 1), Sampled Bone Clearance Check, Template Bilateral Asymmetry Tolerance (0.25 mm) (+1 more)

### Community 122 - "Blender Articulation Checks"
Cohesion: 0.25
Nodes (3): error(), run_articulation_checks(), run_articulation_undo()

### Community 123 - "Mandible Articulation Docs"
Cohesion: 0.29
Nodes (9): Export Measurements JSON, Marker CSV v3, Craniometry schema 1 / CSV v3 extended-reference compatibility, Separate mandibular plane / Mandible articulated with cranium, MANDIBLE_ARTICULATION.md: Explicit mandibular articulation (A4.5), Explicit mandibular articulation (operator-chosen rigid pose), Append-only pose event / Export Pose Session JSON, RIGID_ATOL = 2e-5 rigidity tolerance (+1 more)

### Community 124 - "Preview Performance Docs"
Cohesion: 0.31
Nodes (5): Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Single settled refit per depth batch (Live), Blender preview performance 18.0.1 (PERFORMANCE.md), Bone-only change refit suppression, V18 Windows preview slowdown

### Community 125 - "Identity Subspace Docs"
Cohesion: 0.35
Nodes (10): IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), IMPLEMENTATION_PROGRESS.md: V19 implementation progress, A1.1 Versioned tissue-table exchange, A1.2 Preserve defaults as versioned tissue data (legacy_hardcoded.json, var2026_table2.json), A1.3 Explicit selected-marker scenarios and table comparison (+2 more)

### Community 126 - "test_extended_references.py"
Cohesion: 0.22
Nodes (9): empty_document(), point(), test_aliases_cannot_double_count_same_bone_point(), test_missing_and_reconstructed_do_not_become_observed(), test_new_points_accept_independent_fragments_and_keep_14_chords(), test_new_points_cannot_enable_unregistered_skin_measurements(), test_review_requires_nonplaceholder_definition_and_source(), test_v3_metadata_roundtrip_and_offline_mesh_identity() (+1 more)

### Community 127 - "Export Paths"
Cohesion: 0.14
Nodes (11): default_folder(), error_message(), export_file(), export_folder(), image_stem(), _path(), publish_captures(), Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md) (+3 more)

### Community 128 - "Rule Evidence Registry Docs"
Cohesion: 0.25
Nodes (10): Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API, Fixed Feature Geometric Operators, Native-topology World-mm OBJ Input, Reviewed Feature Mapping (feature_map.json), Source-missing Rule Stubs (not_configured), Traffic-light Threshold Policy (abs_z / max_abs_coordinate_z), A3.1 Anatomical-rule Evidence Registry (Task Report) (+2 more)

### Community 129 - "Addon Dense Skull ICP"
Cohesion: 0.20
Nodes (4): _build_dense_set(), GNM_OT_icp_deform, _on_dense_toggle_update(), _refresh_dense_set()

### Community 130 - "blender_tissue_checks.py"
Cohesion: 0.19
Nodes (7): run_context_checks(), run_direction_checks(), make_scene(), run_offline_weighting_checks(), run_tissue_checks(), run_tissue_undo_checks(), write_user_table()

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "Blender Restoration Patches"
Cohesion: 0.31
Nodes (3): build_patch(), check_source(), protected_surface()

### Community 133 - "A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty)"
Cohesion: 0.50
Nodes (4): A/B manual placement repeatability, A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty), Empirical error-limit calibration (cranio.calibration), Ensemble spread export (cranio.uncertainty_export)

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.23
Nodes (14): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown) (+6 more)

### Community 135 - "Linear Uncertainty Docs"
Cohesion: 0.44
Nodes (7): LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check, A2.3 conditional linear covariance diagnostic, Assumptions JSON (pose, observation and prior covariance), Estimator covariance K C K^T, Independent Monte Carlo covariance check (PCG64), Posterior covariance S, Per-vertex coordinate SD and spread_rms_mm

### Community 136 - "Addon Standardized Captures"
Cohesion: 0.29
Nodes (3): _estimate_facial_axes(), GNM_OT_capturi_standardizate, _render_documentation_still()

### Community 137 - "Bone Acquisition Import"
Cohesion: 0.43
Nodes (5): flatten(), frame_before_import(), import_bones(), read_matrix(), source_frame()

### Community 138 - "Blender Mapping Invalidation"
Cohesion: 0.20
Nodes (7): invalidate(), reset(), invalidate(), reset(), geometry_changed(), unregister(), unregister()

### Community 139 - "Blender Hardening Checks"
Cohesion: 0.25
Nodes (3): run_icp_score_check(), run_map_checks(), run_source_checks()

### Community 140 - "Addon Mirror Reconstruct"
Cohesion: 0.29
Nodes (3): _get_or_create_material(), GNM_OT_mirror_reconstruct, _region_plane()

### Community 141 - "optimize.py"
Cohesion: 0.16
Nodes (7): _distance_rows(), robust_w(), huber_downweight(), _irls_weights(), _per_component_lambda(), robust_alignment(), test_single_huber_layer_does_not_stop_on_unchanged_coefficients()

### Community 142 - "Sagittal Profile Docs"
Cohesion: 0.38
Nodes (6): Optional Reviewed Sagittal Profile (A4.4), Profile Acceptance Gates (baseline_retained), Profile Constraint Manifest (schema 1), Reviewed Profile Sample (bone point, depth, SD), Profile Segments (Glabella to Menton), Revised Ten-batch Development Plan

### Community 143 - "5. Decizii"
Cohesion: 0.18
Nodes (10): _add_marker(), _encode_index(), GNM_OT_init_markers, 5.1 Conținutul catalogului [autor], 5.3 Ce se elimină, 5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”], 5.5 Vârfurile GNM pentru pozițiile noi [autor: „stabilește tu punctele”], 5.6 Compatibilitate și migrare [propunere] (+2 more)

### Community 144 - "blender_prior_audit.py"
Cohesion: 0.21
Nodes (5): import_comparison(), load_comparison(), _read(), _surface(), test_missing_completion_marker_rejected()

### Community 145 - "fit_contract.py"
Cohesion: 0.17
Nodes (4): balanced_indices(), FitInfo, FitResult, test_budget_reallocation_has_no_duplicates()

### Community 147 - "cranio/__init__.py"
Cohesion: 0.12
Nodes (4): make_view(), test_degenerate_or_undeclared_frame_fails(), test_reference_catalogue_keeps_each_marker_and_its_own_source(), test_view_orientation_and_projection_round_trip()

### Community 149 - "conftest.py"
Cohesion: 0.23
Nodes (5): model_file(), raw_v3_writer(), ready_state(), ready_state_data(), user_tissue_table()

### Community 150 - "fit_identity"
Cohesion: 0.22
Nodes (7): fit_identity(), _symmetry_rows(), weighted_geometry(), test_symmetric_basis_has_no_symmetry_penalty(), test_failed_draw_aborts_and_nonconvergence_retained(), failure(), limited()

### Community 151 - "Compare Neutral / Selected Prior Blender operator"
Cohesion: 0.24
Nodes (8): Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects, Compare Neutral / Selected Prior Blender operator, Prior comparison bundle (<PREFIX>_prior_compare/), diagnostic_only_nonconverged status, Experimental identity prior (--prior), --prior-compare paired fit

### Community 152 - "test_preview_performance.py"
Cohesion: 0.28
Nodes (3): loo_select_lambda(), test_loo_factorizes_once_per_landmark(), test_loo_path_matches_independent_augmented_solves()

### Community 153 - "run_baseline.py"
Cohesion: 0.39
Nodes (4): main(), run_suite(), test_baseline_replay_and_drift(), test_incomplete_or_redirected_run_never_publishes()

### Community 155 - "donor_distances.py"
Cohesion: 0.29
Nodes (3): condition(), issue(), Fit manual cu donor GNM si deformare RBF

### Community 157 - "GUIDED_SCENARIOS.md: Guided marker scenarios (B3)"
Cohesion: 0.60
Nodes (5): GUIDED_SCENARIOS.md: Guided marker scenarios (B3), cranio/data/scenarios.json (weights labelled calibrate), Case rules JSON (exclude, weights, required_policy_ids), Guided skull scenario (Preview / Apply Marker Rules), Scenario profiles: Complete, Partial/mixed, Mandible absent, Deformed

### Community 159 - "PropertyGroup"
Cohesion: 0.40
Nodes (4): GNMCranialBinding, GNMCranialPoint, GNMCranialSettings, GNMDonorDistance

### Community 164 - "pose"
Cohesion: 0.50
Nodes (3): robust_weights(), update_scale(), pose()

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check`, `PCL normal-estimation documentation`, `BLENDER_LOCAL_PREPARATION_PASS check` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1172 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Numerical Contract and Scientific Traceability (5.0.0rc4)` connect `Numerical Contract Docs` to `GNM Model Backend`, `Marker Protocol & Atlas Docs`, `Saved-Fit Export Docs`, `Marker Depth Adjustment Docs`, `Scientific Basis Docs`, `Install & Release Gates`, `V19 Review & Lambda Fix`, `dense_correspondences`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `GNM Model Backend` be split into smaller, more focused modules?**
  _Cohesion score 0.06093189964157706 - nodes in this community are weakly interconnected._
- **Why does `sha256_file()` connect `json` to `GNM Model Backend`, `Pipeline Integration Tests`, `Tissue Table Selection`, `pipeline.py`, `Uncertainty Ensemble Export`, `Bone Acquisition Import`, `Validity Domain Checks`, `Saved-Report Check Policy`, `Approximation Record Builder`, `Uncertainty Calibration`, `Marker CSV I/O`, `Saved-Fit Review Export`, `Bone Coverage & Anomaly`, `conftest.py`, `Validation Case Inventory`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `Sagittal Profile Refinement`, `blender_reference_frame.py`, `test_provenance.py`, `Rule Comparison API`, `Postfit Evaluation`, `atomic_text`, `Craniometry Tests`, `Rule Comparison CLI`, `Dental Consistency`, `Blender Rule Panel`, `Blender Features Panel`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.040313549832026875 - nodes in this community are weakly interconnected._
- **Why does `RuleResult` connect `Rule Comparison API` to `Rule Comparison CLI`, `Anatomical Rule Engine`, `NotConfigured`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `Tissue Table Selection` be split into smaller, more focused modules?**
  _Cohesion score 0.0815686274509804 - nodes in this community are weakly interconnected._