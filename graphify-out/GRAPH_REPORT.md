# Graph Report - v21  (2026-11-24)

## Corpus Check
- 364 files · ~316,203 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: .csv 5, .log 5, (none) 3)

## Summary
- 4398 nodes · 12974 edges · 165 communities (152 shown, 13 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 526 edges (avg confidence: 0.87)
- Token cost: 1,058,368 input · 0 output

## Graph Freshness
- Built from commit: `e7917493`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- atomic_text
- Pipeline Integration Tests
- numpy
- load_table
- blender_craniometry.py
- sha256_file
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
- io_csv.py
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
- mathutils
- Workflow Readiness Registry
- Monte Carlo Identity Uncertainty
- A4.2 Explicit anatomical reference frame (REFERENCE_FRAME.md)
- _core_module
- _request_refit
- compute
- select_landmark_candidates.py
- Craniometry Tests
- make_legacy_scene.py
- GHID_RO.md: Romanian quick guide 5.1.0rc1 / addon 20.0.0
- Addon Setup & Tissue Operators
- Anatomical Rules Docs
- Approximation Record Docs
- Marker Depth Adjustment Docs
- Mesh Coherence Docs
- Audit & Local Correction Docs
- Rule Comparison CLI
- _gnm_live_on_depsgraph
- Cranial Features & Pose Docs
- GNMBackend
- Addon Symmetry & Midsagittal
- Surface Normal Estimation
- pipeline.py
- Placement Repeatability (Blender)
- blender_catalog_checks.py
- calibration.py
- Bone-Skin Coherence
- Official GNM Model SHA-256 Checksum
- test_workflow_menu.py
- blender_catalog_migration.py
- blender_surface_origin.py
- Profile Error Tests
- V21 Workflow Docs (RO)
- Presentation & Baseline Docs
- _place_marker_at
- Blender Performance Checks
- Blender Rule & Frame Checks
- Placement Atlas Rendering
- Marker Depth Adjustment
- conftest.py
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
- os
- 5. Decizii
- A2 Uncertainty Tasks
- Regression Suite Manifest
- blender_scenarios.py
- Addon Dual Viewports
- blender_features.py
- Offline Pipeline Docs
- test_anomaly.py
- Anomaly & Check Policy Docs
- blender_finalize.py
- Blender Articulation Checks
- FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda
- blender_restoration.py
- record_job.py
- finite_array
- Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md)
- blender_mapping.py
- test_evaluation.py
- blender_reference_frame.py
- Fragment Proposals Docs
- tps.py
- NotConfigured
- Dental Consistency Docs
- Validation and release gates
- Addon Standardized Captures
- _export_markers
- GNM_UL_postfit
- gnm_backend.py
- blender_finalize_checks.py
- measurement_fit.py
- propose
- 5. Decizii
- test_catalog.py
- LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check
- catalog.py
- Project Metadata
- blender_workflow_checks.py
- gnm_reconstruct.py
- Compare Neutral / Selected Prior Blender operator
- test_geometry_fit.py
- blender_sensitivity.py
- blender_acquisition.py
- blender_placement.py
- digest
- test_depth_weighting.py
- GNM_PT_articulation
- blender_prior_audit_checks.py

## God Nodes (most connected - your core abstractions)
1. `sha256_file()` - 136 edges
2. `run_pipeline()` - 125 edges
3. `finite_array()` - 108 edges
4. `PipelineConfig` - 105 edges
5. `_json()` - 84 edges
6. `read_marker_csv()` - 83 edges
7. `atomic_text()` - 79 edges
8. `canonical_bytes()` - 78 edges
9. `GNMBackend` - 68 edges
10. `write_marker_csv_v3()` - 66 edges

