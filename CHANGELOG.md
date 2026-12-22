# 5.4.0 / add-on 23.1.0

Released 22 December 2026. Problems are named before the fit rather than after it, the age typed at the Case step reaches the eye rule, and the offline result stays in the panel. From the same CSV the face is bit-identical to 5.3.1; the solver, the limits C1-C6 and the marker catalog are unchanged.

**Run diagnostics again only in these scenes:** **Eyes in the fit** ticked, years typed in **Declared age interval** at the Case step, and no age file chosen. There the eyes now enter the fit, so the face and the stored fingerprint change. CSV files and packages already exported give the same face as before.

**The mandible seems open.** Marker checks and the CLI warn when the skin targets put the mandible much farther from the cranium than on the GNM mean face: at least two of Prosthion-Pogonion, Nasion-Pogonion, Nasion-Menton and Prosthion-Infradentale more than 20% too long at the scale of the case. Before, the placement check blamed correctly placed markers of such a case ("suspected of misplacement"); markers suspect only because of these distances are no longer named there. A small opening can pass unnoticed, and a closed mouth can trigger the warning: see [MANDIBLE_ARTICULATION](docs/MANDIBLE_ARTICULATION.md).

**The Case step age opens the eye rule.** `30`, `30-35`, `30 years` or `30 de ani` in **Declared age interval** now counts for the Guyomarc'h eye rule (adults, from 18 years), in the live and manual previews, diagnostics, Finalize, the exported CSV and, through it, the CLI. Until now only an age file did. A chosen age file still decides alone. Any other text (`adult`, `>50`) is not guessed. The age moves no target and does not age the face. With the eyes in the fit, the Craniometry step warns when there is no age in years, when the chosen file has not been read, and when the two ages have no year in common. In the CLI a documented `--case-metadata` age replaces the one typed at the Case step, and the report names both; it is still refused for a guided case already reviewed with the eyes in the fit and another age. See [AGE_CONTEXT](docs/AGE_CONTEXT.md).

**The offline result in the panel.** **Run Offline Fit and Import** leaves its result at the GNM head and fit step, and it is saved with the file: the criteria C1 and C3-C6, a button for each marker over its limit (with skin follows skull, also for one that passes it only on the corrected face), the mandible warning, the skin vertices in the bone, the other warnings of the report, and a note when the case was edited after the run. For an eye over its limit the button, in the diagnostics too, leads to the orbital points of the Craniometry step.

**Skin in bone, counted.** With `--skull`, every run counts the `skin_exterior` vertices more than 0.05 mm inside the bone (within 30 mm of it), the same C2 count that skin follows skull uses. It is informative and never stops a run: without a bone, or with one it cannot read, it is `not assessed`, with the reason.

**Craniometric distances.** A ticked distance that is not filled in yet no longer leaves the panel blank: the Craniometry step names what is missing, and the preview, diagnostics and export wait. The first tick selects the documented prediction, the only target the fit accepts; the other one is labelled as refused. A row ticked only to be looked at, then unticked, does not change a reviewed case. A warning, also in the CLI, names a right-left distance that leaves no room for soft tissue: a skin length shorter than the bone or at most 0.5 mm longer (at ectoconchion, whose GNM vertices are the eye corners, only within 0.5 mm of the bone).

**New keys in the JSON report:** `jaw_open_pairs` (marker pairs, empty when the rule is silent) and `skin_in_bone` (`count`, `reason`, `tolerance_mm`, `within_mm`). No key was removed.

# 5.3.1 / add-on 23.0.1

Released 30 November 2026. A fix for 5.3.0.

**A recovered autosave of a current case is no longer refused.** Blender's autosave runs no save handler, so a case worked on but never saved reached the autosave without the layout stamp. Recovering that autosave refused the case as one from an earlier version, and saving it kept the refusal. The stamp is now written when a file opens (for every case that is not refused) and by the live timer while the case is worked on, as well as on save. A file already saved with the refusal stays refused; it can be repaired by clearing `workflow.refused` and setting `workflow.layout_version` to 2, but only for a case known to have been made with 5.3.0.

# 5.3.0 / add-on 23.0.0

Released 30 November 2026. The first release since 5.0.2 and the release of the 5.3.0a1 solver below. Cases saved by an earlier version are refused when opened (Blender and CLI), not migrated: start them again.

## The reordered workflow

