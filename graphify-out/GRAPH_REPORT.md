# Graph Report - v21  (2026-11-24)

## Corpus Check
- 361 files · ~309,394 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4327 nodes · 12756 edges · 176 communities (163 shown, 13 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 522 edges (avg confidence: 0.87)
- Token cost: 1,058,368 input · 0 output

## Graph Freshness
- Built from commit: `efbfbf05`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- GNMBackend
- Pipeline Integration Tests
- numpy
- load_table
- blender_craniometry.py
- pipeline.py
- fit_identity
- export.py
- Age & Tissue Context
- Validity Domain Checks
- test_tissue_directions.py
- Saved-Report Check Policy
- Approximation Record Builder
- Uncertainty Calibration
- mathutils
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
- test_marker_restoration.py
- Workflow UI Panels
- sha256_file
- Rule Registry CLI
- blender_finalize.py
- scenarios.py
- Tissue Direction & Uncertainty Docs
- Marker Normals & Placement
- Fragment Proposal Review
- craniometry.py
- Scientific Basis and Limits
- optimize.py
- Install & Release Gates
- Tissue Table Validation
- json
- Addon Mesh & Vertex Picking
- blender_legacy_scene_checks.py
- Rule Comparison API
- features.py
- test_profile.py
- _live_timer_tick
- test_local_correction.py
- Changelog & Marker Sets
- Blender Record Capture Jobs
- Postfit Evaluation
- Record Job Runner
- prior_compare.py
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
- test_record_uncertainty.py
- Bone-Skin Coherence
- Official GNM Model SHA-256 Checksum
- test_workflow_menu.py
- blender_catalog_migration.py
- landmarks.py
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
- RuleResult
- dental_consistency.py
- Marker Normals Docs
- write_table
- A2.4 Operator-supplied empirical error-limit calibration
- Directional Thickness Tests
- Bone Reference Registry Docs
- validation.py
- Blender Rule Panel
- Bone Coverage Tests
- V19 Review & Lambda Fix
- os
- re
- A2 Uncertainty Tasks
- Regression Suite Manifest
- TASK A4.3: Protocol-Defined Cranial Measurements
- Addon Dual Viewports
- blender_sensitivity.py
- Offline Pipeline Docs
- test_anomaly.py
- Anomaly & Check Policy Docs
- _xyz
- Blender Articulation Checks
- FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda
- test_extended_references.py
- legacy_depth
- tissue_directions.py
- blender_export_paths.py
- profile.py
- Addon Dense Skull ICP
- blender_reference_frame.py
- Fragment Proposals Docs
- finite_array
- TASK A4.1: Extended Bone References and Definition Review
- Dental Consistency Docs
- INSTALL.md: Installation and offline preparation
- Addon Standardized Captures
- test_postfit.py
- workflow_expert.py
- Addon Mirror Reconstruct
- measurement_fit.py
- Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md)
- 5. Decizii
- test_catalog.py
- LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check
- test_tissue_context.py
- Offline fit baseline replay
- Project Metadata
- blender_workflow_checks.py
- gnm_reconstruct.py
- Compare Neutral / Selected Prior Blender operator
- compute_frame
- .execute
- validate_protocol
- draw_endpoint_review
- parse_table
- TASK A3.3: Measurement and Comparison Foundation
- select_landmark_candidates.py
- blender_mapping.py
- geometry_changed
- set_direction
- GNM_OT_pick_distance_vertex
- conftest.py
- blender_depth_checks.py
- test_self_comparison_carries_weighting
- A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty)
- test_articulation.py
- GNM_PT_articulation
- GNM_PT_postfit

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
- `5.3 Ce se elimină` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `6. Module atinse (din inventarul codului)` --references--> `canonical_label()`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → cranio/catalog.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `Task 8b: Add-onul — migrarea scenelor vechi și confirmarea adâncimilor vechi (B1)` --references--> `_included_fit_markers()`  [INFERRED]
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

## Communities (176 total, 13 thin omitted)

### Community 0 - "GNMBackend"
Cohesion: 0.05
Nodes (19): FaceModelBackend, FaceModelData, build_index_to_label(), default_npz_path(), encode_index(), GNMBackend, main(), main() (+11 more)

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.07
Nodes (34): PipelineConfig, run_pipeline(), test_fit_actions_reports_and_default_mesh_parity(), run(), bundle(), case(), case(), test_missing_sd_is_exact_baseline_including_tps() (+26 more)

### Community 2 - "numpy"
Cohesion: 0.11
Nodes (26): rigid_delta(), flatten(), frame_before_import(), import_bones(), read_matrix(), source_frame(), deformation_metrics(), donor_surface_contacts() (+18 more)

### Community 3 - "load_table"
Cohesion: 0.12
Nodes (19): apply_selected_table(), scene_age_metadata(), MarkerTarget, apply_table(), table_source(), load_table(), test_precomputed_estimators_applied_verbatim_without_deriving_from_mean(), points() (+11 more)

### Community 4 - "blender_craniometry.py"
Cohesion: 0.16
Nodes (14): changed(), clear_segment(), definition_changed(), _detach(), _draw_segment(), GNMCranialBinding, GNMCranialPoint, GNMCranialSettings (+6 more)

### Community 5 - "pipeline.py"
Cohesion: 0.07
Nodes (21): age_text(), load_policy(), report_text(), check_landmark_consistency(), check_side_swap(), flag_outliers(), control_residuals(), build_scalp_mask() (+13 more)

### Community 6 - "fit_identity"
Cohesion: 0.06
Nodes (36): landmark_holdout(), FitInfo, FitResult, active_components(), validate_active_components(), fit_identity(), robust_w(), huber_downweight() (+28 more)

