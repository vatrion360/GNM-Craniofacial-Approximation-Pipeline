# 5.2.0a12 / add-on 21.1.0

One landmark catalog replaces the parallel marker tables. `cranio/data/landmarks.json` holds 80 markers: the 48 existing positions, renamed to scientific names with `_Right` / `_Left` (midline points have no suffix), and 32 new positions from the author's craniometric table (Asterion, Auriculare, Basion, Bregma, Coronale, Frontomalare Anterior / Orbitale / Temporale, Frontotemporale, Incision, Inion, Lambda, Mastoidale, Maxillofrontale, Opisthion, Opisthocranion, Porion, Subspinale, Zygomaxillare, Zygoorbitale). Condylion is a bone reference without a GNM vertex and keeps `co_R` / `co_L`. The 32 new vertices are candidates that **need anatomical review**, in particular Basion and Opisthion (on the nape), Auriculare (pretragal), Porion (on the concha), the near pairs, Ectoconchion / Dacryon on the eye corners, Prosthion / Infradentale in the protected lip groups and the -8.2 degree template tilt. See [MARKERS](docs/MARKERS.md).

No tissue depth is built in any more: the value of every marker is entered by the user. A marker is used (enters the fit, the minimum counts and the guided-flow checks) when it is placed, has a depth and is included; a placed marker without a depth is informative only. Old labels are read through aliases at every boundary (CSV v1/v2/v3, case metadata, tissue tables, direction manifests, reviewed maps, placement files); export writes catalog IDs only. Depths that older versions filled in automatically (`legacy-unvalidated`, or the Table 2 source string) are shown as "old, unconfirmed", stay out of the fit and are confirmed one by one or with **Confirm all legacy values**; editing a value confirms it.

Blender: one marker set; the depth must be entered. A scene saved by an older add-on is migrated once on open (journaled, rolled back on failure, stamped `gnm_landmark_catalog`): labels, objects and the scene keys that refer to them are renamed, review digests are preserved, nothing is deleted. Proposal snapshots and pending articulation previews made before the migration must be regenerated. New operator **Import marker bone points (CSV v3)**. CSV v3 keeps its columns and gains the metadata keys `unused_bones_mm` (bone points of placed markers without a depth, exported with `placed=0`), `legacy_depths` and `confirmed_legacy_depths`.

**Removed:** the marker sets Paper 32 and Legacy 27 and their selector; **Apply Table 2 Tissue Depths**; the bundled tissue tables `legacy_hardcoded.json` and `var2026_table2.json` (tables are now always your own files, and a bare ID is rejected); `landmark_vertex_map.json` and `build_landmark_map.py`; `tools/verify_tissue_migration.py`. The dense-region and scalp offsets (`brow_median` 5.0, `punte_nazala` 3.0, `zigomatic` 8.5, `infraorbital` 7.0, `barbie` 10.0, `scalp` 5.0 mm) moved unchanged to `cranio/data/dense_regions.json`.

Changes from the final review of this release:

- A depth with no source (`''` or `unspecified`, spaces and case ignored) is never entered automatically, neither when an old scene opens nor on **Import marker bone points (CSV v3)**. Above 0 mm it is shown as an old, unconfirmed value; at 0.0 mm (the placeholder that older craniometry copies wrote) the marker is placed without a depth. Values and sources are kept.
- The offline CLI applies the same rule: a placed CSV row with an automatic legacy source, or with no source and a depth above 0, is fitted only if `confirmed_legacy_depths` lists it or with the new option `--accept-legacy-depths` (`PipelineConfig.accept_legacy_depths`). Otherwise it is skipped as `unconfirmed legacy depth` and reported; if too few markers remain, the error names the option. `--strict` now rejects these rows, the Table 2 source included. The option is recorded in the run report only when used.
- The offline CLI also skips a placed row with no source and an explicit 0.0 mm, the placeholder older craniometry copies wrote, as `depth not entered (0.0 mm placeholder)` unless it is confirmed or `--accept-legacy-depths` is given. Rows without a depth column are fitted as before.
- The standalone analyses `cranio.evaluation`, `cranio.uncertainty` and `cranio.linear_uncertainty` now apply the same rule through one shared check and accept `--accept-legacy-depths`; skipped rows and warnings appear in their output.
- Exports list in `confirmed_legacy_depths` every entered depth whose source is automatic or missing, so a typed depth without a source survives re-import and the offline fit.
- Exports no longer write `tissue_reference`: it named Table 2 although no Table 2 depth is applied.
- The landmark audit message and [Fragment restoration](docs/FRAGMENT_RESTORATION.md) state the 80-marker result: two pairs within 2 mm (Nasospinale / Acanthion 1.50 mm, Midphiltrum / Subspinale 1.97 mm).
- Opening a current scene with nothing to rename no longer re-verifies its placements.
- Entering a depth clears the old-default mark, so removing that depth later no longer shows the user's value as an old, unconfirmed one; a failed depth edit restores the mark.
- The session report shows an unconfirmed value with its number ("legacy value, unconfirmed: X mm") instead of "not entered".
- A failed scene migration restores every other entry even when one cannot be restored, and raises its original error, noting the failed entries.