## Surprising Connections (you probably didn't know these)
- `Task 5: Aliasuri la fiecare citire de fișier sau metadate` --references--> `read_marker_csv()`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → cranio/io_csv.py
- `5.4 Fără adâncimi predefinite: ce rămâne și cum se comportă [autor + propunere]` --references--> `read_marker_csv()`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → cranio/io_csv.py
- `Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/plans/2026-11-23-unified-landmark-catalog.md → addon_v13.py
- `5.3 Ce se elimină` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py
- `5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]` --references--> `GNM_OT_init_markers`  [INFERRED]
  docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md → addon_v13.py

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

## Communities (165 total, 13 thin omitted)

### Community 0 - "atomic_text"
Cohesion: 0.06
Nodes (30): atomic_text(), main(), build_face_dense_regions(), _checked_report(), run_comparison(), unchanged(), validate_request(), main() (+22 more)

### Community 1 - "Pipeline Integration Tests"
Cohesion: 0.06
Nodes (44): PipelineConfig, reference_metadata(), _nasal_diagnostic_report(), run_pipeline(), run(), test_offline_preserves_pose_record_and_does_not_rearticulate(), bundle(), case() (+36 more)

### Community 2 - "numpy"
Cohesion: 0.12
Nodes (22): make_view(), deformation_metrics(), donor_surface_contacts(), geometry_quality(), _overlapping_boxes(), sampled_bone_clearance(), self_contacts(), triangles_contact() (+14 more)

### Community 3 - "load_table"
Cohesion: 0.06
Nodes (43): apply_selected_table(), offline_weight_table(), scene_age_metadata(), selected_table_path(), MarkerTarget, apply_table(), table_source(), case_posture() (+35 more)

### Community 4 - "blender_craniometry.py"
Cohesion: 0.06
Nodes (41): changed(), clear_segment(), copy_bone_marker(), copy_recorded_point(), counterpart(), create_skin_control(), definition_changed(), _detach() (+33 more)

### Community 5 - "sha256_file"
Cohesion: 0.09
Nodes (27): gate_unentered_depths(), unentered_depth_reasons(), load_prior(), _fit(), _strings(), summarize_link(), _sample(), main() (+19 more)

### Community 6 - "fit_identity"
Cohesion: 0.07
Nodes (30): landmark_holdout(), main(), FitInfo, FitResult, active_components(), validate_active_components(), fit_identity(), robust_w() (+22 more)

### Community 7 - "export.py"
Cohesion: 0.10
Nodes (22): export_bundle(), export_spread_ply(), main(), region_indices(), replay_vertices(), representative_indices(), summarize_ensemble(), test_beta_selection_centroid_then_farthest() (+14 more)

### Community 8 - "Age & Tissue Context"
Cohesion: 0.11
Nodes (24): age_text(), _case(), describe_age(), empty_estimate(), is_declared(), load_case_age(), main(), resolve() (+16 more)

### Community 9 - "Validity Domain Checks"
Cohesion: 0.08
Nodes (41): _hash(), validate_report(), assess(), case_template(), _count(), empty_domain(), _keys(), main() (+33 more)

### Community 10 - "test_tissue_directions.py"
Cohesion: 0.10
Nodes (22): canonicalize_keys(), DirectionManifest, load_directions(), main(), make_template(), _object(), resolve_direction(), _review() (+14 more)

### Community 11 - "Saved-Report Check Policy"
Cohesion: 0.07
Nodes (37): assess(), _configured(), empty_policy(), _geometry(), main(), _number(), _row(), _text() (+29 more)

### Community 12 - "Approximation Record Builder"
Cohesion: 0.10
Nodes (30): build_record(), canonical_bytes(), compile_record(), empty_limitations(), main(), _text(), validate_limitations(), test_policy_drift_prevents_record_completion() (+22 more)

### Community 13 - "Uncertainty Calibration"
Cohesion: 0.15
Nodes (22): empty_manifest(), fit_calibration(), load_manifest(), main(), digest(), manifest_case(), test_bundled_example_hashes_and_known_negative_holdout(), test_cli_deterministic_fit_evaluate_and_no_overwrite() (+14 more)

### Community 14 - "blender_surface_origin.py"
Cohesion: 0.16
Nodes (6): GNM_OT_dental_consistency, pick(), evaluated_geometry(), sample_surface(), source_geometry(), check()

### Community 15 - "Postfit Consistency Summary"
Cohesion: 0.10
Nodes (34): build_summary(), clearance_summary(), _indices(), main(), _pairs(), read_result(), summarize(), text_report() (+26 more)

### Community 16 - "Standardized Capture Plan"
Cohesion: 0.08
Nodes (32): prepare_request(), read_result(), assert_unchanged(), load_inputs(), plan(), reviewed_frame(), settings(), main() (+24 more)

### Community 17 - "test_local_correction.py"
Cohesion: 0.14
Nodes (23): _indices(), _near_markers(), _positive(), prepare_local_correction(), fixture(), legacy(), test_degenerate_selected_centres_fail_without_synthesizing_anatomy(), test_dense_region_labels_are_not_guessed() (+15 more)

### Community 18 - "read_marker_csv"
Cohesion: 0.11
Nodes (27): read_marker_csv(), write_marker_csv_v2(), write_marker_csv_v3(), test_tissue_comparison_retains_same_age_audit(), _row(), test_failed_export_preserves_destination_and_cleans_temporary(), broken_rows(), test_legacy_serialization_failure_also_preserves_destination() (+19 more)

### Community 19 - "Saved-Fit Review Export"
Cohesion: 0.12
Nodes (33): prepare_export_request(), export_bundle(), write(), validate(), geometry_lines(), main(), _read(), read_result() (+25 more)

### Community 20 - "Addon Fit & ICP Core"
Cohesion: 0.09
Nodes (16): _case_vertices(), _check_external_python(), GNM_OT_cancel_offline, GNM_OT_check_python, GNMBoneSource, GNMLiveSettings, GNMMarkerItem, GNMRestorationRegion (+8 more)

### Community 21 - "Bone Coverage & Anomaly"
Cohesion: 0.13
Nodes (17): _clip_height(), _facet_areas(), _facet_ids(), measure_coverage(), _surface_mesh(), saved_obj_mesh(), barycentric_point(), _intersections() (+9 more)

### Community 22 - "test_blender_prior_audit.py"
Cohesion: 0.16
Nodes (14): import_comparison(), load_comparison(), _read(), _surface(), validate_justification(), test_bundle_roundtrip_and_relocation(), test_different_topology_rejected_even_with_matching_hashes(), test_invalid_obj_rejected() (+6 more)

### Community 23 - "test_depth_weighting.py"
Cohesion: 0.07
Nodes (25): balanced_indices(), dense_fit_weights(), normalized_dense_weights(), compute_vertex_normals(), _cross2(), dense_correspondences(), extract_nasal_profile(), _fit_line_pca() (+17 more)

### Community 24 - "Validation Case Inventory"
Cohesion: 0.07
Nodes (39): _dentition(), documented(), load_policy(), _number(), _validate(), _json(), _unique_object(), _csv() (+31 more)

### Community 25 - "Blender Postfit Mapping"
Cohesion: 0.09
Nodes (18): _publish(), apply_preview(), asset_for(), assign_uv(), checked_preview(), coordinates(), digest(), fit_state() (+10 more)

### Community 26 - "Blender Workflow Preview"
Cohesion: 0.06
Nodes (42): topology_matches(), source_hashes(), apply_target(), assign_values(), checked_state(), confirm_legacy(), diagnose(), _edit() (+34 more)

### Community 27 - "Linear Uncertainty (A2.3)"
Cohesion: 0.11
Nodes (25): _covariance_config(), covariance_crosscheck(), fixed_pose_design(), linear_gaussian(), LinearGaussianResult, main(), propagate_covariance(), _relative_error() (+17 more)

### Community 28 - "blender_articulation.py"
Cohesion: 0.16
Nodes (24): apply(), begin(), cancel(), _cleanup(), diagnostics(), GNM_OT_articulation, GNMArticulationSettings, _json() (+16 more)

### Community 29 - "io_csv.py"
Cohesion: 0.09
Nodes (17): finalize_snapshot(), build_scalp_mask(), load_csv_targets(), audit_landmarks(), duplicate_groups(), require_unique_landmarks(), selected_lambda(), adaptive_lambda() (+9 more)

### Community 30 - "Workflow UI Panels"
Cohesion: 0.09
Nodes (29): bones(), _draw_live_section(), GNM_UL_markers, GNM_UL_restoration_regions, restoration(), tissue(), action(), case() (+21 more)

### Community 31 - "reference_frame.py"
Cohesion: 0.11
Nodes (18): compute(), current_record(), GNM_OT_reference_frame, compute_frame(), empty_config(), _json(), main(), validate_config() (+10 more)

### Community 32 - "Rule Registry CLI"
Cohesion: 0.14
Nodes (19): empty_rule(), validate_registry(), _validate(), error_fixture(), reviewed_fixture(), sample(), test_bundled_sources_are_unverified_and_unconfigured(), test_cli_json_preserves_unicode_under_console_encodings() (+11 more)

### Community 33 - "json"
Cohesion: 0.08
Nodes (11): case(), test_invalid_bindings_refused_before_publishing(), test_no_measurable_dentition_is_not_zero(), run_craniometry_checks(), run_dental_pick(), run_saved_dental(), run_feature_checks(), run_proposal_checks() (+3 more)

### Community 34 - "scenarios.py"
Cohesion: 0.19
Nodes (16): assessment(), _canonical_custom(), catalog(), configure(), decision(), _labels(), _text(), validate() (+8 more)

### Community 35 - "Tissue Direction & Uncertainty Docs"
Cohesion: 0.10
Nodes (31): Tissue estimator and posture metadata (A1.6), Case acquisition posture declaration (acquisition_posture), Case metadata document (case_metadata / --case-metadata), depth_applied flag (applied vs reference-only rows), Posture label comparison (matching_labels / different_labels / unknown), Tissue estimator labels (mean, median, shorth, 75-shormax), Explicit tissue measurement directions (A1.5), Reviewed direction manifest (directions.json) (+23 more)

### Community 36 - "blender_marker_normals.py"
Cohesion: 0.12
Nodes (8): calculate(), clear_preview(), export_record(), marker_source(), normal_frame(), record_application(), set_direction(), show_preview()

### Community 37 - "Fragment Proposal Review"
Cohesion: 0.09
Nodes (19): _advance(), export_receipts(), GNM_OT_review_proposal, GNM_UL_proposal_queue, GNMProposalItem, GNMProposalQueue, _hash(), initialize() (+11 more)

### Community 38 - "craniometry.py"
Cohesion: 0.12
Nodes (22): _bool(), case_reference(), empty_document(), load_document(), measure(), Measurement, resolve_controls(), _sha() (+14 more)

### Community 39 - "Scientific Basis and Limits"
Cohesion: 0.06
Nodes (41): Saved-fit Export Exit Codes (0 / 3 held / 2 invalid), Scientific Basis and Limits, Bookstein (1989) Principal Warps: Thin-plate Splines, Conditional Landmark LOO Regularisation (auto), Optional Dense Skull Constraints, PLY Local Displacement Heatmap, CT Validation of the New Interpretation of Gerasimov's Nasal Projection Method, Gietzen et al. (2019) Dense Statistics of Soft Tissue Thickness (+33 more)

### Community 40 - "optimize.py"
Cohesion: 0.11
Nodes (16): condition(), issue(), deform(), _gaussian(), _cross_matrix(), fit_pose(), build_protected_mask(), pair_label() (+8 more)

### Community 41 - "Install & Release Gates"
Cohesion: 0.24
Nodes (9): Acceptance checks (pytest, build_addon, blender_smoke), Release candidate verification procedure, T0.2 baseline comparison snapshot (baseline/5.0.0rc10), test_addon_zip_contains_core_and_cli(), test_candidate_archive_identity_and_reproducibility(), test_no_background_thread_creation_in_blender(), test_zip_includes_schema_and_is_importable_without_source_tree(), build() (+1 more)

### Community 42 - "Tissue Table Validation"
Cohesion: 0.11
Nodes (25): export_csv(), import_csv(), main(), parse_table(), TissueTable, validate_table(), test_user_tissue_table_and_direction_manifest_with_old_keys(), sample() (+17 more)

### Community 43 - "blender_smoke.py"
Cohesion: 0.07
Nodes (18): run_atlas_checks(), run_capture_checks(), run_context_checks(), run_direction_checks(), run_normal_checks(), run_postfit_checks(), run_profile_external(), run_profile_options() (+10 more)

### Community 44 - "Addon Mesh & Vertex Picking"
Cohesion: 0.08
Nodes (18): _case_name(), _ensure_ghosts(), _ensure_gnm_mesh_object(), _get_or_create_material(), _gnm_collection(), _gnm_live_row_status(), GNM_OT_audit_landmarks, GNM_OT_export_landmark_json (+10 more)

### Community 45 - "blender_legacy_scene_checks.py"
Cohesion: 0.12
Nodes (17): check_b1(), check_confirm_all(), check_counts(), check_labels(), check_open(), check_receipts(), check_reopen(), check_review() (+9 more)

### Community 46 - "Rule Comparison API"
Cohesion: 0.15
Nodes (19): compare_prediction(), measure_and_compare(), _finite(), Prediction, RuleResult, cuts(), run(), test_bad_mapping_rejected() (+11 more)

### Community 47 - "features.py"
Cohesion: 0.07
Nodes (30): compute_features(), empty_config(), evaluate_geometry(), _length(), needs_frame(), _required(), units(), validate_config() (+22 more)

### Community 48 - "test_profile.py"
Cohesion: 0.08
Nodes (32): empty_manifest(), main(), _number(), prepare(), refine(), Optional Reviewed Sagittal Profile (A4.4), Profile Acceptance Gates (baseline_retained), Profile Constraint Manifest (schema 1) (+24 more)

### Community 49 - "_compute_fit"
Cohesion: 0.14
Nodes (8): _adaptive_lambda(), _compute_fit(), _gerasimov_worker(), _icp_deform_job(), _live_lambda(), _multi_start_icp(), _run(), _nasal_rms()

### Community 50 - "test_local_spline.py"
Cohesion: 0.13
Nodes (22): bounded_tps_correction(), LinearPolyharmonic3D, sample(), scipy_field(), test_affine_reproduction_and_zero_field(), test_bad_chunk_sizes(), test_bad_evaluation_points(), test_chunking_empty_queries_and_detached_state() (+14 more)

### Community 51 - "Changelog & Marker Sets"
Cohesion: 0.13
Nodes (23): Extended 48 marker set (with Paper 32 and Legacy 27), Original / mirrored / donor face origin tracking, Fragment landmark proposals and per-site review, Stabilized local tangent normals for marker placement, Marker CSV v3, Placement atlas, Pogonion skin candidate correction (12284 -> 12261), Rangel-de Lazaro et al. (2026), Table 2 (+15 more)

### Community 52 - "Blender Record Capture Jobs"
Cohesion: 0.09
Nodes (10): GNM_OT_capture_bundle, GNM_OT_record_cancel, GNM_OT_record_export, GNM_OT_record_use_active, GNM_PT_record, GNMRecordSettings, poll_job(), _scene() (+2 more)

### Community 53 - "Postfit Evaluation"
Cohesion: 0.12
Nodes (16): evaluate(), load_asset(), pose_eyes(), PresentationAsset, rotation(), similarity_matrix(), asset(), call() (+8 more)

### Community 54 - "Record Job Runner"
Cohesion: 0.16
Nodes (16): _digest(), prepare_request(), read_result(), start_record(), test_bad_request_rejected_before_launch(), test_changed_result_not_displayed(), test_diagnostic_only_result_stays_diagnostic(), test_external_cli_uses_checkout_and_safe_unicode_paths() (+8 more)

### Community 55 - "mathutils"
Cohesion: 0.11
Nodes (6): run_depth_checks(), run_depth_undo_checks(), run_extended_reference_checks(), expect_cancel(), run_fragment_checks(), run_lambda_checks()

### Community 56 - "Workflow Readiness Registry"
Cohesion: 0.15
Nodes (20): correspondence_key(), _carries_values(), case_checks(), depth_entered(), donor_checks(), is_used(), Issue, marker_checks() (+12 more)

### Community 57 - "Monte Carlo Identity Uncertainty"
Cohesion: 0.09
Nodes (26): _fit_record(), monte_carlo_identity(), fit(), placement_config(), _truncated_depths(), test_placement_json_with_old_keys_is_keyed_by_new_ids(), run(), test_auto_lambda_is_refitted_in_every_sample() (+18 more)

### Community 58 - "A4.2 Explicit anatomical reference frame (REFERENCE_FRAME.md)"
Cohesion: 0.10
Nodes (17): EXTENDED_BONE_REFERENCES.md: A4.1 optional extended bone-reference catalogue, Add Extended Bone References (+12, 34 positions), Add Feature Bone References (A4.3: Prosthion, Pogonion, Gonion; 38 rows), Marker CSV v3 (MARKERS.md), craniometry metadata (extended bone references), Marker CSV reader and pipeline validation, Feature bone references (pr, pg, go_R, go_L), Legacy v1/v2 CSV (gnm_landmark_index,x,y,z) (+9 more)

### Community 59 - "_core_module"
Cohesion: 0.11
Nodes (16): _autodetect_paths(), _core_module(), _dense_rows(), _draw_live_section(), _ensure_cranio(), _gnm_live_on_load_post(), GNM_OT_export_csv, _live_dense_config() (+8 more)

### Community 60 - "_request_refit"
Cohesion: 0.09
Nodes (10): _build_dense_set(), GNM_OT_clear_gnm_override, GNM_OT_delete_marker, _on_dense_param_update(), _on_dense_toggle_update(), _on_fit_settings_update(), _on_prior_selection_update(), _refresh_dense_set() (+2 more)

### Community 61 - "compute"
Cohesion: 0.11
Nodes (28): definition_hash(), _classification(), compute(), empty_config(), main(), pose_matrix(), pose_parameters(), Mandibular pose sensitivity A4.6 (POSE_SENSITIVITY.md) (+20 more)

### Community 62 - "select_landmark_candidates.py"
Cohesion: 0.20
Nodes (3): test_reproduces_catalog_candidates(), main(), select_candidates()

### Community 63 - "Craniometry Tests"
Cohesion: 0.17
Nodes (19): control_protocol(), control_residuals(), case(), problem(), resolve(), test_catalog_missing_fragments_and_bone_vs_skin(), test_chords_are_rigid_frame_invariant_and_mm_are_explicit(), test_distance_anchor_limit() (+11 more)

### Community 64 - "make_legacy_scene.py"
Cohesion: 0.19
Nodes (9): _addon(), build_b1_scene(), build_reviewed_scene(), _location(), main(), _metric(), read_scene(), review_state() (+1 more)

### Community 65 - "GHID_RO.md: Romanian quick guide 5.1.0rc1 / addon 20.0.0"
Cohesion: 0.13
Nodes (27): CRANIOMETRY.md: Cranial measurements and reviewed skin-distance controls, CoRA public measurement protocol, Create a custom skin control (Cranio_<code> marker), Endpoint metadata error reporting (18.0.2), Eurion legacy-unvalidated 5 mm tissue depth, Place Bone Reference / Link Selected Marker, Madsen et al. (2018) Probabilistic Joint Face-Skull Modelling (CVPR), --measurement-weight / --craniometry CLI options (+19 more)

### Community 66 - "Addon Setup & Tissue Operators"
Cohesion: 0.06
Nodes (13): GNM_OT_adjust_marker_depths, GNM_OT_apply_tissue_table, GNM_OT_finalize_local, GNM_OT_icp_deform, GNM_OT_import_setup, GNM_OT_load_live_model, GNM_OT_mirror_reconstruct, GNM_OT_next_unplaced (+5 more)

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
Cohesion: 0.15
Nodes (11): empty_map(), _fields(), main(), _model(), _triangles(), validate_map(), validate_thresholds(), _documented() (+3 more)

### Community 73 - "_gnm_live_on_depsgraph"
Cohesion: 0.12
Nodes (10): _assert_prepared_current(), _bone_sources(), _export_registered_bones(), _fingerprint(), _gnm_live_on_depsgraph(), GNM_OT_prepare_skull, GNM_OT_recenter_on_plane, _ray_cast_skull() (+2 more)

### Community 74 - "Cranial Features & Pose Docs"
Cohesion: 0.13
Nodes (17): jaw_transverse_offset score, A4.3 protocol-defined cranial features, anb_angle (A-N-B), Conditional placement intervals (conditional_uncalibrated), Feature configuration contract (ten feature rows), cranio.features template / compute, Feature geometry kinds (distance, ratio, angle, signed_angle, ...), gnathic_ratio (Ba-Pr / Ba-N) (+9 more)

### Community 75 - "GNMBackend"
Cohesion: 0.13
Nodes (8): default_npz_path(), GNMBackend, main(), test_model_mirror_pairs(), case(), test_model_load_is_safe_and_units_explicit(), cli_case(), ensemble()

### Community 76 - "Addon Symmetry & Midsagittal"
Cohesion: 0.18
Nodes (7): _compute_asymmetry_rows(), _fit_midsagittal_plane(), GNM_OT_asymmetry_report, GNM_OT_session_report, GNM_OT_toggle_plane_preview, _pair_label(), _plane_markers()

### Community 77 - "Surface Normal Estimation"
Cohesion: 0.23
Nodes (14): _closest_points(), estimate_normal(), grid(), near(), test_broken_edge_warns_but_does_not_invent_missing_surface(), test_invalid_or_unsupported_inputs_fail_explicitly(), test_narrow_fragment_cannot_supply_a_stable_plane(), test_nearby_disconnected_fragments_are_not_averaged() (+6 more)

### Community 78 - "pipeline.py"
Cohesion: 0.06
Nodes (28): report_text(), check_landmark_consistency(), check_side_swap(), flag_outliers(), build_vertex_region_map(), View, bilateral_pairs(), _existing() (+20 more)

### Community 79 - "Placement Repeatability (Blender)"
Cohesion: 0.10
Nodes (23): _active(), _binding(), _check(), _context(), draw(), GNM_OT_repeat_export, GNM_OT_repeat_pick, GNM_OT_repeat_session (+15 more)

### Community 80 - "blender_catalog_checks.py"
Cohesion: 0.05
Nodes (51): read_values(), test_value_table_partial_edits_and_invalid_last_row(), _assert_review_current(), _bone_only_csv(), check_current_scene_skips_snapshots(), check_depth_writers(), check_entered_depth_clears_legacy_flag(), failing() (+43 more)

### Community 81 - "calibration.py"
Cohesion: 0.18
Nodes (13): coverage_metrics(), evaluate_calibration(), fit_multiplier(), _hash(), _independent_cases(), _keys(), _measurements(), protocol_hash() (+5 more)

### Community 82 - "Bone-Skin Coherence"
Cohesion: 0.26
Nodes (13): _classify(), measure(), _selection(), obj(), reviewed(), shell_files(), test_concentric_shells_and_repeatable_json(), test_invalid_ply_solid_declines_volume_score() (+5 more)

### Community 83 - "Official GNM Model SHA-256 Checksum"
Cohesion: 0.06
Nodes (24): Official GNM Model SHA-256 Checksum, TASK A3.4: Blender Anatomical-Rule Inspection Panel, Shared-Core Parity Check, TASK A4.1: Extended Bone References and Definition Review, 12-Position Bone-Reference Catalogue, Marker CSV v3 Format, Definition Review Invalidation, TASK A6.1: Paired Prior Audit (+16 more)

### Community 84 - "test_workflow_menu.py"
Cohesion: 0.09
Nodes (33): evaluate(), require_ready(), placed_row(), unplaced_row(), _reviewed(), _row(), test_old_and_new_spelling_give_identical_targets(), test_reviewed_map_with_old_keys_resolves_to_new_ids() (+25 more)

### Community 85 - "blender_catalog_migration.py"
Cohesion: 0.08
Nodes (23): _DryRun, ensure_current(), _guide(), _Journal, _loads(), mark_current(), migrate_scene(), rename() (+15 more)

### Community 87 - "blender_surface_origin.py"
Cohesion: 0.17
Nodes (11): _decode(), donor(), GNM_OT_surface_origin, metadata(), tag(), terms(), apply_sd(), digest() (+3 more)

### Community 88 - "Profile Error Tests"
Cohesion: 0.21
Nodes (18): export_obj(), paired_points(), anchor(), edit(), fixture(), metric(), test_copied_fit_never_scores_zero_error(), test_degenerate_reference_anchor() (+10 more)

### Community 89 - "V21 Workflow Docs (RO)"
Cohesion: 0.17
Nodes (17): Add missing counterpart markers (21.0.10), Fit skin to marker tips (manual donor default), Independent donor distance control (bone chord + signed adjustment), FLUX_V21_RO.md: Eight-step GNM add-on workflow guide (Romanian, 21.0.10), Constraint modes: Full 3D / Normal only / Minimum along normal, Distance constraints without tissue markers, Eight-step workflow (Case, Skull, Donor, Markers, Values, Review, Result, Export), GNM Exports step-8 output folder (TXT, 3 PNG, CSV, reviewed package) (+9 more)

### Community 90 - "Presentation & Baseline Docs"
Cohesion: 0.11
Nodes (13): benchmark_numpy_spline.json local spline benchmark, Replaying an offline fit baseline (OFFLINE_BASELINE.md), Baseline snapshot 5.0.0rc10, environment.json numerical environment record, Baseline record mode (--record), Regression suite (examples/regression/suite.json), Hierarchical linear blend skinning for eye rotation, GNM Head v3 asset (17,821 vertices, 35,324 triangles) (+5 more)

### Community 91 - "_place_marker_at"
Cohesion: 0.16
Nodes (7): GNM_OT_marker_normal, GNM_OT_place_marker, _is_mm_scene(), _marker_fit_changed(), _place_marker_at(), _record_marker_surface(), _refresh_marker_objects()

### Community 92 - "Blender Performance Checks"
Cohesion: 0.07
Nodes (5): run_icp_score_check(), run_map_checks(), run_source_checks(), HeadlessLayout, run_performance_checks()

### Community 93 - "Blender Rule & Frame Checks"
Cohesion: 0.11
Nodes (3): run_reference_frame_checks(), Layout, run_rule_checks()

### Community 94 - "Placement Atlas Rendering"
Cohesion: 0.14
Nodes (13): active_label(), clear(), draw(), GNM_OT_atlas_refresh, _key(), _reference(), reference_object(), register() (+5 more)

### Community 95 - "Marker Depth Adjustment"
Cohesion: 0.20
Nodes (7): adjusted_depth(), apply_adjustment(), audit_for(), _apply_changes(), history(), test_invalid_depth_change_is_rejected(), test_manual_percentage()

### Community 96 - "conftest.py"
Cohesion: 0.22
Nodes (6): marker_file(), model_file(), raw_v3_writer(), ready_state(), ready_state_data(), user_tissue_table()

### Community 97 - "Marker Protocol & Atlas Docs"
Cohesion: 0.14
Nodes (17): Add Missing Markers operator, PDF-based marker protocol (PDF_PROTOCOL.md), Apply Table 2 Tissue Depths operator, Dense surface constraint regional offsets, Gerasimov nasal diagnostic (experimental), GNM skin vertex candidate map for added sites, Marker sets: Extended 48, Paper 32, Legacy 27, Rangel-de Lazaro et al. (2026) A face from the pre-Columbian Caribbean, Virtual Archaeology Review 17(34) (+9 more)

### Community 98 - "Saved-Fit Export Docs"
Cohesion: 0.12
Nodes (23): GUIDED_SCENARIOS.md: Guided marker scenarios (B3), cranio/data/scenarios.json (weights labelled calibrate), Case rules JSON (exclude, weights, required_policy_ids), Guided skull scenario (Preview / Apply Marker Rules), Scenario profiles: Complete, Partial/mixed, Mandible absent, Deformed, A7.3.1 Gated Labelled Saved-fit Mesh Export, Export Labelled Saved-fit Mesh (Blender), Check Override Reason (--allow-blocked / --check-override) (+15 more)

### Community 99 - "Tissue SD & Error Tasks"
Cohesion: 0.27
Nodes (8): A1.4 Optional Tissue SD Weighting (Task Report), Inverse-SD-square Depth Weighting (--depth-weighting sd), Tissue Migration Regression Replay (seed 1902), A1.5 Selected-marker Tissue Measurement Directions (Task Report), Atomic Tissue Application Planner with Rollback, Reviewed Tissue Direction Manifest, A1.6 Tissue Estimator and Posture Metadata (Task Report), Supplied Tissue Estimator Audit (shorth / 75-shormax)

### Community 100 - "test_rule_contracts.py"
Cohesion: 0.12
Nodes (19): predict(), _predict(), readiness(), _rows(), empty_registry(), load_registry(), RuleRegistry, main() (+11 more)

### Community 101 - "dental_consistency.py"
Cohesion: 0.21
Nodes (10): _asset(), compare(), main(), _metric(), _obj(), result_text(), run(), _save() (+2 more)

### Community 102 - "Marker Normals Docs"
Cohesion: 0.15
Nodes (11): Stabilized local normal (3 mm initial radius), Perpendicular marker placement (MARKER_NORMALS.md), Face normal placement mode, Flip normals source flag, gnm_normal_record bone object property, Local radius (mm) parameter, PCL normal-estimation documentation, Preview Normal operator (+3 more)

### Community 103 - "B1.2 shared local-correction preparation (plan.apply / plan.record)"
Cohesion: 0.17
Nodes (12): LOCAL_CORRECTION_PREPARATION.md: B1.2 shared preparation of local correction, Bounded local correction solver (tanh cap, protected damping; SciPy/NumPy backends), Integer face-cap truncation fix, marker_metadata.local_correction_preparation report record, B1.2 shared local-correction preparation (plan.apply / plan.record), B1.1 NumPy local-correction backend (NUMPY_LOCAL_SPLINE.md), B1 reversible Blender Finalize operator (pending), SciPy RBFInterpolator default backend (+4 more)

### Community 104 - "A2.4 Operator-supplied empirical error-limit calibration"
Cohesion: 0.10
Nodes (26): Manual placement repeatability B2.4 (PLACEMENT_REPEATABILITY.md), A2 marker ensemble sensitivity scenario (cranio.uncertainty --repeatability), A/B manual placement repeatability study, Pick Selected Bone Site operator, placement_error.json repeat placement report, Validare CT pe subiect (cazurile 03260 si 03266), A2.4 Operator-supplied empirical error-limit calibration, Calibration manifest (schema_version, protocol, cases) (+18 more)

### Community 105 - "Directional Thickness Tests"
Cohesion: 0.33
Nodes (14): fixture(), metric(), point(), site(), test_changed_mesh_refuses_review(), test_grazing_skin_and_unrelated_vertical_patch(), test_malformed_review_fails_without_metric(), test_rotated_translated_pair_in_stl_frame() (+6 more)

### Community 106 - "Bone Reference Registry Docs"
Cohesion: 0.15
Nodes (17): Change Log, Correspondence review bound to label, vertex and donor checksum, Fit skin to marker tips (manual donor 3D tip interpolation), Step 8 shared export folder (GNM Exports), Manual donor solver revision 2, Measured length constraints between selected donor vertices, Per-region inferred patches for mixed-side fragments, Shared acquisition frame (+9 more)

### Community 107 - "articulation.py"
Cohesion: 0.11
Nodes (11): closed_manifold(), point_distances(), rigid_delta(), _inside(), TASK A4.5: Explicit Mandibular Articulation, Explicit Mandibular Articulation, Stale Placement/Pose/Geometry Signatures, test_invalid_transform() (+3 more)

### Community 108 - "Blender Rule Panel"
Cohesion: 0.09
Nodes (8): draw_cached(), GNM_OT_rule_checks, GNM_PT_rule_checks, GNMRuleSettings, _lines(), _protected_inputs(), _snapshot(), export_heatmap_ply()

### Community 109 - "Bone Coverage Tests"
Cohesion: 0.32
Nodes (13): main(), case(), coverage(), mesh(), test_clip_both_ends_of_slanted_triangle_and_reverse_normal(), test_inclusive_normal_segment_in_rotated_frame(), test_invalid_selected_facets_are_not_assessed(), test_missing_review_has_no_area_score() (+5 more)

### Community 110 - "TASKS.md Analysis and Revised Plan (V19 Review)"
Cohesion: 0.09
Nodes (29): IMPLEMENTATION_PROGRESS.md: V19 implementation progress, A1.1 Versioned tissue-table exchange, A1.2 Preserve defaults as versioned tissue data (legacy_hardcoded.json, var2026_table2.json), A1.3 Explicit selected-marker scenarios and table comparison, Atomic marker export and source attribution, Synthetic replay benchmarks (TISSUE_MIGRATION / TISSUE_SELECTION), Native-topology Measurements and Rule Comparison (A3.3), compare_prediction Residual API (+21 more)

### Community 111 - "os"
Cohesion: 0.16
Nodes (5): main(), main(), run_preparation_checks(), run_spline_checks(), guarded()

### Community 112 - "5. Decizii"
Cohesion: 0.18
Nodes (10): _add_marker(), _encode_index(), GNM_OT_init_markers, 5.1 Conținutul catalogului [autor], 5.3 Ce se elimină, 5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”], 5.5 Vârfurile GNM pentru pozițiile noi [autor: „stabilește tu punctele”], 5.6 Compatibilitate și migrare [propunere] (+2 more)

### Community 113 - "A2 Uncertainty Tasks"
Cohesion: 0.17
Nodes (16): A2.1 Seeded Marker-error Propagation (Task Report), Seeded Monte Carlo Marker-error Ensemble, Paired Prior Scenarios, Uncertainty Benchmark (200 draws, synthetic 0.2 mm SD), A2.2 Ensemble Mean, SD Fields and Representative Samples (Task Report), Ensemble Mean OBJ and Coordinate-SD PLY Export, Representative Sample Selection (beta centroid / farthest-point), Staged Export Publication with Hash Rechecks (+8 more)

### Community 114 - "Regression Suite Manifest"
Cohesion: 0.13
Nodes (14): cases, protocol, alignment_protocol, error_definition, fit_settings_sha256, model_sha256, pooling, prediction_kind (+6 more)

### Community 115 - "blender_scenarios.py"
Cohesion: 0.26
Nodes (8): active(), _decode(), _draft(), draw(), GNM_OT_guided_case, _invalidate(), metadata(), register()

### Community 116 - "Addon Dual Viewports"
Cohesion: 0.19
Nodes (5): _gnm_live_objects(), GNM_OT_setup_dual_viewports, GNM_OT_toggle_skull_overlay, _sync_gnm_to_right_local_view(), _view3d_areas_sorted()

### Community 117 - "blender_features.py"
Cohesion: 0.15
Nodes (3): GNM_OT_features, GNM_PT_features, GNMFeatureSettings

### Community 118 - "Offline Pipeline Docs"
Cohesion: 0.16
Nodes (13): Dense facial offsets and scalp depth, Paired CT evaluation protocol, Verification at audited revision af97f88, Headless Blender smoke gate (tools/blender_smoke.py), Dense skull constraints (experimental), Offline baseline runner, Offline fitting pipeline (gnm_reconstruct.py), Pipeline outputs (face.obj, face_statistical.obj, face_heatmap.ply, face_statistici.txt) (+5 more)

### Community 119 - "test_anomaly.py"
Cohesion: 0.24
Nodes (13): _geometry(), screen(), template(), inputs(), rule(), test_analytic_distortions_pose_rotation_partial_and_stale(), scores(), test_degenerate_and_unconfigured_are_not_negative_results() (+5 more)

### Community 120 - "Anomaly & Check Policy Docs"
Cohesion: 0.22
Nodes (10): absent_reviewed_sites score, Anomaly policy (--anomaly-policy: flag / reduce / exclude), anterior_mandible_chord score, axis_obliquity score, C1 descriptive bone screens, dentition_observation case metadata, vault_breadth_length score, vault_side_difference score (+2 more)

### Community 121 - "blender_finalize.py"
Cohesion: 0.29
Nodes (5): create(), _markers(), read_reviewed_map(), reviewed_vertices(), test_reviewed_map_identity_and_duplicates()

### Community 122 - "Blender Articulation Checks"
Cohesion: 0.25
Nodes (3): error(), run_articulation_checks(), run_articulation_undo()

### Community 123 - "FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda"
Cohesion: 0.15
Nodes (16): Export Measurements JSON, Marker CSV v3, Craniometry schema 1 / CSV v3 extended-reference compatibility, FRAGMENT_RESTORATION.md: Mixed fragments, duplicate audit and adaptive lambda, Audit Landmark Duplicates (GNM_Landmark_Audit), Caple (2018) Elliptical Fourier analysis of lateral skull profiles (thesis), Digitally repaired marker provenance, Global half-skull mirroring (replaced) (+8 more)

### Community 124 - "blender_restoration.py"
Cohesion: 0.36
Nodes (3): build_patch(), check_source(), protected_surface()

### Community 125 - "record_job.py"
Cohesion: 0.13
Nodes (20): start(), clean_environment(), executable_path(), inspect_python(), launch_error(), process_options(), start_pipeline(), start_consistency() (+12 more)

### Community 126 - "finite_array"
Cohesion: 0.14
Nodes (13): attach_snapshot(), _angle(), camera_basis(), geometry_frame(), input_signature(), _unit(), donor_half(), fit_reference_plane() (+5 more)

### Community 127 - "Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md)"
Cohesion: 0.13
Nodes (11): default_folder(), error_message(), export_file(), export_folder(), image_stem(), _path(), publish_captures(), Planul de rescriere si optimizare a add-onului GNM v21 (PLAN_RESCRIERE_V21.md) (+3 more)

### Community 128 - "blender_mapping.py"
Cohesion: 0.32
Nodes (4): pick_in_view(), pick_vertex(), reset(), topology()

### Community 129 - "test_evaluation.py"
Cohesion: 0.32
Nodes (5): _heat_color(), load_skull_samples(), test_heatmap_maximum_is_red(), test_holdout_does_not_leak_excluded_target(), test_skull_sampling_is_reproducible()

### Community 131 - "Fragment Proposals Docs"
Cohesion: 0.38
Nodes (7): FRAGMENT_PROPOSALS.md: Propose bone landmarks on one observed fragment (B2.2-B2.3), ATLAS_PATCH / ATLAS_REVIEWED vertex groups, Fragment landmark proposals (Propose Landmarks Review Only), Independent manual placement comparison (median error, availability), proposal_reviews_at_placement CSV metadata, Proposal review queue (Confirm / Confirm Adjusted Cursor / Reject), GNM Landmark Proposals.json snapshot

### Community 132 - "tps.py"
Cohesion: 0.11
Nodes (10): PreparedCorrection, _kernel(), B1.1 NumPy polyharmonic solver and shared bounded correction (task record), Keyword-only spline backend selector (SciPy default), BLENDER_NUMPY_SPLINE_PARITY_PASS check, NumPy vs SciPy spline benchmark (700 centres, 17,821 vertices), B1.2 Shared local-correction preparation (task record), BLENDER_LOCAL_PREPARATION_PASS check (+2 more)

### Community 133 - "NotConfigured"
Cohesion: 0.09
Nodes (12): NotConfigured, predict(), predict(), predict(), predict(), TASK A3.2: Rule Contracts and Unavailable-Rule Infrastructure, Needs-Verification Bibliographic Leads, Pending Numerical A3.2 Formulas (+4 more)

### Community 134 - "Dental Consistency Docs"
Cohesion: 0.23
Nodes (14): DENTAL_CONSISTENCY.md: C2 observed teeth vs the neutral fitted dentition, Approximation Record (saved fit) panel, C2 observed vs fitted dentition comparison, Dental sites JSON template (12 anterior tooth sites), model_minus_observed_mm (G - O) tooth discrepancy, Read Selected Preserved Tooth Point, Reviewed tooth correspondence (reviewer, definition, tooth_vertex, lip_vertex), Dental site states (observed/absent/reconstructed/unknown) (+6 more)

### Community 135 - "Validation and release gates"
Cohesion: 0.13
Nodes (14): Performance fix 18.0.1 (cheap marker count, 0.35 s idle refit), Single settled refit per depth batch (Live), Blender preview performance 18.0.1 (PERFORMANCE.md), Blender preview benchmark (tools/blender_benchmark.py), Bone-only change refit suppression, performance_v18.json measurements, V18 Windows preview slowdown, Validation and release gates (+6 more)

### Community 136 - "Addon Standardized Captures"
Cohesion: 0.29
Nodes (3): _estimate_facial_axes(), GNM_OT_capturi_standardizate, _render_documentation_still()

### Community 137 - "_export_markers"
Cohesion: 0.10
Nodes (16): _add_live_handler(), _apply_result(), _bind_case(), _build_snapshot(), _case_token(), _export_markers(), GNM_OT_run_offline, _live_timer_tick() (+8 more)

### Community 139 - "gnm_backend.py"
Cohesion: 0.09
Nodes (4): FaceModelBackend, FaceModelData, build_index_to_label(), encode_index()

### Community 141 - "measurement_fit.py"
Cohesion: 0.24
Nodes (7): differences(), linear_rows(), prepare(), robust_weights(), update_scale(), pose(), test_distance_jacobian_matches_finite_differences_at_nonunit_scale()

### Community 142 - "propose"
Cohesion: 0.18
Nodes (8): held_out_errors(), _project(), propose(), apply(), assess(), test_invalid_anchors(), test_missing_support_and_config_limits(), test_registered_nonlinear_fixture_and_held_out_error()

### Community 143 - "5. Decizii"
Cohesion: 0.09
Nodes (26): _included_fit_markers(), rename(), canonical_label(), Catalog unic de markeri — plan de implementare, Constrângeri globale, Task 0: Mediu de test și punct de revenire, Task 10: Documentație, versiune și verificarea finală, Task 1: Catalogul de date și încărcătorul lui (+18 more)

### Community 144 - "test_catalog.py"
Cohesion: 0.13
Nodes (8): _norm(), _raw(), test_author_table_definitions_verbatim(), test_canonicalize_keys_rejects_old_and_new_together(), test_depth_needs_confirmation(), test_load_rejects_duplicate_id_and_asymmetric_mirror(), test_load_rejects_invalid_rows(), _write()

### Community 145 - "LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check"
Cohesion: 0.22
Nodes (14): IDENTITY_SUBSPACE.md: Identity fitting with all components or head only, GNM identity component groups (head 0-169, eyes 170-172, teeth 173-252), HEAD_IDENTITY_BENCHMARK.json synthetic comparison, Head-only identity subspace (--identity-subspace all|head), Opt-in head-only identity fitting task, google/GNM upstream repository, Official GNM v3 model gnm_head.npz (17,821 vertices, 253 identity dims, SHA-256 e3710378...), LINEAR_UNCERTAINTY.md: A2.3 conditional linear covariance cross-check (+6 more)

### Community 146 - "catalog.py"
Cohesion: 0.27
Nodes (5): depth_needs_confirmation(), Landmark, load_catalog(), _row(), _unique_object()

### Community 149 - "blender_workflow_checks.py"
Cohesion: 0.19
Nodes (7): offline(), blocked(), check_case_geometry(), check_marker_guidance(), operator(), check_viewport_status(), run()

### Community 150 - "gnm_reconstruct.py"
Cohesion: 0.11
Nodes (23): main(), Offline outputs (statistical OBJ, final OBJ, heatmap PLY, stats TXT, report JSON), --strict traceability mode, main(), parse_args(), test_cli_defaults_to_all_and_accepts_head(), _legacy_csv(), _rows() (+15 more)

### Community 151 - "Compare Neutral / Selected Prior Blender operator"
Cohesion: 0.24
Nodes (8): Run Offline Fit and Import, Experimental identity-prior comparison A6 (PRIOR_COMPARISON.md), GNM_Audit_<run>_prior / _neutral imported objects, Compare Neutral / Selected Prior Blender operator, Prior comparison bundle (<PREFIX>_prior_compare/), diagnostic_only_nonconverged status, Experimental identity prior (--prior), --prior-compare paired fit

### Community 152 - "test_geometry_fit.py"
Cohesion: 0.19
Nodes (12): _symmetry_rows(), weighted_umeyama(), test_weighted_rank_accepts_planarity_but_rejects_effective_collinearity(), test_degenerate_alignment_fails(), test_fit_reproduces_mean_under_rigid_transform(), test_invalid_weight_fails(), test_local_correction_caps_and_protected_regions(), test_local_correction_rejects_bad_inputs() (+4 more)

### Community 158 - "blender_sensitivity.py"
Cohesion: 0.13
Nodes (4): GNM_OT_sensitivity, GNM_PT_sensitivity, GNMSensitivitySettings, Reviewed Articulation Gate

### Community 160 - "blender_acquisition.py"
Cohesion: 0.43
Nodes (5): flatten(), frame_before_import(), import_bones(), read_matrix(), source_frame()

### Community 161 - "blender_placement.py"
Cohesion: 0.13
Nodes (15): invalidate(), receipt(), vector3(), bindings(), invalidate(), placement_issue(), reset(), translate_receipts() (+7 more)

### Community 164 - "digest"
Cohesion: 0.53
Nodes (5): _review_state(), diagnostic_checks(), digest(), input_digest(), test_steps_and_versioned_acknowledgement()

### Community 166 - "test_depth_weighting.py"
Cohesion: 0.12
Nodes (14): marker_weights(), multiply_weights(), precision_factors(), region_factors(), expected_tps(), test_bad_effective_weight_is_not_silently_dropped(), test_cli_sd_preserves_case_targets_and_tps_confidence(), test_formula_fallback_and_source_audit() (+6 more)

## Knowledge Gaps
- **104 isolated node(s):** `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check`, `PCL normal-estimation documentation`, `B1 reversible Blender Finalize operator (pending)` (+99 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1239 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_performance_checks()` connect `Blender Performance Checks` to `blender_smoke.py`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **What connects `gnm-craniofacial`, `Flip normals source flag`, `Source binding and placement hash check` to the rest of the system?**
  _104 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `atomic_text` be split into smaller, more focused modules?**
  _Cohesion score 0.05573770491803279 - nodes in this community are weakly interconnected._
