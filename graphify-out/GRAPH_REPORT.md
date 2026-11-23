# Graph Report - v21  (2026-11-23)

## Corpus Check
- 360 files · ~302,566 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4250 nodes · 12579 edges · 168 communities (156 shown, 12 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 520 edges (avg confidence: 0.87)
- Token cost: 1,058,368 input · 0 output

## Graph Freshness
- Built from commit: `cfb5c257`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- backend/__init__.py
- Pipeline Integration Tests
- test_quality.py
- Tissue Table Selection
- Blender Craniometry Placement
- pipeline.py
- fit_identity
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
- read_marker_csv
- Saved-Fit Review Export
- Addon Fit & ICP Core
- Bone Coverage & Anomaly
- test_blender_prior_audit.py
- test_fit_contract.py
- Validation Case Inventory
- Blender Postfit Mapping
- Blender Workflow Preview
- Linear Uncertainty (A2.3)
- Sagittal Profile Refinement
- optimize.py
- Workflow UI Panels
- reference_frame.py
- Rule Registry CLI
- blender_finalize.py
- scenarios.py
- Tissue Direction & Uncertainty Docs
- Marker Normals & Placement
- Fragment Proposal Review
- craniometry.py
- Scientific Basis Docs
- donor_fit.py
- Install & Release Gates
- Tissue Table Validation
- blender_smoke.py
- Addon Mesh & Vertex Picking
- Blender Articulation & Occlusion
- Rule Comparison API
- features.py
- Local Spline (TPS) Backend
- _live_timer_tick
- Local Correction Preparation
- Changelog & Marker Sets
- Blender Record Capture Jobs
- Postfit Evaluation
- Record Job Runner
- test_prior_compare.py
- Workflow Readiness Registry
- Monte Carlo Identity Uncertainty
- Bone References & Frame Docs
- _core_module
- _request_refit
- sensitivity.py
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
- test_marker_restoration.py
- Cranial Features & Pose Docs
- FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda
- Addon Symmetry & Midsagittal
- Surface Normal Estimation
- canonical_label
- Placement Repeatability (Blender)
- blender_catalog_checks.py
- record.py
- Bone-Skin Coherence
- TASK A4.1: Extended Bone References and Definition Review
- test_workflow_menu.py
- blender_catalog_migration.py
- landmarks.py
- Surface Origin Tracking
- Profile Error Tests
- V21 Workflow Docs (RO)
- Presentation & Baseline Docs
- config.py
- Blender Performance Checks
- Blender Rule & Frame Checks
- Placement Atlas Rendering
- Marker Depth Adjustment
- Local Spline Docs
- Marker Protocol & Atlas Docs
- Saved-Fit Export Docs
- Tissue SD & Error Tasks
- RuleResult
- dental_consistency.py
- Marker Normals Docs
- Local Correction Core
- A2.4 Operator-supplied empirical error-limit calibration
- Directional Thickness Tests
- Bone Reference Registry Docs
- finite_array
- Blender Rule Panel
- Bone Coverage Tests
- V19 Review & Lambda Fix
- os
- re
- A2 Uncertainty Tasks
- Regression Suite Manifest
- Blender Workflow Checks
- Addon Dual Viewports
- cranio/__init__.py
- Offline Pipeline Docs
- test_anomaly.py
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
- .execute
- Fragment Proposals Docs
- landmark_proposals.py
- A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty)
- Dental Consistency Docs
- INSTALL.md: Installation and offline preparation
- Addon Standardized Captures
- Bone Acquisition Import
- blender_mapping.py
- GNMBackend
- Addon Mirror Reconstruct
- solve
- Sagittal Profile Docs
- 5. Decizii
- test_catalog.py
- atomic_text
- Articulation Panel
- Project Metadata
- postfit.py
- blender_reference_frame.py
- Compare Neutral / Selected Prior Blender operator
- TASK A4.3: Protocol-Defined Cranial Measurements
- blender_scenarios.py
- catalog.py
- doctor.py
- numpy
- GUIDED_SCENARIOS.md: Guided marker scenarios (B3)
- surface_origin.py
- blender_spline_checks.py
- GNM_PT_postfit
- GNM_UL_postfit
- test_evaluation.py
- marker_status
- blender_prior_audit_checks.py
- json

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
- `5.3 Ce se elimină` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `6. Module atinse (din inventarul codului)` --references--> `canonical_label()`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → cranio/catalog.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `_included_fit_markers()`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `Task 8b: Add-onul — migrarea scenelor vechi și confirmarea adâncimilor vechi (B1)` --references--> `_gnm_live_on_load_post()`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py

## Import Cycles
- 2-file cycle: `cranio/blender_workflow.py -> cranio/workflow_ui.py -> cranio/blender_workflow.py`
- 2-file cycle: `cranio/record.py -> cranio/record_uncertainty.py -> cranio/record.py`
- 2-file cycle: `cranio/record.py -> cranio/validity_domain.py -> cranio/record.py`
- 2-file cycle: `cranio/check_policy.py -> cranio/record.py -> cranio/check_policy.py`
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

## Communities (168 total, 12 thin omitted)