The Blender sidebar follows the operator's order: Case, Skull, Craniometry, Markers, Marker checks, GNM head and fit, Anatomical information (optional), Export. Steps 1-5 need only the skull and the entered values (bone-side checks); the GNM head, its correspondences and the manual preview move to step 6. Optional steps never block. A case saved before this workflow is refused when opened (solver state schema 2), not migrated. Step numbers in earlier entries and specs refer to the earlier eight-step workflow:

| Before | Now |
|---|---|
| 1 Case and protocol | 1 Case |
| 2 Skull (with craniometry, features, eyes, articulation, reference frame, musculature, skin follows skull) | 2 Skull (articulation, reference frame); 3 Craniometry (measurements, features, eyes); skin follows skull in 6 |
| 3 Donor and definitions | 6 GNM head and fit |
| 4 Markers | 4 Markers |
| 5 Values | 4 Markers (values for this marker, batch values) |
| 6 Review (with rules) | 5 Marker checks; rules in 7 Anatomical information |
| 7 Result and diagnostics (with post-fit, constructions, sensitivity) | 6 GNM head and fit (sensitivity); post-fit and constructions in 7 Anatomical information |
| 8 Export | 8 Export |

**Musculature removed.** The musculature step (case muscle sets, staged captures, the `--muscles` zonal check and its tools) is gone: it served visuals the approximation does not need.

**Marker checks.** Marker status colours show in the viewport (markers are small spheres with a status material). A warning names two used markers that nearly coincide on the GNM head or on the bone. The known length for the unit scale is picked on skull vertices, and **Add missing markers** is back in step 4.

## Nose and eye constructions

`cranio/constructions/` draws the Rynn 2010 and Tedeschi-Oliveira 2016 nose constructions and the Guyomarc'h 2012 eyeball placement from bone points in world mm, as a construction layer that replaces the Gerasimov ghost. The nose is diagnostic only: drawn and reported, never moving the face. The eyes can enter the fit as observations with their own sigma. Inputs come from reviewed craniometry only. See [NOSE_EYE_CONSTRUCTIONS](docs/NOSE_EYE_CONSTRUCTIONS.md).

## Skin follows skull

An opt-in second round of the fit keeps the skin out of the bone and pulls it toward a depth field built from the case's own markers (`--skull-follow --depth-radius-mm R`; in Blender, step 6). Where the case markers are sparse, a background tissue table (for example De Greef 2006 by sex and BMI class) continues the field: `--skull-follow-table table.csv`, or the table path in Blender; its rows travel in the case document. Depth-mismatched markers feed neither the field nor the correction. The live tick runs about 170 ms with it on. See [SKULL_FOLLOWING_SKIN](docs/SKULL_FOLLOWING_SKIN.md).

## Marker diagnosis

`--marker-diagnosis` and **Diagnose Flagged Markers** explain why each marker past its C1 limit misfits and propose a reviewable vertex where another correspondence might fit. Nothing changes without the operator. See [MARKER_DIAGNOSIS](docs/MARKER_DIAGNOSIS.md).

## Post-fit presentation

Each post-fit control names the face zones and markers it moves. **Engineering limits** is off by default while the limits are reassessed.

## Tests and CI

CI runs Blender 4.5: construction object names stay within its 63-byte limit, the local-view check is skipped where 4.5 has no local view in background, and live-time bounds are widened threefold on shared GitHub runners. The SHA-pinned example data keeps its line endings on Windows (`.gitattributes`).

# 5.3.0a1 / add-on 22.0.0 (pre-release)

One statistical solver replaces the three deformation paths. `cranio/solver.py` fits pose (R, t) and identity coefficients β jointly by Gauss-Newton, with scale fixed at 1, a fixed prior multiplier λ = 1 (`--prior-strength`) and a cap of 50 iterations (`SOLVER_REVISION = 'gnm-joint-1'`). The offline CLI, the live preview, Blender's finalize, the guided workflow (preview, diagnostic and export), `cranio.evaluation` and `cranio.uncertainty` all call it, so the same inputs give the same face: bit for bit in the same runtime, within 0.001 mm across runtimes (criterion C6; the Blender-versus-CLI check measured at most 3.6e-6 mm). A face from the guided workflow now comes from the GNM statistical model, not from the mean face plus an RBF field. The live fit takes about 11 ms at 80 markers (see [PERFORMANCE](docs/PERFORMANCE.md)).