Tools: `tools/select_landmark_candidates.py` reproduces the 32 new vertices; `tools/make_legacy_scene.py` (run with the pre-catalog add-on) and `tools/blender_legacy_scene_checks.py` verify the migration on a scene saved by that add-on; `tools/blender_catalog_checks.py` checks the catalog in Blender. The numerical regression suite is unchanged against a local baseline; the checked-in Linux snapshot `baseline/5.0.0rc10` already differs at about 1e-13 on Windows before any change ([offline baseline](docs/OFFLINE_BASELINE.md)). Version references: package 5.2.0a12, add-on 21.1.0.

# 5.2.0a11 / add-on 21.0.10

The manual donor now interpolates full 3D marker tips by default. Normal-only, unilateral and protected sites retain their respective constraints. Switch off **Fit skin to marker tips** for the previous weighted fit. Step 2 accepts marker anchor gaps strictly below 1 mm on the same source, copies both Dacryon sites and can recover missing counterparts in existing scenes. Measured bone chords can also constrain the statistical fit through explicitly chosen donor vertices.

# 5.2.0a10 / add-on 21.0.9

Step 8 has a shared export folder for session reports, images, CSV files, reviewed ZIPs and saved-fit jobs. The default is `GNM Exports` under the user's home folder. The session report can be saved as UTF-8 text. Capture names support Windows filenames and exports report denied destinations.

# 5.2.0a9 / add-on 21.0.8

Step 2 accepts named case points and fits measured lengths between two selected donor vertices. Known bone equivalents populate step 4 on placement. Step 7 reports fitted lengths and residuals. CSV v3 carries the observations into the offline manual fit.

# 5.2.0a8 / add-on 21.0.7

Steps 4–6 explain landmark types, target directions, uncertainty and fitting constraints in English and Romanian. Step 6 shows the signed normal offset and tangential length of the selected skin target relative to its bone point and reviewed surface normal.

# 5.2.0a7 / add-on 21.0.6

The marker list and viewport colours use the current placement, review and manual values. Changes to the evaluated bone also update marker colours when the live preview is off. Restoring verified geometry allows the preview to reappear.

# 5.2.0a6 / add-on 21.0.5

Step 3 binds each correspondence review to its label, vertex and donor checksum. Picking uses the hit triangle on the evaluated donor. The guided export uses the map loaded with the case. Reload the model to apply edits from the external map. Older Blender cases require confirmation of the correspondences and fresh diagnostics.

# 5.2.0a5 / add-on 21.0.4

Step 7 checks contacts between nonadjacent exterior skin triangles on the aligned donor and the result. New pairs carry GNM face indices into the review and CSV. Partial coverage and new contacts require a documented review. Open an existing scene and run diagnostics again before exporting a reviewed case.

# 5.2.0a4 / add-on 21.0.3

Step 4 checks manual placements against evaluated source surfaces. Review, diagnosis and export verify current geometry. Case recentering carries matching observations through a verified translation. Archived CSV replay remains compatible.

# 5.2.0a3 / add-on 21.0.2

Step 7 reports local bone-clearance scope. Manual checks use exterior skin and separate reviewed from unreviewed nearest bone sources. Statistical full QC reports incomplete checks when bone samples are absent. Offline Blender imports now display QC and convergence with marker RMSE.