### Community 0 - "backend/__init__.py"
Cohesion: 0.10
Nodes (4): FaceModelBackend, FaceModelData, build_index_to_label(), encode_index()

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.05
Nodes (54): PipelineConfig, write_marker_csv_v3(), require_unique_landmarks(), run_pipeline(), run(), test_offline_preserves_pose_record_and_does_not_rearticulate(), bundle(), case() (+46 more)

### Community 2 - "test_quality.py"
Cohesion: 0.17
Nodes (14): deformation_metrics(), donor_surface_contacts(), geometry_quality(), _overlapping_boxes(), sampled_bone_clearance(), self_contacts(), triangles_contact(), test_clearance_detects_inward_surface() (+6 more)

### Community 3 - "Tissue Table Selection"
Cohesion: 0.11
Nodes (28): MarkerTarget, validate_protocol(), empty_table(), load_table(), write_table(), table(), sd_table(), test_self_comparison_carries_weighting() (+20 more)

### Community 4 - "Blender Craniometry Placement"
Cohesion: 0.06
Nodes (41): changed(), clear_segment(), copy_bone_marker(), copy_recorded_point(), counterpart(), create_skin_control(), definition_changed(), _detach() (+33 more)

### Community 5 - "pipeline.py"
Cohesion: 0.07
Nodes (17): load_policy(), report_text(), check_landmark_consistency(), check_side_swap(), flag_outliers(), export_heatmap_ply(), build_face_dense_regions(), build_scalp_mask() (+9 more)

### Community 6 - "fit_identity"
Cohesion: 0.09
Nodes (26): landmark_holdout(), active_components(), validate_active_components(), fit_identity(), LossConfig, stability_warnings(), fit_preview(), _fit_record() (+18 more)