Nothing is added to the user's inputs: no default sigma, no catalog confidence weight, no automatic exclusion, no clipped coefficient in the solver. Only the opt-in `--profile-constraint` refinement keeps its own |β| ≤ 3 safeguard: it clips its candidate, and it refuses a baseline fit beyond that bound.

## Per-marker sigma, CSV v4

Every marker enters the fit with the uncertainty the user declared: `sigma_n_mm` along the surface normal and `sigma_t_mm` in the tangent plane. A marker with no sigma is skipped with the reason `sigma not entered`, as a marker with no depth is. The catalog confidence weights (`CONFIDENCE_WEIGHTS`, 0.5 for 58 of the 80 markers) **no longer enter the fit**: they would have turned a declared sigma into an effective sigma of √2·σ that nobody entered. The only multiplier left is an explicit `weight` w (default 1: a `fit_weight` set by the user, or the face-origin factor from the catalog work); the precision is w/σ², so the effective sigma is σ/√w. From a v1-v3 CSV only the origin factor survives; the other `weight` values were mostly the catalog's and are ignored, and the report says so.

CSV v4 (`# gnm-marker-csv v4`) is v3 plus six columns:

| Column | Content |
| --- | --- |
| `sigma_n_mm`, `sigma_t_mm` | Positive sigma in mm. An empty cell (or 0) is not entered: the marker is skipped. `sigma_t_mm` may be empty for NORMAL and MINIMUM |
| `constraint` | `FULL` (3 rows), `NORMAL` (1 row along the normal, tangent free) or `MINIMUM` (1 row, active only while the skin is short of the target). **An empty `constraint` cell is read as FULL** |
| `normal_x`, `normal_y`, `normal_z` | Surface normal, all three or none. Required when σn differs from σt or the constraint is not FULL; when missing it is derived from the bone point to the target (depth above 0), otherwise the marker is skipped with the reason |

Blender writes v4 from the fields of the markers (`wf_sigma_n`, `wf_sigma_t`, `wf_constraint`, the row normal) and records the fit settings (`fit_settings`: prior multiplier, demographic prior weight, identity subspace, prior and craniometry digests); the CLI warns when its own settings differ from the recorded ones. The prior weight is recorded only with a demographic prior, which it multiplies; `--prior-weight` other than 1 without `--prior` is refused. v1-v3 files stay readable. See [MARKERS](docs/MARKERS.md).

### Declaring one sigma for the whole case

- **CLI.** A v1-v3 CSV has no sigma, so the fit needs `--sigma-n-mm X --sigma-t-mm Y`, both together and both above 0 (one alone is refused). The report and the metadata record the source as declared by the user for the whole case. Without the declaration the fit is refused with a message naming both ways out: the declaration or a v4 re-export. On a v4 CSV, or on a guided-workflow CSV that carries its own sigma, the two options are refused, so there is only one source of sigma.
- **Blender.** **Declare Case Sigma** (`gnm.declare_sigma`) enters one normal and one tangent sigma, both above 0, for the placed, included markers whose sigma is still 0; sigma already entered is kept. Each declaration is recorded (a list, appended on each use) and travels in the CSV v4 metadata. Live preview and finalize skip a marker without sigma and the panel says why.

`examples/regression/suite.json` declares an isotropic `--sigma-n-mm 1 --sigma-t-mm 1` for both cases. `sparse_offset.csv` has no bone positions, hence no normals, so the 2/1 anisotropic declaration first planned for it would skip all of its markers (ruling R10).

## Outliers are flagged, not dropped

For each marker z = √(Σ (e·√w/σ)²) over its constrained directions (3 for FULL, 1 for NORMAL; for MINIMUM only while active). A marker is flagged above **z > 4.03 (FULL)** or **z > 3.29 (NORMAL, MINIMUM)**, the 0.999 quantiles of χ² with 3 and 1 degrees of freedom: a correct marker is flagged about once in 1000. The CLI sets the QC status to `needs_review` and names the markers; nothing is removed. `--exclude-outliers` still removes, on request, the marker with the largest z above its threshold, refits and repeats, reporting each exclusion. In Blender a flagged marker blocks the exports that produce a face (guided package, finalize) until the operator repositions it or excludes it with a written reason; a justification alone does not accept it. The CSV export for the CLI is not blocked. The editable "Residual limit (σ)" setting is gone. The old thresholds (Huber k = 10 mm, max(15 mm, median + 3 MAD) and max(20 mm, 2.5·median)) are gone too.