# 5.2.0a2 / add-on 21.0.1

Manual donor solver revision 2 uses normal and tangential tolerances for the global pose. Protected targets outside the configured tolerance block reviewed export. Previously reviewed CSV files without a revision replay using revision 1. Saved scenes require fresh diagnostics.

# 5.2.0a1 / add-on 21.0.0

Shared acquisition frame for fragment imports, multi-source recentering and specialist tools in the eight workflow steps.

# 5.1.0rc1 / add-on 20.0.0

Release candidate for T-FINAL. See [release scope and acceptance](docs/T_FINAL.md).

- Expose optional tissue SD weighting when launching an offline fit from Blender. Each weighted run archives its reference table. Blender shows how many retained markers have an SD after an ordinary fit.

- Compare homologous cutaneous profile sites on a fitted face and a withheld registered reference. Report 3D and sagittal-plane errors in mm, eligible-site counts and omissions.

- Add regional tissue thickness to the offline coherence report. Reviewed bone sites and signed directions give individual distances, skin endpoints and regional summaries in mm.

- Measure the area of reviewed external bone without skin coverage along outward normals, using a case-specific search distance and explicit bone and skin facet selections.

- Add an optional offline mesh-coherence command to count eligible facial vertices inside a reviewed closed bone volume, with explicit boundary and incomplete results.

- Add a source-checkout runner to record and replay offline fits against compact regression snapshots, with two synthetic cases.

- Fix saving a reviewed mandibular pose when Blender’s NumPy returns a float32 dental boundary tolerance. The review JSON now stores the computed value as a number.

- Add a manual study ledger for paired CT evaluation and historical inventory. Freeze case meshes, import reviewed surface fields or anatomical point pairs, and report subject-weighted summaries with failures and study arms kept distinct. Does not run CT registration, fit a mesh or change defaults.

- Add an optional saved-fit dental comparison in Blender and the CLI. Compare reviewed incisor/canine positions on observed dentition with the two saved GNM meshes; optionally measure a tooth-to-fitted-lip chord difference. No new tooth fit, thresholds or default behavior.

- Add optional C1 bone geometry and reviewed dentition screens in offline fits. The case policy and per-marker actions are recorded; missing evidence stays unassessed. No bundled anatomical bounds, diagnoses or default fit changes.

- Track markers on original, mirrored and external donor faces in Blender, v3 CSV and derived records. Optional case-specific factors adjust fit weights and placement uncertainty; unset factors do not supply missing evidence. Existing untagged workflows are unchanged.

- Add four optional guided skull scenarios in Blender. Preview marker exclusions and case-specific weights, share them with the v3 CSV, and enforce required checks in the existing A5 scientific bundle. No new calibrated weights or default fit changes.

- Add independent A/B manual bone picks in Blender and a same-case repeat-distance report. A2 can explicitly consume the paired evidence with a justified isotropic sensitivity model. No fit or uncertainty defaults changed.

- Add per-site review of fragment proposals in Blender. Confirm or adjust a site on the observed patch using the normal manual placement path, or reject it without placement. Keep optional placement receipts in v3 CSV metadata; no new defaults.

- Add optional, patch-specific bone landmark proposals and a held-out comparison command. Results are snapshots for manual review; nothing changes in marker placement, fitting or exports by default.

- Add an opt-in placement atlas to the Blender marker list: sourced definitions where available and optional reviewed reference-skull views. No change to fitting, placement or export defaults.

- Add **Finalize Local Fit (New Mesh)** in Blender: fresh marker-constrained fit, optional prepared bone constraints, bounded NumPy correction, independent neutral mesh, provenance, basic stored-mesh QC and Undo. No live or offline default changes.

- Share local-correction centre selection, confidence-scaled vectors, caps and protection through a NumPy-only preparation API used by the opt-in offline stage. Record selected/rejected rows and preserve frozen statistical inputs for repeatable application. Keep SciPy/default behavior; fix fractional scalp-cap truncation for Python callers supplying an integer face cap. Add legacy-output, malformed-input and installed-Blender regressions. Finalize scene/UI integration remains pending.

