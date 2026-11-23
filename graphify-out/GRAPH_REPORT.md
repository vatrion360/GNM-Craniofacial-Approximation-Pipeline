# Graph Report - v21  (2026-11-24)

## Corpus Check
- 361 files · ~305,835 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4323 nodes · 12755 edges · 154 communities (149 shown, 5 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 522 edges (avg confidence: 0.87)
- Token cost: 1,058,368 input · 0 output

## Graph Freshness
- Built from commit: `1f7807a1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- config.py
- Pipeline Integration Tests
- numpy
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
- test_depth_weighting.py
- Validation Case Inventory
- Blender Postfit Mapping
- Blender Workflow Preview
- Linear Uncertainty (A2.3)
- blender_articulation.py
- test_preview_performance.py
- Workflow UI Panels
- reference_frame.py
- Rule Registry CLI
- test_label_aliases.py
- scenarios.py
- Tissue Direction & Uncertainty Docs
- Marker Normals & Placement
- Fragment Proposal Review
- craniometry.py
- Scientific Basis Docs
- optimize.py
- Install & Release Gates
- Tissue Table Validation
- json
- Addon Mesh & Vertex Picking
- blender_legacy_scene_checks.py
- Rule Comparison API
- features.py
- Local Spline (TPS) Backend
- _live_timer_tick
- Local Correction Preparation
- Changelog & Marker Sets
- Blender Record Capture Jobs
- Postfit Evaluation
- Record Job Runner
- sha256_file
- Workflow Readiness Registry
- Monte Carlo Identity Uncertainty
- Bone References & Frame Docs
- _core_module
- _request_refit
- compute
- External Python Jobs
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
- canonical_label
- Placement Repeatability (Blender)
- blender_catalog_checks.py
- record.py
- Bone-Skin Coherence
- Official GNM Model SHA-256 Checksum
- test_workflow_menu.py
- blender_catalog_migration.py
- landmarks.py
- Surface Origin Tracking
- Profile Error Tests
- V21 Workflow Docs (RO)
- Presentation & Baseline Docs
- blender_tissue_checks.py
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
- bounded_tps_correction
- A2.4 Operator-supplied empirical error-limit calibration
- Directional Thickness Tests
- Bone Reference Registry Docs
- TASK A4.5: Explicit Mandibular Articulation
- Blender Rule Panel
- Bone Coverage Tests
- V19 Review & Lambda Fix
- argparse
- re
- A2 Uncertainty Tasks
- Regression Suite Manifest
- Specialist Workflow
- Addon Dual Viewports
- blender_sensitivity.py
- Offline Pipeline Docs
- test_anomaly.py
- Anomaly & Check Policy Docs
- Numerical Contract Docs
- Blender Articulation Checks
- FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda
- Preview Performance Docs
- legacy_depth
- tissue_directions.py
- blender_export_paths.py
- Rule Evidence Registry Docs
- Addon Dense Skull ICP
- export_bundle
- Fragment Proposals Docs
- finite_array
- TASK A4.1: Extended Bone References and Definition Review
- Dental Consistency Docs
- INSTALL.md: Installation and offline preparation
- Addon Standardized Captures
- _gnm_live_on_depsgraph
- digest
- uncertainty_export.py
- Addon Mirror Reconstruct
- measurement_fit.py
- Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md)
- 5. Decizii
- test_catalog.py
- LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check
- Marker-error propagation (A2.1)
- Offline fit baseline replay
- Project Metadata
- Compare Neutral / Selected Prior Blender operator
- GNM_UL_workflow
- lock_runtime.py

## God Nodes (most connected - your core abstractions)
1. `sha256_file()` - 134 edges
2. `run_pipeline()` - 123 edges
3. `finite_array()` - 108 edges
4. `PipelineConfig` - 103 edges
5. `_json()` - 84 edges
6. `read_marker_csv()` - 82 edges
7. `atomic_text()` - 79 edges
8. `canonical_bytes()` - 78 edges
9. `GNMBackend` - 74 edges
10. `fit_identity()` - 62 edges

## Surprising Connections (you probably didn't know these)
- `6. Module atinse (din inventarul codului)` --references--> `canonical_label()`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → cranio/catalog.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `5.3 Ce se elimină` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `_included_fit_markers()`  [INFERRED]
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

## Communities (154 total, 5 thin omitted)

### Community 0 - "config.py"
Cohesion: 0.06
Nodes (10): FaceModelBackend, FaceModelData, build_index_to_label(), default_npz_path(), encode_index(), main(), main(), case() (+2 more)

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.05
Nodes (55): PipelineConfig, run_pipeline(), scientific_settings(), parse_args(), test_offline_preserves_pose_record_and_does_not_rearticulate(), bundle(), case(), case() (+47 more)

### Community 2 - "numpy"
Cohesion: 0.08
Nodes (37): flatten(), frame_before_import(), import_bones(), read_matrix(), source_frame(), create(), _markers(), _publish() (+29 more)

### Community 3 - "Tissue Table Selection"
Cohesion: 0.06
Nodes (43): apply_selected_table(), offline_weight_table(), scene_age_metadata(), selected_table_path(), MarkerTarget, apply_table(), table_source(), case_posture() (+35 more)

### Community 4 - "Blender Craniometry Placement"
Cohesion: 0.06
Nodes (38): changed(), clear_segment(), copy_bone_marker(), copy_recorded_point(), counterpart(), create_skin_control(), definition_changed(), _detach() (+30 more)

### Community 5 - "pipeline.py"
Cohesion: 0.05
Nodes (35): age_text(), report_text(), check_landmark_consistency(), check_side_swap(), flag_outliers(), export_heatmap_ply(), finalize_snapshot(), build_face_dense_regions() (+27 more)

### Community 6 - "fit_identity"
Cohesion: 0.08
Nodes (31): landmark_holdout(), _heat_color(), active_components(), validate_active_components(), fit_identity(), LossConfig, stability_warnings(), fit_preview() (+23 more)

### Community 7 - "Uncertainty Ensemble Export"
Cohesion: 0.13
Nodes (18): main(), region_indices(), replay_vertices(), representative_indices(), _sample(), summarize_ensemble(), test_beta_selection_centroid_then_farthest(), test_cli_and_wrong_model_hash() (+10 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.13
Nodes (21): _case(), describe_age(), empty_estimate(), is_declared(), load_case_age(), main(), resolve(), validate_estimate() (+13 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (41): _hash(), validate_report(), assess(), case_template(), _count(), empty_domain(), _keys(), main() (+33 more)

### Community 10 - "test_tissue_directions.py"
Cohesion: 0.16
Nodes (16): load_directions(), main(), make_template(), test_bad_directions_fail_without_mutating_first_planned_row(), test_cli_pipeline_records_directions_and_preserves_csv(), test_comparison_preflights_same_manifest_and_reports_applied_direction(), test_direction_change_during_fit_aborts_before_outputs(), test_direction_file_protected_from_output_overwrite() (+8 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.08
Nodes (34): assess(), _configured(), empty_policy(), _geometry(), main(), _number(), _row(), _text() (+26 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.10
Nodes (32): build_record(), canonical_bytes(), compile_record(), empty_limitations(), main(), validate_limitations(), test_policy_drift_prevents_record_completion(), test_record_and_blender_request_preserve_default_and_input() (+24 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.10
Nodes (35): coverage_metrics(), empty_manifest(), evaluate_calibration(), fit_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys() (+27 more)

### Community 14 - "pathlib"
Cohesion: 0.07
Nodes (13): _publish(), main(), run_suite(), test_baseline_replay_and_drift(), test_incomplete_or_redirected_run_never_publishes(), run_depth_checks(), run_depth_undo_checks(), run_extended_reference_checks() (+5 more)

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.10
Nodes (34): build_summary(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize(), text_report() (+26 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.08
Nodes (31): prepare_request(), read_result(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings(), main() (+23 more)

### Community 17 - "Anatomical Rule Engine"
Cohesion: 0.13
Nodes (16): predict(), readiness(), _rows(), load_registry(), RuleRegistry, altered_registry(), test_ear_is_unused_not_an_assessed_inapplicable_case(), test_invalid_or_ambiguous_result() (+8 more)

### Community 18 - "read_marker_csv"
Cohesion: 0.09
Nodes (36): load_csv_targets(), read_marker_csv(), write_marker_csv_v2(), write_marker_csv_v3(), test_tissue_comparison_retains_same_age_audit(), _row(), test_failed_export_preserves_destination_and_cleans_temporary(), broken_rows() (+28 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.12
Nodes (33): prepare_export_request(), export_bundle(), write(), validate(), geometry_lines(), main(), _read(), read_result() (+25 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.06
Nodes (23): _adaptive_lambda(), _add_live_handler(), _add_marker(), _compute_fit(), _dense_rows(), _encode_index(), _gerasimov_worker(), GNMBoneSource (+15 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.10
Nodes (28): _dentition(), documented(), _geometry(), load_policy(), _number(), screen(), _validate(), _clip_height() (+20 more)

### Community 22 - "test_blender_prior_audit.py"
Cohesion: 0.14
Nodes (14): import_comparison(), load_comparison(), _read(), _surface(), validate_justification(), test_bundle_roundtrip_and_relocation(), test_different_topology_rejected_even_with_matching_hashes(), test_invalid_obj_rejected() (+6 more)

### Community 23 - "test_depth_weighting.py"
Cohesion: 0.07
Nodes (28): marker_weights(), multiply_weights(), precision_factors(), region_factors(), balanced_indices(), dense_fit_weights(), normalized_dense_weights(), compute_vertex_normals() (+20 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.10
Nodes (29): _json(), parse_table(), TissueTable, _unique_object(), _csv(), distances(), _file(), _folder() (+21 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.09
Nodes (14): assign_uv(), checked_preview(), coordinates(), digest(), fit_state(), freeze(), GNM_OT_postfit, GNM_OT_postfit_texture (+6 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.06
Nodes (39): invalidate(), pick_in_view(), pick_vertex(), reset(), topology_matches(), set_direction(), topology(), apply_target() (+31 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.12
Nodes (23): _covariance_config(), covariance_crosscheck(), fixed_pose_design(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error() (+15 more)

### Community 28 - "blender_articulation.py"
Cohesion: 0.05
Nodes (55): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNM_PT_articulation, GNMArticulationSettings (+47 more)

### Community 29 - "test_preview_performance.py"
Cohesion: 0.28
Nodes (3): loo_select_lambda(), test_loo_factorizes_once_per_landmark(), test_loo_path_matches_independent_augmented_solves()

### Community 30 - "Workflow UI Panels"
Cohesion: 0.10
Nodes (30): bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, restoration(), tissue(), action(), case() (+22 more)

### Community 31 - "reference_frame.py"
Cohesion: 0.09
Nodes (22): attach_snapshot(), compute(), current_record(), GNM_OT_reference_frame, _angle(), camera_basis(), compute_frame(), empty_config() (+14 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.15
Nodes (20): empty_registry(), empty_rule(), validate_registry(), main(), _validate(), error_fixture(), reviewed_fixture(), sample() (+12 more)

### Community 33 - "test_label_aliases.py"
Cohesion: 0.12
Nodes (18): read_reviewed_map(), reviewed_vertices(), _reviewed(), _row(), test_old_and_new_spelling_give_identical_targets(), test_reviewed_map_with_old_keys_resolves_to_new_ids(), test_same_marker_under_old_and_new_label_rejected(), test_unknown_label_passes_through() (+10 more)

### Community 34 - "scenarios.py"
Cohesion: 0.12
Nodes (24): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register() (+16 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.12
Nodes (25): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json) (+17 more)

### Community 36 - "Marker Normals & Placement"
Cohesion: 0.09
Nodes (21): calculate(), clear_preview(), export_record(), marker_source(), normal_frame(), receipt(), record_application(), show_preview() (+13 more)

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.09
Nodes (18): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+10 more)

### Community 38 - "craniometry.py"
Cohesion: 0.09
Nodes (26): _bool(), case_reference(), control_residuals(), empty_document(), load_document(), measure(), Measurement, require_reference_definition() (+18 more)

### Community 39 - "Scientific Basis Docs"
Cohesion: 0.14
Nodes (19): Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method, Gietzen et al. (2019) Dense Statistics of Soft Tissue Thickness, Google GNM Parametric Head Model (+11 more)

### Community 40 - "optimize.py"
Cohesion: 0.08
Nodes (21): condition(), issue(), deform(), _gaussian(), _cross_matrix(), fit_pose(), FitInfo, FitResult (+13 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.26
Nodes (8): Release candidate verification procedure, T0.2 baseline comparison snapshot (baseline/5.0.0rc10), test_addon_zip_contains_core_and_cli(), test_candidate_archive_identity_and_reproducibility(), test_no_background_thread_creation_in_blender(), test_zip_includes_schema_and_is_importable_without_source_tree(), build(), default_archive()

### Community 42 - "Tissue Table Validation"
Cohesion: 0.15
Nodes (22): export_csv(), import_csv(), main(), validate_table(), sample(), test_atomic_writes_keep_destination_on_failure(), test_bundled_table_ids_rejected(), test_cli_roundtrip_refuses_overwrite_input_and_preserves_failed_output() (+14 more)

### Community 43 - "json"
Cohesion: 0.06
Nodes (22): run_atlas_checks(), run_capture_checks(), run_craniometry_checks(), run_dental_pick(), run_saved_dental(), run_feature_checks(), obj_record(), run_finalize_checks() (+14 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.09
Nodes (17): _apply_result(), _case_name(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _gnm_collection(), _gnm_live_row_status(), GNM_OT_export_landmark_json, GNM_OT_pick_gnm_vertex (+9 more)

### Community 45 - "blender_legacy_scene_checks.py"
Cohesion: 0.12
Nodes (17): check_b1(), check_confirm_all(), check_counts(), check_labels(), check_open(), check_receipts(), check_reopen(), check_review() (+9 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.22
Nodes (15): compare_prediction(), measure_and_compare(), Prediction, cuts(), run(), test_bad_mapping_rejected(), test_geometry_validation_and_degenerate_width(), test_measurement_and_partial_review_do_not_mutate() (+7 more)

### Community 47 - "features.py"
Cohesion: 0.07
Nodes (32): compute_features(), empty_config(), evaluate_geometry(), _length(), needs_frame(), _required(), units(), validate_config() (+24 more)

### Community 48 - "Local Spline (TPS) Backend"
Cohesion: 0.20
Nodes (15): LinearPolyharmonic3D, sample(), scipy_field(), test_affine_reproduction_and_zero_field(), test_bad_chunk_sizes(), test_bad_evaluation_points(), test_chunking_empty_queries_and_detached_state(), test_invalid_centres_and_values_rejected() (+7 more)

### Community 49 - "_live_timer_tick"
Cohesion: 0.18
Nodes (6): _assert_prepared_current(), GNM_OT_toggle_live, _live_timer_tick(), _push_worker_result(), _start_live(), _stop_live()

### Community 50 - "Local Correction Preparation"
Cohesion: 0.10
Nodes (28): _indices(), _near_markers(), _positive(), prepare_local_correction(), PreparedCorrection, B1.2 Shared local-correction preparation (task record), BLENDER_LOCAL_PREPARATION_PASS check, Base-vs-branch byte-identical end-to-end comparison (+20 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.13
Nodes (23): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261), Rangel-de Lazaro et al. (2026), Table 2 (+15 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.10
Nodes (10): GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, poll_job(), _scene() (+2 more)

### Community 53 - "Postfit Evaluation"
Cohesion: 0.10
Nodes (20): apply_preview(), asset_for(), check_topology(), evaluate(), load_asset(), pose_eyes(), PresentationAsset, rotation() (+12 more)

### Community 54 - "Record Job Runner"
Cohesion: 0.14
Nodes (16): _digest(), prepare_request(), read_result(), start_consistency(), start_export(), _start_module(), start_record(), test_bad_request_rejected_before_launch() (+8 more)

### Community 55 - "sha256_file"
Cohesion: 0.05
Nodes (36): GNMBackend, control_protocol(), main(), bilateral_pairs(), _checked_report(), run_comparison(), unchanged(), validate_request() (+28 more)

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.13
Nodes (22): correspondence_key(), _carries_values(), case_checks(), depth_entered(), donor_checks(), is_used(), Issue, marker_checks() (+14 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.15
Nodes (17): main(), test_real_prior_cli_link(), run(), test_auto_lambda_is_refitted_in_every_sample(), test_cli_input_change_refuses_publication(), test_cli_reproducibility_safe_outputs_and_config_errors(), test_depth_and_placement_geometry(), test_invalid_options() (+9 more)

### Community 58 - "Bone References & Frame Docs"
Cohesion: 0.11
Nodes (17): EXTENDED_BONE_REFERENCES.md: A4.1 optional extended bone-reference catalogue, Add Extended Bone References (+12, 34 positions), Add Feature Bone References (A4.3: Prosthion, Pogonion, Gonion; 38 rows), Marker CSV v3 (MARKERS.md), craniometry metadata (extended bone references), Marker CSV reader and pipeline validation, Feature bone references (pr, pg, go_R, go_L), Legacy v1/v2 CSV (gnm_landmark_index,x,y,z) (+9 more)

### Community 59 - "_core_module"
Cohesion: 0.11
Nodes (23): _autodetect_paths(), _bind_case(), _bone_sources(), _build_snapshot(), _case_token(), _check_external_python(), _core_module(), _draw_live_section() (+15 more)

### Community 60 - "_request_refit"
Cohesion: 0.09
Nodes (12): GNM_OT_clear_gnm_override, GNM_OT_delete_marker, GNM_OT_marker_normal, _is_mm_scene(), _marker_fit_changed(), _on_dense_param_update(), _on_fit_settings_update(), _on_prior_selection_update() (+4 more)

### Community 61 - "compute"
Cohesion: 0.14
Nodes (25): GNM_OT_sensitivity, definition_hash(), _json(), compute(), empty_config(), main(), pose_matrix(), validate_config() (+17 more)

### Community 62 - "External Python Jobs"
Cohesion: 0.11
Nodes (22): start(), clean_environment(), executable_path(), inspect_python(), launch_error(), process_options(), start_pipeline(), test_model_mirror_pairs() (+14 more)

### Community 63 - "Craniometry Tests"
Cohesion: 0.20
Nodes (17): case(), problem(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit(), test_endpoint_metadata_diagnostic_reports_only_the_failed_field(), test_final_scale_retains_distance_control_even_without_deformation_basis() (+9 more)

### Community 64 - "make_legacy_scene.py"
Cohesion: 0.19
Nodes (9): _addon(), build_b1_scene(), build_reviewed_scene(), _location(), main(), _metric(), read_scene(), review_state() (+1 more)

### Community 65 - "Craniometry & Romanian Guide"
Cohesion: 0.13
Nodes (24): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), --measurement-weight / --craniometry CLI options (+16 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.06
Nodes (13): GNM_OT_adjust_marker_depths, GNM_OT_apply_tissue_table, GNM_OT_check_python, GNM_OT_finalize_local, GNM_OT_import_setup, GNM_OT_load_live_model, GNM_OT_next_unplaced, GNM_OT_prepare_skull (+5 more)

### Community 67 - "Anatomical Rules Docs"
Cohesion: 0.10
Nodes (24): Post-fit presentation copy (GNM UV, expressions, teeth, eyes), A3.2 rule contracts and unavailable-rule handling, Six bundled bibliographic leads (needs_verification), cranio.rules.engine.predict, Anatomical-rule evidence registry (A3.1), Guyomarc'h & Stephan (2012), NotConfigured, Prediction contract (+16 more)

### Community 68 - "Approximation Record Docs"
Cohesion: 0.09
Nodes (37): A/B manual placement repeatability, External Python executable check, Guided skull scenarios, Head-only identity subspace (--identity-subspace head), 5.1.0rc1 T-FINAL release candidate (add-on 20.0.0), Explicit A2.1 Monte Carlo association (linked_uncalibrated_analysis), Derived approximation record (A7.1), Derived status (diagnostic_only / recorded_not_validated) (+29 more)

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
Cohesion: 0.11
Nodes (16): empty_map(), _fields(), main(), _model(), _triangles(), validate_map(), validate_thresholds(), _finite() (+8 more)

### Community 73 - "sensitivity.py"
Cohesion: 0.17
Nodes (7): _classification(), pose_parameters(), Mandibular pose sensitivity A4.6 (POSE_SENSITIVITY.md), TASK A4.6: Explicit Mandibular Pose Sensitivity, Mandibular Pose Sensitivity Scenario Engine, Optional Profile Bone-Normal Targets, Reviewed Articulation Gate

### Community 74 - "Cranial Features & Pose Docs"
Cohesion: 0.13
Nodes (17): jaw_transverse_offset score, A4.3 protocol-defined cranial features, anb_angle (A-N-B), Conditional placement intervals (conditional_uncalibrated), Feature configuration contract (ten feature rows), cranio.features template / compute, Feature geometry kinds (distance, ratio, angle, signed_angle, ...), gnathic_ratio (Ba-Pr / Ba-N) (+9 more)

### Community 75 - "_gnm_live_on_load_post"
Cohesion: 0.13
Nodes (11): _case_vertices(), _gnm_live_on_load_post(), GNM_OT_cancel_offline, _included_fit_markers(), _migrate_scenes(), _normal_settings_changed(), register(), _saved_vertices() (+3 more)

### Community 76 - "Addon Symmetry & Midsagittal"
Cohesion: 0.12
Nodes (9): _compute_asymmetry_rows(), _fit_midsagittal_plane(), GNM_OT_asymmetry_report, GNM_OT_place_marker, GNM_OT_session_report, GNM_OT_toggle_plane_preview, _pair_label(), _plane_markers() (+1 more)

### Community 77 - "Surface Normal Estimation"
Cohesion: 0.21
Nodes (14): _closest_points(), estimate_normal(), grid(), near(), test_broken_edge_warns_but_does_not_invent_missing_surface(), test_invalid_or_unsupported_inputs_fail_explicitly(), test_narrow_fragment_cannot_supply_a_stable_plane(), test_nearby_disconnected_fragments_are_not_averaged() (+6 more)

### Community 78 - "canonical_label"
Cohesion: 0.13
Nodes (18): canonical_label(), canonicalize_keys(), pair_label(), side_of(), Catalog unic de markeri — plan de implementare, Constrângeri globale, Task 0: Mediu de test și punct de revenire, Task 10: Documentație, versiune și verificarea finală (+10 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.14
Nodes (13): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+5 more)

### Community 80 - "blender_catalog_checks.py"
Cohesion: 0.07
Nodes (40): _assert_review_current(), _bone_only_csv(), check_depth_writers(), check_export_reimport(), check_fault_on_open(), check_fault_recovery(), check_fit_needs_entered_depth(), check_initialisation() (+32 more)

### Community 81 - "record.py"
Cohesion: 0.07
Nodes (24): _text(), _fit(), _strings(), summarize_link(), Canonical A7 Record Consolidation (Pending), TASK A7.1: Derived Approximation Record, TASK A7.1 Increment 3: Blender Saved-Fit Record Export, Scene/File/Unregister Cleanup Hooks (+16 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.17
Nodes (14): _classify(), measure(), export_obj(), numerical_environment(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json() (+6 more)

### Community 83 - "Official GNM Model SHA-256 Checksum"
Cohesion: 0.15
Nodes (9): Official GNM Model SHA-256 Checksum, TASK A6.1: Paired Prior Audit, Final and Statistical Difference PLYs, TASK A6.2: Age-at-Death Context, Age Snapshot in Tissue History and Marker CSV, Inclusive Age-Interval Audit and Conflict Checking, Deterministic Multi-Table Age Comparison CLI, Source-Reviewed Table-Selection Policy (Pending) (+1 more)

### Community 84 - "test_workflow_menu.py"
Cohesion: 0.11
Nodes (23): evaluate(), require_ready(), model_file(), placed_row(), raw_v3_writer(), ready_state(), ready_state_data(), unplaced_row() (+15 more)

### Community 85 - "blender_catalog_migration.py"
Cohesion: 0.10
Nodes (20): ensure_current(), _guide(), _Journal, _loads(), mark_current(), migrate_scene(), rename(), _pose_history() (+12 more)

### Community 86 - "landmarks.py"
Cohesion: 0.07
Nodes (13): Landmark, load_catalog(), _row(), _unique_object(), card(), make_view(), View, _existing() (+5 more)

### Community 87 - "Surface Origin Tracking"
Cohesion: 0.09
Nodes (18): GNM_OT_dental_consistency, pick(), evaluated_geometry(), generated_surface(), sample_surface(), source_geometry(), check(), _decode() (+10 more)

### Community 88 - "Profile Error Tests"
Cohesion: 0.26
Nodes (16): paired_points(), anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor(), test_documented_reference_access() (+8 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.13
Nodes (23): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), Independent donor distance control (bone chord + signed adjustment), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package) (+15 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.16
Nodes (9): benchmark_numpy_spline.json local spline benchmark, Regression suite (examples/regression/suite.json), Hierarchical linear blend skinning for eye rotation, GNM Head v3 asset (17,821 vertices, 35,324 triangles), Load GNM UV Texture, Native GNM expression, tongue, pupil, teeth and eye controls, Presentation copy (Create Presentation Copy), Presentation shape keys and .blend metadata (+1 more)

### Community 91 - "blender_tissue_checks.py"
Cohesion: 0.19
Nodes (7): run_context_checks(), run_direction_checks(), make_scene(), run_offline_weighting_checks(), run_tissue_checks(), run_tissue_undo_checks(), write_user_table()

### Community 92 - "Blender Performance Checks"
Cohesion: 0.07
Nodes (10): offline(), HeadlessLayout, run_performance_checks(), blocked(), check_case_geometry(), check_donor_pick(), check_marker_guidance(), operator() (+2 more)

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
Cohesion: 0.10
Nodes (23): Add Missing Markers operator, PDF-based marker protocol (PDF_PROTOCOL.md), Apply Table 2 Tissue Depths operator, Dense surface constraint regional offsets, Gerasimov nasal diagnostic (experimental), GNM skin vertex candidate map for added sites, Marker sets: Extended 48, Paper 32, Legacy 27, Rangel-de Lazaro et al. (2026) A face from the pre-Columbian Caribbean, Virtual Archaeology Review 17(34) (+15 more)

### Community 98 - "Saved-Fit Export Docs"
Cohesion: 0.14
Nodes (20): GUIDED_SCENARIOS.md: Guided marker scenarios (B3), cranio/data/scenarios.json (weights labelled calibrate), Case rules JSON (exclude, weights, required_policy_ids), Guided skull scenario (Preview / Apply Marker Rules), Scenario profiles: Complete, Partial/mixed, Mandible absent, Deformed, Reviewed Sagittal Plane, A7.3.1 Gated Labelled Saved-fit Mesh Export, Export Labelled Saved-fit Mesh (Blender) (+12 more)

### Community 99 - "Tissue SD & Error Tasks"
Cohesion: 0.20
Nodes (8): A1.4 Optional Tissue SD Weighting (Task Report), Inverse-SD-square Depth Weighting (--depth-weighting sd), Tissue Migration Regression Replay (seed 1902), A1.5 Selected-marker Tissue Measurement Directions (Task Report), Atomic Tissue Application Planner with Rollback, Reviewed Tissue Direction Manifest, A1.6 Tissue Estimator and Posture Metadata (Task Report), Supplied Tissue Estimator Audit (shorth / 75-shormax)

### Community 100 - "RuleResult"
Cohesion: 0.10
Nodes (12): NotConfigured, RuleResult, predict(), _predict(), predict(), predict(), predict(), TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure (+4 more)

### Community 101 - "dental_consistency.py"
Cohesion: 0.19
Nodes (11): _asset(), compare(), main(), _metric(), _obj(), result_text(), run(), _save() (+3 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.15
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "bounded_tps_correction"
Cohesion: 0.20
Nodes (5): bounded_tps_correction(), test_default_scipy_arithmetic_is_exactly_unchanged(), test_no_implicit_backend_fallback(), test_numpy_path_does_not_import_optional_runtime_modules(), test_official_mesh_700_centres_numpy_scipy_parity()

### Community 104 - "A2.4 Operator-supplied empirical error-limit calibration"
Cohesion: 0.21
Nodes (13): Validare CT pe subiect (cazurile 03260 si 03266), A2.4 Operator-supplied empirical error-limit calibration, Calibration manifest (schema_version, protocol, cases), calibration_status: exploratory, Calibration measurement CSV (vertex_index, region, error_mm, spread_rms_mm), Calibration/validation subject split (skull_only conditioning), Zero-spread handling policy, C3 Manual paired-face evaluation and inter-observer protocol (+5 more)

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.15
Nodes (17): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Shared acquisition frame (+9 more)

### Community 107 - "TASK A4.5: Explicit Mandibular Articulation"
Cohesion: 0.13
Nodes (12): closed_manifold(), point_distances(), rigid_delta(), check_surfaces(), _inside(), TASK A4.5: Explicit Mandibular Articulation, Explicit Mandibular Articulation, Stale Placement/Pose/Geometry Signatures (+4 more)

### Community 108 - "Blender Rule Panel"
Cohesion: 0.08
Nodes (13): GNM_OT_features, draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines(), _protected_inputs(), _snapshot() (+5 more)

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "V19 Review & Lambda Fix"
Cohesion: 0.16
Nodes (13): Adaptive Lambda clip(base * 48 / n_used), --strict Provenance Check, TASKS.md Analysis and Revised Plan (V19 Review), Adaptive Lambda Reported as fixed, Revised Definition of Done, Empty Tissue Source Accepted in Strict Mode, Head-only Identity Subspace (A4.7), Non-atomic CSV Export Before Validation (+5 more)

### Community 111 - "argparse"
Cohesion: 0.07
Nodes (11): main(), main(), test_reproduces_catalog_candidates(), main(), benchmark(), main(), main(), main() (+3 more)

### Community 112 - "re"
Cohesion: 0.26
Nodes (10): for_uncertainty(), paired_report(), _session(), _text(), metadata(), pair(), test_a2_consumes_report_only_with_documented_model(), test_mixed_fragments_tampering_and_coordinates() (+2 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.17
Nodes (16): A2.1 Seeded Marker-error Propagation (Task Report), Seeded Monte Carlo Marker-error Ensemble, Paired Prior Scenarios, Uncertainty Benchmark (200 draws, synthetic 0.2 mm SD), A2.2 Ensemble Mean, SD Fields and Representative Samples (Task Report), Ensemble Mean OBJ and Coordinate-SD PLY Export, Representative Sample Selection (beta centroid / farthest-point), Staged Export Publication with Hash Rechecks (+8 more)

### Community 114 - "Regression Suite Manifest"
Cohesion: 0.13
Nodes (14): cases, protocol, alignment_protocol, error_definition, fit_settings_sha256, model_sha256, pooling, prediction_kind (+6 more)

### Community 115 - "Specialist Workflow"
Cohesion: 0.16
Nodes (10): Specialist Workflow, Archive and Second-specialist Review, Bookstein, Morphometric Tools for Landmark Data, Fold Screening and Self-contact Diagnostics, Guided Donor Workflow (GNM Markers, 8 steps), Landmark Types I / II / III, Manual Gaussian RBF Donor Solver, Marker Status Colours (grey / blue / amber / red / green) (+2 more)

### Community 116 - "Addon Dual Viewports"
Cohesion: 0.19
Nodes (5): _gnm_live_objects(), GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay, _sync_gnm_to_right_local_view(), _view3d_areas_sorted()

### Community 117 - "blender_sensitivity.py"
Cohesion: 0.07
Nodes (6): GNM_PT_features, GNMFeatureSettings, GNM_PT_reference_frame, GNMReferenceFrameSettings, GNM_PT_sensitivity, GNMSensitivitySettings

### Community 118 - "Offline Pipeline Docs"
Cohesion: 0.16
Nodes (13): Dense facial offsets and scalp depth, Paired CT evaluation protocol, Verification at audited revision af97f88, Headless Blender smoke gate (tools/blender_smoke.py), Dense skull constraints (experimental), Offline baseline runner, Offline fitting pipeline (gnm_reconstruct.py), Pipeline outputs (face.obj, face_statistical.obj, face_heatmap.ply, face_statistici.txt) (+5 more)

### Community 119 - "test_anomaly.py"
Cohesion: 0.32
Nodes (10): template(), inputs(), rule(), test_analytic_distortions_pose_rotation_partial_and_stale(), test_degenerate_and_unconfigured_are_not_negative_results(), test_fit_actions_reports_and_default_mesh_parity(), run(), test_partial_dentition_uses_inspected_sites_and_current_source() (+2 more)

### Community 120 - "Anomaly & Check Policy Docs"
Cohesion: 0.22
Nodes (10): absent_reviewed_sites score, Anomaly policy (--anomaly-policy: flag / reduce / exclude), anterior_mandible_chord score, axis_obliquity score, C1 descriptive bone screens, dentition_observation case metadata, vault_breadth_length score, vault_side_difference score (+2 more)

### Community 121 - "Numerical Contract Docs"
Cohesion: 0.22
Nodes (11): Saved-fit Export Exit Codes (0 / 3 held / 2 invalid), Weighted Ridge Identity Fitting with Radial Huber Reweighting, Numerical Contract and Scientific Traceability (5.0.0rc4), Geometry QC (--geometry-qc basic / full), Experimental Markerless ICP, Observed Bone Sources Registry, Required-QC Exit Codes (0 / 2 / 3), Reviewed Landmark Map (schema_version 1) (+3 more)

### Community 122 - "Blender Articulation Checks"
Cohesion: 0.25
Nodes (3): error(), run_articulation_checks(), run_articulation_undo()

### Community 123 - "FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda"
Cohesion: 0.13
Nodes (22): Export Measurements JSON, Marker CSV v3, Craniometry schema 1 / CSV v3 extended-reference compatibility, FACE_ORIGIN.md: Track which bone surface supplied a landmark, Copy Aligned External Donor Region, Face provenance and donor regions, gnm_bone_origin face attribute (1 original, 2 mirrored, 3 donor), Mark All Faces of Active Preserved Bone as Original (+14 more)

### Community 124 - "Preview Performance Docs"
Cohesion: 0.21
Nodes (8): Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Single settled refit per depth batch (Live), Blender preview performance 18.0.1 (PERFORMANCE.md), Blender preview benchmark (tools/blender_benchmark.py), Bone-only change refit suppression, performance_v18.json measurements, V18 Windows preview slowdown, Release evidence records (5.0.0rc1 to 5.0.0rc10)

### Community 125 - "legacy_depth"
Cohesion: 0.21
Nodes (5): confirm_legacy(), GNM_OT_confirm_all_legacy_depths, GNM_OT_confirm_legacy_depth, legacy_depth(), selected()

### Community 126 - "tissue_directions.py"
Cohesion: 0.24
Nodes (5): DirectionManifest, _object(), resolve_direction(), _review(), unit_vector()

### Community 127 - "blender_export_paths.py"
Cohesion: 0.27
Nodes (7): default_folder(), error_message(), export_file(), export_folder(), image_stem(), _path(), publish_captures()

### Community 128 - "Rule Evidence Registry Docs"
Cohesion: 0.25
Nodes (10): Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API, Fixed Feature Geometric Operators, Native-topology World-mm OBJ Input, Reviewed Feature Mapping (feature_map.json), Source-missing Rule Stubs (not_configured), Traffic-light Threshold Policy (abs_z / max_abs_coordinate_z), A3.1 Anatomical-rule Evidence Registry (Task Report) (+2 more)

### Community 129 - "Addon Dense Skull ICP"
Cohesion: 0.20
Nodes (4): _build_dense_set(), GNM_OT_icp_deform, _on_dense_toggle_update(), _refresh_dense_set()

### Community 130 - "export_bundle"
Cohesion: 0.18
Nodes (6): export_bundle(), export_spread_ply(), test_clipping_partial_and_fewer_variants_remain_visible(), test_export_determinism_hashes_numeric_ply_and_obj(), test_failure_and_input_changes_publish_nothing(), test_output_appearing_midrun_is_preserved()

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "finite_array"
Cohesion: 0.07
Nodes (24): nearest(), build_patch(), check_source(), protected_surface(), held_out_errors(), _project(), propose(), apply() (+16 more)

### Community 133 - "TASK A4.1: Extended Bone References and Definition Review"
Cohesion: 0.22
Nodes (6): TASK A4.1: Extended Bone References and Definition Review, 34-Reference Full Craniometry Registry, 12-Position Bone-Reference Catalogue, Marker CSV v3 Format, Definition Review Invalidation, 38-Row Opt-In Bone Reference Initialization

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.39
Nodes (8): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown)

### Community 135 - "INSTALL.md: Installation and offline preparation"
Cohesion: 0.12
Nodes (23): Post-fit Presentation / GNM UV (19.0.0), IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), Opt-in head-only identity fitting task, INSTALL.md: Installation and offline preparation, Acceptance checks (pytest, build_addon, blender_smoke) (+15 more)

### Community 136 - "Addon Standardized Captures"
Cohesion: 0.29
Nodes (3): _estimate_facial_axes(), GNM_OT_capturi_standardizate, _render_documentation_still()

### Community 137 - "_gnm_live_on_depsgraph"
Cohesion: 0.20
Nodes (4): _fingerprint(), _gnm_live_on_depsgraph(), GNM_OT_recenter_on_plane, _source_changed()

### Community 138 - "digest"
Cohesion: 0.33
Nodes (7): _review_state(), diagnostic_checks(), digest(), input_digest(), test_official_donor_protected_lips_and_tangential_pogonion(), mean_protected_motion(), test_steps_and_versioned_acknowledgement()

### Community 139 - "uncertainty_export.py"
Cohesion: 0.31
Nodes (7): A2.2 Mean surfaces, simulated spread and representative samples, Vertex-wise mean posed surface (mean.obj), Hash-bound region file (--regions), Representative variants (farthest-point beta-space selection), spread_rms_mm (square root of sample covariance trace), Staged atomic bundle publication, Welford mean/variance accumulation

### Community 140 - "Addon Mirror Reconstruct"
Cohesion: 0.29
Nodes (3): _get_or_create_material(), GNM_OT_mirror_reconstruct, _region_plane()

### Community 141 - "measurement_fit.py"
Cohesion: 0.16
Nodes (10): differences(), linear_rows(), prepare(), robust_weights(), update_scale(), _distance_rows(), pose(), solve() (+2 more)

### Community 142 - "Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md)"
Cohesion: 0.25
Nodes (4): Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md), Registrul de opt pasi (eight-step workflow registry), Reorganizarea instrumentelor pe pasi (tools moved to their workflow step), Destinatie de export vizibila

### Community 143 - "5. Decizii"
Cohesion: 0.12
Nodes (18): GNM_OT_init_markers, 1. Intenție, 2. Obiective, non-obiective, anti-obiective, 3. Constrângeri, 4. Abordări, 5.1 Conținutul catalogului [autor], 5.3 Ce se elimină, 5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”] (+10 more)

### Community 144 - "test_catalog.py"
Cohesion: 0.15
Nodes (7): _norm(), _raw(), test_author_table_definitions_verbatim(), test_canonicalize_keys_rejects_old_and_new_together(), test_load_rejects_duplicate_id_and_asymmetric_mirror(), test_load_rejects_invalid_rows(), _write()

### Community 145 - "LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check"
Cohesion: 0.44
Nodes (7): LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check, A2.3 conditional linear covariance diagnostic, Assumptions JSON (pose, observation and prior covariance), Estimator covariance K C K^T, Independent Monte Carlo covariance check (PCG64), Posterior covariance S, Per-vertex coordinate SD and spread_rms_mm

### Community 146 - "Marker-error propagation (A2.1)"
Cohesion: 0.32
Nodes (6): Marker-error propagation (A2.1), Isotropic placement noise (sigma_mm per Cartesian coordinate), Paired-draw prior scenarios (prior off / on), partial_conditional_sensitivity mode (--allow-partial), Placement error JSON (per-label sigma_mm and source), Statistical surface replay in world mm

### Community 147 - "Offline fit baseline replay"
Cohesion: 0.33
Nodes (4): Replaying an offline fit baseline (OFFLINE_BASELINE.md), Baseline snapshot 5.0.0rc10, environment.json numerical environment record, Baseline record mode (--record)

### Community 151 - "Compare Neutral / Selected Prior Blender operator"
Cohesion: 0.24
Nodes (8): Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects, Compare Neutral / Selected Prior Blender operator, Prior comparison bundle (<PREFIX>_prior_compare/), diagnostic_only_nonconverged status, Experimental identity prior (--prior), --prior-compare paired fit

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check`, `PCL normal-estimation documentation`, `BLENDER_LOCAL_PREPARATION_PASS check` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1209 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `finite_array()` connect `finite_array` to `numpy`, `Tissue Table Selection`, `pipeline.py`, `fit_identity`, `Uncertainty Ensemble Export`, `uncertainty_export.py`, `Uncertainty Calibration`, `measurement_fit.py`, `read_marker_csv`, `test_depth_weighting.py`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `blender_articulation.py`, `test_preview_performance.py`, `reference_frame.py`, `craniometry.py`, `optimize.py`, `Rule Comparison API`, `features.py`, `Local Correction Preparation`, `sha256_file`, `compute`, `Rule Comparison CLI`, `sensitivity.py`, `record.py`, `bounded_tps_correction`, `TASK A4.5: Explicit Mandibular Articulation`, `Blender Rule Panel`, `re`, `tissue_directions.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `config.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06028368794326241 - nodes in this community are weakly interconnected._
- **Why does `_json()` connect `Validation Case Inventory` to `export_bundle`, `fit_identity`, `Age & Tissue Context`, `Validity Domain Checks`, `test_tissue_directions.py`, `Saved-Report Check Policy`, `Approximation Record Builder`, `Uncertainty Calibration`, `uncertainty_export.py`, `Postfit Consistency Summary`, `Standardized Capture Plan`, `Anatomical Rule Engine`, `pathlib`, `Saved-Fit Review Export`, `Bone Coverage & Anomaly`, `test_blender_prior_audit.py`, `Linear Uncertainty (A2.3)`, `Rule Registry CLI`, `scenarios.py`, `Tissue Table Validation`, `json`, `Record Job Runner`, `sha256_file`, `Monte Carlo Identity Uncertainty`, `Rule Comparison CLI`, `record.py`, `Bone-Skin Coherence`, `Surface Origin Tracking`, `dental_consistency.py`, `Blender Rule Panel`, `tissue_directions.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.0483609217786433 - nodes in this community are weakly interconnected._
- **Why does `TASKS.md Analysis and Revised Plan (V19 Review)` connect `V19 Review & Lambda Fix` to `Numerical Contract Docs`, `Tissue SD & Error Tasks`, `Scientific Basis Docs`, `Audit & Local Correction Docs`, `INSTALL.md: Installation and offline preparation`, `A2 Uncertainty Tasks`, `V21 Workflow Docs (RO)`, `blender_articulation.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.07526881720430108 - nodes in this community are weakly interconnected._