## Acceptance criteria reported on every run

| Criterion | Rule | Effect |
| --- | --- | --- |
| C1 | per-marker z as above; global √(Σz² / Σ directions) ≤ 1 | per marker as above; global: "declared sigma look too small or the model does not fit" |
| C3 | ‖β‖² ≤ χ²_K(0.99) (308.3 at K = 253) and max\|β_k\| < 3 on the active components | flag |
| C4 | free-scale diagnostic \|ŝ − 1\| ≤ 0.07 (a larger value usually means a unit error); every chord residual ≤ 2σ_j | flag |
| C5 | asymmetry A of the final face ≤ 0.29 mm (rigid alignment with the mirror) | flag |
| C6 | the solver converged (iteration count reported) | flag |

C2 (skin inside bone) stays the skin-bone distance detection of `--skull`. The C3 and C5 thresholds come from the model population and are still to be confirmed on real faces. A flag is `needs_review` in the CLI and, in Blender, a finding that can be accepted with a justification and a second reviewer; the exception is per-marker C1.

## Chords

Independent measured lengths enter as rows (‖x_a − x_b‖ − L*)/σ_j. One set of chords exists: the craniometry document, a chord entering the fit if and only if it is enabled, in every path (`statistical` and the old donor-distance switch are gone). A chord enters only with a confirmed sigma: new chords start with an empty sigma and are skipped, with the reason, until the user fills one. The old fixed default of 2 mm cannot be told from a typed value, so a chord left at exactly 2 mm is treated as an unconfirmed sigma until it is confirmed or changed. The `skin_markers` mode (target computed from the same markers, a double count) is refused with an explicit error. `--measurement-weight` and `gnm_craniometry.weight` are gone; `influence` is the documented per-chord multiplier (default 1).

## Replay of signed guided cases

- A case signed with the donor method (`donor_revision` 1-4, non-empty accepted report, same inputs as at acceptance) still reproduces its signed face through `donor_fit.deform`, unchanged. Unsigned old cases and signed ones edited afterwards go to the solver at the next preview, with a note in the panel that the method changed; the earlier signed package on disk is untouched. The state of new cases records `solver_revision` instead of `donor_revision`.
- **CLI.** `gnm_reconstruct.py` now routes every guided-workflow CSV (v3 `manual_donor` or v4) to the solver, reading sigma from the workflow metadata. On an old signed guided CSV it therefore gives the **solver face**, not the signed donor face, and says so: the console and the report warn that the face differs and name `python -m cranio.donor_fit --input <csv>`. Replay of the signed face goes through `python -m cranio.donor_fit`, which stays the entry point outside Blender.
- **Exactness.** A real 21.0.10 signed case replays within 1e-6 mm of the signed export, not byte-identically, because the catalog rename of 21.1.0 changed the sorted label order in `donor_fit`. This predates this release and is far below any anatomical relevance.
- The frozen donor state of a signed case uses the legacy catalog confidence weights; `CONFIDENCE_WEIGHTS` appear only on this replay path, never in a solver fit.

## Retired options

Each retired option now stops with an error that names the reason and points to this section; none is silently ignored. Taken from `cranio.pipeline.RETIRED_OPTIONS`:

| Option | Why |
| --- | --- |
| `--regularization`, `--lambda-base`, `--lambda-min`, `--lambda-max` | the identity prior now has one fixed multiplier; use `--prior-strength` (default 1) |
| `--max-iter` | the solver has a fixed cap of 50 Gauss-Newton iterations |
| `--tolerance` | the solver uses fixed convergence tolerances |
| `--clip-sigma` | identity coefficients are no longer clipped; acceptance criterion C3 flags implausible ones |
| `--local-correction`, `--skip-tps`, `--max-correction-mm`, `--face-cap-mm`, `--protect-damping`, `--tps-scalp-centres`, `--tps-face-centres` | the local TPS correction was removed; `face.obj` is the statistical solver face |
| `--scalp-offset-mm`, `--dense-weight`, `--dense-samples`, `--no-face-dense`, `--no-dense-fit`, `--no-dense-tps`, `--dense-max-rows`, `--dense-nose-weight` | dense skull constraints were removed; `--skull` only checks the marker-skull distance and the skin-bone clearance |
| `--symmetry-weight`, `--distance-weight`, `--prior-soft-sigma`, `--prior-soft-weight` | this loss term was removed from the solver |
| `--measurement-weight` | reviewed craniometry chords enter the fit with their own sigma; there is no global weight |
| `--depth-weighting` | the per-marker sigma (v4 columns, or `--sigma-n-mm`/`--sigma-t-mm`) replaces SD depth weighting |