- Add an opt-in NumPy local spline backend matching the existing 3-D `-r` kernel, affine tail and zero smoothing. Share cap/damping arithmetic with the unchanged default SciPy path; reject unresolved numerical systems without fallback. Add parity/degeneracy tests, an official-mesh benchmark and installed-Blender oracle comparison. This is the numerical foundation for B1, not a Finalize operator or a default change.

- Add opt-in saved-fit consistency diagnostics in CLI and Blender: recorded QC/contact summaries, sampled local-clearance statistics and new minimum triangle angles on serialized statistical/final meshes. Keep missing anatomical checks unassessed, preserve legacy tolerances, verify source/output hashes, and retain the original meshes and export gates.

- Add explicit reviewed saved-fit captures: frontal, three-quarter and right-profile orthographic PNGs with metric bars, mode/override labels and a hashed manifest. Use an isolated CPU Blender process, preserve the working scene and saved bundle, refuse stale/missing references. No fit/default changes or final-mesh uncertainty claim.

- Add explicit saved-fit scientific/illustrative mesh bundles, neutral gray materials and hashed decisions. Scientific mode enforces A5 checks or records a visible override; held exports contain diagnostics but no face OBJ. Blender uses the existing external-process lifecycle. No fit/default changes; current textured scenes, standardized captures and final-mesh uncertainty remain outside this increment.

- A5.1: add opt-in sourced policy criteria for bone chords, regional fitted-marker counts and midline RMS.
- Preserve pass/warn/block/not_assessed, legacy diagnostic provenance and explicit override reasons.
- Integrate with derived records and the Blender external-process record panel; no fit/default changes.
- This is the gate contract, not yet mesh-export enforcement or scientific validation.

- Add opt-in operator-declared validation domains and report-bound case observations, with conservative model/run signatures, unknown/outside/matching statuses, study-only regional results and visible CLI/Blender banners. Templates contain no invented conditions or scientific values; matching is not independent validation or export approval. Fitting and defaults remain unchanged.

- Add a Blender saved-fit approximation-record panel with explicit source selection, asynchronous external export, optional limitations/Monte Carlo linkage, verified result text and cancellation/lifecycle cleanup. Preserve meshes, markers, earlier reports and fitting defaults; current scene edits are not silently treated as saved fit evidence.

- Add explicit A2.1 ensemble association to approximation records, requiring recorded model/CSV and selected-prior hash matches. Preserve nonconvergence, clipping, partial sensitivity and source warnings; compare settings descriptively without claiming final-mesh uncertainty or applying calibration. Existing unlinked exports and fitting defaults are unchanged.

- Add an opt-in derived approximation record: verified output hashes, deterministic JSON/TXT and separate timestamp/path provenance. Preserve unknown assessments and diagnostic-only status; accept explicitly approved RO/EN limitations. No fit or default changes.

- Add a separate Blender neutral/prior comparison action with required operator rationale, using the existing offline audit. Validate complete bundles before transactional import; preserve scenario labels and nonconvergence status. Ordinary fitting remains the default.

- Add opt-in structured age-at-death metadata, source/method validation and tissue age-range auditing in JSON/TXT. Blender reads an optional case JSON only on Apply/export and retains history/source hashes. No automatic table selection, simulated ageing or fit/default changes.

- Add opt-in tissue-table selection, explicit selected-marker replacement on current case axes, and independent offline table comparisons with statistical/final vertex-difference PLYs. Preserve manual values unless explicitly selected for replacement; record sources, input hashes and before/after history. Blender application supports rollback and Undo/Redo. No source-direction enforcement or uncertainty calibration is implied.

- Migrate existing marker and dense-region/scalp depths to two versioned data files; retain exact values, default sets and manual case precedence. Include data/schema hashes and an explicitly labelled default catalogue in audit reports.

- Add opt-in versioned tissue-table JSON/CSV validation and exchange, exact-file provenance hashes and explicit missing-data diagnostics. No new tissue values, weights or automatic case changes. Package the schema in the wheel and Blender ZIP.

- Add opt-in `--identity-subspace head` and the Blender Identity fit selector. Resolve the 170 head components from validated GNM names; inactive eye/teeth coefficients stay zero even with a prior. Default `all` retains the prior numerical path.
- Preserve full-order coefficients for replay, record active component/clip diagnostics, and pass the same choice through live preview, external fitting and marker holdout. Add synthetic and official-model parity/invariance checks.