### Community 7 - "Uncertainty Ensemble Export"
Cohesion: 0.08
Nodes (27): unchanged(), unchanged(), export_bundle(), export_spread_ply(), main(), region_indices(), replay_vertices(), representative_indices() (+19 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.13
Nodes (22): age_text(), _case(), describe_age(), empty_estimate(), is_declared(), load_case_age(), main(), resolve() (+14 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (41): _hash(), validate_report(), assess(), case_template(), _count(), empty_domain(), _keys(), main() (+33 more)

### Community 10 - "test_tissue_directions.py"
Cohesion: 0.06
Nodes (30): history(), apply_selected_table(), latest_context_messages(), offline_weight_table(), scene_age_metadata(), selected_table_path(), apply_table(), table_source() (+22 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.09
Nodes (33): assess(), _configured(), empty_policy(), main(), _number(), _row(), _text(), validate_policy() (+25 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.11
Nodes (28): build_record(), compile_record(), empty_limitations(), main(), validate_limitations(), test_policy_drift_prevents_record_completion(), test_record_and_blender_request_preserve_default_and_input(), read() (+20 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.10
Nodes (35): coverage_metrics(), empty_manifest(), evaluate_calibration(), fit_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys() (+27 more)

### Community 14 - "pathlib"
Cohesion: 0.10
Nodes (10): run_context_checks(), run_direction_checks(), run_normal_checks(), run_postfit_checks(), run_queue_checks(), run_surface_origin_checks(), make_scene(), run_tissue_checks() (+2 more)

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.09
Nodes (35): _geometry(), build_summary(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize() (+27 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.08
Nodes (33): prepare_request(), read_result(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings(), main() (+25 more)

### Community 17 - "Anatomical Rule Engine"
Cohesion: 0.16
Nodes (14): predict(), readiness(), _rows(), RuleRegistry, altered_registry(), test_ear_is_unused_not_an_assessed_inapplicable_case(), test_invalid_or_ambiguous_result(), test_invalid_prediction_representation() (+6 more)

### Community 18 - "read_marker_csv"
Cohesion: 0.09
Nodes (32): load_csv_targets(), read_marker_csv(), write_marker_csv_v2(), _row(), test_failed_export_preserves_destination_and_cleans_temporary(), broken_rows(), test_legacy_serialization_failure_also_preserves_destination(), test_valid_export_retains_serialization_and_multiline_notes() (+24 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.11
Nodes (35): canonical_bytes(), prepare_export_request(), start_export(), export_bundle(), write(), validate(), geometry_lines(), main() (+27 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.07
Nodes (24): _adaptive_lambda(), _add_live_handler(), _check_external_python(), _compute_fit(), _dense_rows(), _draw_live_section(), _gerasimov_worker(), GNM_OT_check_python (+16 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.16
Nodes (17): documented(), _clip_height(), _facet_areas(), _facet_ids(), measure_coverage(), _selection(), barycentric_point(), _intersections() (+9 more)

### Community 22 - "test_blender_prior_audit.py"
Cohesion: 0.13
Nodes (15): import_comparison(), load_comparison(), _read(), _surface(), validate_justification(), offline_qc_summary(), test_bundle_roundtrip_and_relocation(), test_different_topology_rejected_even_with_matching_hashes() (+7 more)

### Community 23 - "test_fit_contract.py"
Cohesion: 0.07
Nodes (24): multiply_weights(), balanced_indices(), dense_fit_weights(), normalized_dense_weights(), compute_vertex_normals(), _cross2(), dense_correspondences(), extract_nasal_profile() (+16 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.07
Nodes (40): numerical_environment(), _csv(), distances(), _file(), _folder(), freeze(), _ids(), initialize() (+32 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.15
Nodes (12): apply_preview(), assign_uv(), checked_preview(), coordinates(), digest(), fit_state(), freeze(), GNM_OT_postfit (+4 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.06
Nodes (44): invalidate(), set_direction(), invalidate(), placement_issue(), source_hashes(), apply_target(), assign_values(), checked_state() (+36 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.11
Nodes (24): _covariance_config(), covariance_crosscheck(), fixed_pose_design(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error() (+16 more)

### Community 28 - "Sagittal Profile Refinement"
Cohesion: 0.10
Nodes (25): empty_manifest(), main(), _number(), prepare(), refine(), TASK A4.4: Reviewed Segmented Sagittal Profile Refinement, Profile Non-Worsening Acceptance Gates, Profile Manifest (+17 more)

### Community 29 - "optimize.py"
Cohesion: 0.07
Nodes (15): FitInfo, FitResult, robust_w(), huber_downweight(), _irls_weights(), loo_select_lambda(), robust_alignment(), _kernel() (+7 more)

### Community 30 - "Workflow UI Panels"
Cohesion: 0.09
Nodes (31): legacy_depth(), bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, restoration(), tissue(), action() (+23 more)

### Community 31 - "reference_frame.py"
Cohesion: 0.11
Nodes (20): attach_snapshot(), camera_basis(), compute_frame(), empty_config(), input_signature(), _inputs(), _json(), main() (+12 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.14
Nodes (22): _documented(), empty_registry(), empty_rule(), load_registry(), validate_registry(), main(), error_fixture(), reviewed_fixture() (+14 more)

### Community 33 - "blender_finalize.py"
Cohesion: 0.20
Nodes (7): create(), _markers(), _publish(), stamp_fit(), read_reviewed_map(), reviewed_vertices(), test_reviewed_map_identity_and_duplicates()

### Community 34 - "scenarios.py"
Cohesion: 0.19
Nodes (16): assessment(), _canonical_custom(), catalog(), configure(), decision(), _labels(), _text(), validate() (+8 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.10
Nodes (31): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json) (+23 more)

### Community 36 - "Marker Normals & Placement"
Cohesion: 0.09
Nodes (15): calculate(), clear_preview(), export_record(), marker_source(), normal_frame(), receipt(), record_application(), show_preview() (+7 more)

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.09
Nodes (18): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+10 more)

### Community 38 - "craniometry.py"
Cohesion: 0.15
Nodes (15): _bool(), case_reference(), control_residuals(), load_document(), measure(), Measurement, resolve_controls(), _sha() (+7 more)

### Community 39 - "Scientific Basis Docs"
Cohesion: 0.10
Nodes (28): Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method, Gietzen et al. (2019) Dense Statistics of Soft Tissue Thickness, Google GNM Parametric Head Model (+20 more)

### Community 40 - "donor_fit.py"
Cohesion: 0.11
Nodes (17): condition(), issue(), deform(), _gaussian(), _cross_matrix(), fit_pose(), build_protected_mask(), weighted_umeyama() (+9 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.26
Nodes (8): Release candidate verification procedure, T0.2 baseline comparison snapshot (baseline/5.0.0rc10), test_addon_zip_contains_core_and_cli(), test_candidate_archive_identity_and_reproducibility(), test_no_background_thread_creation_in_blender(), test_zip_includes_schema_and_is_importable_without_source_tree(), build(), default_archive()

### Community 42 - "Tissue Table Validation"
Cohesion: 0.10
Nodes (28): export_csv(), import_csv(), main(), parse_table(), table_path(), TissueTable, _validate(), validate_table() (+20 more)

### Community 43 - "blender_smoke.py"
Cohesion: 0.05
Nodes (20): run_atlas_checks(), run_capture_checks(), run_depth_checks(), run_depth_undo_checks(), run_extended_reference_checks(), obj_record(), run_finalize_checks(), expect_cancel() (+12 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.08
Nodes (19): _case_name(), _case_vertices(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _gnm_collection(), _gnm_live_row_status(), GNM_OT_export_landmark_json, GNM_OT_pick_gnm_vertex (+11 more)

### Community 45 - "Blender Articulation & Occlusion"
Cohesion: 0.18
Nodes (22): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNMArticulationSettings, _json() (+14 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.19
Nodes (16): compare_prediction(), measure_and_compare(), Prediction, case(), cuts(), run(), test_bad_mapping_rejected(), test_geometry_validation_and_degenerate_width() (+8 more)

### Community 47 - "features.py"
Cohesion: 0.11
Nodes (25): GNM_OT_features, compute_features(), empty_config(), evaluate_geometry(), _length(), main(), needs_frame(), _required() (+17 more)

### Community 48 - "Local Spline (TPS) Backend"
Cohesion: 0.15
Nodes (21): bounded_tps_correction(), LinearPolyharmonic3D, sample(), scipy_field(), test_affine_reproduction_and_zero_field(), test_bad_chunk_sizes(), test_bad_evaluation_points(), test_chunking_empty_queries_and_detached_state() (+13 more)

### Community 49 - "_live_timer_tick"
Cohesion: 0.09
Nodes (16): _apply_result(), _assert_prepared_current(), _bind_case(), _case_token(), _fingerprint(), _gnm_live_on_depsgraph(), _gnm_live_on_load_post(), GNM_OT_cancel_offline (+8 more)

### Community 50 - "Local Correction Preparation"
Cohesion: 0.17
Nodes (20): prepare_local_correction(), fixture(), legacy(), test_degenerate_selected_centres_fail_without_synthesizing_anatomy(), test_dense_region_labels_are_not_guessed(), test_detached_snapshot_and_repeat_apply_never_accumulate(), test_exact_legacy_selection_and_default_scipy_output(), test_exclusion_is_at_statistical_marker_not_target_and_strict_boundary() (+12 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.10
Nodes (28): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Guided skull scenarios, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261) (+20 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.08
Nodes (13): error_message(), GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, poll_job() (+5 more)

### Community 53 - "Postfit Evaluation"
Cohesion: 0.20
Nodes (13): check_topology(), evaluate(), similarity_matrix(), call(), test_additive_expression_preserves_residual_and_never_accumulates(), test_combined_world_mm_bound(), test_eye_rotation_about_fitted_pivot_and_zero_cap(), test_invalid_or_locked_controls_rejected() (+5 more)

### Community 54 - "Record Job Runner"
Cohesion: 0.16
Nodes (16): _digest(), prepare_request(), read_result(), start_record(), test_bad_request_rejected_before_launch(), test_changed_result_not_displayed(), test_diagnostic_only_result_stays_diagnostic(), test_external_cli_uses_checkout_and_safe_unicode_paths() (+8 more)

### Community 55 - "test_prior_compare.py"
Cohesion: 0.07
Nodes (23): _heat_color(), _checked_report(), run_comparison(), validate_request(), load_prior(), export_difference_ply(), read_exported_vertices(), run_comparison() (+15 more)

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.15
Nodes (20): correspondence_key(), _carries_values(), case_checks(), depth_entered(), donor_checks(), is_used(), Issue, marker_checks() (+12 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.16
Nodes (16): main(), run(), test_auto_lambda_is_refitted_in_every_sample(), test_cli_input_change_refuses_publication(), test_cli_reproducibility_safe_outputs_and_config_errors(), test_depth_and_placement_geometry(), test_invalid_options(), test_invalid_placement() (+8 more)

### Community 58 - "Bone References & Frame Docs"
Cohesion: 0.10
Nodes (17): EXTENDED_BONE_REFERENCES.md: A4.1 optional extended bone-reference catalogue, Add Extended Bone References (+12, 34 positions), Add Feature Bone References (A4.3: Prosthion, Pogonion, Gonion; 38 rows), Marker CSV v3 (MARKERS.md), craniometry metadata (extended bone references), Marker CSV reader and pipeline validation, Feature bone references (pr, pg, go_R, go_L), Legacy v1/v2 CSV (gnm_landmark_index,x,y,z) (+9 more)

### Community 59 - "_core_module"
Cohesion: 0.12
Nodes (18): _bone_sources(), _build_snapshot(), _core_module(), _export_markers(), _export_registered_bones(), GNM_OT_export_csv, GNM_OT_run_offline, _is_mm_scene() (+10 more)

### Community 60 - "_request_refit"
Cohesion: 0.12
Nodes (8): GNM_OT_clear_gnm_override, GNM_OT_delete_marker, _marker_fit_changed(), _on_dense_param_update(), _on_fit_settings_update(), _on_prior_selection_update(), _request_refit(), _update_tissue_depth()

### Community 61 - "sensitivity.py"
Cohesion: 0.12
Nodes (27): definition_hash(), _classification(), compute(), empty_config(), main(), pose_matrix(), pose_parameters(), TASK A4.6: Explicit Mandibular Pose Sensitivity (+19 more)

### Community 62 - "External Python Jobs"
Cohesion: 0.15
Nodes (19): start(), clean_environment(), executable_path(), inspect_python(), launch_error(), process_options(), start_pipeline(), start_consistency() (+11 more)

### Community 63 - "Craniometry Tests"
Cohesion: 0.18
Nodes (18): control_protocol(), frozen_from_report(), _is_sha256(), case(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit() (+10 more)

### Community 64 - "Depth Weighting"
Cohesion: 0.16
Nodes (13): marker_weights(), precision_factors(), region_factors(), expected_tps(), test_bad_effective_weight_is_not_silently_dropped(), test_cli_sd_preserves_case_targets_and_tps_confidence(), test_formula_fallback_and_source_audit(), test_larger_sd_reduces_identity_ridge_pull_with_hand_solution() (+5 more)

### Community 65 - "Craniometry & Romanian Guide"
Cohesion: 0.14
Nodes (23): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), --measurement-weight / --craniometry CLI options (+15 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.06
Nodes (13): GNM_OT_adjust_marker_depths, GNM_OT_apply_tissue_table, GNM_OT_audit_landmarks, GNM_OT_finalize_local, GNM_OT_import_setup, GNM_OT_marker_normal, GNM_OT_next_unplaced, GNM_OT_prepare_skull (+5 more)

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
Cohesion: 0.11
Nodes (13): _protected_inputs(), _snapshot(), empty_map(), _fields(), _model(), _triangles(), validate_map(), validate_thresholds() (+5 more)

### Community 73 - "test_marker_restoration.py"
Cohesion: 0.09
Nodes (17): build_patch(), check_source(), protected_surface(), audit_landmarks(), duplicate_groups(), tuning_key(), donor_half(), fit_reference_plane() (+9 more)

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
Cohesion: 0.12
Nodes (19): canonical_label(), canonicalize_keys(), bilateral_pairs(), pair_label(), side_of(), Catalog unic de markeri — plan de implementare, Constrângeri globale, Task 0: Mediu de test și punct de revenire (+11 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.15
Nodes (13): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+5 more)

### Community 80 - "blender_catalog_checks.py"
Cohesion: 0.10
Nodes (30): check_depth_writers(), check_export_reimport(), check_fit_needs_entered_depth(), check_initialisation(), check_legacy_csv_import(), no_record(), round_trip(), unconfirmed() (+22 more)

### Community 81 - "record.py"
Cohesion: 0.09
Nodes (23): _text(), _fit(), _strings(), summarize_link(), Canonical A7 Record Consolidation (Pending), TASK A7.1: Derived Approximation Record, TASK A7.1 Increment 2: Monte Carlo Evidence Association, A2.1 CLI Uncertainty Ensemble (+15 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.24
Nodes (14): _classify(), measure(), _surface_mesh(), saved_obj_mesh(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json() (+6 more)

### Community 83 - "TASK A4.1: Extended Bone References and Definition Review"
Cohesion: 0.10
Nodes (13): Official GNM Model SHA-256 Checksum, TASK A4.1: Extended Bone References and Definition Review, 12-Position Bone-Reference Catalogue, Marker CSV v3 Format, Definition Review Invalidation, TASK A6.1: Paired Prior Audit, Final and Statistical Difference PLYs, TASK A6.2: Age-at-Death Context (+5 more)

### Community 84 - "test_workflow_menu.py"
Cohesion: 0.10
Nodes (25): evaluate(), require_ready(), marker_file(), model_file(), placed_row(), raw_v3_writer(), ready_state(), ready_state_data() (+17 more)

### Community 85 - "blender_catalog_migration.py"
Cohesion: 0.12
Nodes (23): _guide(), _loads(), mark_current(), migrate_scene(), rename(), _pose_history(), _pose_record(), _rekey() (+15 more)

### Community 86 - "landmarks.py"
Cohesion: 0.11
Nodes (9): card(), make_view(), View, _existing(), reference_metadata(), test_degenerate_or_undeclared_frame_fails(), test_reference_catalogue_keeps_each_marker_and_its_own_source(), test_view_orientation_and_projection_round_trip() (+1 more)

### Community 87 - "Surface Origin Tracking"
Cohesion: 0.14
Nodes (12): pick(), evaluated_geometry(), source_geometry(), check(), _decode(), donor(), GNM_OT_surface_origin, lineage() (+4 more)

### Community 88 - "Profile Error Tests"
Cohesion: 0.24
Nodes (17): export_obj(), anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor(), test_documented_reference_access() (+9 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.17
Nodes (17): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), Independent donor distance control (bone chord + signed adjustment), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package) (+9 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.15
Nodes (10): benchmark_numpy_spline.json local spline benchmark, Blender preview benchmark (tools/blender_benchmark.py), performance_v18.json measurements, Hierarchical linear blend skinning for eye rotation, GNM Head v3 asset (17,821 vertices, 35,324 triangles), Load GNM UV Texture, Native GNM expression, tongue, pupil, teeth and eye controls, Presentation copy (Create Presentation Copy) (+2 more)

### Community 91 - "config.py"
Cohesion: 0.09
Nodes (23): main(), scientific_settings(), case_posture(), context_text(), describe_context(), normalized_posture(), main(), parse_args() (+15 more)

### Community 93 - "Blender Rule & Frame Checks"
Cohesion: 0.11
Nodes (3): run_reference_frame_checks(), Layout, run_rule_checks()

### Community 94 - "Placement Atlas Rendering"
Cohesion: 0.17
Nodes (11): active_label(), clear(), draw(), GNM_OT_atlas_refresh, _key(), _reference(), reference_object(), register() (+3 more)

### Community 95 - "Marker Depth Adjustment"
Cohesion: 0.21
Nodes (6): adjusted_depth(), apply_adjustment(), audit_for(), _apply_changes(), test_invalid_depth_change_is_rejected(), test_manual_percentage()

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

### Community 100 - "RuleResult"
Cohesion: 0.10
Nodes (12): NotConfigured, RuleResult, predict(), _predict(), predict(), predict(), predict(), TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure (+4 more)

### Community 101 - "dental_consistency.py"
Cohesion: 0.11
Nodes (15): GNM_OT_dental_consistency, _asset(), compare(), main(), _metric(), _obj(), result_text(), run() (+7 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.15
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "Local Correction Core"
Cohesion: 0.18
Nodes (5): PreparedCorrection, B1.2 Shared local-correction preparation (task record), BLENDER_LOCAL_PREPARATION_PASS check, Base-vs-branch byte-identical end-to-end comparison, Fractional scalp cap preservation (integer-array truncation fix)

### Community 104 - "A2.4 Operator-supplied empirical error-limit calibration"
Cohesion: 0.13
Nodes (20): Validare CT pe subiect (cazurile 03260 si 03266), A2.4 Operator-supplied empirical error-limit calibration, Calibration manifest (schema_version, protocol, cases), calibration_status: exploratory, Calibration measurement CSV (vertex_index, region, error_mm, spread_rms_mm), Calibration/validation subject split (skull_only conditioning), Zero-spread handling policy, A2.2 Mean surfaces, simulated spread and representative samples (+12 more)

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.15
Nodes (17): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Shared acquisition frame (+9 more)

### Community 107 - "finite_array"
Cohesion: 0.08
Nodes (20): closed_manifold(), point_distances(), rigid_delta(), check_surfaces(), _inside(), finalize_snapshot(), _indices(), _near_markers() (+12 more)

### Community 108 - "Blender Rule Panel"
Cohesion: 0.12
Nodes (7): draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines(), TASK A3.4: Blender Anatomical-Rule Inspection Panel, Shared-Core Parity Check

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "V19 Review & Lambda Fix"
Cohesion: 0.16
Nodes (13): Adaptive Lambda clip(base * 48 / n_used), --strict Provenance Check, TASKS.md Analysis and Revised Plan (V19 Review), Adaptive Lambda Reported as fixed, Revised Definition of Done, Empty Tissue Source Accepted in Strict Mode, Head-only Identity Subspace (A4.7), Non-atomic CSV Export Before Validation (+5 more)

### Community 112 - "re"
Cohesion: 0.20
Nodes (13): for_uncertainty(), paired_report(), _session(), _text(), placement_config(), test_placement_json_with_old_keys_is_keyed_by_new_ids(), metadata(), pair() (+5 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.17
Nodes (16): A2.1 Seeded Marker-error Propagation (Task Report), Seeded Monte Carlo Marker-error Ensemble, Paired Prior Scenarios, Uncertainty Benchmark (200 draws, synthetic 0.2 mm SD), A2.2 Ensemble Mean, SD Fields and Representative Samples (Task Report), Ensemble Mean OBJ and Coordinate-SD PLY Export, Representative Sample Selection (beta centroid / farthest-point), Staged Export Publication with Hash Rechecks (+8 more)

### Community 114 - "Regression Suite Manifest"
Cohesion: 0.13
Nodes (14): cases, protocol, alignment_protocol, error_definition, fit_settings_sha256, model_sha256, pooling, prediction_kind (+6 more)

### Community 115 - "Blender Workflow Checks"
Cohesion: 0.17
Nodes (8): offline(), blocked(), check_case_geometry(), check_donor_pick(), check_marker_guidance(), operator(), check_viewport_status(), run()

### Community 116 - "Addon Dual Viewports"
Cohesion: 0.19
Nodes (5): _gnm_live_objects(), GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay, _sync_gnm_to_right_local_view(), _view3d_areas_sorted()

### Community 117 - "cranio/__init__.py"
Cohesion: 0.08
Nodes (6): GNM_PT_features, GNMFeatureSettings, GNM_OT_sensitivity, GNM_PT_sensitivity, GNMSensitivitySettings, Reviewed Articulation Gate

### Community 118 - "Offline Pipeline Docs"
Cohesion: 0.15
Nodes (16): Head-only identity subspace (--identity-subspace head), Tissue-source placeholder rejection, Demographic prior activation, Dense facial offsets and scalp depth, Experimental demographic-prior NPZs, Dense skull constraints (experimental), Identity-prior audit (A6, --prior-compare), Conditional linear covariance diagnostic (cranio.linear_uncertainty) (+8 more)

### Community 119 - "test_anomaly.py"
Cohesion: 0.19
Nodes (16): _dentition(), _geometry(), _number(), screen(), template(), _validate(), inputs(), rule() (+8 more)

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
Cohesion: 0.27
Nodes (6): Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Single settled refit per depth batch (Live), Blender preview performance 18.0.1 (PERFORMANCE.md), Bone-only change refit suppression, V18 Windows preview slowdown, Release evidence records (5.0.0rc1 to 5.0.0rc10)

### Community 125 - "Identity Subspace Docs"
Cohesion: 0.30
Nodes (11): IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), IMPLEMENTATION_PROGRESS.md: V19 implementation progress, A1.1 Versioned tissue-table exchange, A1.2 Preserve defaults as versioned tissue data (legacy_hardcoded.json, var2026_table2.json), A1.3 Explicit selected-marker scenarios and table comparison (+3 more)

### Community 126 - "test_extended_references.py"
Cohesion: 0.22
Nodes (9): empty_document(), point(), test_aliases_cannot_double_count_same_bone_point(), test_missing_and_reconstructed_do_not_become_observed(), test_new_points_accept_independent_fragments_and_keep_14_chords(), test_new_points_cannot_enable_unregistered_skin_measurements(), test_review_requires_nonplaceholder_definition_and_source(), test_v3_metadata_roundtrip_and_offline_mesh_identity() (+1 more)

### Community 127 - "Export Paths"
Cohesion: 0.13
Nodes (10): default_folder(), export_file(), export_folder(), image_stem(), _path(), publish_captures(), Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md), Registrul de opt pasi (eight-step workflow registry) (+2 more)

### Community 128 - "Rule Evidence Registry Docs"
Cohesion: 0.25
Nodes (10): Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API, Fixed Feature Geometric Operators, Native-topology World-mm OBJ Input, Reviewed Feature Mapping (feature_map.json), Source-missing Rule Stubs (not_configured), Traffic-light Threshold Policy (abs_z / max_abs_coordinate_z), A3.1 Anatomical-rule Evidence Registry (Task Report) (+2 more)

### Community 129 - "Addon Dense Skull ICP"
Cohesion: 0.20
Nodes (4): _build_dense_set(), GNM_OT_icp_deform, _on_dense_toggle_update(), _refresh_dense_set()

### Community 130 - ".execute"
Cohesion: 0.12
Nodes (11): _add_marker(), _autodetect_paths(), _encode_index(), _ensure_cranio(), GNM_OT_init_markers, GNM_OT_load_live_model, _label_to_vertex_map(), _load_gnm_model() (+3 more)

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "landmark_proposals.py"
Cohesion: 0.16
Nodes (9): nearest(), held_out_errors(), _project(), propose(), apply(), assess(), test_invalid_anchors(), test_missing_support_and_config_limits() (+1 more)

### Community 133 - "A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty)"
Cohesion: 0.50
Nodes (4): A/B manual placement repeatability, A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty), Empirical error-limit calibration (cranio.calibration), Ensemble spread export (cranio.uncertainty_export)

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.23
Nodes (14): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown) (+6 more)

### Community 135 - "INSTALL.md: Installation and offline preparation"
Cohesion: 0.11
Nodes (25): INSTALL.md: Installation and offline preparation, Acceptance checks (pytest, build_addon, blender_smoke), Air-gapped installation kit (wheelhouse), google/GNM upstream repository, Official GNM v3 model gnm_head.npz (17,821 vertices, 253 identity dims, SHA-256 e3710378...), Python executable check / WinError 193, requirements-tested-py312.txt hash-locked runtime, Run Offline Fit and Import (+17 more)

### Community 136 - "Addon Standardized Captures"
Cohesion: 0.29
Nodes (3): _estimate_facial_axes(), GNM_OT_capturi_standardizate, _render_documentation_still()

### Community 137 - "Bone Acquisition Import"
Cohesion: 0.43
Nodes (5): flatten(), frame_before_import(), import_bones(), read_matrix(), source_frame()

### Community 138 - "blender_mapping.py"
Cohesion: 0.31
Nodes (5): pick_in_view(), pick_vertex(), reset(), topology_matches(), topology()

### Community 139 - "GNMBackend"
Cohesion: 0.19
Nodes (8): GNMBackend, main(), case(), cli_case(), test_official_head_pipeline_preview_and_replay(), test_csv_default_baseline_uses_shared_fit(), main(), main()

### Community 140 - "Addon Mirror Reconstruct"
Cohesion: 0.29
Nodes (3): _get_or_create_material(), GNM_OT_mirror_reconstruct, _region_plane()

### Community 141 - "solve"
Cohesion: 0.22
Nodes (6): robust_weights(), update_scale(), _distance_rows(), pose(), solve(), _per_component_lambda()

### Community 142 - "Sagittal Profile Docs"
Cohesion: 0.38
Nodes (6): Optional Reviewed Sagittal Profile (A4.4), Profile Acceptance Gates (baseline_retained), Profile Constraint Manifest (schema 1), Reviewed Profile Sample (bone point, depth, SD), Profile Segments (Glabella to Menton), Revised Ten-batch Development Plan

### Community 143 - "5. Decizii"
Cohesion: 0.12
Nodes (17): 1. Intenție, 2. Obiective, non-obiective, anti-obiective, 3. Constrângeri, 4. Abordări, 5.1 Conținutul catalogului [autor], 5.3 Ce se elimină, 5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”], 5.5 Vârfurile GNM pentru pozițiile noi [autor: „stabilește tu punctele”] (+9 more)

### Community 144 - "test_catalog.py"
Cohesion: 0.14
Nodes (8): _norm(), _raw(), test_author_table_definitions_verbatim(), test_canonicalize_keys_rejects_old_and_new_together(), test_load_rejects_duplicate_id_and_asymmetric_mirror(), test_load_rejects_invalid_rows(), test_model_mirror_pairs(), _write()

### Community 145 - "atomic_text"
Cohesion: 0.18
Nodes (8): atomic_text(), main(), main(), validate_outputs(), test_cli_bound_template_determinism_and_overwrite_protection(), main(), main(), main()

### Community 149 - "postfit.py"
Cohesion: 0.16
Nodes (6): asset_for(), load_asset(), pose_eyes(), PresentationAsset, rotation(), asset()

### Community 150 - "blender_reference_frame.py"
Cohesion: 0.15
Nodes (5): compute(), current_record(), GNM_OT_reference_frame, GNM_PT_reference_frame, GNMReferenceFrameSettings

### Community 151 - "Compare Neutral / Selected Prior Blender operator"
Cohesion: 0.24
Nodes (8): Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects, Compare Neutral / Selected Prior Blender operator, Prior comparison bundle (<PREFIX>_prior_compare/), diagnostic_only_nonconverged status, Experimental identity prior (--prior), --prior-compare paired fit

### Community 152 - "TASK A4.3: Protocol-Defined Cranial Measurements"
Cohesion: 0.16
Nodes (6): TASK A4.2: Reference Frame and Standardized Orientation, Capture Camera Restoration on Render Failure, Three-Point Frankfort Reference Frame, TASK A4.3: Protocol-Defined Cranial Measurements, A2 Per-Coordinate SD Contract, Bigonial Width

### Community 153 - "blender_scenarios.py"
Cohesion: 0.26
Nodes (8): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register()

### Community 154 - "catalog.py"
Cohesion: 0.36
Nodes (4): Landmark, load_catalog(), _row(), _unique_object()

### Community 156 - "numpy"
Cohesion: 0.09
Nodes (26): extremum(), get_group_positions(), differences(), linear_rows(), _symmetry_rows(), _angle(), geometry_frame(), _unit() (+18 more)

### Community 157 - "GUIDED_SCENARIOS.md: Guided marker scenarios (B3)"
Cohesion: 0.60
Nodes (5): GUIDED_SCENARIOS.md: Guided marker scenarios (B3), cranio/data/scenarios.json (weights labelled calibrate), Case rules JSON (exclude, weights, required_policy_ids), Guided skull scenario (Preview / Apply Marker Rules), Scenario profiles: Complete, Partial/mixed, Mandible absent, Deformed

### Community 158 - "surface_origin.py"
Cohesion: 0.48
Nodes (4): apply_sd(), policy(), _str(), validate_receipt()

### Community 159 - "blender_spline_checks.py"
Cohesion: 0.33
Nodes (3): run_preparation_checks(), run_spline_checks(), guarded()

### Community 162 - "test_evaluation.py"
Cohesion: 0.40
Nodes (4): load_skull_samples(), test_heatmap_maximum_is_red(), test_holdout_does_not_leak_excluded_target(), test_skull_sampling_is_reproducible()

### Community 165 - "json"
Cohesion: 0.10
Nodes (7): run_craniometry_checks(), run_dental_pick(), run_saved_dental(), run_feature_checks(), run_proposal_checks(), run_record_checks(), main()

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check`, `PCL normal-estimation documentation`, `BLENDER_LOCAL_PREPARATION_PASS check` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1173 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `sha256_file()` connect `Uncertainty Ensemble Export` to `backend/__init__.py`, `Pipeline Integration Tests`, `Tissue Table Selection`, `pipeline.py`, `fit_identity`, `Age & Tissue Context`, `Bone Acquisition Import`, `Validity Domain Checks`, `GNMBackend`, `Saved-Report Check Policy`, `Uncertainty Calibration`, `atomic_text`, `Saved-Fit Review Export`, `postfit.py`, `blender_reference_frame.py`, `test_blender_prior_audit.py`, `Validation Case Inventory`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `doctor.py`, `Sagittal Profile Refinement`, `reference_frame.py`, `blender_finalize.py`, `json`, `donor_fit.py`, `Rule Comparison API`, `features.py`, `Local Spline (TPS) Backend`, `test_prior_compare.py`, `Monte Carlo Identity Uncertainty`, `sensitivity.py`, `Craniometry Tests`, `Rule Comparison CLI`, `test_marker_restoration.py`, `record.py`, `test_workflow_menu.py`, `config.py`, `dental_consistency.py`, `finite_array`, `Blender Rule Panel`, `os`, `cranio/__init__.py`, `test_anomaly.py`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `backend/__init__.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0960591133004926 - nodes in this community are weakly interconnected._
- **Why does `Derived approximation record (A7.1)` connect `Approximation Record Docs` to `Anatomical Rules Docs`, `Tissue Direction & Uncertainty Docs`, `record.py`, `Offline Pipeline Docs`, `Anomaly & Check Policy Docs`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.051189400782896716 - nodes in this community are weakly interconnected._
- **Why does `Numerical Contract and Scientific Traceability (5.0.0rc4)` connect `Numerical Contract Docs` to `Marker Protocol & Atlas Docs`, `Saved-Fit Export Docs`, `Marker Depth Adjustment Docs`, `fit_identity`, `Scientific Basis Docs`, `V19 Review & Lambda Fix`, `config.py`, `Preview Performance Docs`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `Tissue Table Selection` be split into smaller, more focused modules?**
  _Cohesion score 0.10897435897435898 - nodes in this community are weakly interconnected._