`cranio.evaluation` and `cranio.uncertainty` refuse `--regularization` and `--max-iter` the same way. Removed from the code: `fit_identity` and `LossConfig`, adaptive lambda and the leave-one-out tuning, IRLS-Huber, the "robust" alignment, the coefficient clip and the soft prior, the symmetry and template-distance terms, the scale update from chords, `local_correction`, the dense constraints (the `dense_regions.json` offsets) and `depth_weighting.py` (no caller was left; `tissue_compare` keeps its own SD computations). The Blender controls for lambda, LOO, dense and local correction are gone; scenes that stored them still open. Kept: `--prior` and `--prior-weight` (multiplier of the demographic prior), `--skull`, `--profile-constraint`, `--exclude-outliers`, `--accept-legacy-depths`, `--geometry-qc`, `weighted_umeyama` and `tps.py` (used by landmark proposals). New: `--sigma-n-mm`, `--sigma-t-mm`, `--prior-strength`.

## Uncertainty and evaluation JSON

`cranio.uncertainty` and `cranio.evaluation` run on the solver and accept the same sigma options and CSV v3/v4. In the uncertainty JSON:

- `stop_reason` is now `converged` or `iteration_cap` (it was `tolerances_met` / `max_iterations`);
- `last_iteration_change`, the `clipped_*` fields and `fold_lambdas` are removed;
- `fold_converged` is added (the evaluation records whether each fold converged).

## Regression, before and after

`scripts/run_baseline.py --suite examples/regression/suite.json --model models/gnm_head.npz`. The old results are the snapshot recorded at commit 27138e7, the new ones are `baseline/5.3.0a1`; both cases converge and `--compare baseline/5.3.0a1` reports "Matched 2 case(s)". The snapshots store hashes of the meshes, not iteration counts or meshes, so the iteration counts and vertex differences below come from running the old code (27138e7) and the new code on the same inputs.

| Case | Marker RMS before (final fit) | Marker RMS after | Iterations before / after | Max vertex difference |
| --- | --- | --- | --- | --- |
| `mean_model` (`--regularization 20` before; sigma 1/1 after) | 1.1e-13 mm | 1.4e-14 mm | 1 / 2 | 1.0e-6 mm (OBJ print precision) |
| `sparse_offset` (adaptive lambda, local correction and `--max-iter 150` before; sigma 1/1 after) | 0.0092 mm after the TPS correction (0.685 mm for the statistical face alone) | 0.375 mm | 135 / 6 | 2.14 mm on the final face (1.29 mm against the old statistical-only face) |

`mean_model` is the model's own mean, so both RMS values are zero to rounding. On `sparse_offset` the old final RMS was small because the TPS correction interpolated the markers; the new face is the statistical one, and its marker residual of 0.375 mm is what a declared sigma of 1 mm allows. The lambda of the old reports (20 and 6) is now always 1.

## Out of scope (round 2)

Round 2 will bring the bone as an inequality (the skin may not enter the bone, with the declared minimum depth), the smoothed correction of residuals with its anti-penetration projection, validation on real skull-face pairs and calibration of λ. Until then C2 stays a detection.

## Documentation, versions and tools

- `tools/bench_solver.py` times `fit_preview` (median of 20 runs at 8, 48 and 80 markers); results are in [PERFORMANCE](docs/PERFORMANCE.md).
- README, [GHID_RO](docs/GHID_RO.md) and [MARKERS](docs/MARKERS.md) describe the solver, CSV v4, the sigma declaration, flagging and replay. Documents that describe removed modules (`NUMPY_LOCAL_SPLINE`, `LOCAL_CORRECTION_PREPARATION`, `TASK_B1_*` and others) carry a note that they are historical.
- Package `cranio` 5.3.0a1, add-on 22.0.0 (CSV format and solver change).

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