- Publish marker CSV v3 only after validating the serialized temporary; preserve existing exports on write, validation or replacement failure. Legacy v2 writes are atomic too.
- Replace the session report's incorrect "GNM table" attribution with per-marker recorded tissue sources and current depths.

- Share tissue-source presence validation across strict preflight, frozen protocols and craniometry. Reject whitespace-only or case-disguised reserved placeholders without rewriting the original source text.
- Correct the JSON lambda-selection label for adaptive regularization; record the actual included marker count and heuristic parameters. Fitting mathematics and defaults are unchanged.
- Add regression tests and a V19 comparison against the proposed V13.5 task list; CT validation remains separate from software acceptance.

# 5.0.0rc10 / add-on 19.0.0

- Add Blender-only presentation copies of completed live/offline fits, retaining the exact frozen neutral surface and any local correction.
- Transfer native GNM per-corner UVs; provide independent skin, teeth/gums, tongue and eye materials with local image-texture loading.
- Expose 383 native expression components, 80 teeth and three eye shape offsets, plus eye axis-angle rotation; lock head identity and head/neck pose.
- Apply controls relative to the frozen result with a combined world-mm displacement cap; explicit Apply and exact Reset avoid accumulated deformation and per-slider fitting.
- Persist controls, fit transform, neutral hash and displacement diagnostics in `.blend`; reject changed topology, frozen basis or unsupported object transforms/modifiers.
- Add numerical and installed-Blender tests, including native upstream LBS parity, UV seams, final-surface preservation, texture assignment and save/reload. Presentation bounds do not guarantee anatomical validity or collision avoidance.

# 5.0.0rc9 / add-on 18.1.0

- Blender-only percentage adjustment for one or more checked marker rows, with Increase/Decrease and select-all/clear controls independent of fit inclusion.
- Update current mm values, placed targets and pegs while preserving bone points and directions; coalesce refit requests for the batch and support Undo.
- Validate the full selection before mutation, roll back adapter failures and retain per-marker manual-adjustment provenance in `.blend` and CSV metadata.
- Add arithmetic and installed-ZIP Blender regressions to the existing Windows/Linux CI workflow. No BMI calibration, tissue-table change or offline solver multiplier is introduced.

# 5.0.0rc8 / add-on 18.0.2

- Replace the combined craniometry marker error with field-specific diagnostics for both endpoints of a rejected pair, shared by live and offline fitting.
- Expose the existing endpoint marker review/source fields directly in the Craniometry panel, with metadata-only checks and no draw-time geometry/model reads.
- Reject whitespace-only, non-text and reserved tissue-source placeholders. Preserve case metadata and all source/anchor checks; do not automatically certify existing markers.
- Add numeric and installed-Blender regressions for the reported legacy-marker failure and inline review controls.

# 5.0.0rc6 / add-on 18.0.0

- Table 3 catalogue: 22 bone references, 14 case-specific chords, observed/reconstructed/missing status and placement/source review.
- Dedicated Blender panel, bone placement/linking, selected-chord display, custom reviewed skin controls and standalone JSON/CSV export.
- Optional shared live/offline skin-distance fitting, with explicit bone-to-skin correspondence and target construction. No specimen values or bone-to-skin multipliers are supplied.
- Distance-aware scale updates, tolerance/Huber weighting, excluded-endpoint filtering and unchanged adaptive-lambda counting.
- Before/statistical/final skin residuals and cranial measurements in reports; control policy included in frozen protocols.
- Numeric and installed-ZIP Blender regressions added to existing Windows/Linux CI.

# 5.0.0rc5 / add-on 17.1.0

- Stabilized local tangent normals from connected, area-weighted surface patches; configurable radius and explicit face-normal alternative.
- Preview arrow/tangent circle and selective reorientation preserve bone point, tissue depth and source mesh.
- Evaluated geometry, winding/transform handling, fragment/edge guards and explicit insufficient-support errors.
- Per-marker direction provenance in CSV v3 and offline JSON, including detection of later manual direction changes.
- Numeric and actual Blender regressions added to existing Windows/Linux CI.