- **Why does `read_marker_csv()` connect `read_marker_csv` to `atomic_text`, `Pipeline Integration Tests`, `numpy`, `load_table`, `sha256_file`, `fit_identity`, `Age & Tissue Context`, `test_tissue_directions.py`, `5. Decizii`, `blender_workflow_checks.py`, `gnm_reconstruct.py`, `Blender Workflow Preview`, `Linear Uncertainty (A2.3)`, `io_csv.py`, `Workflow UI Panels`, `json`, `test_depth_weighting.py`, `craniometry.py`, `optimize.py`, `Tissue Table Validation`, `Workflow Readiness Registry`, `Monte Carlo Identity Uncertainty`, `Craniometry Tests`, `pipeline.py`, `blender_catalog_checks.py`, `test_workflow_menu.py`, `blender_surface_origin.py`, `finite_array`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `Pipeline Integration Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.05750658472344162 - nodes in this community are weakly interconnected._
- **Why does `run_comparison()` connect `atomic_text` to `Pipeline Integration Tests`, `json`, `load_table`, `numpy`, `sha256_file`, `test_depth_weighting.py`, `Age & Tissue Context`, `test_tissue_directions.py`, `GNMBackend`, `pipeline.py`, `read_marker_csv`, `io_csv.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.11711711711711711 - nodes in this community are weakly interconnected._