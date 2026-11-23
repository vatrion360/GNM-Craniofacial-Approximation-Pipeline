# Graph Report - v21  (2026-11-23)

## Corpus Check
- 352 files · ~281,304 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4010 nodes · 11981 edges · 149 communities (144 shown, 5 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 467 edges (avg confidence: 0.86)
- Token cost: 1,058,368 input · 0 output

## Community Hubs (Navigation)
- GNM Model Backend
- Pipeline Integration Tests
- Fit Quality & Finalize
- Tissue Table Selection
- Blender Craniometry Placement
- Core Pipeline & Landmarks
- Identity Fitting Optimizer
- Uncertainty Ensemble Export
- Age & Tissue Context
- Validity Domain Checks
- Tissue Tables & Prior Compare
- Saved-Report Check Policy
- Approximation Record Builder
- Uncertainty Calibration
- Blender Smoke Checks
- Postfit Consistency Summary
- Standardized Capture Plan
- Anatomical Rule Engine
- Marker CSV I/O
- Saved-Fit Review Export
- Addon Fit & ICP Core
- Bone Coverage & Anomaly
- Prior Audit (A6)
- Dense Correspondence Contract
- Validation Case Inventory
- Blender Postfit Mapping
- Blender Workflow Preview
- Linear Uncertainty (A2.3)
- Sagittal Profile Refinement
- Landmark Proposals & TPS
- Workflow UI Panels
- Reference Frame
- Rule Registry CLI
- Protocol & Provenance
- Guided Scenarios
- Tissue Direction & Uncertainty Docs
- Marker Normals & Placement
- Fragment Proposal Review
- Craniometry Measurement
- Scientific Basis Docs
- Manual Donor Fit (RBF)
- Install & Release Gates
- Tissue Table Validation
- Blender Baseline Checks
- Addon Mesh & Vertex Picking
- Blender Articulation & Occlusion
- Rule Comparison API
- Pose Sensitivity
- Local Spline (TPS) Backend
- Addon Live Preview Timer
- Local Correction Preparation
- Changelog & Marker Sets
- Blender Record Capture Jobs
- Postfit Evaluation
- Record Job Runner
- Rule Contract Tasks (A3-A4)
- Workflow Readiness Registry
- Monte Carlo Identity Uncertainty
- Bone References & Frame Docs
- Addon Marker Placement
- Addon Refit & Prior Loading
- Mandibular Pose Sensitivity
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
- Fragment Restoration Docs
- Addon Symmetry & Midsagittal
- Surface Normal Estimation
- Offline Reconstruct Entry
- Placement Repeatability (Blender)
- Cranial Features Compute
- Approximation Record Tasks
- Bone-Skin Coherence
- Features & Frame Tasks
- Benchmarks & Demographic Prior
- Repeatability Reports
- Addon Offline Fit Snapshot
- Surface Origin Tracking
- Profile Error Tests
- V21 Workflow Docs (RO)
- Presentation & Baseline Docs
- Blender Depth & Fragment Checks
- Blender Performance Checks
- Blender Rule & Frame Checks
- Placement Atlas Rendering
- Marker Depth Adjustment
- Local Spline Docs
- Marker Protocol & Atlas Docs
- Saved-Fit Export Docs
- Tissue SD & Error Tasks
- Blender Bone Sources
- Dental Consistency
- Marker Normals Docs
- Local Correction Core
- Measurement Fit Solver
- Directional Thickness Tests
- Bone Reference Registry Docs
- Mandibular Articulation
- Blender Rule Panel
- Bone Coverage Tests
- V19 Review & Lambda Fix
- Blender Reference Frame
- Calibration & Validation Protocol
- A2 Uncertainty Tasks
- Regression Suite Manifest
- Blender Workflow Checks
- Addon Dual Viewports
- Blender Features Panel
- Offline Pipeline Docs
- Anomaly Screen Tests
- Anomaly & Check Policy Docs
- Numerical Contract Docs
- Blender Articulation Checks
- Mandible Articulation Docs
- Preview Performance Docs
- Identity Subspace Docs
- Benchmark & Provenance
- Export Paths
- Rule Evidence Registry Docs
- Addon Dense Skull ICP
- V21 Rewrite Plan
- Fragment Proposals Docs
- Blender Restoration Patches
- Prior & Uncertainty Changelog
- Dental Consistency Docs
- Linear Uncertainty Docs
- Addon Standardized Captures
- Bone Acquisition Import
- Blender Mapping Invalidation
- Blender Hardening Checks
- Addon Mirror Reconstruct
- Placement Repeatability Docs
- Sagittal Profile Docs
- Blender Spline Checks
- Workflow Marker Status
- Blender Prior Audit Checks
- Articulation Panel
- Landmark Atlas Tests
- Project Metadata

## God Nodes (most connected - your core abstractions)
1. `sha256_file()` - 136 edges
2. `run_pipeline()` - 125 edges
3. `PipelineConfig` - 106 edges
4. `finite_array()` - 106 edges
5. `GNMBackend` - 89 edges
6. `_json()` - 84 edges
7. `atomic_text()` - 79 edges
8. `canonical_bytes()` - 78 edges
9. `_run_pipeline()` - 67 edges
10. `read_marker_csv()` - 66 edges

## Surprising Connections (you probably didn't know these)
- `B1.2 shared local-correction preparation (plan.apply / plan.record)` --references--> `dense_correspondences()`  [INFERRED]
  docs/LOCAL_CORRECTION_PREPARATION.md → cranio/geometry.py
- `TASK A4.5: Explicit Mandibular Articulation` --references--> `fit_identity()`  [INFERRED]
  docs/TASK_A4_5.md → cranio/optimize.py
- `validate_thresholds()` --implements--> `Optional Sourced Threshold Policies`  [INFERRED]
  cranio/rules/comparison.py → docs/TASK_A3_3.md
- `validate_map()` --implements--> `Strict Topology/Index Checks`  [INFERRED]
  cranio/rules/comparison.py → docs/TASK_A3_3.md
- `compare_prediction()` --implements--> `Signed Scalar and Vector Residuals`  [INFERRED]
  cranio/rules/comparison.py → docs/TASK_A3_3.md

## Import Cycles
- 2-file cycle: `cranio/blender_workflow.py -> cranio/workflow_ui.py -> cranio/blender_workflow.py`
- 2-file cycle: `cranio/record.py -> cranio/record_uncertainty.py -> cranio/record.py`
- 2-file cycle: `cranio/record.py -> cranio/validity_domain.py -> cranio/record.py`
- 2-file cycle: `cranio/check_policy.py -> cranio/record.py -> cranio/check_policy.py`
- 3-file cycle: `cranio/blender_workflow.py -> cranio/workflow_ui.py -> cranio/workflow_expert.py -> cranio/blender_workflow.py`

## Hyperedges (group relationships)
- **Saved-fit evidence and export chain** — readme_face_report_json, docs_approximation_record_derived_approximation_record, docs_check_policy_a5_1_saved_report_checks, readme_saved_fit_mesh_export_modes, readme_standardized_captures, readme_saved_fit_consistency, docs_blender_approximation_record_approximation_record_panel [INFERRED 0.85]
- **C1 descriptive bone screen scores** — docs_anomaly_screen_axis_obliquity, docs_anomaly_screen_vault_breadth_length, docs_anomaly_screen_vault_side_difference, docs_anomaly_screen_jaw_transverse_offset, docs_anomaly_screen_anterior_mandible_chord, docs_anomaly_screen_absent_reviewed_sites [EXTRACTED 1.00]
- **Opt-in local correction stack (kernel, NumPy backend, B1.2 preparation, caps, Blender finalize)** — changelog_local_polyharmonic_correction, readme_numpy_local_spline, readme_local_correction_preparation, docs_audit_local_correction_caps, docs_blender_local_finalize_finalize_local_fit [INFERRED 0.85]
- **Bone evidence provenance labelling (original / mirrored / donor / repaired / missing)** — docs_face_origin_gnm_bone_origin, docs_fragment_restoration_digitally_repaired_provenance, docs_craniometry_preservation_status, docs_dental_consistency_site_states, docs_guided_scenarios_guided_skull_scenario [INFERRED 0.85]
- **Case records embedded in marker CSV v3 metadata** — docs_craniometry_marker_csv_v3, docs_fragment_proposals_proposal_reviews_at_placement, docs_mandible_articulation_pose_event_record, docs_face_origin_origin_weight_policy, docs_guided_scenarios_guided_skull_scenario, docs_extended_bone_references_export_compatibility, docs_fragment_restoration_digitally_repaired_provenance [INFERRED 0.95]
- **Fragmentary skull restoration workflow (regions, provenance, articulation, proposals)** — docs_fragment_restoration_region_patches, docs_fragment_restoration_mandibular_plane, docs_mandible_articulation_explicit_articulation, docs_fragment_proposals_landmark_proposals, docs_face_origin_face_provenance_panel [INFERRED 0.85]
- **T0.3 bone-skin coherence diagnostics** — docs_mesh_coherence_skin_in_bone, docs_mesh_coherence_bone_without_skin_coverage, docs_mesh_coherence_regional_thickness, docs_mesh_coherence_profile_error [EXTRACTED 1.00]
- **CSV v3 optional provenance metadata extensions** — docs_markers_marker_orientation, docs_markers_marker_depth_adjustments, docs_markers_craniometry_metadata, docs_markers_reference_frame_snapshot, docs_markers_feature_bone_references [EXTRACTED 1.00]
- **connected-area-pca-v1 normal estimation stages** — docs_marker_normals_connected_area_pca_v1, docs_marker_normals_connectivity_barriers, docs_marker_normals_area_weighted_quadrature, docs_marker_normals_huber_reweighting, docs_marker_normals_seed_winding_sign, docs_marker_normals_support_rejection_rules [EXTRACTED 1.00]
- **Implemented Numerical Fitting Stages** — docs_science_weighted_similarity_alignment, docs_science_ridge_identity_fitting, docs_science_conditional_loo_regularisation, docs_science_dense_constraints, docs_science_local_correction, docs_science_nasal_tangent_diagnostic [EXTRACTED 1.00]
- **A2 Uncertainty Propagation, Export, Covariance and Calibration Chain** — docs_task_a2_1_monte_carlo_ensemble, docs_task_a2_2_ensemble_mean_sd_export, docs_task_a2_3_gaussian_posterior_covariance, docs_task_a2_4_spread_multiplier [EXTRACTED 1.00]
- **Saved-fit Gated Export and Standardized Capture Flow** — docs_saved_fit_export_scientific_mode, docs_saved_fit_export_export_decision_json, docs_standardized_captures_frankfort_frame, docs_standardized_captures_orthographic_views, docs_standardized_captures_capture_manifest [EXTRACTED 1.00]
- **Anatomical Rule Stack (A3.2-A3.4)** — cranio_rules_contracts, cranio_rules_engine, cranio_rules_comparison, cranio_blender_rules [INFERRED 0.85]
- **Mandibular Pose Review Workflow (A4.3-A4.6)** — docs_task_a4_3_mandibular_review_gate, docs_task_a4_5_reviewed_pose, docs_task_a4_6_reviewed_articulation_gate, docs_task_a4_6_pose_sensitivity_engine [INFERRED 0.85]
- **Approximation Record Export Chain (A5.1/A7.1)** — docs_task_a7_1_derived_approximation_record, docs_task_a7_1_links_monte_carlo_evidence_association, docs_task_a7_1_blender_saved_fit_record_panel, docs_task_a5_1_check_policy_gate [INFERRED 0.85]
- **A2 ensemble -> spread export -> empirical calibration chain** — docs_uncertainty_marker_error_propagation, docs_uncertainty_exports_spread_rms_mm, docs_uncertainty_calibration_empirical_radial_error_limit, cranio_uncertainty, cranio_uncertainty_export, cranio_calibration [EXTRACTED 1.00]
- **A1 versioned tissue-table workflow (schema, replacement, SD weighting, source directions, posture)** — docs_tissue_tables_howto_tissue_table_schema, docs_tissue_scenarios_existing_axis_replacement, docs_tissue_scenarios_sd_weighting, docs_tissue_directions_source_direction_mode, docs_tissue_context_acquisition_posture [INFERRED 0.85]
- **Explicit saved-fit external actions reusing the record/Blender job lifecycle** — docs_task_a7_2, docs_task_a7_3_1_scientific_export_mode, docs_task_a7_3_2_standardized_orthographic_captures, docs_task_b4_1_saved_fit_consistency_diagnostics, cranio_record_job, cranio_blender_record [INFERRED 0.85]

## Communities (149 total, 5 thin omitted)

### Community 0 - "GNM Model Backend"
Cohesion: 0.05
Nodes (25): FaceModelBackend, FaceModelData, build_index_to_label(), encode_index(), GNMBackend, main(), main(), main() (+17 more)

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.05
Nodes (50): PipelineConfig, run_pipeline(), read_exported_vertices(), test_tissue_comparison_retains_same_age_audit(), run(), test_offline_preserves_pose_record_and_does_not_rearticulate(), bundle(), case() (+42 more)

### Community 2 - "Fit Quality & Finalize"
Cohesion: 0.06
Nodes (40): extremum(), get_group_positions(), rigid_delta(), finalize_snapshot(), build_protected_mask(), build_scalp_mask(), _symmetry_rows(), deformation_metrics() (+32 more)

### Community 3 - "Tissue Table Selection"
Cohesion: 0.07
Nodes (47): apply_selected_table(), MarkerTarget, apply_table(), load_directions(), empty_table(), load_table(), write_table(), table() (+39 more)

### Community 4 - "Blender Craniometry Placement"
Cohesion: 0.06
Nodes (39): changed(), clear_segment(), copy_bone_marker(), copy_recorded_point(), counterpart(), create_skin_control(), definition_changed(), _detach() (+31 more)

### Community 5 - "Core Pipeline & Landmarks"
Cohesion: 0.06
Nodes (26): load_policy(), report_text(), check_landmark_consistency(), check_side_swap(), flag_outliers(), build_face_dense_regions(), build_vertex_region_map(), card() (+18 more)

### Community 6 - "Identity Fitting Optimizer"
Cohesion: 0.07
Nodes (29): landmark_holdout(), FitInfo, FitResult, active_components(), validate_active_components(), fit_identity(), robust_w(), huber_downweight() (+21 more)

### Community 7 - "Uncertainty Ensemble Export"
Cohesion: 0.06
Nodes (37): export_heatmap_ply(), _heat_color(), load_skull_samples(), _fit(), export_bundle(), export_spread_ply(), main(), region_indices() (+29 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.08
Nodes (34): age_text(), _case(), describe_age(), empty_estimate(), is_declared(), load_case_age(), main(), resolve() (+26 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (41): _hash(), validate_report(), assess(), case_template(), _count(), empty_domain(), _keys(), main() (+33 more)

### Community 10 - "Tissue Tables & Prior Compare"
Cohesion: 0.06
Nodes (22): offline_weight_table(), scene_age_metadata(), selected_table_path(), atomic_text(), main(), _checked_report(), run_comparison(), unchanged() (+14 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.07
Nodes (35): assess(), _configured(), empty_policy(), _geometry(), main(), _number(), _row(), _text() (+27 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.08
Nodes (40): build_record(), compile_record(), empty_limitations(), main(), _strings(), summarize_link(), validate_limitations(), test_record_and_blender_request_preserve_default_and_input() (+32 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.10
Nodes (35): coverage_metrics(), empty_manifest(), evaluate_calibration(), fit_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys() (+27 more)

### Community 14 - "Blender Smoke Checks"
Cohesion: 0.08
Nodes (16): run_atlas_checks(), run_context_checks(), run_direction_checks(), run_normal_checks(), run_postfit_checks(), run_profile_external(), run_profile_options(), run_proposal_checks() (+8 more)

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.10
Nodes (35): build_summary(), validate(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize() (+27 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.10
Nodes (29): prepare_request(), read_result(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings(), main() (+21 more)

### Community 17 - "Anatomical Rule Engine"
Cohesion: 0.09
Nodes (19): NotConfigured, predict(), predict(), _predict(), readiness(), _rows(), predict(), RuleRegistry (+11 more)

### Community 18 - "Marker CSV I/O"
Cohesion: 0.09
Nodes (34): load_csv_targets(), read_marker_csv(), write_marker_csv_v2(), write_marker_csv_v3(), reference_metadata(), validate_exchange(), _row(), test_failed_export_preserves_destination_and_cleans_temporary() (+26 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.11
Nodes (35): prepare_export_request(), export_bundle(), unchanged(), validate(), write(), validate(), geometry_lines(), main() (+27 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.06
Nodes (26): _adaptive_lambda(), _case_vertices(), _check_external_python(), _compute_fit(), _dense_rows(), _encode_index(), _gerasimov_worker(), _gnm_live_row_status() (+18 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.11
Nodes (26): _dentition(), documented(), _geometry(), _number(), screen(), _validate(), _clip_height(), _facet_areas() (+18 more)

### Community 22 - "Prior Audit (A6)"
Cohesion: 0.07
Nodes (26): import_comparison(), load_comparison(), _read(), _surface(), validate_justification(), Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects (+18 more)

### Community 23 - "Dense Correspondence Contract"
Cohesion: 0.07
Nodes (22): balanced_indices(), dense_fit_weights(), normalized_dense_weights(), compute_vertex_normals(), _cross2(), dense_correspondences(), extract_nasal_profile(), _fit_line_pca() (+14 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.11
Nodes (29): _json(), _unique_object(), _csv(), distances(), _file(), _folder(), freeze(), _ids() (+21 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.07
Nodes (22): pick_in_view(), pick_vertex(), topology_matches(), apply_preview(), asset_for(), assign_uv(), checked_preview(), coordinates() (+14 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.12
Nodes (30): source_hashes(), apply_target(), assign_values(), checked_state(), diagnose(), _edit(), exterior_clearance(), geometry_receipt() (+22 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.11
Nodes (25): _covariance_config(), covariance_crosscheck(), fixed_pose_design(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error() (+17 more)

### Community 28 - "Sagittal Profile Refinement"
Cohesion: 0.10
Nodes (25): empty_manifest(), main(), _number(), prepare(), refine(), TASK A4.4: Reviewed Segmented Sagittal Profile Refinement, Profile Non-Worsening Acceptance Gates, Profile Manifest (+17 more)

### Community 29 - "Landmark Proposals & TPS"
Cohesion: 0.10
Nodes (16): held_out_errors(), _project(), propose(), apply(), assess(), _kernel(), finite_array(), validate_points() (+8 more)

### Community 30 - "Workflow UI Panels"
Cohesion: 0.11
Nodes (26): bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, restoration(), tissue(), action(), case() (+18 more)

### Community 31 - "Reference Frame"
Cohesion: 0.09
Nodes (23): attach_snapshot(), units(), validate_config(), _angle(), camera_basis(), compute_frame(), empty_config(), geometry_frame() (+15 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.12
Nodes (22): empty_registry(), empty_rule(), load_registry(), validate_registry(), main(), test_readiness_is_deterministic_and_does_not_mutate_registry(), error_fixture(), reviewed_fixture() (+14 more)

### Community 33 - "Protocol & Provenance"
Cohesion: 0.09
Nodes (21): create(), _markers(), _publish(), bilateral_pairs(), pair_label(), read_reviewed_map(), reviewed_vertices(), load_prior() (+13 more)

### Community 34 - "Guided Scenarios"
Cohesion: 0.12
Nodes (23): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register() (+15 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.10
Nodes (31): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json) (+23 more)

### Community 36 - "Marker Normals & Placement"
Cohesion: 0.09
Nodes (17): calculate(), clear_preview(), export_record(), marker_source(), normal_frame(), receipt(), record_application(), set_direction() (+9 more)

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.09
Nodes (19): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+11 more)

### Community 38 - "Craniometry Measurement"
Cohesion: 0.12
Nodes (22): _bool(), case_reference(), empty_document(), load_document(), measure(), Measurement, require_reference_definition(), resolve_controls() (+14 more)

### Community 39 - "Scientific Basis Docs"
Cohesion: 0.09
Nodes (28): Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method, Gietzen et al. (2019) Dense Statistics of Soft Tissue Thickness, Google GNM Parametric Head Model (+20 more)

### Community 40 - "Manual Donor Fit (RBF)"
Cohesion: 0.11
Nodes (18): condition(), deform(), _gaussian(), _cross_matrix(), fit_pose(), weighted_umeyama(), read_values(), value_errors() (+10 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.10
Nodes (26): Post-fit Presentation / GNM UV (19.0.0), INSTALL.md: Installation and offline preparation, Acceptance checks (pytest, build_addon, blender_smoke), Air-gapped installation kit (wheelhouse), google/GNM upstream repository, Official GNM v3 model gnm_head.npz (17,821 vertices, 253 identity dims, SHA-256 e3710378...), requirements-tested-py312.txt hash-locked runtime, Post-fit presentation: native GNM controls and UVs (POSTFIT_PRESENTATION.md) (+18 more)

### Community 42 - "Tissue Table Validation"
Cohesion: 0.14
Nodes (22): export_csv(), import_csv(), main(), _validate(), validate_table(), sample(), test_atomic_writes_keep_destination_on_failure(), test_bundled_id_resolution_and_no_external_schema_fetch() (+14 more)

### Community 43 - "Blender Baseline Checks"
Cohesion: 0.10
Nodes (11): main(), run_suite(), test_baseline_replay_and_drift(), test_incomplete_or_redirected_run_never_publishes(), run_craniometry_checks(), run_dental_pick(), run_saved_dental(), run_feature_checks() (+3 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.09
Nodes (16): _apply_result(), _case_name(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _gnm_collection(), GNM_OT_export_landmark_json, GNM_OT_pick_gnm_vertex, _label_to_vertex_map() (+8 more)

### Community 45 - "Blender Articulation & Occlusion"
Cohesion: 0.16
Nodes (23): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNMArticulationSettings, _json() (+15 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.15
Nodes (19): compare_prediction(), measure_and_compare(), _finite(), Prediction, RuleResult, cuts(), run(), test_bad_mapping_rejected() (+11 more)

### Community 47 - "Pose Sensitivity"
Cohesion: 0.17
Nodes (23): definition_hash(), _json(), compute(), empty_config(), main(), pose_matrix(), add_profile(), case_data() (+15 more)

### Community 48 - "Local Spline (TPS) Backend"
Cohesion: 0.16
Nodes (20): bounded_tps_correction(), LinearPolyharmonic3D, sample(), scipy_field(), test_affine_reproduction_and_zero_field(), test_bad_chunk_sizes(), test_bad_evaluation_points(), test_chunking_empty_queries_and_detached_state() (+12 more)

### Community 49 - "Addon Live Preview Timer"
Cohesion: 0.09
Nodes (16): _add_live_handler(), _bind_case(), _case_token(), _export_markers(), _fingerprint(), _gnm_live_on_depsgraph(), _gnm_live_on_load_post(), GNM_OT_recenter_on_plane (+8 more)

### Community 50 - "Local Correction Preparation"
Cohesion: 0.17
Nodes (20): prepare_local_correction(), fixture(), legacy(), test_degenerate_selected_centres_fail_without_synthesizing_anatomy(), test_dense_region_labels_are_not_guessed(), test_detached_snapshot_and_repeat_apply_never_accumulate(), test_exact_legacy_selection_and_default_scipy_output(), test_exclusion_is_at_statistical_marker_not_target_and_strict_boundary() (+12 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.10
Nodes (28): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261), Rangel-de Lazaro et al. (2026), Table 2 (+20 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.10
Nodes (10): GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, poll_job(), _scene() (+2 more)

### Community 53 - "Postfit Evaluation"
Cohesion: 0.12
Nodes (16): evaluate(), load_asset(), pose_eyes(), PresentationAsset, rotation(), similarity_matrix(), asset(), call() (+8 more)

### Community 54 - "Record Job Runner"
Cohesion: 0.13
Nodes (19): _digest(), prepare_request(), read_result(), start_consistency(), start_export(), _start_module(), start_record(), test_bad_request_rejected_before_launch() (+11 more)

### Community 55 - "Rule Contract Tasks (A3-A4)"
Cohesion: 0.11
Nodes (14): TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure, Needs-Verification Bibliographic Leads, Official GNM Model SHA-256 Checksum, Pending Numerical A3.2 Formulas, TASK A3.3: Measurement and Comparison Foundation, Case-Input Adapters (Pending), Euclidean Widths and World-mm Positions, Signed Scalar and Vector Residuals (+6 more)

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.12
Nodes (22): issue(), correspondence_key(), case_checks(), diagnostic_checks(), digest(), donor_checks(), evaluate(), input_digest() (+14 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.12
Nodes (21): _fit_record(), monte_carlo_identity(), placement_config(), _truncated_depths(), run(), test_auto_lambda_is_refitted_in_every_sample(), test_config_typo_and_unknown_marker_rejected(), test_depth_and_placement_geometry() (+13 more)

### Community 58 - "Bone References & Frame Docs"
Cohesion: 0.11
Nodes (17): EXTENDED_BONE_REFERENCES.md: A4.1 optional extended bone-reference catalogue, Add Extended Bone References (+12, 34 positions), Add Feature Bone References (A4.3: Prosthion, Pogonion, Gonion; 38 rows), Marker CSV v3 (MARKERS.md), craniometry metadata (extended bone references), Marker CSV reader and pipeline validation, Feature bone references (pr, pg, go_R, go_L), Legacy v1/v2 CSV (gnm_landmark_index,x,y,z) (+9 more)

### Community 59 - "Addon Marker Placement"
Cohesion: 0.11
Nodes (17): _assert_prepared_current(), _bone_sources(), _core_module(), _draw_live_section(), _export_registered_bones(), GNM_OT_export_csv, GNM_OT_marker_normal, GNM_OT_prepare_skull (+9 more)

### Community 60 - "Addon Refit & Prior Loading"
Cohesion: 0.08
Nodes (13): _autodetect_paths(), _ensure_cranio(), GNM_OT_clear_gnm_override, GNM_OT_delete_marker, GNM_OT_load_live_model, _load_gnm_model(), _load_prior(), _on_dense_param_update() (+5 more)

### Community 61 - "Mandibular Pose Sensitivity"
Cohesion: 0.09
Nodes (9): GNM_OT_sensitivity, GNM_PT_sensitivity, GNMSensitivitySettings, _classification(), pose_parameters(), TASK A4.6: Explicit Mandibular Pose Sensitivity, Mandibular Pose Sensitivity Scenario Engine, Optional Profile Bone-Normal Targets (+1 more)

### Community 62 - "External Python Jobs"
Cohesion: 0.16
Nodes (17): start(), clean_environment(), executable_path(), inspect_python(), launch_error(), process_options(), start_pipeline(), test_actual_python_probe_ignores_embedded_python_paths() (+9 more)

### Community 63 - "Craniometry Tests"
Cohesion: 0.18
Nodes (20): control_protocol(), control_residuals(), case(), problem(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit() (+12 more)

### Community 64 - "Depth Weighting"
Cohesion: 0.14
Nodes (16): marker_weights(), multiply_weights(), precision_factors(), region_factors(), expected_tps(), test_bad_effective_weight_is_not_silently_dropped(), test_cli_sd_preserves_case_targets_and_tps_confidence(), test_formula_fallback_and_source_audit() (+8 more)

### Community 65 - "Craniometry & Romanian Guide"
Cohesion: 0.15
Nodes (22): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), --measurement-weight / --craniometry CLI options (+14 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.08
Nodes (10): GNM_OT_adjust_marker_depths, GNM_OT_apply_paper_tissues, GNM_OT_apply_tissue_table, GNM_OT_finalize_local, GNM_OT_import_setup, GNM_OT_next_unplaced, GNM_OT_region_add, GNM_OT_region_remove (+2 more)

### Community 67 - "Anatomical Rules Docs"
Cohesion: 0.10
Nodes (24): Post-fit presentation copy (GNM UV, expressions, teeth, eyes), A3.2 rule contracts and unavailable-rule handling, Six bundled bibliographic leads (needs_verification), cranio.rules.engine.predict, Anatomical-rule evidence registry (A3.1), Guyomarc'h & Stephan (2012), NotConfigured, Prediction contract (+16 more)

### Community 68 - "Approximation Record Docs"
Cohesion: 0.17
Nodes (23): Guided skull scenarios, 5.1.0rc1 T-FINAL release candidate (add-on 20.0.0), Explicit A2.1 Monte Carlo association (linked_uncalibrated_analysis), Derived approximation record (A7.1), Derived status (diagnostic_only / recorded_not_validated), cranio.record build, approximation_record.json / approximation_record.txt / provenance.json, Operator-approved RO/EN limitations (+15 more)

### Community 69 - "Marker Depth Adjustment Docs"
Cohesion: 0.10
Nodes (21): Percentage tissue-depth adjustment (18.1.0), Manual tissue-depth scenarios (MARKER_DEPTH_ADJUSTMENT.md), Depth adjustment selection checkboxes, Apply to Selected Depths operator, Depth adjustment audit history, Bone landmark columns (bone_x, bone_y, bone_z), Bone source provenance fields (bone_source_id, bone_source_geometry_sha256, articulation_reviewed), bone_status (observed/reconstructed/inferred/unspecified) (+13 more)

### Community 70 - "Mesh Coherence Docs"
Cohesion: 0.10
Nodes (19): Bone-skin coherence measurement T0.3 (MESH_COHERENCE.md), Barycentric triangle site specification, gnm.bone-coverage-review.v1 review file, Bone surface without skin coverage, Coherence inventory command (file hashes and mesh angles), gnm.coherence-review.v1 review file, Face mesh minimum triangle angle, Profile error against withheld skin reference (+11 more)

### Community 71 - "Audit & Local Correction Docs"
Cohesion: 0.12
Nodes (21): Proper-rotation Umeyama alignment, Nonadjacent exterior skin triangle contact check, Fit entry points (live preview, Finalize, Run Offline, CLI), Global scale estimation (weighted Umeyama), Historical repository audit (2026-09-25, b72fb73), Local correction displacement caps (8 mm / 15 mm scalp, 0.25 protected damping), Nasospinale_BazaNas / Acanthion 1.5 mm proximity pair, Limitations recorded in September 2026 (+13 more)

### Community 72 - "Rule Comparison CLI"
Cohesion: 0.13
Nodes (13): _protected_inputs(), _snapshot(), empty_map(), _fields(), main(), _model(), _triangles(), validate_map() (+5 more)

### Community 73 - "Marker Restoration & Lambda"
Cohesion: 0.13
Nodes (15): duplicate_groups(), selected_lambda(), adaptive_lambda(), tuning_key(), donor_half(), fit_reference_plane(), plane_values(), reflect_points() (+7 more)

### Community 74 - "Cranial Features & Pose Docs"
Cohesion: 0.11
Nodes (19): jaw_transverse_offset score, A4.3 protocol-defined cranial features, anb_angle (A-N-B), Conditional placement intervals (conditional_uncalibrated), Feature configuration contract (ten feature rows), cranio.features template / compute, Feature geometry kinds (distance, ratio, angle, signed_angle, ...), gnathic_ratio (Ba-Pr / Ba-N) (+11 more)

### Community 75 - "Fragment Restoration Docs"
Cohesion: 0.15
Nodes (18): FACE_ORIGIN.md: Track which bone surface supplied a landmark, Copy Aligned External Donor Region, Face provenance and donor regions, gnm_bone_origin face attribute (1 original, 2 mirrored, 3 donor), Mark All Faces of Active Preserved Bone as Original, gnm.origin-factors.v1 case factors JSON, FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda, Audit Landmark Duplicates (GNM_Landmark_Audit) (+10 more)

### Community 76 - "Addon Symmetry & Midsagittal"
Cohesion: 0.12
Nodes (9): _compute_asymmetry_rows(), _fit_midsagittal_plane(), GNM_OT_asymmetry_report, GNM_OT_place_marker, GNM_OT_session_report, GNM_OT_toggle_plane_preview, _pair_label(), _plane_markers() (+1 more)

### Community 77 - "Surface Normal Estimation"
Cohesion: 0.21
Nodes (14): _closest_points(), estimate_normal(), grid(), near(), test_broken_edge_warns_but_does_not_invent_missing_surface(), test_invalid_or_unsupported_inputs_fail_explicitly(), test_narrow_fragment_cannot_supply_a_stable_plane(), test_nearby_disconnected_fragments_are_not_averaged() (+6 more)

### Community 78 - "Offline Reconstruct Entry"
Cohesion: 0.13
Nodes (13): default_npz_path(), main(), initial_tissue_source(), Offline outputs (statistical OBJ, final OBJ, heatmap PLY, stats TXT, report JSON), --strict traceability mode, main(), parse_args(), test_default_catalogue_does_not_claim_to_be_applied_to_case() (+5 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.15
Nodes (13): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+5 more)

### Community 80 - "Cranial Features Compute"
Cohesion: 0.15
Nodes (17): compute_features(), empty_config(), _verified(), case(), configure_error(), spec(), test_blank_config_and_catalogue(), test_cli_roundtrip_no_overwrite() (+9 more)

### Community 81 - "Approximation Record Tasks"
Cohesion: 0.13
Nodes (10): _text(), TASK A7.1: Derived Approximation Record, TASK A7.1 Increment 3: Blender Saved-Fit Record Export, Scene/File/Unregister Cleanup Hooks, TASK A7.1 Increment 2: Monte Carlo Evidence Association, A2.1 CLI Uncertainty Ensemble, Shared Model/CSV Hash and Prior-State Matching, Paired --uncertainty / --uncertainty-scenario Options (+2 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.20
Nodes (15): _classify(), measure(), saved_obj_mesh(), export_obj(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json() (+7 more)

### Community 83 - "Features & Frame Tasks"
Cohesion: 0.14
Nodes (10): evaluate_geometry(), _length(), needs_frame(), _required(), TASK A4.2: Reference Frame and Standardized Orientation, Capture Camera Restoration on Render Failure, Three-Point Frankfort Reference Frame, TASK A4.3: Protocol-Defined Cranial Measurements (+2 more)

### Community 84 - "Benchmarks & Demographic Prior"
Cohesion: 0.15
Nodes (4): main(), main(), run_capture_checks(), main()

### Community 85 - "Repeatability Reports"
Cohesion: 0.20
Nodes (13): for_uncertainty(), paired_report(), _session(), _text(), main(), metadata(), pair(), test_a2_consumes_report_only_with_documented_model() (+5 more)

### Community 86 - "Addon Offline Fit Snapshot"
Cohesion: 0.11
Nodes (11): _build_snapshot(), GNM_OT_audit_landmarks, GNM_OT_cancel_offline, GNM_OT_run_offline, _included_fit_markers(), _marker_terms(), _offline_poll(), _profile_offline_arguments() (+3 more)

### Community 87 - "Surface Origin Tracking"
Cohesion: 0.16
Nodes (10): _decode(), donor(), GNM_OT_surface_origin, tag(), terms(), apply_sd(), digest(), policy() (+2 more)

### Community 88 - "Profile Error Tests"
Cohesion: 0.26
Nodes (16): paired_points(), anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor(), test_documented_reference_access() (+8 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.17
Nodes (17): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), Independent donor distance control (bone chord + signed adjustment), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package) (+9 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.11
Nodes (13): benchmark_numpy_spline.json local spline benchmark, Replaying an offline fit baseline (OFFLINE_BASELINE.md), Baseline snapshot 5.0.0rc10, environment.json numerical environment record, Baseline record mode (--record), Regression suite (examples/regression/suite.json), Hierarchical linear blend skinning for eye rotation, GNM Head v3 asset (17,821 vertices, 35,324 triangles) (+5 more)

### Community 91 - "Blender Depth & Fragment Checks"
Cohesion: 0.11
Nodes (6): run_depth_checks(), run_depth_undo_checks(), run_extended_reference_checks(), expect_cancel(), run_fragment_checks(), run_lambda_checks()

### Community 93 - "Blender Rule & Frame Checks"
Cohesion: 0.11
Nodes (3): run_reference_frame_checks(), Layout, run_rule_checks()

### Community 94 - "Placement Atlas Rendering"
Cohesion: 0.17
Nodes (11): active_label(), clear(), draw(), GNM_OT_atlas_refresh, _key(), _reference(), reference_object(), register() (+3 more)

### Community 95 - "Marker Depth Adjustment"
Cohesion: 0.16
Nodes (8): adjusted_depth(), apply_adjustment(), audit_for(), _apply_changes(), history(), latest_context_messages(), test_invalid_depth_change_is_rejected(), test_manual_percentage()

### Community 96 - "Local Spline Docs"
Cohesion: 0.17
Nodes (12): LOCAL_CORRECTION_PREPARATION.md: B1.2 shared preparation of local correction, Bounded local correction solver (tanh cap, protected damping; SciPy/NumPy backends), Integer face-cap truncation fix, marker_metadata.local_correction_preparation report record, B1.2 shared local-correction preparation (plan.apply / plan.record), B1.1 NumPy local-correction backend (NUMPY_LOCAL_SPLINE.md), B1 reversible Blender Finalize operator (pending), SciPy RBFInterpolator default backend (+4 more)

### Community 97 - "Marker Protocol & Atlas Docs"
Cohesion: 0.14
Nodes (17): Add Missing Markers operator, PDF-based marker protocol (PDF_PROTOCOL.md), Apply Table 2 Tissue Depths operator, Dense surface constraint regional offsets, Gerasimov nasal diagnostic (experimental), GNM skin vertex candidate map for added sites, Marker sets: Extended 48, Paper 32, Legacy 27, Rangel-de Lazaro et al. (2026) A face from the pre-Columbian Caribbean, Virtual Archaeology Review 17(34) (+9 more)

### Community 98 - "Saved-Fit Export Docs"
Cohesion: 0.15
Nodes (18): Reviewed Sagittal Plane, A7.3.1 Gated Labelled Saved-fit Mesh Export, Export Labelled Saved-fit Mesh (Blender), Check Override Reason (--allow-blocked / --check-override), Saved-fit Export Exit Codes (0 / 3 held / 2 invalid), export_decision.json Decision Marker, Illustrative Export Mode (ILLUSTRATIVE - NOT VALIDATED), Saved-fit Mesh Bundle Contract (face.obj, face.mtl, README, record) (+10 more)

### Community 99 - "Tissue SD & Error Tasks"
Cohesion: 0.16
Nodes (14): A1.4 Optional Tissue SD Weighting (Task Report), Inverse-SD-square Depth Weighting (--depth-weighting sd), Tissue Migration Regression Replay (seed 1902), A1.5 Selected-marker Tissue Measurement Directions (Task Report), Atomic Tissue Application Planner with Rollback, Reviewed Tissue Direction Manifest, A1.6 Tissue Estimator and Posture Metadata (Task Report), Supplied Tissue Estimator Audit (shorth / 75-shormax) (+6 more)

### Community 100 - "Blender Bone Sources"
Cohesion: 0.16
Nodes (7): GNM_OT_dental_consistency, pick(), evaluated_geometry(), sample_surface(), source_geometry(), check(), metadata()

### Community 101 - "Dental Consistency"
Cohesion: 0.19
Nodes (11): _asset(), compare(), main(), _metric(), _obj(), result_text(), run(), _save() (+3 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.15
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "Local Correction Core"
Cohesion: 0.13
Nodes (8): _indices(), _near_markers(), _positive(), PreparedCorrection, B1.2 Shared local-correction preparation (task record), BLENDER_LOCAL_PREPARATION_PASS check, Base-vs-branch byte-identical end-to-end comparison, Fractional scalp cap preservation (integer-array truncation fix)

### Community 104 - "Measurement Fit Solver"
Cohesion: 0.16
Nodes (10): differences(), linear_rows(), prepare(), robust_weights(), update_scale(), _distance_rows(), pose(), solve() (+2 more)

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.17
Nodes (16): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Table 3 craniometry catalogue (22 bone references, 14 chords) (+8 more)

### Community 107 - "Mandibular Articulation"
Cohesion: 0.16
Nodes (8): closed_manifold(), point_distances(), _inside(), TASK A4.5: Explicit Mandibular Articulation, Explicit Mandibular Articulation, Stale Placement/Pose/Geometry Signatures, test_open_surface_not_assumed_closed(), test_partial_reference_distances()

### Community 108 - "Blender Rule Panel"
Cohesion: 0.14
Nodes (5): draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines()

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "V19 Review & Lambda Fix"
Cohesion: 0.16
Nodes (13): Adaptive Lambda clip(base * 48 / n_used), --strict Provenance Check, TASKS.md Analysis and Revised Plan (V19 Review), Adaptive Lambda Reported as fixed, Revised Definition of Done, Empty Tissue Source Accepted in Strict Mode, Head-only Identity Subspace (A4.7), Non-atomic CSV Export Before Validation (+5 more)

### Community 111 - "Blender Reference Frame"
Cohesion: 0.15
Nodes (5): compute(), current_record(), GNM_OT_reference_frame, GNM_PT_reference_frame, GNMReferenceFrameSettings

### Community 112 - "Calibration & Validation Protocol"
Cohesion: 0.20
Nodes (13): Validare CT pe subiect (cazurile 03260 si 03266), A2.4 Operator-supplied empirical error-limit calibration, Calibration manifest (schema_version, protocol, cases), calibration_status: exploratory, Calibration measurement CSV (vertex_index, region, error_mm, spread_rms_mm), Calibration/validation subject split (skull_only conditioning), Zero-spread handling policy, C3 Manual paired-face evaluation and inter-observer protocol (+5 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.24
Nodes (10): Seeded Monte Carlo Marker-error Ensemble, Ensemble Mean OBJ and Coordinate-SD PLY Export, A2.3 Conditional Linear Covariance (Task Report), Augmented Least-squares Monte Carlo Cross-check, Conditional Gaussian Posterior Covariance, Repeated-data MAP Estimator Covariance, A2.4 Empirical Calibration Harness (Task Report), Calibration Manifest (target coverage, metric, higher quantile) (+2 more)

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
Cohesion: 0.18
Nodes (12): External Python executable check, Output SHA-256 integrity check, Dense facial offsets and scalp depth, Dense skull constraints (experimental), Offline fitting pipeline (gnm_reconstruct.py), Pipeline outputs (face.obj, face_statistical.obj, face_heatmap.ply, face_statistici.txt), Run Offline Fit and Import, SD depth weighting (--depth-weighting sd) (+4 more)

### Community 119 - "Anomaly Screen Tests"
Cohesion: 0.36
Nodes (9): template(), inputs(), rule(), test_analytic_distortions_pose_rotation_partial_and_stale(), test_degenerate_and_unconfigured_are_not_negative_results(), test_fit_actions_reports_and_default_mesh_parity(), test_partial_dentition_uses_inspected_sites_and_current_source(), test_reject_case_mismatch_and_undocumented_source() (+1 more)

### Community 120 - "Anomaly & Check Policy Docs"
Cohesion: 0.17
Nodes (11): absent_reviewed_sites score, Anomaly policy (--anomaly-policy: flag / reduce / exclude), anterior_mandible_chord score, axis_obliquity score, C1 descriptive bone screens, dentition_observation case metadata, vault_breadth_length score, vault_side_difference score (+3 more)

### Community 121 - "Numerical Contract Docs"
Cohesion: 0.21
Nodes (9): Weighted Ridge Identity Fitting with Radial Huber Reweighting, Numerical Contract and Scientific Traceability (5.0.0rc4), Geometry QC (--geometry-qc basic / full), Experimental Markerless ICP, Observed Bone Sources Registry, Reviewed Landmark Map (schema_version 1), Sampled Bone Clearance Check, Template Bilateral Asymmetry Tolerance (0.25 mm) (+1 more)

### Community 122 - "Blender Articulation Checks"
Cohesion: 0.17
Nodes (5): error(), run_articulation_checks(), run_articulation_undo(), obj_record(), run_finalize_checks()

### Community 123 - "Mandible Articulation Docs"
Cohesion: 0.29
Nodes (9): Export Measurements JSON, Marker CSV v3, Craniometry schema 1 / CSV v3 extended-reference compatibility, Separate mandibular plane / Mandible articulated with cranium, MANDIBLE_ARTICULATION.md: Explicit mandibular articulation (A4.5), Explicit mandibular articulation (operator-chosen rigid pose), Append-only pose event / Export Pose Session JSON, RIGID_ATOL = 2e-5 rigidity tolerance (+1 more)

### Community 124 - "Preview Performance Docs"
Cohesion: 0.21
Nodes (8): Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Single settled refit per depth batch (Live), Blender preview performance 18.0.1 (PERFORMANCE.md), Blender preview benchmark (tools/blender_benchmark.py), Bone-only change refit suppression, performance_v18.json measurements, V18 Windows preview slowdown, Release evidence records (5.0.0rc1 to 5.0.0rc10)

### Community 125 - "Identity Subspace Docs"
Cohesion: 0.30
Nodes (11): IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), IMPLEMENTATION_PROGRESS.md: V19 implementation progress, A1.1 Versioned tissue-table exchange, A1.2 Preserve defaults as versioned tissue data (legacy_hardcoded.json, var2026_table2.json), A1.3 Explicit selected-marker scenarios and table comparison (+3 more)

### Community 126 - "Benchmark & Provenance"
Cohesion: 0.27
Nodes (3): numerical_environment(), benchmark(), main()

### Community 127 - "Export Paths"
Cohesion: 0.29
Nodes (7): default_folder(), error_message(), export_file(), export_folder(), image_stem(), _path(), publish_captures()

### Community 128 - "Rule Evidence Registry Docs"
Cohesion: 0.25
Nodes (10): Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API, Fixed Feature Geometric Operators, Native-topology World-mm OBJ Input, Reviewed Feature Mapping (feature_map.json), Source-missing Rule Stubs (not_configured), Traffic-light Threshold Policy (abs_z / max_abs_coordinate_z), A3.1 Anatomical-rule Evidence Registry (Task Report) (+2 more)

### Community 129 - "Addon Dense Skull ICP"
Cohesion: 0.20
Nodes (4): _build_dense_set(), GNM_OT_icp_deform, _on_dense_toggle_update(), _refresh_dense_set()

### Community 130 - "V21 Rewrite Plan"
Cohesion: 0.22
Nodes (4): Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md), Registrul de opt pasi (eight-step workflow registry), Reorganizarea instrumentelor pe pasi (tools moved to their workflow step), Destinatie de export vizibila

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "Blender Restoration Patches"
Cohesion: 0.31
Nodes (3): build_patch(), check_source(), protected_surface()

### Community 133 - "Prior & Uncertainty Changelog"
Cohesion: 0.25
Nodes (9): A/B manual placement repeatability, Head-only identity subspace (--identity-subspace head), Demographic prior activation, A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty), Experimental demographic-prior NPZs, Identity-prior audit (A6, --prior-compare), Conditional linear covariance diagnostic (cranio.linear_uncertainty), Empirical error-limit calibration (cranio.calibration) (+1 more)

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.39
Nodes (8): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown)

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
Cohesion: 0.25
Nodes (6): invalidate(), reset(), invalidate(), geometry_changed(), unregister(), unregister()

### Community 139 - "Blender Hardening Checks"
Cohesion: 0.25
Nodes (3): run_icp_score_check(), run_map_checks(), run_source_checks()

### Community 140 - "Addon Mirror Reconstruct"
Cohesion: 0.29
Nodes (3): _get_or_create_material(), GNM_OT_mirror_reconstruct, _region_plane()

### Community 141 - "Placement Repeatability Docs"
Cohesion: 0.33
Nodes (6): Manual placement repeatability B2.4 (PLACEMENT_REPEATABILITY.md), A2 marker ensemble sensitivity scenario (cranio.uncertainty --repeatability), A/B manual placement repeatability study, Pick Selected Bone Site operator, placement_error.json repeat placement report, Inter-observer and repeat-session design

### Community 142 - "Sagittal Profile Docs"
Cohesion: 0.38
Nodes (6): Optional Reviewed Sagittal Profile (A4.4), Profile Acceptance Gates (baseline_retained), Profile Constraint Manifest (schema 1), Reviewed Profile Sample (bone point, depth, SD), Profile Segments (Glabella to Menton), Revised Ten-batch Development Plan

### Community 143 - "Blender Spline Checks"
Cohesion: 0.33
Nodes (3): run_preparation_checks(), run_spline_checks(), guarded()

### Community 147 - "Landmark Atlas Tests"
Cohesion: 0.67
Nodes (3): make_view(), test_degenerate_or_undeclared_frame_fails(), test_view_orientation_and_projection_round_trip()

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Step 8 shared export folder (GNM Exports)`, `Correspondence review bound to label, vertex and donor checksum`, `Per-region inferred patches for mixed-side fragments`, `Empirical error-limit calibration (cranio.calibration)` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1074 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Numerical Contract and Scientific Traceability (5.0.0rc4)` connect `Numerical Contract Docs` to `Marker Protocol & Atlas Docs`, `Saved-Fit Export Docs`, `Marker Depth Adjustment Docs`, `Identity Fitting Optimizer`, `Scientific Basis Docs`, `V19 Review & Lambda Fix`, `Offline Reconstruct Entry`, `Preview Performance Docs`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Step 8 shared export folder (GNM Exports)`, `Correspondence review bound to label, vertex and donor checksum` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `GNM Model Backend` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Why does `atomic_text()` connect `Tissue Tables & Prior Compare` to `GNM Model Backend`, `Tissue Table Selection`, `Blender Craniometry Placement`, `Core Pipeline & Landmarks`, `Identity Fitting Optimizer`, `Uncertainty Ensemble Export`, `Age & Tissue Context`, `Validity Domain Checks`, `Saved-Report Check Policy`, `Approximation Record Builder`, `Uncertainty Calibration`, `Blender Smoke Checks`, `Postfit Consistency Summary`, `Standardized Capture Plan`, `Marker CSV I/O`, `Saved-Fit Review Export`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `Sagittal Profile Refinement`, `Reference Frame`, `Rule Registry CLI`, `Protocol & Provenance`, `Tissue Table Validation`, `Blender Articulation & Occlusion`, `Pose Sensitivity`, `Mandibular Pose Sensitivity`, `Rule Comparison CLI`, `Placement Repeatability (Blender)`, `Approximation Record Tasks`, `Bone-Skin Coherence`, `Features & Frame Tasks`, `Benchmarks & Demographic Prior`, `Repeatability Reports`, `Blender Rule Panel`, `Blender Features Panel`, `Benchmark & Provenance`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.04706264199935086 - nodes in this community are weakly interconnected._
- **Why does `Derived approximation record (A7.1)` connect `Approximation Record Docs` to `Tissue Direction & Uncertainty Docs`, `Anatomical Rules Docs`, `Prior & Uncertainty Changelog`, `Approximation Record Tasks`, `Offline Pipeline Docs`, `Anomaly & Check Policy Docs`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `Fit Quality & Finalize` be split into smaller, more focused modules?**
  _Cohesion score 0.05754527162977867 - nodes in this community are weakly interconnected._