### Community 7 - "export.py"
Cohesion: 0.07
Nodes (29): export_heatmap_ply(), export_obj(), _heat_color(), export_bundle(), export_spread_ply(), main(), region_indices(), replay_vertices() (+21 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.10
Nodes (29): _case(), describe_age(), empty_estimate(), is_declared(), load_case_age(), main(), resolve(), validate_estimate() (+21 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (40): _hash(), assess(), case_template(), _count(), empty_domain(), _keys(), main(), _number() (+32 more)

### Community 10 - "test_tissue_directions.py"
Cohesion: 0.20
Nodes (15): load_directions(), main(), pipeline_case(), save_manifest(), scenario(), test_bad_directions_fail_without_mutating_first_planned_row(), test_cli_pipeline_records_directions_and_preserves_csv(), test_each_direction_on_synthetic_sphere() (+7 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.08
Nodes (34): assess(), _configured(), empty_policy(), _geometry(), main(), _number(), _row(), _text() (+26 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.10
Nodes (29): build_record(), compile_record(), empty_limitations(), main(), _text(), validate_limitations(), test_policy_drift_prevents_record_completion(), test_record_and_blender_request_preserve_default_and_input() (+21 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.10
Nodes (35): coverage_metrics(), empty_manifest(), evaluate_calibration(), fit_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys() (+27 more)

### Community 14 - "mathutils"
Cohesion: 0.12
Nodes (5): run_extended_reference_checks(), expect_cancel(), run_fragment_checks(), run_lambda_checks(), run_repeatability_checks()

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.09
Nodes (35): build_summary(), validate(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize() (+27 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.08
Nodes (35): prepare_request(), read_result(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings(), main() (+27 more)

### Community 17 - "Anatomical Rule Engine"
Cohesion: 0.16
Nodes (16): predict(), readiness(), _rows(), load_registry(), RuleRegistry, altered_registry(), test_ear_is_unused_not_an_assessed_inapplicable_case(), test_invalid_or_ambiguous_result() (+8 more)

### Community 18 - "read_marker_csv"
Cohesion: 0.09
Nodes (33): read_marker_csv(), write_marker_csv_v2(), write_marker_csv_v3(), reference_metadata(), read_values(), _row(), test_failed_export_preserves_destination_and_cleans_temporary(), broken_rows() (+25 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.11
Nodes (36): prepare_export_request(), export_bundle(), unchanged(), validate(), write(), validate(), geometry_lines(), main() (+28 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.07
Nodes (20): _add_live_handler(), _add_marker(), _check_external_python(), _draw_live_section(), _encode_index(), GNM_OT_check_python, GNM_OT_init_markers, GNMBoneSource (+12 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.12
Nodes (22): _dentition(), documented(), _number(), _validate(), _clip_height(), _facet_areas(), _facet_ids(), measure_coverage() (+14 more)

### Community 22 - "test_blender_prior_audit.py"
Cohesion: 0.12
Nodes (15): import_comparison(), load_comparison(), _read(), _surface(), validate_justification(), TASK A6.3: Explicit Blender Prior Comparison, test_bundle_roundtrip_and_relocation(), test_different_topology_rejected_even_with_matching_hashes() (+7 more)

### Community 23 - "test_depth_weighting.py"
Cohesion: 0.06
Nodes (30): marker_weights(), multiply_weights(), precision_factors(), region_factors(), balanced_indices(), dense_fit_weights(), normalized_dense_weights(), compute_vertex_normals() (+22 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.12
Nodes (27): _csv(), distances(), _file(), _folder(), freeze(), _ids(), initialize(), inventory() (+19 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.11
Nodes (15): apply_preview(), asset_for(), assign_uv(), checked_preview(), coordinates(), digest(), fit_state(), freeze() (+7 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.09
Nodes (30): topology_matches(), apply_target(), assign_values(), confirm_legacy(), diagnose(), _edit(), exterior_clearance(), _follow_entered_depth() (+22 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.12
Nodes (23): _covariance_config(), covariance_crosscheck(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error(), _spd() (+15 more)

### Community 28 - "blender_articulation.py"
Cohesion: 0.17
Nodes (23): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNMArticulationSettings, _json() (+15 more)

### Community 29 - "test_marker_restoration.py"
Cohesion: 0.08
Nodes (23): build_patch(), check_source(), protected_surface(), finalize_snapshot(), audit_landmarks(), duplicate_groups(), require_unique_landmarks(), selected_lambda() (+15 more)

### Community 30 - "Workflow UI Panels"
Cohesion: 0.17
Nodes (21): action(), case(), definitions(), export(), GNM_OT_init_workflow_definitions, GNM_PT_panel, lines(), manual_values() (+13 more)

### Community 31 - "sha256_file"
Cohesion: 0.08
Nodes (27): attach_snapshot(), _snapshot(), GNM_OT_sensitivity, atomic_text(), main(), main(), empty_config(), input_signature() (+19 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.18
Nodes (17): empty_registry(), validate_registry(), error_fixture(), reviewed_fixture(), sample(), test_cli_is_deterministic_and_templates_do_not_replace_inputs(), test_cli_json_preserves_unicode_under_console_encodings(), test_completed_review_cannot_be_a_bare_status() (+9 more)

### Community 33 - "blender_finalize.py"
Cohesion: 0.31
Nodes (5): create(), _markers(), _publish(), read_reviewed_map(), load_prior()

### Community 34 - "scenarios.py"
Cohesion: 0.12
Nodes (24): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register() (+16 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.10
Nodes (31): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json) (+23 more)

### Community 36 - "Marker Normals & Placement"
Cohesion: 0.08
Nodes (22): pick(), calculate(), export_record(), marker_source(), receipt(), record_application(), vector3(), bindings() (+14 more)

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.08
Nodes (18): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+10 more)

### Community 38 - "craniometry.py"
Cohesion: 0.17
Nodes (14): _bool(), case_reference(), load_document(), measure(), Measurement, require_reference_definition(), resolve_controls(), _sha() (+6 more)

### Community 39 - "Scientific Basis and Limits"
Cohesion: 0.06
Nodes (42): Bone source provenance fields (bone_source_id, bone_source_geometry_sha256, articulation_reviewed), Saved-fit Export Exit Codes (0 / 3 held / 2 invalid), Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method (+34 more)

### Community 40 - "optimize.py"
Cohesion: 0.08
Nodes (27): condition(), issue(), deform(), _gaussian(), _cross_matrix(), fit_pose(), build_protected_mask(), _symmetry_rows() (+19 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.26
Nodes (8): Release candidate verification procedure, T0.2 baseline comparison snapshot (baseline/5.0.0rc10), test_addon_zip_contains_core_and_cli(), test_candidate_archive_identity_and_reproducibility(), test_no_background_thread_creation_in_blender(), test_zip_includes_schema_and_is_importable_without_source_tree(), build(), default_archive()

### Community 42 - "Tissue Table Validation"
Cohesion: 0.13
Nodes (24): export_csv(), import_csv(), main(), _validate(), validate_table(), sample(), test_atomic_writes_keep_destination_on_failure(), test_bundled_id_resolution_and_no_external_schema_fetch() (+16 more)

### Community 43 - "json"
Cohesion: 0.06
Nodes (22): run_atlas_checks(), run_capture_checks(), run_craniometry_checks(), run_dental_pick(), run_saved_dental(), run_feature_checks(), obj_record(), run_finalize_checks() (+14 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.08
Nodes (16): _case_name(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _gnm_collection(), _gnm_live_row_status(), GNM_OT_clear_gnm_override, GNM_OT_export_landmark_json, GNM_OT_pick_gnm_vertex (+8 more)

### Community 45 - "blender_legacy_scene_checks.py"
Cohesion: 0.12
Nodes (17): check_b1(), check_confirm_all(), check_counts(), check_labels(), check_open(), check_receipts(), check_reopen(), check_review() (+9 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.21
Nodes (16): compare_prediction(), measure_and_compare(), _triangles(), Prediction, cuts(), run(), test_bad_mapping_rejected(), test_geometry_validation_and_degenerate_width() (+8 more)

### Community 47 - "features.py"
Cohesion: 0.11
Nodes (26): GNM_OT_features, compute_features(), definition_hash(), empty_config(), evaluate_geometry(), _length(), main(), needs_frame() (+18 more)

### Community 48 - "test_profile.py"
Cohesion: 0.14
Nodes (21): empty_manifest(), prepare(), fitted(), pipeline_manifest(), profile_case(), test_clip_and_inactive_components(), test_gaps_are_explicit_and_never_interpolated(), test_hand_computed_ridge_and_preserved_markers() (+13 more)

### Community 49 - "_live_timer_tick"
Cohesion: 0.09
Nodes (15): _adaptive_lambda(), _apply_result(), _case_token(), _compute_fit(), _dense_rows(), _gerasimov_worker(), _icp_deform_job(), _live_dense_config() (+7 more)

### Community 50 - "test_local_correction.py"
Cohesion: 0.05
Nodes (53): prepare_local_correction(), bounded_tps_correction(), LinearPolyharmonic3D, LOCAL_CORRECTION_PREPARATION.md: B1.2 shared preparation of local correction, Bounded local correction solver (tanh cap, protected damping; SciPy/NumPy backends), Integer face-cap truncation fix, marker_metadata.local_correction_preparation report record, B1.2 shared local-correction preparation (plan.apply / plan.record) (+45 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.10
Nodes (28): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Guided skull scenarios, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261) (+20 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.09
Nodes (11): GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, poll_job(), _scene() (+3 more)

### Community 53 - "Postfit Evaluation"
Cohesion: 0.15
Nodes (7): evaluate(), load_asset(), pose_eyes(), PresentationAsset, rotation(), asset(), test_official_postfit_asset_and_neutral()

### Community 54 - "Record Job Runner"
Cohesion: 0.16
Nodes (16): _digest(), prepare_request(), read_result(), start_record(), test_bad_request_rejected_before_launch(), test_changed_result_not_displayed(), test_diagnostic_only_result_stays_diagnostic(), test_external_cli_uses_checkout_and_safe_unicode_paths() (+8 more)

### Community 55 - "prior_compare.py"
Cohesion: 0.14
Nodes (7): _checked_report(), run_comparison(), unchanged(), validate_request(), export_difference_ply(), TASK A6.1: Paired Prior Audit, Final and Statistical Difference PLYs

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.14
Nodes (22): correspondence_key(), _carries_values(), case_checks(), depth_entered(), diagnostic_checks(), donor_checks(), is_used(), Issue (+14 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.14
Nodes (18): placement_config(), test_placement_json_with_old_keys_is_keyed_by_new_ids(), run(), test_auto_lambda_is_refitted_in_every_sample(), test_cli_input_change_refuses_publication(), test_cli_reproducibility_safe_outputs_and_config_errors(), test_config_typo_and_unknown_marker_rejected(), test_depth_and_placement_geometry() (+10 more)

### Community 58 - "Bone References & Frame Docs"
Cohesion: 0.12
Nodes (16): EXTENDED_BONE_REFERENCES.md: A4.1 optional extended bone-reference catalogue, Add Extended Bone References (+12, 34 positions), Add Feature Bone References (A4.3: Prosthion, Pogonion, Gonion; 38 rows), Marker CSV v3 (MARKERS.md), craniometry metadata (extended bone references), Marker CSV reader and pipeline validation, Feature bone references (pr, pg, go_R, go_L), Legacy v1/v2 CSV (gnm_landmark_index,x,y,z) (+8 more)

### Community 59 - "_core_module"
Cohesion: 0.11
Nodes (22): _autodetect_paths(), _bind_case(), _bone_sources(), _build_snapshot(), _core_module(), _ensure_cranio(), _export_markers(), _export_registered_bones() (+14 more)

### Community 60 - "_request_refit"
Cohesion: 0.08
Nodes (12): _assert_prepared_current(), _fingerprint(), _gnm_live_on_depsgraph(), GNM_OT_delete_marker, GNM_OT_recenter_on_plane, _on_dense_param_update(), _on_fit_settings_update(), _on_prior_selection_update() (+4 more)

### Community 61 - "compute"
Cohesion: 0.25
Nodes (17): compute(), add_profile(), case_data(), test_cli_reproducibility_and_output_safety(), test_evidence_and_scope_gates(), test_failed_scenario_is_not_filtered(), test_incomplete_anatomy_is_regional(), test_invalid_configuration() (+9 more)

### Community 62 - "External Python Jobs"
Cohesion: 0.13
Nodes (22): start(), clean_environment(), executable_path(), inspect_python(), launch_error(), process_options(), start_pipeline(), start_consistency() (+14 more)

### Community 63 - "Craniometry Tests"
Cohesion: 0.27
Nodes (14): case(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit(), test_endpoint_metadata_diagnostic_reports_only_the_failed_field(), test_invalid_or_unreviewed_controls_are_rejected(), test_legacy_endpoint_error_names_actual_fields_for_both_markers() (+6 more)

### Community 64 - "make_legacy_scene.py"
Cohesion: 0.19
Nodes (9): _addon(), build_b1_scene(), build_reviewed_scene(), _location(), main(), _metric(), read_scene(), review_state() (+1 more)

### Community 65 - "Craniometry & Romanian Guide"
Cohesion: 0.16
Nodes (22): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), --measurement-weight / --craniometry CLI options (+14 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.06
Nodes (14): GNM_OT_adjust_marker_depths, GNM_OT_apply_tissue_table, GNM_OT_audit_landmarks, GNM_OT_finalize_local, GNM_OT_import_setup, GNM_OT_load_live_model, GNM_OT_marker_normal, GNM_OT_next_unplaced (+6 more)

### Community 67 - "Anatomical Rules Docs"
Cohesion: 0.12
Nodes (22): Post-fit presentation copy (GNM UV, expressions, teeth, eyes), A3.2 rule contracts and unavailable-rule handling, Six bundled bibliographic leads (needs_verification), cranio.rules.engine.predict, Anatomical-rule evidence registry (A3.1), Guyomarc'h & Stephan (2012), NotConfigured, Prediction contract (+14 more)

### Community 68 - "Approximation Record Docs"
Cohesion: 0.12
Nodes (27): Nonadjacent exterior skin triangle contact check, 5.1.0rc1 T-FINAL release candidate (add-on 20.0.0), Explicit A2.1 Monte Carlo association (linked_uncalibrated_analysis), Derived approximation record (A7.1), Derived status (diagnostic_only / recorded_not_validated), Output SHA-256 integrity check, cranio.record build, approximation_record.json / approximation_record.txt / provenance.json (+19 more)

### Community 69 - "Marker Depth Adjustment Docs"
Cohesion: 0.12
Nodes (19): Manual tissue-depth scenarios (MARKER_DEPTH_ADJUSTMENT.md), Depth adjustment selection checkboxes, Apply to Selected Depths operator, Depth adjustment audit history, Bone landmark columns (bone_x, bone_y, bone_z), bone_status (observed/reconstructed/inferred/unspecified), mapping_reviewed / mapping_source correspondence review, Marker CSV v3 format (+11 more)

### Community 70 - "Mesh Coherence Docs"
Cohesion: 0.09
Nodes (20): Bone-skin coherence measurement T0.3 (MESH_COHERENCE.md), Barycentric triangle site specification, gnm.bone-coverage-review.v1 review file, Bone surface without skin coverage, Coherence inventory command (file hashes and mesh angles), gnm.coherence-review.v1 review file, Declared midsagittal plane and tolerance, Face mesh minimum triangle angle (+12 more)

### Community 71 - "Audit & Local Correction Docs"
Cohesion: 0.12
Nodes (21): External Python executable check, Proper-rotation Umeyama alignment, Fit entry points (live preview, Finalize, Run Offline, CLI), Global scale estimation (weighted Umeyama), Historical repository audit (2026-09-25, b72fb73), Local correction displacement caps (8 mm / 15 mm scalp, 0.25 protected damping), Nasospinale_BazaNas / Acanthion 1.5 mm proximity pair, Limitations recorded in September 2026 (+13 more)

### Community 72 - "Rule Comparison CLI"
Cohesion: 0.12
Nodes (8): empty_map(), _fields(), validate_map(), validate_thresholds(), _finite(), _documented(), empty_rule(), case()

### Community 73 - "sensitivity.py"
Cohesion: 0.14
Nodes (10): _classification(), empty_config(), pose_matrix(), pose_parameters(), validate_config(), Mandibular pose sensitivity A4.6 (POSE_SENSITIVITY.md), TASK A4.6: Explicit Mandibular Pose Sensitivity, Mandibular Pose Sensitivity Scenario Engine (+2 more)

### Community 74 - "Cranial Features & Pose Docs"
Cohesion: 0.12
Nodes (17): jaw_transverse_offset score, A4.3 protocol-defined cranial features, anb_angle (A-N-B), Conditional placement intervals (conditional_uncalibrated), Feature configuration contract (ten feature rows), cranio.features template / compute, Feature geometry kinds (distance, ratio, angle, signed_angle, ...), gnathic_ratio (Ba-Pr / Ba-N) (+9 more)

### Community 75 - "_gnm_live_on_load_post"
Cohesion: 0.12
Nodes (12): _case_vertices(), _gnm_live_on_load_post(), GNM_OT_cancel_offline, GNM_OT_toggle_live, _migrate_scenes(), _normal_settings_changed(), register(), _saved_vertices() (+4 more)

### Community 76 - "Addon Symmetry & Midsagittal"
Cohesion: 0.12
Nodes (9): _compute_asymmetry_rows(), _fit_midsagittal_plane(), GNM_OT_asymmetry_report, GNM_OT_place_marker, GNM_OT_session_report, GNM_OT_toggle_plane_preview, _pair_label(), _plane_markers() (+1 more)

### Community 77 - "Surface Normal Estimation"
Cohesion: 0.21
Nodes (14): _closest_points(), estimate_normal(), grid(), near(), test_broken_edge_warns_but_does_not_invent_missing_surface(), test_invalid_or_unsupported_inputs_fail_explicitly(), test_narrow_fragment_cannot_supply_a_stable_plane(), test_nearby_disconnected_fragments_are_not_averaged() (+6 more)

### Community 78 - "canonical_label"
Cohesion: 0.08
Nodes (26): import_bone_points(), canonical_label(), canonicalize_keys(), load_csv_targets(), bilateral_pairs(), _existing(), pair_label(), side_of() (+18 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.15
Nodes (13): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+5 more)

### Community 80 - "blender_catalog_checks.py"
Cohesion: 0.07
Nodes (40): _assert_review_current(), _bone_only_csv(), check_depth_writers(), check_export_reimport(), check_fault_on_open(), check_fault_recovery(), check_fit_needs_entered_depth(), check_initialisation() (+32 more)

### Community 81 - "test_record_uncertainty.py"
Cohesion: 0.14
Nodes (16): _fit(), _strings(), summarize_link(), _sample(), Shared Model/CSV Hash and Prior-State Matching, read(), summary(), test_different_targets_settings_and_extra_losses_never_claim_equivalence() (+8 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.25
Nodes (13): _classify(), measure(), saved_obj_mesh(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json(), test_invalid_ply_solid_declines_volume_score() (+5 more)

### Community 83 - "Official GNM Model SHA-256 Checksum"
Cohesion: 0.13
Nodes (10): Official GNM Model SHA-256 Checksum, TASK A4.5: Explicit Mandibular Articulation, Stale Placement/Pose/Geometry Signatures, Canonical A7 Record Consolidation (Pending), TASK A7.1: Derived Approximation Record, TASK A7.1 Increment 3: Blender Saved-Fit Record Export, TASK A7.1 Increment 2: Monte Carlo Evidence Association, A2.1 CLI Uncertainty Ensemble (+2 more)

### Community 84 - "test_workflow_menu.py"
Cohesion: 0.09
Nodes (36): evaluate(), input_digest(), require_ready(), placed_row(), ready_state(), ready_state_data(), unplaced_row(), _reviewed() (+28 more)

### Community 85 - "blender_catalog_migration.py"
Cohesion: 0.10
Nodes (21): ensure_current(), _guide(), _Journal, _loads(), mark_current(), migrate_scene(), rename(), _pose_history() (+13 more)

### Community 86 - "landmarks.py"
Cohesion: 0.08
Nodes (10): Landmark, load_catalog(), _row(), _unique_object(), card(), make_view(), View, test_degenerate_or_undeclared_frame_fails() (+2 more)

### Community 87 - "surface_origin.py"
Cohesion: 0.26
Nodes (8): donor(), GNM_OT_surface_origin, tag(), apply_sd(), digest(), policy(), _str(), validate_receipt()

### Community 88 - "Profile Error Tests"
Cohesion: 0.26
Nodes (16): paired_points(), anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor(), test_documented_reference_access() (+8 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.13
Nodes (23): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), Independent donor distance control (bone chord + signed adjustment), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package) (+15 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.14
Nodes (11): benchmark_numpy_spline.json local spline benchmark, Regression suite (examples/regression/suite.json), Blender preview benchmark (tools/blender_benchmark.py), performance_v18.json measurements, Hierarchical linear blend skinning for eye rotation, GNM Head v3 asset (17,821 vertices, 35,324 triangles), Load GNM UV Texture, Native GNM expression, tongue, pupil, teeth and eye controls (+3 more)

### Community 91 - "blender_tissue_checks.py"
Cohesion: 0.13
Nodes (9): run_context_checks(), run_direction_checks(), run_queue_checks(), run_surface_origin_checks(), make_scene(), run_offline_weighting_checks(), run_tissue_checks(), run_tissue_undo_checks() (+1 more)

### Community 93 - "Blender Rule & Frame Checks"
Cohesion: 0.09
Nodes (5): TASK A3.4: Blender Anatomical-Rule Inspection Panel, Shared-Core Parity Check, run_reference_frame_checks(), Layout, run_rule_checks()

### Community 94 - "Placement Atlas Rendering"
Cohesion: 0.17
Nodes (11): active_label(), clear(), draw(), GNM_OT_atlas_refresh, _key(), _reference(), reference_object(), register() (+3 more)

### Community 95 - "Marker Depth Adjustment"
Cohesion: 0.16
Nodes (8): adjusted_depth(), apply_adjustment(), audit_for(), _apply_changes(), history(), latest_context_messages(), test_invalid_depth_change_is_rejected(), test_manual_percentage()

### Community 96 - "test_prior_compare.py"
Cohesion: 0.13
Nodes (14): comparison(), read_summary(), test_changed_input_or_child_artifact_has_no_summary(), test_cli_audit_flags_and_unicode_reason(), test_geometry_and_difference_metrics_repeat(), test_invalid_requests_prevent_creation(), test_legacy_prior_and_default_fit_remain_opt_in(), test_local_correction_keeps_separate_statistical_differences() (+6 more)

### Community 97 - "Marker Protocol & Atlas Docs"
Cohesion: 0.11
Nodes (21): Add Missing Markers operator, PDF-based marker protocol (PDF_PROTOCOL.md), Apply Table 2 Tissue Depths operator, Dense surface constraint regional offsets, Gerasimov nasal diagnostic (experimental), GNM skin vertex candidate map for added sites, Marker sets: Extended 48, Paper 32, Legacy 27, Rangel-de Lazaro et al. (2026) A face from the pre-Columbian Caribbean, Virtual Archaeology Review 17(34) (+13 more)

### Community 98 - "Saved-Fit Export Docs"
Cohesion: 0.11
Nodes (24): GUIDED_SCENARIOS.md: Guided marker scenarios (B3), cranio/data/scenarios.json (weights labelled calibrate), Case rules JSON (exclude, weights, required_policy_ids), Guided skull scenario (Preview / Apply Marker Rules), Scenario profiles: Complete, Partial/mixed, Mandible absent, Deformed, Reviewed Sagittal Plane, A7.3.1 Gated Labelled Saved-fit Mesh Export, Export Labelled Saved-fit Mesh (Blender) (+16 more)

### Community 99 - "Tissue SD & Error Tasks"
Cohesion: 0.20
Nodes (8): A1.4 Optional Tissue SD Weighting (Task Report), Inverse-SD-square Depth Weighting (--depth-weighting sd), Tissue Migration Regression Replay (seed 1902), A1.5 Selected-marker Tissue Measurement Directions (Task Report), Atomic Tissue Application Planner with Rollback, Reviewed Tissue Direction Manifest, A1.6 Tissue Estimator and Posture Metadata (Task Report), Supplied Tissue Estimator Audit (shorth / 75-shormax)

### Community 100 - "RuleResult"
Cohesion: 0.12
Nodes (9): NotConfigured, RuleResult, predict(), _predict(), predict(), predict(), predict(), test_scalar_and_point_contract_preserves_units_and_unknown_sd() (+1 more)

### Community 101 - "dental_consistency.py"
Cohesion: 0.11
Nodes (15): GNM_OT_dental_consistency, _asset(), compare(), main(), _metric(), _obj(), result_text(), run() (+7 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.14
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "write_table"
Cohesion: 0.13
Nodes (12): empty_table(), write_table(), user_tissue_table(), table(), sd_table(), test_zero_strength_nose_needs_no_sd(), table_file(), case() (+4 more)

### Community 104 - "A2.4 Operator-supplied empirical error-limit calibration"
Cohesion: 0.11
Nodes (22): Manual placement repeatability B2.4 (PLACEMENT_REPEATABILITY.md), Validare CT pe subiect (cazurile 03260 si 03266), A2.4 Operator-supplied empirical error-limit calibration, Calibration manifest (schema_version, protocol, cases), calibration_status: exploratory, Calibration measurement CSV (vertex_index, region, error_mm, spread_rms_mm), Calibration/validation subject split (skull_only conditioning), Zero-spread handling policy (+14 more)

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.15
Nodes (17): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Shared acquisition frame (+9 more)

### Community 107 - "validation.py"
Cohesion: 0.11
Nodes (9): closed_manifold(), check_surfaces(), _inside(), implementation_manifest(), numerical_environment(), write_run_json(), residual_metrics(), Explicit Mandibular Articulation (+1 more)

### Community 108 - "Blender Rule Panel"
Cohesion: 0.13
Nodes (6): draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines(), _protected_inputs()

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "V19 Review & Lambda Fix"
Cohesion: 0.10
Nodes (22): Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API, Fixed Feature Geometric Operators, Native-topology World-mm OBJ Input, Reviewed Feature Mapping (feature_map.json), Source-missing Rule Stubs (not_configured), Traffic-light Threshold Policy (abs_z / max_abs_coordinate_z), --strict Provenance Check (+14 more)

### Community 111 - "os"
Cohesion: 0.15
Nodes (5): main(), main(), run_preparation_checks(), run_spline_checks(), guarded()

### Community 112 - "re"
Cohesion: 0.28
Nodes (10): for_uncertainty(), paired_report(), _session(), _text(), metadata(), pair(), test_a2_consumes_report_only_with_documented_model(), test_mixed_fragments_tampering_and_coordinates() (+2 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.17
Nodes (16): A2.1 Seeded Marker-error Propagation (Task Report), Seeded Monte Carlo Marker-error Ensemble, Paired Prior Scenarios, Uncertainty Benchmark (200 draws, synthetic 0.2 mm SD), A2.2 Ensemble Mean, SD Fields and Representative Samples (Task Report), Ensemble Mean OBJ and Coordinate-SD PLY Export, Representative Sample Selection (beta centroid / farthest-point), Staged Export Publication with Hash Rechecks (+8 more)

### Community 114 - "Regression Suite Manifest"
Cohesion: 0.13
Nodes (14): cases, protocol, alignment_protocol, error_definition, fit_settings_sha256, model_sha256, pooling, prediction_kind (+6 more)

### Community 115 - "TASK A4.3: Protocol-Defined Cranial Measurements"
Cohesion: 0.14
Nodes (7): TASK A4.2: Reference Frame and Standardized Orientation, Capture Camera Restoration on Render Failure, Three-Point Frankfort Reference Frame, TASK A4.3: Protocol-Defined Cranial Measurements, A2 Per-Coordinate SD Contract, Bigonial Width, Reviewed Articulation Gate

### Community 116 - "Addon Dual Viewports"
Cohesion: 0.19
Nodes (5): _gnm_live_objects(), GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay, _sync_gnm_to_right_local_view(), _view3d_areas_sorted()

### Community 117 - "blender_sensitivity.py"
Cohesion: 0.08
Nodes (4): GNM_PT_features, GNMFeatureSettings, GNM_PT_sensitivity, GNMSensitivitySettings

### Community 118 - "Offline Pipeline Docs"
Cohesion: 0.15
Nodes (16): Head-only identity subspace (--identity-subspace head), Tissue-source placeholder rejection, Demographic prior activation, Dense facial offsets and scalp depth, Experimental demographic-prior NPZs, Dense skull constraints (experimental), Identity-prior audit (A6, --prior-compare), Conditional linear covariance diagnostic (cranio.linear_uncertainty) (+8 more)

### Community 119 - "test_anomaly.py"
Cohesion: 0.24
Nodes (12): _geometry(), screen(), template(), inputs(), rule(), test_analytic_distortions_pose_rotation_partial_and_stale(), scores(), test_degenerate_and_unconfigured_are_not_negative_results() (+4 more)

### Community 120 - "Anomaly & Check Policy Docs"
Cohesion: 0.22
Nodes (10): absent_reviewed_sites score, Anomaly policy (--anomaly-policy: flag / reduce / exclude), anterior_mandible_chord score, axis_obliquity score, C1 descriptive bone screens, dentition_observation case metadata, vault_breadth_length score, vault_side_difference score (+2 more)

### Community 121 - "_xyz"
Cohesion: 0.17
Nodes (10): create_skin_control(), distance_rows(), document(), fingerprint(), GNM_UL_cranial_measurements, GNM_UL_cranial_points, GNM_UL_donor_distances, _review_current() (+2 more)

### Community 122 - "Blender Articulation Checks"
Cohesion: 0.25
Nodes (3): error(), run_articulation_checks(), run_articulation_undo()

### Community 123 - "FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda"
Cohesion: 0.12
Nodes (23): Export Measurements JSON, Marker CSV v3, Craniometry schema 1 / CSV v3 extended-reference compatibility, FACE_ORIGIN.md: Track which bone surface supplied a landmark, Copy Aligned External Donor Region, Face provenance and donor regions, gnm_bone_origin face attribute (1 original, 2 mirrored, 3 donor), Mark All Faces of Active Preserved Bone as Original (+15 more)

### Community 124 - "test_extended_references.py"
Cohesion: 0.22
Nodes (9): empty_document(), point(), test_aliases_cannot_double_count_same_bone_point(), test_missing_and_reconstructed_do_not_become_observed(), test_new_points_accept_independent_fragments_and_keep_14_chords(), test_new_points_cannot_enable_unregistered_skin_measurements(), test_review_requires_nonplaceholder_definition_and_source(), test_v3_metadata_roundtrip_and_offline_mesh_identity() (+1 more)

### Community 125 - "legacy_depth"
Cohesion: 0.16
Nodes (6): GNM_OT_confirm_all_legacy_depths, GNM_OT_confirm_legacy_depth, GNM_OT_import_marker_csv, GNM_OT_workflow_action, GNM_OT_workflow_export, selected()

### Community 126 - "tissue_directions.py"
Cohesion: 0.22
Nodes (5): DirectionManifest, make_template(), _object(), resolve_direction(), _review()

### Community 127 - "blender_export_paths.py"
Cohesion: 0.19
Nodes (11): default_folder(), error_message(), export_file(), export_folder(), image_stem(), _path(), publish_captures(), checked_state() (+3 more)

### Community 128 - "profile.py"
Cohesion: 0.17
Nodes (8): Optional Reviewed Sagittal Profile (A4.4), Profile Acceptance Gates (baseline_retained), Profile Constraint Manifest (schema 1), Reviewed Profile Sample (bone point, depth, SD), Profile Segments (Glabella to Menton), TASK A4.4: Reviewed Segmented Sagittal Profile Refinement, Profile Non-Worsening Acceptance Gates, Revised Ten-batch Development Plan

### Community 129 - "Addon Dense Skull ICP"
Cohesion: 0.20
Nodes (4): _build_dense_set(), GNM_OT_icp_deform, _on_dense_toggle_update(), _refresh_dense_set()

### Community 130 - "blender_reference_frame.py"
Cohesion: 0.15
Nodes (5): compute(), current_record(), GNM_OT_reference_frame, GNM_PT_reference_frame, GNMReferenceFrameSettings

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "finite_array"
Cohesion: 0.06
Nodes (27): nearest(), held_out_errors(), _project(), propose(), apply(), assess(), fixed_pose_design(), _indices() (+19 more)

### Community 133 - "TASK A4.1: Extended Bone References and Definition Review"
Cohesion: 0.18
Nodes (5): TASK A4.1: Extended Bone References and Definition Review, 12-Position Bone-Reference Catalogue, Marker CSV v3 Format, Definition Review Invalidation, Unknown Assessment Fields as not_assessed

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.39
Nodes (8): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown)

### Community 135 - "INSTALL.md: Installation and offline preparation"
Cohesion: 0.10
Nodes (25): Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Post-fit Presentation / GNM UV (19.0.0), IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), Opt-in head-only identity fitting task, INSTALL.md: Installation and offline preparation (+17 more)

### Community 136 - "Addon Standardized Captures"
Cohesion: 0.29
Nodes (3): _estimate_facial_axes(), GNM_OT_capturi_standardizate, _render_documentation_still()

### Community 138 - "test_postfit.py"
Cohesion: 0.22
Nodes (11): check_topology(), similarity_matrix(), call(), test_additive_expression_preserves_residual_and_never_accumulates(), test_combined_world_mm_bound(), test_eye_rotation_about_fitted_pivot_and_zero_cap(), test_invalid_or_locked_controls_rejected(), test_non_similarity_transform_rejected() (+3 more)

### Community 139 - "workflow_expert.py"
Cohesion: 0.16
Nodes (8): bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, offline(), restoration(), tissue(), 5.4 Fără adâncimi predefinite: ce rămâne și cum se comportă [autor + propunere]

### Community 140 - "Addon Mirror Reconstruct"
Cohesion: 0.29
Nodes (3): _get_or_create_material(), GNM_OT_mirror_reconstruct, _region_plane()

### Community 141 - "measurement_fit.py"
Cohesion: 0.14
Nodes (12): differences(), linear_rows(), prepare(), robust_weights(), update_scale(), _distance_rows(), pose(), solve() (+4 more)

### Community 142 - "Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md)"
Cohesion: 0.22
Nodes (4): Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md), Registrul de opt pasi (eight-step workflow registry), Reorganizarea instrumentelor pe pasi (tools moved to their workflow step), Destinatie de export vizibila

### Community 143 - "5. Decizii"
Cohesion: 0.11
Nodes (17): 1. Intenție, 2. Obiective, non-obiective, anti-obiective, 3. Constrângeri, 4. Abordări, 5.1 Conținutul catalogului [autor], 5.3 Ce se elimină, 5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”], 5.5 Vârfurile GNM pentru pozițiile noi [autor: „stabilește tu punctele”] (+9 more)

### Community 144 - "test_catalog.py"
Cohesion: 0.15
Nodes (7): _norm(), _raw(), test_author_table_definitions_verbatim(), test_canonicalize_keys_rejects_old_and_new_together(), test_load_rejects_duplicate_id_and_asymmetric_mirror(), test_load_rejects_invalid_rows(), _write()

### Community 145 - "LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check"
Cohesion: 0.44
Nodes (7): LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check, A2.3 conditional linear covariance diagnostic, Assumptions JSON (pose, observation and prior covariance), Estimator covariance K C K^T, Independent Monte Carlo covariance check (PCG64), Posterior covariance S, Per-vertex coordinate SD and spread_rms_mm

### Community 146 - "test_tissue_context.py"
Cohesion: 0.21
Nodes (9): case_posture(), context_text(), test_compact_ui_does_not_dump_unapplied_catalogue(), test_conflicting_or_malformed_case_posture_rejected(), test_consistent_raw_declarations_retained(), test_modalities_never_impute_case_posture(), test_null_case_document_leaves_posture_unknown(), test_posture_labels_only_no_synonym_or_ct_inference() (+1 more)

### Community 147 - "Offline fit baseline replay"
Cohesion: 0.33
Nodes (4): Replaying an offline fit baseline (OFFLINE_BASELINE.md), Baseline snapshot 5.0.0rc10, environment.json numerical environment record, Baseline record mode (--record)

### Community 149 - "blender_workflow_checks.py"
Cohesion: 0.19
Nodes (7): blocked(), check_case_geometry(), check_donor_pick(), check_marker_guidance(), operator(), check_viewport_status(), run()

### Community 150 - "gnm_reconstruct.py"
Cohesion: 0.18
Nodes (10): Offline outputs (statistical OBJ, final OBJ, heatmap PLY, stats TXT, report JSON), --strict traceability mode, Profile Manifest, main(), parse_args(), test_cli_defaults_to_all_and_accepts_head(), test_pipeline_report_replay_and_disabled_mesh_parity(), test_scalp_default_shared_and_explicit_case_override_retained() (+2 more)

### Community 151 - "Compare Neutral / Selected Prior Blender operator"
Cohesion: 0.24
Nodes (8): Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects, Compare Neutral / Selected Prior Blender operator, Prior comparison bundle (<PREFIX>_prior_compare/), diagnostic_only_nonconverged status, Experimental identity prior (--prior), --prior-compare paired fit

### Community 152 - "compute_frame"
Cohesion: 0.27
Nodes (9): compute_frame(), test_conditional_mc_seed_zero_sd_and_failed_draw_policy(), test_frame_metadata_does_not_change_fit(), test_geometrical_failures(), test_ineligible_evidence_refused(), test_known_pose_and_rigid_equivariance(), test_midline_is_independent_and_signature_tracks_only_used_points(), test_missing_references_and_changed_source_refused() (+1 more)

### Community 153 - ".execute"
Cohesion: 0.27
Nodes (8): copy_bone_marker(), copy_recorded_point(), counterpart(), fill_endpoint(), initialize(), place_reference(), selected_point(), 5.6b Legătura cu craniometria (pasul 2) [propunere, după evaluare]

### Community 154 - "validate_protocol"
Cohesion: 0.21
Nodes (10): control_protocol(), frozen_from_report(), _is_sha256(), scientific_settings(), validate_protocol(), test_protocol_freezes_sd_mode(), test_justification_is_case_metadata_not_a_frozen_numeric_setting(), test_frozen_protocol_refuses_profile() (+2 more)

### Community 155 - "draw_endpoint_review"
Cohesion: 0.18
Nodes (5): draw_donor_distances(), draw_endpoint_review(), GNM_PT_craniometry, _skin_marker_record(), snapshot_controls()

### Community 157 - "parse_table"
Cohesion: 0.20
Nodes (5): offline_weight_table(), selected_table_path(), parse_table(), TissueTable, test_user_tissue_table_and_direction_manifest_with_old_keys()

### Community 158 - "TASK A3.3: Measurement and Comparison Foundation"
Cohesion: 0.24
Nodes (7): TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure, Needs-Verification Bibliographic Leads, Pending Numerical A3.2 Formulas, TASK A3.3: Measurement and Comparison Foundation, Case-Input Adapters (Pending), Euclidean Widths and World-mm Positions, Signed Scalar and Vector Residuals

### Community 160 - "blender_mapping.py"
Cohesion: 0.32
Nodes (4): pick_in_view(), pick_vertex(), reset(), topology()

### Community 161 - "geometry_changed"
Cohesion: 0.25
Nodes (7): invalidate(), invalidate(), geometry_changed(), register(), unregister(), register(), unregister()

### Community 162 - "set_direction"
Cohesion: 0.25
Nodes (4): clear_preview(), normal_frame(), set_direction(), show_preview()

### Community 163 - "GNM_OT_pick_distance_vertex"
Cohesion: 0.29
Nodes (3): GNM_OT_craniometry, GNM_OT_pick_distance_vertex, GNM_OT_place_cranial_point

### Community 164 - "conftest.py"
Cohesion: 0.38
Nodes (3): marker_file(), model_file(), raw_v3_writer()

### Community 166 - "test_self_comparison_carries_weighting"
Cohesion: 0.33
Nodes (5): expected_tps(), test_cli_sd_preserves_case_targets_and_tps_confidence(), test_pipeline_refit_retains_original_dense_budget_and_tps_weights(), test_self_comparison_carries_weighting(), write_case_points()

### Community 167 - "A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty)"
Cohesion: 0.50
Nodes (4): A/B manual placement repeatability, A2.1 marker-error Monte Carlo ensemble (cranio.uncertainty), Empirical error-limit calibration (cranio.calibration), Ensemble spread export (cranio.uncertainty_export)

### Community 169 - "test_articulation.py"
Cohesion: 0.67
Nodes (3): point_distances(), test_offline_preserves_pose_record_and_does_not_rearticulate(), test_partial_reference_distances()

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check`, `PCL normal-estimation documentation`, `calibration_status: exploratory` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1213 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Change Log` connect `Bone Reference Registry Docs` to `Saved-Fit Export Docs`, `Anatomical Rules Docs`, `Approximation Record Docs`, `Audit & Local Correction Docs`, `Changelog & Marker Sets`, `V21 Workflow Docs (RO)`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `GNMBackend` be split into smaller, more focused modules?**
  _Cohesion score 0.04984779299847793 - nodes in this community are weakly interconnected._
- **Why does `sha256_file()` connect `sha256_file` to `GNMBackend`, `Pipeline Integration Tests`, `numpy`, `blender_reference_frame.py`, `load_table`, `pipeline.py`, `fit_identity`, `export.py`, `Validity Domain Checks`, `Saved-Report Check Policy`, `Uncertainty Calibration`, `Saved-Fit Review Export`, `test_blender_prior_audit.py`, `gnm_reconstruct.py`, `Validation Case Inventory`, `validate_protocol`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `test_marker_restoration.py`, `blender_finalize.py`, `conftest.py`, `optimize.py`, `Rule Comparison API`, `features.py`, `test_profile.py`, `test_local_correction.py`, `Postfit Evaluation`, `prior_compare.py`, `Craniometry Tests`, `Rule Comparison CLI`, `sensitivity.py`, `canonical_label`, `test_record_uncertainty.py`, `test_prior_compare.py`, `dental_consistency.py`, `validation.py`, `Blender Rule Panel`, `os`, `blender_sensitivity.py`, `blender_export_paths.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.06901960784313725 - nodes in this community are weakly interconnected._
- **Why does `A4.3 protocol-defined cranial features` connect `Cranial Features & Pose Docs` to `Anatomical Rules Docs`, `Bone Reference Registry Docs`, `TASK A4.3: Protocol-Defined Cranial Measurements`, `Anomaly & Check Policy Docs`, `Bone References & Frame Docs`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.1073170731707317 - nodes in this community are weakly interconnected._