# 5.0.0rc4 / add-on 17.0.0

- Shared live/offline dense objective, single Huber layer, pose-aware convergence and weighted-rank diagnostics.
- ICP coverage-score fix, explicit exterior-normal review, multiple observed bone sources and case-state invalidation.
- Reviewed model-bound maps, orbital bilateral-pair coverage, multiline CSV validation and placement source hashes.
- Geometry QC at both stages, report schema 2 and an enforceable numerical freeze for planned blinded CT studies.
- Hashed Python 3.12 runtime, expanded Blender regressions, official-model CI and dependency audit.

# 5.0.0rc3 / Blender add-on 16.0.0

- Audit runtime duplicate labels, model vertices and coincident skin targets; preserve distinct anatomical sites and flag near bone placements.
- Share the base * 48 / actual included count lambda rule between preview and Blender-launched offline fitting. Remove artificial 24-marker counts from dense/ICP paths; invalidate LOO cache on changed data, not just count.
- Replace global half-skull cutting with per-region inferred patches that preserve mixed-side original fragments. Support vertex-group donors and independent mandibular planes, and reject mixed-side donor selection.
- Fit automatic cranial planes only to stable observed cranial references; keep unarticulated mandibular/inferred landmarks out. Record inferred-surface placement and exclude it from fit by default.
- Add mixed-fragment and lambda/duplicate regression coverage; document methods and limitations in FRAGMENT_RESTORATION.md.

# 5.0.0rc2 / Blender add-on 15.0.0

- Extend to 48 unique marker sites; selectable 32-position paper and 27-position legacy sets.
- Transcribe and cite Table 2 of Rangel-de Lazaro et al. (2026), with explicit case/population applicability and anatomical definitions.
- Preserve existing placements, tissue edits and manual correspondences when adding missing markers; provide an explicit tissue-profile application action.
- Correct the default Pogonion skin candidate from lower-lip vertex 12284 to chin vertex 12261. Explicit v3 and manual picks remain authoritative; review previous cases.
- Record observed/repaired/inferred bone, placement notes, operator correspondence review and documentation-only markers across Blender, CSV and offline reports.
- Exclude documentation-only markers from preview/offline fitting; apply CLI exclusions before strict review checks.
- Check external Python executable type, version, bitness and imports before creating case output. Reject wrong scripts/installers, copied foreign-platform environments and Blender itself, with actionable Windows 193 diagnostics.
- Isolate child Python paths from Blender's embedded environment; preserve virtualenv symlinks, Unicode paths, logs and cancellation.
- Add regression tests and Windows Blender integration to the existing Linux and Python CI checks.

# 5.0.0rc1 / Blender add-on 14.0.0

- Installable Python package/CLI and complete Blender ZIP with a namespaced numerical core.
- Explicit v3 marker labels, placed flag, manual vertex indices, bone/skin coordinates, tissue provenance and model hash. v1/v2 remain readable with documented limitations.
- Safe numeric model loading without pickle; topology, dimensions and finite-value checks; offline doctor.
- Proper-rotation Umeyama including planar sets; degenerate-input rejection; correct RMSE; sagittal reflection in symmetry loss; soft-prior IRLS gradient correction; final pose re-estimation.
- Local 3-D polyharmonic correction is now opt-in, uses the dimension-appropriate radial kernel, rejects singular configurations and preserves an unwarped output.
- Separate outer landmark holdout evaluation, with no held-out target in pose/identity fitting.
- JSON reproducibility manifest and per-file atomic exports; deterministic skull sampling; output collision protection; true red maximum in the displacement heatmap.
- Nasal diagnostics use explicit bone positions in pose-aligned axes, never legacy skin-target coordinates.
- Explicit skull import units; editable tissue depths update placed targets; final fitting in a cancellable external Python process. No persistent background fitting thread inside Blender.
- Synthetic tests, real GNM integration check, packaging CI, headless Blender acceptance script, installation guide and scientific validation protocol.

## Changes requiring attention

Local correction is disabled by default. Its kernel and the numerical fixes can change previous results. Revalidate existing research protocols before comparing runs across versions. v3 export requires a selected model and a metric scene scale of 0.001. Unknown legacy vertex encodings now fail instead of being silently discarded.
