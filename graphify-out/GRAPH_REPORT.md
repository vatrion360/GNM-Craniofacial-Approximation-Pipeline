# Graph Report - v21  (2026-11-24)

## Corpus Check
- 362 files · ~313,654 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4383 nodes · 12915 edges · 177 communities (163 shown, 14 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 528 edges (avg confidence: 0.87)
- Token cost: 1,058,368 input · 0 output

## Graph Freshness
- Built from commit: `670a1c3f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- sha256_file
- Pipeline Integration Tests
- numpy
- load_table
- blender_craniometry.py
- geometry.py
- fit_identity
- export.py
- Age & Tissue Context
- Validity Domain Checks
- test_tissue_directions.py
- Saved-Report Check Policy
- Approximation Record Builder
- Uncertainty Calibration
- blender_surface_origin.py
- Postfit Consistency Summary
- Standardized Capture Plan
- test_local_correction.py
- read_marker_csv
- Saved-Fit Review Export
- Addon Fit & ICP Core
- Bone Coverage & Anomaly
- test_blender_prior_audit.py
- test_depth_weighting.py
- Validation Case Inventory
- Blender Postfit Mapping
- Blender Workflow Preview
- Linear Uncertainty (A2.3)
- blender_articulation.py
- pipeline.py
- Workflow UI Panels
- reference_frame.py
- Rule Registry CLI
- json
- scenarios.py
- Tissue Direction & Uncertainty Docs
- blender_marker_normals.py
- Fragment Proposal Review
- craniometry.py
- Scientific Basis and Limits
- optimize.py
- Install & Release Gates
- Tissue Table Validation
- blender_smoke.py
- Addon Mesh & Vertex Picking
- blender_legacy_scene_checks.py
- Rule Comparison API
- features.py
- test_profile.py
- _compute_fit
- test_local_spline.py
- Changelog & Marker Sets
- Blender Record Capture Jobs
- Postfit Evaluation
- Record Job Runner
- age_context.py
- Workflow Readiness Registry
- Monte Carlo Identity Uncertainty
- A4.2 Explicit anatomical reference frame (REFERENCE_FRAME.md)
- _core_module
- _request_refit
- compute
- test_external_python.py
- Craniometry Tests
- make_legacy_scene.py
- Craniometry & Romanian Guide
- Addon Setup & Tissue Operators
- Anatomical Rules Docs
- Approximation Record Docs
- Marker Depth Adjustment Docs
- Mesh Coherence Docs
- Audit & Local Correction Docs
- Rule Comparison CLI
- sensitivity.py
- Cranial Features & Pose Docs
- _gnm_live_on_load_post
- Addon Symmetry & Midsagittal
- Surface Normal Estimation
- test_provenance.py
- Placement Repeatability (Blender)
- blender_catalog_checks.py
- calibration.py
- Bone-Skin Coherence
- Official GNM Model SHA-256 Checksum
- test_workflow_menu.py
- blender_catalog_migration.py
- test_landmarks_catalog.py
- surface_origin.py
- Profile Error Tests
- V21 Workflow Docs (RO)
- Presentation & Baseline Docs
- blender_tissue_checks.py
- Blender Performance Checks
- Blender Rule & Frame Checks
- Placement Atlas Rendering
- Marker Depth Adjustment
- test_prior_compare.py
- Marker Protocol & Atlas Docs
- Saved-Fit Export Docs
- Tissue SD & Error Tasks
- test_rule_contracts.py
- dental_consistency.py
- Marker Normals Docs
- B1.2 shared local-correction preparation (plan.apply / plan.record)
- A2.4 Operator-supplied empirical error-limit calibration
- Directional Thickness Tests
- Bone Reference Registry Docs
- articulation.py
- Blender Rule Panel
- Bone Coverage Tests
- TASKS.md Analysis and Revised Plan (V19 Review)
- pathlib
- re
- A2 Uncertainty Tasks
- Regression Suite Manifest
- features.py
- Addon Dual Viewports
- blender_features.py
- Offline Pipeline Docs
- test_anomaly.py
- Anomaly & Check Policy Docs
- GNM_UL_cranial_measurements
- Blender Articulation Checks
- FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda
- test_extended_references.py
- record_job.py
- blender_restoration.py
- blender_export_paths.py
- profile.py
- local_correction.py
- blender_reference_frame.py
- Fragment Proposals Docs
- finite_array
- TASK A4.1: Extended Bone References and Definition Review
- Dental Consistency Docs
- INSTALL.md: Installation and offline preparation
- Addon Standardized Captures
- _live_timer_tick
- Explicit tissue-table selection and comparison (A1.3)
- gnm_backend.py
- Addon Mirror Reconstruct
- measurement_fit.py
- propose
- 5. Decizii
- test_catalog.py
- LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check
- catalog.py
- Offline fit baseline replay
- Project Metadata
- blender_workflow_checks.py
- gnm_reconstruct.py
- Compare Neutral / Selected Prior Blender operator
- test_geometry_fit.py
- uncertainty_export.py
- Native-topology Measurements and Rule Comparison (A3.3)
- draw_endpoint_review
- tissue.py
- blender_sensitivity.py
- FaceModelData
- blender_acquisition.py
- mapping.py
- Optional Reviewed Sagittal Profile (A4.4)
- blender_spline_checks.py
- digest
- empty_manifest
- test_depth_weighting.py
- Head-only identity subspace (--identity-subspace head)
- PropertyGroup
- GNM_PT_articulation
- blender_prior_audit_checks.py
- control_residuals

## God Nodes (most connected - your core abstractions)
1. `sha256_file()` - 134 edges
2. `run_pipeline()` - 125 edges
3. `finite_array()` - 108 edges
4. `PipelineConfig` - 105 edges
5. `_json()` - 84 edges
6. `read_marker_csv()` - 83 edges
7. `atomic_text()` - 79 edges
8. `canonical_bytes()` - 78 edges
9. `GNMBackend` - 72 edges
10. `write_marker_csv_v3()` - 66 edges

## Surprising Connections (you probably didn't know these)
- `5.3 Ce se elimină` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `Task 8b: Add-onul — migrarea scenelor vechi și confirmarea adâncimilor vechi (B1)` --references--> `_included_fit_markers()`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_export_landmark_json`  [INFERRED]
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

## Communities (177 total, 14 thin omitted)

### Community 0 - "sha256_file"
Cohesion: 0.06
Nodes (34): default_npz_path(), GNMBackend, main(), main(), atomic_text(), export_heatmap_ply(), _heat_color(), load_skull_samples() (+26 more)

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.06
Nodes (40): rigid_delta(), PipelineConfig, _nasal_diagnostic_report(), run_pipeline(), test_tissue_comparison_retains_same_age_audit(), run(), test_invalid_transform(), test_offline_preserves_pose_record_and_does_not_rearticulate() (+32 more)

### Community 2 - "numpy"
Cohesion: 0.14
Nodes (19): compute_vertex_normals(), deformation_metrics(), donor_surface_contacts(), geometry_quality(), _overlapping_boxes(), sampled_bone_clearance(), self_contacts(), triangles_contact() (+11 more)

### Community 3 - "load_table"
Cohesion: 0.06
Nodes (42): MarkerTarget, apply_table(), table_source(), case_posture(), empty_table(), load_table(), write_table(), has_documented_tissue_source() (+34 more)

### Community 4 - "blender_craniometry.py"
Cohesion: 0.11
Nodes (27): changed(), clear_segment(), copy_bone_marker(), copy_recorded_point(), counterpart(), create_skin_control(), definition_changed(), _detach() (+19 more)

### Community 5 - "geometry.py"
Cohesion: 0.16
Nodes (7): build_face_dense_regions(), _cross2(), extract_nasal_profile(), _fit_line_pca(), fit_lower_nasal_tangent(), fit_upper_nasal_tangent(), gerasimov_pronasale()

### Community 6 - "fit_identity"
Cohesion: 0.10
Nodes (23): landmark_holdout(), active_components(), validate_active_components(), fit_identity(), LossConfig, stability_warnings(), fit_preview(), _fit_record() (+15 more)

### Community 7 - "export.py"
Cohesion: 0.10
Nodes (22): export_bundle(), main(), region_indices(), replay_vertices(), representative_indices(), _sample(), summarize_ensemble(), test_beta_selection_centroid_then_farthest() (+14 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.15
Nodes (19): _case(), describe_age(), is_declared(), resolve(), validate_estimate(), context_text(), describe_context(), with_case_metadata() (+11 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (41): _hash(), validate_report(), assess(), case_template(), _count(), empty_domain(), _keys(), main() (+33 more)

### Community 10 - "test_tissue_directions.py"
Cohesion: 0.11
Nodes (21): canonicalize_keys(), DirectionManifest, load_directions(), main(), make_template(), _object(), resolve_direction(), _review() (+13 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.07
Nodes (39): assess(), _configured(), empty_policy(), _geometry(), main(), _number(), _row(), _text() (+31 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.07
Nodes (43): build_record(), canonical_bytes(), compile_record(), empty_limitations(), main(), _text(), _fit(), _strings() (+35 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.15
Nodes (23): empty_manifest(), fit_calibration(), load_manifest(), main(), digest(), manifest_case(), test_bundled_example_hashes_and_known_negative_holdout(), test_cli_deterministic_fit_evaluate_and_no_overwrite() (+15 more)

### Community 14 - "blender_surface_origin.py"
Cohesion: 0.11
Nodes (13): GNM_OT_dental_consistency, pick(), evaluated_geometry(), generated_surface(), sample_surface(), source_geometry(), check(), _decode() (+5 more)

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.10
Nodes (34): build_summary(), validate(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize() (+26 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.09
Nodes (30): prepare_request(), read_result(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings(), render_bundle() (+22 more)

### Community 17 - "test_local_correction.py"
Cohesion: 0.18
Nodes (20): prepare_local_correction(), fixture(), legacy(), test_degenerate_selected_centres_fail_without_synthesizing_anatomy(), test_dense_region_labels_are_not_guessed(), test_detached_snapshot_and_repeat_apply_never_accumulate(), test_exact_legacy_selection_and_default_scipy_output(), test_exclusion_is_at_statistical_marker_not_target_and_strict_boundary() (+12 more)

### Community 18 - "read_marker_csv"
Cohesion: 0.10
Nodes (32): load_csv_targets(), read_marker_csv(), write_marker_csv_v2(), write_marker_csv_v3(), numerical_environment(), main(), _row(), test_failed_export_preserves_destination_and_cleans_temporary() (+24 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.12
Nodes (34): prepare_export_request(), export_bundle(), write(), validate(), geometry_lines(), main(), _read(), read_result() (+26 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.07
Nodes (20): _add_live_handler(), _add_marker(), _check_external_python(), _draw_live_section(), _encode_index(), GNM_OT_check_python, GNM_OT_init_markers, GNMBoneSource (+12 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.10
Nodes (27): _dentition(), documented(), _geometry(), _number(), screen(), _validate(), _clip_height(), _facet_areas() (+19 more)

### Community 22 - "test_blender_prior_audit.py"
Cohesion: 0.16
Nodes (13): load_comparison(), _surface(), validate_request(), validate_justification(), test_bundle_roundtrip_and_relocation(), test_different_topology_rejected_even_with_matching_hashes(), test_invalid_obj_rejected(), test_missing_completion_marker_rejected() (+5 more)

### Community 23 - "test_depth_weighting.py"
Cohesion: 0.06
Nodes (23): multiply_weights(), balanced_indices(), dense_fit_weights(), FitInfo, FitResult, normalized_dense_weights(), dense_correspondences(), model_winding_flip() (+15 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.12
Nodes (26): _csv(), distances(), _file(), _folder(), freeze(), _ids(), initialize(), inventory() (+18 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.09
Nodes (17): apply_preview(), asset_for(), assign_uv(), checked_preview(), coordinates(), digest(), fit_state(), freeze() (+9 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.06
Nodes (42): topology_matches(), source_hashes(), apply_target(), assign_values(), checked_state(), confirm_legacy(), diagnose(), _edit() (+34 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.11
Nodes (24): _covariance_config(), covariance_crosscheck(), fixed_pose_design(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error() (+16 more)

### Community 28 - "blender_articulation.py"
Cohesion: 0.17
Nodes (23): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNMArticulationSettings, _json() (+15 more)

### Community 29 - "pipeline.py"
Cohesion: 0.05
Nodes (35): load_policy(), report_text(), depth_needs_confirmation(), check_landmark_consistency(), flag_outliers(), finalize_snapshot(), build_scalp_mask(), build_vertex_region_map() (+27 more)

### Community 30 - "Workflow UI Panels"
Cohesion: 0.09
Nodes (30): bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, restoration(), tissue(), action(), case() (+22 more)

### Community 31 - "reference_frame.py"
Cohesion: 0.10
Nodes (20): attach_snapshot(), _angle(), camera_basis(), compute_frame(), empty_config(), geometry_frame(), input_signature(), _inputs() (+12 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.16
Nodes (18): empty_registry(), empty_rule(), validate_registry(), error_fixture(), reviewed_fixture(), sample(), test_bundled_sources_are_unverified_and_unconfigured(), test_cli_json_preserves_unicode_under_console_encodings() (+10 more)

### Community 33 - "json"
Cohesion: 0.09
Nodes (15): create(), _markers(), _publish(), read_reviewed_map(), main(), main(), test_baseline_replay_and_drift(), test_incomplete_or_redirected_run_never_publishes() (+7 more)

### Community 34 - "scenarios.py"
Cohesion: 0.12
Nodes (24): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register() (+16 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.14
Nodes (16): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), marker_metadata.tissue_application JSON record, Offline tissue-table comparison (--tissue-compare), Bundled tissue-table migration (A1.2) (+8 more)

### Community 36 - "blender_marker_normals.py"
Cohesion: 0.11
Nodes (15): calculate(), clear_preview(), export_record(), marker_source(), normal_frame(), receipt(), record_application(), set_direction() (+7 more)

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.09
Nodes (18): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+10 more)

### Community 38 - "craniometry.py"
Cohesion: 0.16
Nodes (15): _bool(), case_reference(), load_document(), measure(), Measurement, require_reference_definition(), resolve_controls(), _sha() (+7 more)

### Community 39 - "Scientific Basis and Limits"
Cohesion: 0.10
Nodes (28): Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method, Gietzen et al. (2019) Dense Statistics of Soft Tissue Thickness, Google GNM Parametric Head Model (+20 more)

### Community 40 - "optimize.py"
Cohesion: 0.10
Nodes (17): condition(), issue(), deform(), _gaussian(), _cross_matrix(), fit_pose(), build_protected_mask(), pair_label() (+9 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.24
Nodes (9): Acceptance checks (pytest, build_addon, blender_smoke), Release candidate verification procedure, T0.2 baseline comparison snapshot (baseline/5.0.0rc10), test_addon_zip_contains_core_and_cli(), test_candidate_archive_identity_and_reproducibility(), test_no_background_thread_creation_in_blender(), test_zip_includes_schema_and_is_importable_without_source_tree(), build() (+1 more)

### Community 42 - "Tissue Table Validation"
Cohesion: 0.15
Nodes (22): export_csv(), import_csv(), main(), validate_table(), sample(), test_atomic_writes_keep_destination_on_failure(), test_bundled_table_ids_rejected(), test_cli_roundtrip_refuses_overwrite_input_and_preserves_failed_output() (+14 more)

### Community 43 - "blender_smoke.py"
Cohesion: 0.05
Nodes (20): run_atlas_checks(), run_capture_checks(), run_craniometry_checks(), run_depth_checks(), run_depth_undo_checks(), run_extended_reference_checks(), run_feature_checks(), obj_record() (+12 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.08
Nodes (17): _case_name(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _gnm_collection(), _gnm_live_row_status(), GNM_OT_clear_gnm_override, GNM_OT_export_landmark_json, GNM_OT_pick_gnm_vertex (+9 more)

### Community 45 - "blender_legacy_scene_checks.py"
Cohesion: 0.12
Nodes (17): check_b1(), check_confirm_all(), check_counts(), check_labels(), check_open(), check_receipts(), check_reopen(), check_review() (+9 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.15
Nodes (19): compare_prediction(), measure_and_compare(), _finite(), Prediction, RuleResult, cuts(), run(), test_bad_mapping_rejected() (+11 more)

### Community 47 - "features.py"
Cohesion: 0.11
Nodes (24): GNM_OT_features, GNM_OT_sensitivity, compute_features(), definition_hash(), empty_config(), main(), units(), validate_config() (+16 more)

### Community 48 - "test_profile.py"
Cohesion: 0.16
Nodes (18): _number(), prepare(), refine(), fitted(), test_clip_and_inactive_components(), test_frozen_protocol_refuses_profile(), test_gaps_are_explicit_and_never_interpolated(), test_hand_computed_ridge_and_preserved_markers() (+10 more)

### Community 49 - "_compute_fit"
Cohesion: 0.13
Nodes (10): _adaptive_lambda(), _compute_fit(), _dense_rows(), _gerasimov_worker(), _icp_deform_job(), _live_dense_config(), _live_lambda(), _multi_start_icp() (+2 more)

### Community 50 - "test_local_spline.py"
Cohesion: 0.13
Nodes (22): bounded_tps_correction(), LinearPolyharmonic3D, sample(), scipy_field(), test_affine_reproduction_and_zero_field(), test_bad_chunk_sizes(), test_bad_evaluation_points(), test_chunking_empty_queries_and_detached_state() (+14 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.10
Nodes (28): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261), Rangel-de Lazaro et al. (2026), Table 2 (+20 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.10
Nodes (7): GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, _scene()

### Community 53 - "Postfit Evaluation"
Cohesion: 0.11
Nodes (18): check_topology(), evaluate(), load_asset(), pose_eyes(), PresentationAsset, rotation(), similarity_matrix(), asset() (+10 more)

### Community 54 - "Record Job Runner"
Cohesion: 0.14
Nodes (17): _digest(), prepare_request(), read_result(), start_record(), request_data(), test_bad_request_rejected_before_launch(), test_changed_result_not_displayed(), test_diagnostic_only_result_stays_diagnostic() (+9 more)

### Community 55 - "age_context.py"
Cohesion: 0.15
Nodes (11): age_text(), empty_estimate(), load_case_age(), main(), TASK A6.2: Age-at-Death Context, Age Snapshot in Tissue History and Marker CSV, Inclusive Age-Interval Audit and Conflict Checking, Deterministic Multi-Table Age Comparison CLI (+3 more)

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.14
Nodes (21): correspondence_key(), _carries_values(), case_checks(), depth_entered(), donor_checks(), is_used(), Issue, marker_checks() (+13 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.11
Nodes (22): placement_config(), _truncated_depths(), test_placement_json_with_old_keys_is_keyed_by_new_ids(), run(), test_auto_lambda_is_refitted_in_every_sample(), test_cli_input_change_refuses_publication(), test_cli_reproducibility_safe_outputs_and_config_errors(), test_config_typo_and_unknown_marker_rejected() (+14 more)

### Community 58 - "A4.2 Explicit anatomical reference frame (REFERENCE_FRAME.md)"
Cohesion: 0.20
Nodes (7): craniometry.reference_frame snapshot, Declared midsagittal plane and tolerance, A4.2 Explicit anatomical reference frame (REFERENCE_FRAME.md), Frame configuration JSON (schema_version 1), Three-point Frankfort plane (Porion R/L + Orbitale), RAS reference frame (frame_to_world / world_to_frame), Reviewed frame for standardized captures

### Community 59 - "_core_module"
Cohesion: 0.11
Nodes (21): _autodetect_paths(), _bone_sources(), _build_snapshot(), _core_module(), _ensure_cranio(), _export_markers(), _export_registered_bones(), GNM_OT_export_csv (+13 more)

### Community 60 - "_request_refit"
Cohesion: 0.09
Nodes (10): _build_dense_set(), GNM_OT_delete_marker, GNM_OT_icp_deform, _on_dense_param_update(), _on_dense_toggle_update(), _on_fit_settings_update(), _on_prior_selection_update(), _refresh_dense_set() (+2 more)

### Community 61 - "compute"
Cohesion: 0.21
Nodes (19): compute(), pose_matrix(), add_profile(), case_data(), test_axes_and_rotation_order(), test_cli_reproducibility_and_output_safety(), test_evidence_and_scope_gates(), test_failed_scenario_is_not_filtered() (+11 more)

### Community 62 - "test_external_python.py"
Cohesion: 0.12
Nodes (14): executable_path(), inspect_python(), test_model_mirror_pairs(), test_actual_python_probe_ignores_embedded_python_paths(), test_external_process_handles_unicode_spaces_and_metacharacters(), test_linux_environment_is_not_accepted_as_windows_python(), test_probe_reports_incompatible_environment(), test_probe_translates_native_format_error() (+6 more)

### Community 63 - "Craniometry Tests"
Cohesion: 0.21
Nodes (16): control_protocol(), case(), problem(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit(), test_endpoint_metadata_diagnostic_reports_only_the_failed_field() (+8 more)

### Community 64 - "make_legacy_scene.py"
Cohesion: 0.19
Nodes (9): _addon(), build_b1_scene(), build_reviewed_scene(), _location(), main(), _metric(), read_scene(), review_state() (+1 more)

### Community 65 - "Craniometry & Romanian Guide"
Cohesion: 0.14
Nodes (22): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Export Measurements JSON, Independent donor distance control (bone chord + signed adjustment), Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), Marker CSV v3 (+14 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.06
Nodes (14): GNM_OT_adjust_marker_depths, GNM_OT_apply_tissue_table, GNM_OT_audit_landmarks, GNM_OT_finalize_local, GNM_OT_import_setup, GNM_OT_load_live_model, GNM_OT_marker_normal, GNM_OT_next_unplaced (+6 more)

### Community 67 - "Anatomical Rules Docs"
Cohesion: 0.10
Nodes (24): Post-fit presentation copy (GNM UV, expressions, teeth, eyes), A3.2 rule contracts and unavailable-rule handling, Six bundled bibliographic leads (needs_verification), cranio.rules.engine.predict, Anatomical-rule evidence registry (A3.1), Guyomarc'h & Stephan (2012), NotConfigured, Prediction contract (+16 more)

### Community 68 - "Approximation Record Docs"
Cohesion: 0.17
Nodes (23): Guided skull scenarios, 5.1.0rc1 T-FINAL release candidate (add-on 20.0.0), Explicit A2.1 Monte Carlo association (linked_uncalibrated_analysis), Derived approximation record (A7.1), Derived status (diagnostic_only / recorded_not_validated), cranio.record build, approximation_record.json / approximation_record.txt / provenance.json, Operator-approved RO/EN limitations (+15 more)

### Community 69 - "Marker Depth Adjustment Docs"
Cohesion: 0.08
Nodes (28): Manual tissue-depth scenarios (MARKER_DEPTH_ADJUSTMENT.md), Depth adjustment selection checkboxes, Apply to Selected Depths operator, Single settled refit per depth batch (Live), Depth adjustment audit history, Marker CSV v3 (MARKERS.md), Bone landmark columns (bone_x, bone_y, bone_z), Bone source provenance fields (bone_source_id, bone_source_geometry_sha256, articulation_reviewed) (+20 more)

### Community 70 - "Mesh Coherence Docs"
Cohesion: 0.10
Nodes (20): Bone-skin coherence measurement T0.3 (MESH_COHERENCE.md), Barycentric triangle site specification, gnm.bone-coverage-review.v1 review file, Bone surface without skin coverage, Coherence inventory command (file hashes and mesh angles), gnm.coherence-review.v1 review file, Face mesh minimum triangle angle, Profile error against withheld skin reference (+12 more)

### Community 71 - "Audit & Local Correction Docs"
Cohesion: 0.12
Nodes (21): Proper-rotation Umeyama alignment, Nonadjacent exterior skin triangle contact check, Fit entry points (live preview, Finalize, Run Offline, CLI), Global scale estimation (weighted Umeyama), Historical repository audit (2026-09-25, b72fb73), Local correction displacement caps (8 mm / 15 mm scalp, 0.25 protected damping), Nasospinale_BazaNas / Acanthion 1.5 mm proximity pair, Limitations recorded in September 2026 (+13 more)

### Community 72 - "Rule Comparison CLI"
Cohesion: 0.13
Nodes (13): _protected_inputs(), _snapshot(), empty_map(), _fields(), main(), _model(), _triangles(), validate_map() (+5 more)

### Community 73 - "sensitivity.py"
Cohesion: 0.19
Nodes (7): _classification(), empty_config(), pose_parameters(), validate_config(), TASK A4.6: Explicit Mandibular Pose Sensitivity, Mandibular Pose Sensitivity Scenario Engine, Optional Profile Bone-Normal Targets

### Community 74 - "Cranial Features & Pose Docs"
Cohesion: 0.11
Nodes (19): jaw_transverse_offset score, A4.3 protocol-defined cranial features, anb_angle (A-N-B), Conditional placement intervals (conditional_uncalibrated), Feature configuration contract (ten feature rows), cranio.features template / compute, Feature geometry kinds (distance, ratio, angle, signed_angle, ...), gnathic_ratio (Ba-Pr / Ba-N) (+11 more)

### Community 75 - "_gnm_live_on_load_post"
Cohesion: 0.15
Nodes (10): _case_vertices(), _gnm_live_on_load_post(), GNM_OT_cancel_offline, _migrate_scenes(), _normal_settings_changed(), register(), _saved_vertices(), _stop_offline() (+2 more)

### Community 76 - "Addon Symmetry & Midsagittal"
Cohesion: 0.10
Nodes (10): _compute_asymmetry_rows(), _fit_midsagittal_plane(), GNM_OT_asymmetry_report, GNM_OT_place_marker, GNM_OT_recenter_on_plane, GNM_OT_session_report, GNM_OT_toggle_plane_preview, _pair_label() (+2 more)

### Community 77 - "Surface Normal Estimation"
Cohesion: 0.23
Nodes (14): _closest_points(), estimate_normal(), grid(), near(), test_broken_edge_warns_but_does_not_invent_missing_surface(), test_invalid_or_unsupported_inputs_fail_explicitly(), test_narrow_fragment_cannot_supply_a_stable_plane(), test_nearby_disconnected_fragments_are_not_averaged() (+6 more)

### Community 78 - "test_provenance.py"
Cohesion: 0.11
Nodes (12): bilateral_pairs(), _existing(), load_prior(), marker_file(), model_file(), raw_v3_writer(), ready_state(), user_tissue_table() (+4 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.14
Nodes (13): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+5 more)

### Community 80 - "blender_catalog_checks.py"
Cohesion: 0.06
Nodes (49): _assert_review_current(), _bone_only_csv(), check_current_scene_skips_snapshots(), check_depth_writers(), check_entered_depth_clears_legacy_flag(), failing(), check_export_reimport(), check_fault_on_open() (+41 more)

### Community 81 - "calibration.py"
Cohesion: 0.19
Nodes (12): coverage_metrics(), evaluate_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys(), _measurements(), protocol_hash() (+4 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.25
Nodes (13): _classify(), measure(), saved_obj_mesh(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json(), test_invalid_ply_solid_declines_volume_score() (+5 more)

### Community 83 - "Official GNM Model SHA-256 Checksum"
Cohesion: 0.07
Nodes (18): import_comparison(), _read(), offline_qc_summary(), Official GNM Model SHA-256 Checksum, TASK A4.5: Explicit Mandibular Articulation, Stale Placement/Pose/Geometry Signatures, TASK A6.1: Paired Prior Audit, Final and Statistical Difference PLYs (+10 more)

### Community 84 - "test_workflow_menu.py"
Cohesion: 0.09
Nodes (35): reviewed_vertices(), evaluate(), require_ready(), placed_row(), ready_state_data(), unplaced_row(), _reviewed(), _row() (+27 more)

### Community 85 - "blender_catalog_migration.py"
Cohesion: 0.08
Nodes (23): _DryRun, ensure_current(), _guide(), _Journal, _loads(), mark_current(), migrate_scene(), rename() (+15 more)

### Community 87 - "surface_origin.py"
Cohesion: 0.39
Nodes (5): apply_sd(), digest(), policy(), _str(), validate_receipt()

### Community 88 - "Profile Error Tests"
Cohesion: 0.24
Nodes (17): export_obj(), anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor(), test_documented_reference_access() (+9 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.10
Nodes (24): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package), Landmark types I/II/III (+16 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.16
Nodes (9): benchmark_numpy_spline.json local spline benchmark, Regression suite (examples/regression/suite.json), Hierarchical linear blend skinning for eye rotation, GNM Head v3 asset (17,821 vertices, 35,324 triangles), Load GNM UV Texture, Native GNM expression, tongue, pupil, teeth and eye controls, Presentation copy (Create Presentation Copy), Presentation shape keys and .blend metadata (+1 more)

### Community 91 - "blender_tissue_checks.py"
Cohesion: 0.19
Nodes (7): run_context_checks(), run_direction_checks(), make_scene(), run_offline_weighting_checks(), run_tissue_checks(), run_tissue_undo_checks(), write_user_table()

### Community 92 - "Blender Performance Checks"
Cohesion: 0.07
Nodes (5): run_icp_score_check(), run_map_checks(), run_source_checks(), HeadlessLayout, run_performance_checks()

### Community 93 - "Blender Rule & Frame Checks"
Cohesion: 0.11
Nodes (3): run_reference_frame_checks(), Layout, run_rule_checks()

### Community 94 - "Placement Atlas Rendering"
Cohesion: 0.10
Nodes (17): active_label(), clear(), draw(), GNM_OT_atlas_refresh, _key(), _reference(), reference_object(), register() (+9 more)

### Community 95 - "Marker Depth Adjustment"
Cohesion: 0.11
Nodes (12): adjusted_depth(), apply_adjustment(), audit_for(), _apply_changes(), history(), apply_selected_table(), latest_context_messages(), offline_weight_table() (+4 more)

### Community 96 - "test_prior_compare.py"
Cohesion: 0.11
Nodes (17): scientific_settings(), read_exported_vertices(), comparison(), read_summary(), test_changed_input_or_child_artifact_has_no_summary(), test_cli_audit_flags_and_unicode_reason(), test_geometry_and_difference_metrics_repeat(), test_invalid_requests_prevent_creation() (+9 more)

### Community 97 - "Marker Protocol & Atlas Docs"
Cohesion: 0.14
Nodes (17): Add Missing Markers operator, PDF-based marker protocol (PDF_PROTOCOL.md), Apply Table 2 Tissue Depths operator, Dense surface constraint regional offsets, Gerasimov nasal diagnostic (experimental), GNM skin vertex candidate map for added sites, Marker sets: Extended 48, Paper 32, Legacy 27, Rangel-de Lazaro et al. (2026) A face from the pre-Columbian Caribbean, Virtual Archaeology Review 17(34) (+9 more)

### Community 98 - "Saved-Fit Export Docs"
Cohesion: 0.14
Nodes (20): GUIDED_SCENARIOS.md: Guided marker scenarios (B3), cranio/data/scenarios.json (weights labelled calibrate), Case rules JSON (exclude, weights, required_policy_ids), Guided skull scenario (Preview / Apply Marker Rules), Scenario profiles: Complete, Partial/mixed, Mandible absent, Deformed, Reviewed Sagittal Plane, A7.3.1 Gated Labelled Saved-fit Mesh Export, Export Labelled Saved-fit Mesh (Blender) (+12 more)

### Community 99 - "Tissue SD & Error Tasks"
Cohesion: 0.18
Nodes (11): Weighted Ridge Identity Fitting with Radial Huber Reweighting, A1.4 Optional Tissue SD Weighting (Task Report), Inverse-SD-square Depth Weighting (--depth-weighting sd), Tissue Migration Regression Replay (seed 1902), A1.5 Selected-marker Tissue Measurement Directions (Task Report), Atomic Tissue Application Planner with Rollback, Reviewed Tissue Direction Manifest, A1.6 Tissue Estimator and Posture Metadata (Task Report) (+3 more)

### Community 100 - "test_rule_contracts.py"
Cohesion: 0.08
Nodes (21): NotConfigured, predict(), predict(), _predict(), readiness(), _rows(), predict(), load_registry() (+13 more)

### Community 101 - "dental_consistency.py"
Cohesion: 0.19
Nodes (11): _asset(), compare(), main(), _metric(), _obj(), result_text(), run(), _save() (+3 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.14
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "B1.2 shared local-correction preparation (plan.apply / plan.record)"
Cohesion: 0.17
Nodes (12): LOCAL_CORRECTION_PREPARATION.md: B1.2 shared preparation of local correction, Bounded local correction solver (tanh cap, protected damping; SciPy/NumPy backends), Integer face-cap truncation fix, marker_metadata.local_correction_preparation report record, B1.2 shared local-correction preparation (plan.apply / plan.record), B1.1 NumPy local-correction backend (NUMPY_LOCAL_SPLINE.md), B1 reversible Blender Finalize operator (pending), SciPy RBFInterpolator default backend (+4 more)

### Community 104 - "A2.4 Operator-supplied empirical error-limit calibration"
Cohesion: 0.14
Nodes (19): Manual placement repeatability B2.4 (PLACEMENT_REPEATABILITY.md), A2 marker ensemble sensitivity scenario (cranio.uncertainty --repeatability), A/B manual placement repeatability study, Pick Selected Bone Site operator, placement_error.json repeat placement report, Validare CT pe subiect (cazurile 03260 si 03266), A2.4 Operator-supplied empirical error-limit calibration, Calibration manifest (schema_version, protocol, cases) (+11 more)

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.17
Nodes (16): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Table 3 craniometry catalogue (22 bone references, 14 chords) (+8 more)

### Community 107 - "articulation.py"
Cohesion: 0.15
Nodes (7): closed_manifold(), point_distances(), check_surfaces(), _inside(), Explicit Mandibular Articulation, test_open_surface_not_assumed_closed(), test_partial_reference_distances()

### Community 108 - "Blender Rule Panel"
Cohesion: 0.12
Nodes (7): draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines(), TASK A3.4: Blender Anatomical-Rule Inspection Panel, Shared-Core Parity Check

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "TASKS.md Analysis and Revised Plan (V19 Review)"
Cohesion: 0.08
Nodes (24): Saved-fit Export Exit Codes (0 / 3 held / 2 invalid), Numerical Contract and Scientific Traceability (5.0.0rc4), Adaptive Lambda clip(base * 48 / n_used), Geometry QC (--geometry-qc basic / full), Experimental Markerless ICP, Observed Bone Sources Registry, Required-QC Exit Codes (0 / 2 / 3), Reviewed Landmark Map (schema_version 1) (+16 more)

### Community 111 - "pathlib"
Cohesion: 0.12
Nodes (5): main(), main(), main(), main(), main()

### Community 112 - "re"
Cohesion: 0.24
Nodes (11): image_stem(), for_uncertainty(), paired_report(), _session(), _text(), metadata(), pair(), test_a2_consumes_report_only_with_documented_model() (+3 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.19
Nodes (14): Seeded Monte Carlo Marker-error Ensemble, Paired Prior Scenarios, A2.2 Ensemble Mean, SD Fields and Representative Samples (Task Report), Ensemble Mean OBJ and Coordinate-SD PLY Export, Representative Sample Selection (beta centroid / farthest-point), Staged Export Publication with Hash Rechecks, A2.3 Conditional Linear Covariance (Task Report), Augmented Least-squares Monte Carlo Cross-check (+6 more)

### Community 114 - "Regression Suite Manifest"
Cohesion: 0.13
Nodes (14): cases, protocol, alignment_protocol, error_definition, fit_settings_sha256, model_sha256, pooling, prediction_kind (+6 more)

### Community 115 - "features.py"
Cohesion: 0.12
Nodes (12): evaluate_geometry(), _length(), needs_frame(), _observations(), _required(), _verified(), TASK A4.2: Reference Frame and Standardized Orientation, Capture Camera Restoration on Render Failure (+4 more)

### Community 116 - "Addon Dual Viewports"
Cohesion: 0.19
Nodes (5): _gnm_live_objects(), GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay, _sync_gnm_to_right_local_view(), _view3d_areas_sorted()

### Community 117 - "blender_features.py"
Cohesion: 0.14
Nodes (3): GNM_PT_features, GNMFeatureSettings, Reviewed Articulation Gate

### Community 118 - "Offline Pipeline Docs"
Cohesion: 0.18
Nodes (12): External Python executable check, Output SHA-256 integrity check, Dense facial offsets and scalp depth, Dense skull constraints (experimental), Offline fitting pipeline (gnm_reconstruct.py), Pipeline outputs (face.obj, face_statistical.obj, face_heatmap.ply, face_statistici.txt), Run Offline Fit and Import, SD depth weighting (--depth-weighting sd) (+4 more)

### Community 119 - "test_anomaly.py"
Cohesion: 0.36
Nodes (9): template(), inputs(), rule(), test_analytic_distortions_pose_rotation_partial_and_stale(), test_degenerate_and_unconfigured_are_not_negative_results(), test_fit_actions_reports_and_default_mesh_parity(), test_partial_dentition_uses_inspected_sites_and_current_source(), test_reject_case_mismatch_and_undocumented_source() (+1 more)

### Community 120 - "Anomaly & Check Policy Docs"
Cohesion: 0.17
Nodes (11): absent_reviewed_sites score, Anomaly policy (--anomaly-policy: flag / reduce / exclude), anterior_mandible_chord score, axis_obliquity score, C1 descriptive bone screens, dentition_observation case metadata, vault_breadth_length score, vault_side_difference score (+3 more)

### Community 122 - "Blender Articulation Checks"
Cohesion: 0.25
Nodes (3): error(), run_articulation_checks(), run_articulation_undo()

### Community 123 - "FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda"
Cohesion: 0.18
Nodes (12): FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda, Audit Landmark Duplicates (GNM_Landmark_Audit), Caple (2018) Elliptical Fourier analysis of lateral skull profiles (thesis), Digitally repaired marker provenance, Global half-skull mirroring (replaced), Landmark audit (48 registry labels / 48 distinct skin vertices), Separate mandibular plane / Mandible articulated with cranium, Observed bone sources registry (add-on 17) (+4 more)

### Community 124 - "test_extended_references.py"
Cohesion: 0.26
Nodes (8): empty_document(), point(), test_aliases_cannot_double_count_same_bone_point(), test_missing_and_reconstructed_do_not_become_observed(), test_new_points_accept_independent_fragments_and_keep_14_chords(), test_new_points_cannot_enable_unregistered_skin_measurements(), test_review_requires_nonplaceholder_definition_and_source(), test_v3_metadata_roundtrip_and_offline_mesh_identity()

### Community 125 - "record_job.py"
Cohesion: 0.23
Nodes (9): start(), clean_environment(), launch_error(), process_options(), start_pipeline(), start_consistency(), start_export(), _start_module() (+1 more)

### Community 126 - "blender_restoration.py"
Cohesion: 0.19
Nodes (9): build_patch(), check_source(), protected_surface(), donor_half(), fit_reference_plane(), plane_values(), reflect_points(), test_degenerate_plane_and_mixed_side_donor_are_rejected() (+1 more)

### Community 127 - "blender_export_paths.py"
Cohesion: 0.20
Nodes (9): default_folder(), error_message(), export_file(), export_folder(), _path(), publish_captures(), poll_job(), stop() (+1 more)

### Community 128 - "profile.py"
Cohesion: 0.29
Nodes (3): TASK A4.4: Reviewed Segmented Sagittal Profile Refinement, Profile Non-Worsening Acceptance Gates, Profile Manifest

### Community 129 - "local_correction.py"
Cohesion: 0.13
Nodes (8): _indices(), _near_markers(), _positive(), PreparedCorrection, B1.2 Shared local-correction preparation (task record), BLENDER_LOCAL_PREPARATION_PASS check, Base-vs-branch byte-identical end-to-end comparison, Fractional scalp cap preservation (integer-array truncation fix)

### Community 130 - "blender_reference_frame.py"
Cohesion: 0.14
Nodes (5): compute(), current_record(), GNM_OT_reference_frame, GNM_PT_reference_frame, GNMReferenceFrameSettings

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "finite_array"
Cohesion: 0.09
Nodes (15): _project(), _distance_rows(), solve(), loo_select_lambda(), _per_component_lambda(), _kernel(), finite_array(), validate_points() (+7 more)

### Community 133 - "TASK A4.1: Extended Bone References and Definition Review"
Cohesion: 0.13
Nodes (11): TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure, Needs-Verification Bibliographic Leads, Pending Numerical A3.2 Formulas, TASK A3.3: Measurement and Comparison Foundation, Case-Input Adapters (Pending), Euclidean Widths and World-mm Positions, Signed Scalar and Vector Residuals, TASK A4.1: Extended Bone References and Definition Review (+3 more)

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.23
Nodes (14): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown) (+6 more)

### Community 135 - "INSTALL.md: Installation and offline preparation"
Cohesion: 0.08
Nodes (32): Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, GHID_RO.md: Romanian quick guide 5.1.0rc1 / addon 20.0.0, Apply Table 2 Tissue Depths, Marker sets: Extended 48 / VAR 2026 Table 2: 32 / Legacy 27, Offline outputs (statistical OBJ, final OBJ, heatmap PLY, stats TXT, report JSON), Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Pogonion GNM candidate correction (12284 to 12261) (+24 more)

### Community 136 - "Addon Standardized Captures"
Cohesion: 0.29
Nodes (3): _estimate_facial_axes(), GNM_OT_capturi_standardizate, _render_documentation_still()

### Community 137 - "_live_timer_tick"
Cohesion: 0.12
Nodes (12): _apply_result(), _assert_prepared_current(), _bind_case(), _case_token(), _fingerprint(), _gnm_live_on_depsgraph(), GNM_OT_toggle_live, _live_timer_tick() (+4 more)

### Community 138 - "Explicit tissue-table selection and comparison (A1.3)"
Cohesion: 0.21
Nodes (15): Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json), Bone source geometry hash binding (bone_source_geometry_sha256), Measurement direction kinds (bone_normal, vertical, sagittal, other), Source-direction mode (--tissue-axis source), Explicit tissue-table selection and comparison (A1.3), marker_depth_adjustments history (.blend / CSV) (+7 more)

### Community 139 - "gnm_backend.py"
Cohesion: 0.16
Nodes (3): FaceModelBackend, build_index_to_label(), encode_index()

### Community 140 - "Addon Mirror Reconstruct"
Cohesion: 0.29
Nodes (3): _get_or_create_material(), GNM_OT_mirror_reconstruct, _region_plane()

### Community 141 - "measurement_fit.py"
Cohesion: 0.24
Nodes (7): differences(), linear_rows(), prepare(), robust_weights(), update_scale(), pose(), test_distance_jacobian_matches_finite_differences_at_nonunit_scale()

### Community 142 - "propose"
Cohesion: 0.19
Nodes (8): nearest(), held_out_errors(), propose(), apply(), assess(), test_invalid_anchors(), test_missing_support_and_config_limits(), test_registered_nonlinear_fixture_and_held_out_error()

### Community 143 - "5. Decizii"
Cohesion: 0.07
Nodes (32): rename(), canonical_label(), Catalog unic de markeri — plan de implementare, Constrângeri globale, Task 0: Mediu de test și punct de revenire, Task 10: Documentație, versiune și verificarea finală, Task 1: Catalogul de date și încărcătorul lui, Task 2: `landmarks.py` și `paper_reference.py` derivate din catalog (+24 more)

### Community 144 - "test_catalog.py"
Cohesion: 0.13
Nodes (8): _norm(), _raw(), test_author_table_definitions_verbatim(), test_canonicalize_keys_rejects_old_and_new_together(), test_depth_needs_confirmation(), test_load_rejects_duplicate_id_and_asymmetric_mirror(), test_load_rejects_invalid_rows(), _write()

### Community 145 - "LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check"
Cohesion: 0.18
Nodes (15): Conditional LOO tuning, IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), Opt-in head-only identity fitting task, google/GNM upstream repository, Official GNM v3 model gnm_head.npz (17,821 vertices, 253 identity dims, SHA-256 e3710378...) (+7 more)

### Community 146 - "catalog.py"
Cohesion: 0.24
Nodes (4): Landmark, load_catalog(), _row(), _unique_object()

### Community 147 - "Offline fit baseline replay"
Cohesion: 0.33
Nodes (4): Replaying an offline fit baseline (OFFLINE_BASELINE.md), Baseline snapshot 5.0.0rc10, environment.json numerical environment record, Baseline record mode (--record)

### Community 149 - "blender_workflow_checks.py"
Cohesion: 0.19
Nodes (7): offline(), blocked(), check_case_geometry(), check_marker_guidance(), operator(), check_viewport_status(), run()

### Community 150 - "gnm_reconstruct.py"
Cohesion: 0.12
Nodes (20): main(), main(), parse_args(), run_suite(), _legacy_csv(), _rows(), _run(), test_a_selected_table_value_replaces_the_legacy_depth() (+12 more)

### Community 151 - "Compare Neutral / Selected Prior Blender operator"
Cohesion: 0.24
Nodes (8): Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects, Compare Neutral / Selected Prior Blender operator, Prior comparison bundle (<PREFIX>_prior_compare/), diagnostic_only_nonconverged status, Experimental identity prior (--prior), --prior-compare paired fit

### Community 152 - "test_geometry_fit.py"
Cohesion: 0.25
Nodes (8): _symmetry_rows(), test_degenerate_alignment_fails(), test_fit_reproduces_mean_under_rigid_transform(), test_invalid_weight_fails(), test_local_correction_caps_and_protected_regions(), test_local_correction_rejects_bad_inputs(), test_similarity_recovers_known_pose_including_planar_case(), test_symmetric_basis_has_no_symmetry_penalty()

### Community 153 - "uncertainty_export.py"
Cohesion: 0.24
Nodes (8): export_spread_ply(), A2.2 Mean surfaces, simulated spread and representative samples, Vertex-wise mean posed surface (mean.obj), Hash-bound region file (--regions), Representative variants (farthest-point beta-space selection), spread_rms_mm (square root of sample covariance trace), Staged atomic bundle publication, Welford mean/variance accumulation

### Community 154 - "Native-topology Measurements and Rule Comparison (A3.3)"
Cohesion: 0.25
Nodes (10): Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API, Fixed Feature Geometric Operators, Native-topology World-mm OBJ Input, Reviewed Feature Mapping (feature_map.json), Source-missing Rule Stubs (not_configured), Traffic-light Threshold Policy (abs_z / max_abs_coordinate_z), A3.1 Anatomical-rule Evidence Registry (Task Report) (+2 more)

### Community 155 - "draw_endpoint_review"
Cohesion: 0.14
Nodes (5): draw_endpoint_review(), GNM_OT_pick_distance_vertex, GNM_OT_place_cranial_point, GNM_PT_craniometry, selected_point()

### Community 157 - "tissue.py"
Cohesion: 0.18
Nodes (6): parse_table(), TissueTable, _unique_object(), _validate(), test_user_tissue_table_and_direction_manifest_with_old_keys(), test_bundled_id_resolution_and_no_external_schema_fetch()

### Community 160 - "blender_acquisition.py"
Cohesion: 0.43
Nodes (5): flatten(), frame_before_import(), import_bones(), read_matrix(), source_frame()

### Community 161 - "mapping.py"
Cohesion: 0.11
Nodes (11): invalidate(), pick_in_view(), pick_vertex(), reset(), invalidate(), reset(), geometry_changed(), register() (+3 more)

### Community 162 - "Optional Reviewed Sagittal Profile (A4.4)"
Cohesion: 0.38
Nodes (6): Optional Reviewed Sagittal Profile (A4.4), Profile Acceptance Gates (baseline_retained), Profile Constraint Manifest (schema 1), Reviewed Profile Sample (bone point, depth, SD), Profile Segments (Glabella to Menton), Revised Ten-batch Development Plan

### Community 163 - "blender_spline_checks.py"
Cohesion: 0.33
Nodes (3): run_preparation_checks(), run_spline_checks(), guarded()

### Community 164 - "digest"
Cohesion: 0.53
Nodes (5): _review_state(), diagnostic_checks(), digest(), input_digest(), test_steps_and_versioned_acknowledgement()

### Community 165 - "empty_manifest"
Cohesion: 0.40
Nodes (4): empty_manifest(), main(), profile_case(), test_template_safe_and_unconfigured()

### Community 166 - "test_depth_weighting.py"
Cohesion: 0.15
Nodes (13): marker_weights(), precision_factors(), region_factors(), expected_tps(), test_bad_effective_weight_is_not_silently_dropped(), test_cli_sd_preserves_case_targets_and_tps_confidence(), test_formula_fallback_and_source_audit(), test_larger_sd_reduces_identity_ridge_pull_with_hand_solution() (+5 more)

### Community 167 - "Head-only identity subspace (--identity-subspace head)"
Cohesion: 0.25
Nodes (9): A/B manual placement repeatability, Head-only identity subspace (--identity-subspace head), Demographic prior activation, A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty), Experimental demographic-prior NPZs, Identity-prior audit (A6, --prior-compare), Conditional linear covariance diagnostic (cranio.linear_uncertainty), Empirical error-limit calibration (cranio.calibration) (+1 more)

### Community 169 - "PropertyGroup"
Cohesion: 0.40
Nodes (4): GNMCranialBinding, GNMCranialPoint, GNMCranialSettings, GNMDonorDistance

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check`, `PCL normal-estimation documentation`, `calibration_status: exploratory` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1235 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `read_marker_csv()` connect `read_marker_csv` to `sha256_file`, `Pipeline Integration Tests`, `numpy`, `load_table`, `finite_array`, `fit_identity`, `Age & Tissue Context`, `test_tissue_directions.py`, `5. Decizii`, `blender_workflow_checks.py`, `gnm_reconstruct.py`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `pipeline.py`, `Workflow UI Panels`, `json`, `test_depth_weighting.py`, `optimize.py`, `Tissue Table Validation`, `Workflow Readiness Registry`, `Monte Carlo Identity Uncertainty`, `Craniometry Tests`, `test_provenance.py`, `test_workflow_menu.py`, `surface_origin.py`, `test_extended_references.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `sha256_file` be split into smaller, more focused modules?**
  _Cohesion score 0.061569416498993966 - nodes in this community are weakly interconnected._
- **Why does `fit_identity()` connect `fit_identity` to `Optional Reviewed Sagittal Profile (A4.4)`, `finite_array`, `test_depth_weighting.py`, `measurement_fit.py`, `LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check`, `A2 Uncertainty Tasks`, `Official GNM Model SHA-256 Checksum`, `test_depth_weighting.py`, `test_geometry_fit.py`, `Monte Carlo Identity Uncertainty`, `pipeline.py`, `Craniometry Tests`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.059227921734531994 - nodes in this community are weakly interconnected._
- **Why does `finite_array()` connect `finite_array` to `sha256_file`, `Pipeline Integration Tests`, `local_correction.py`, `profile.py`, `numpy`, `geometry.py`, `fit_identity`, `load_table`, `export.py`, `test_tissue_directions.py`, `Approximation Record Builder`, `measurement_fit.py`, `propose`, `test_local_correction.py`, `read_marker_csv`, `Bone Coverage & Anomaly`, `test_blender_prior_audit.py`, `test_depth_weighting.py`, `uncertainty_export.py`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `pipeline.py`, `reference_frame.py`, `craniometry.py`, `test_depth_weighting.py`, `optimize.py`, `Rule Comparison API`, `test_profile.py`, `test_local_spline.py`, `Monte Carlo Identity Uncertainty`, `compute`, `Rule Comparison CLI`, `sensitivity.py`, `test_provenance.py`, `calibration.py`, `test_prior_compare.py`, `articulation.py`, `Blender Rule Panel`, `re`, `features.py`, `blender_restoration.py`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.13709677419354838 - nodes in this community are weakly interconnected._