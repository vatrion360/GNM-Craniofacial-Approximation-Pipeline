# Validation and release gates

For 5.1.0rc1 / add-on 20.0.0 see [T-FINAL](T_FINAL.md).

## Evidence for 5.0.0rc10 / add-on 19.0.0

Local execution on 2026-10-16 with the reviewed official GNM asset: **211 passed,
1 native-Windows test skipped** (Linux x86_64, Python 3.12.14, NumPy 2.3.5,
SciPy 1.17.0, trimesh 5.1.1). Ruff and ZIP compilation passed. The 17 additional
numeric cases cover exact neutral preservation with a non-statistical residual,
combined displacement bounds in world mm, non-accumulating edits, local teeth
support, analytic eye rotation, malformed controls, locked head parameters,
topology order and invalid transforms.

The installed ZIP passed the full Blender **4.5.0** Linux suite (official binary,
build `8cb6b388974a`), including `BLENDER_POSTFIT_PRESENTATION_PASS` and
`BLENDER_EXTERNAL_FIT_IMPORT_CANCEL_PASS`. New checks cover the frozen final
surface under a nontrivial similarity, all 466 scalar controls, exact face-corner
UVs, independent materials, bounded/repeated Apply, unchanged source geometry,
exact Reset, a modified-Basis rejection, local texture assignment, `.blend`
save/reload with an empty model cache, and offline-report metadata with a
non-statistical final residual. Existing marker-depth Undo checks also passed;
interactive acceptance of the new presentation controls remains pending.

`tools/check_postfit_upstream.py` compares eye skinning plus expression to
`gnm.shape.gnm_common.linear_blend_skinning` from Google GNM commit
`5cf11d785a38a83597e64ad0b6d15950bcd6b390`. With seed 1900 and an uncapped
synthetic case, maximum absolute coordinate difference was
**5.684341886080802e-14 mm**. This verifies the LBS calculation with identical
inputs; it does not validate the anatomical correctness of residual-based eye
pivots or expressive surfaces. To reproduce, install upstream's optional
dependencies and run:

```bash
PYTHONPATH=/path/to/google/GNM python tools/check_postfit_upstream.py /path/to/gnm_head.npz
```

The existing Windows/Linux Actions matrix includes the new checks. Check its
result for the exact PR commit; local Linux success is not Windows evidence.
No CT subject, dental ground truth, texture accuracy, collision-free animation
or interactive workstation performance was evaluated by these software tests.

## Evidence for 5.0.0rc9 / add-on 18.1.0

Local execution on 2026-10-15: **194 passed, 1 native-Windows test skipped**,
with the reviewed official GNM v3 asset (Linux x86_64, Python 3.12.14, NumPy
2.3.5, SciPy 1.17.0, trimesh 5.1.1). Ruff and ZIP compilation passed. Sixteen
new arithmetic cases cover manual percentage changes, compounding, zero,
out-of-range decreases, non-finite inputs and float overflow.

The installed ZIP passed the full Blender **4.5.0** Linux suite (official
checksum-verified binary, build `8cb6b388974a`), including
`BLENDER_MARKER_DEPTH_ADJUSTMENT_PASS`, `BLENDER_MARKER_DEPTH_UNDO_PASS`,
`BLENDER_SMOKE_PASS` and `BLENDER_EXTERNAL_FIT_IMPORT_CANCEL_PASS`. New checks
exercise selected/untouched and unplaced/excluded rows, fixed bone coordinates,
targets and pegs, one batch refit request, rollback after an injected geometry
failure, invalid placements/constraints, zero-depth direction retention,
`.blend` persistence, CSV history and real Blender undo/redo boundaries.

The existing Windows/Linux CI matrix runs these same checks. Its remote result
must be read for the exact PR commit; local Linux success does not establish
Windows or interactive acceptance. No BMI calibration or anatomical accuracy
was evaluated by these software tests. The local dependency versions above are
reported as executed; the existing pinned CI runtime was not changed.

## Evidence for 5.0.0rc8 / add-on 18.0.2

Local execution on 2026-10-05 with the official GNM asset: **178 passed,
1 native-Windows test skipped** (Linux x86_64, Python 3.12.14, NumPy 2.3.5,
SciPy 1.17.0, trimesh 5.1.0). Ruff passed. Eleven added cases exercise both
endpoints with legacy defaults, isolated bone/mapping/tissue failures,
whitespace/reserved/non-text sources, partial completion and unchanged input
records. Existing fit, source/anchor and exclusion regressions also passed.

The installed-ZIP Blender suite includes `BLENDER_CRANIOMETRY_DIAGNOSTICS_PASS`:
the production Craniometry draw callback must expose both endpoints' actual
RNA properties, report the missing metadata, leave those records unchanged,
and avoid file hashes, source geometry and fit snapshots. Blender is not
available in this local environment; Windows/Linux execution is tracked by
the patch pull request's Blender integration checks. Headless checks do not
establish visual usability in the user's scene or scientific accuracy.

## Evidence for 5.0.0rc7 / add-on 18.0.1

Local execution on 2026-10-04 with the official GNM asset: **167 passed,
1 native-Windows test skipped** (Linux x86_64, Python 3.12.14, NumPy 2.3.5,
SciPy 1.17.0, trimesh 5.1.0). Ruff passed. New numerical tests compare the
reused conditional-LOO SVD path with independent augmented least-squares
solves, including rank deficiency and poor scaling, and bound factorization
count to one per held-out landmark.

The actual ZIP passed Blender 4.5.0 Linux (`8cb6b388974a`), including
`BLENDER_PREVIEW_RESPONSIVENESS_PASS`: no draw-time snapshots, 50 coalesced
requests, latest target position, no idle refit loop, loaded-model checksum
reuse, disabled-control handling, delayed validation errors and cancellation
on Stop Live. The existing measurement source-change/review/export checks,
fragment safeguards, shared fit and external fitting/import/cancel also passed.

The [benchmark and limitations](PERFORMANCE.md) record baseline and patched
timings and full numerical outputs on a synthetic 500,000-triangle scene.
These are software tests; this user's Windows scene and interactive frame
rate were not measured. Windows/Linux CI must be checked on the patch PR;
the successful earlier runs below do not validate this revision.

## Evidence for 5.0.0rc6 / add-on 18.0

Local execution on 2026-10-03, Linux x86_64, Python 3.12.14, NumPy 2.3.5,
SciPy 1.17.0 and trimesh 5.1.0, with the pinned official GNM asset:
**162 passed, 1 native-Windows test skipped**. The 23 new numeric regressions
cover missing/reconstructed/stale endpoints, alias duplicates, nonfinite and
malformed inputs, bone-versus-skin targets, scale/Jacobian correctness,
tolerance weighting, live/offline equality, marker-count regularization,
manual/automatic exclusions, separate/embedded JSON and frozen control policy.

The actual add-on ZIP passed the Blender 4.5.0 Linux suite (official build
`8cb6b388974a`), including `BLENDER_CRANIOMETRY_PASS`: registry initialization,
bone-only placement, reviewed custom skin markers, moved-point review
invalidation, unchanged source geometry, missing/reconstructed/stale rejection,
CSV/resolver parity, standalone JSON, borrowed-marker preservation, unit guard
and display-handler cleanup. Existing fragment, normal, live timer and external
fit/import/cancellation checks also passed. Interactive picking/display remains
a workstation acceptance check; headless checks do not establish visual usability.

The wheel was installed in a separate environment and invoked with `python -I`
outside the checkout. A synthetic official-model case with 48 skin markers and
an active skin-distance control completed with full geometry QC, lambda 1.0,
and residuals below 0.001 mm. These are software-generated mean-shape targets,
not specimen evidence. No observed skull surface was supplied for contact QC.

Ruff, source/wheel builds and add-on ZIP packaging passed. The ZIP also includes
the offline guides. All seven remote jobs passed for code commit
`0a25b69f3c7f24b93c157c61a61bc78fbc99ff37` on 2026-10-03:

| Check | Evidence |
| --- | --- |
| Python 3.10 / 3.12, Windows / Linux and dependency audit | Four test/lint/build jobs and the runtime audit passed: [run 37145965441](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/37145965441). |
| Official model and Blender 4.5.0, Windows / Linux | Both numeric/installed-ZIP integration jobs passed: [run 37145965406](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/37145965406). |

No CT accuracy, calibrated uncertainty, population applicability, macOS or other
Blender-version validation is claimed. See [the complete contract](CRANIOMETRY.md).

## Evidence for 5.0.0rc5 / add-on 17.1

Local execution on 2026-09-28, Linux x86_64, Python 3.12, with the pinned official
GNM asset: **139 passed, 1 native-Windows test skipped**. Ruff, wheel/source and
add-on ZIP builds passed. The 19 added numeric/provenance regressions cover local
normal geometry and preservation of orientation records through the offline report.

Actual Blender 4.5.0 Linux (official build `8cb6b388974a`) passed the packaged
ZIP suite, including new marker placement, preview without target movement,
reorientation, peg endpoints, zero-depth edits, nonuniform/negative transforms,
explicit normal flips, evaluated modifiers, unchanged source vertices, CSV
orientation records, stale-source rejection, inferred-bone exclusions and cleanup.
The existing official-model/live-fit/external-fit/import/cancellation tests also
passed. The new milestone is `GNM NORMAL CHECKS PASSED`.

These are software checks. The new estimator's thresholds/radius are engineering
defaults, not CT-calibrated anatomical parameters. Interactive acceptance, macOS,
other Blender versions and independent CT validation remain unverified. See
[method, controls and limitations](MARKER_NORMALS.md).

## Evidence for 5.0.0rc4 / add-on 17

Local execution on 2026-09-27, Linux x86_64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, trimesh 5.1.0: **120 passed, 1 native-Windows test skipped**, including the pinned official model. Ruff passed. The 17 topological bilateral pairs, including both orbital pairs, are tested separately from the template's small spatial asymmetry.

**Actual Blender 4.5.0 Linux**, official build `8cb6b388974a`, passed the packaged ZIP regressions: all previous marker/fragment/external-process tests plus multiple observed bone sources, articulation guard, reviewed normals, evaluated modifiers, transform invalidation, generated-face ray exclusion, raw import calibration, reviewed-map priority, case-state reset, ICP coverage scoring, shared live fit, timer execution and stale-result rejection. The official-model mean demonstration also passed full geometry QC with `--require-qc`. These are software tests on synthetic cases.

`pip-audit 2.10.1` reported no known vulnerabilities for the three exact runtime pins on this date. This does not audit Blender's bundled libraries or the separate optional TensorFlow generator. The runtime hash lock is enforced by the Python 3.12 and Blender CI jobs; Python 3.10 jobs exercise declared compatibility ranges.

All seven remote jobs passed for code commit `fea69b8836fc6098fcf064d63c00f603cd602a95` on 2026-09-27:

| Check | Evidence |
| --- | --- |
| Python 3.10 / 3.12 on Linux / Windows, plus runtime dependency audit | Four test/lint/build jobs and the security job passed; [run 36302841145](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36302841145). |
| Official model and Blender 4.5.0 on Linux / Windows | Both jobs passed; [run 36302841154](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36302841154). Each official-model suite reported 120 passed, 1 platform-specific test skipped. Both Blender logs include all nine `BLENDER_*_PASS` milestones, including shared live fit, stale results and external-process fitting/import/cancellation. |
| Installed wheel outside the source tree | Python isolated-mode invocation (`-I`) completed the strict synthetic official-model reconstruction with full geometry QC and `--require-qc`; convergence and complete contact searches passed. The validation environment used the exact runtime pins. |

The final provenance regression also checks malformed JSON field types, duplicate source IDs, invalid hashes and changed source geometry. Packaged Python sources were compared byte-for-byte with the reviewed checkout. The full-QC demonstration supplies no observed bone, so its signed bone clearance is explicitly **not assessed**; it does not establish specimen-level anatomical validity.

Interactive acceptance, other Blender versions/macOS, real mixed-fragment scan cases, demographic-prior generation and independent paired CT/recognition validation remain pending. No new empirical anatomical accuracy claim is made. See [numerical contract and CT preparation](SCIENTIFIC_HARDENING.md).

## Evidence for 5.0.0rc3 / add-on 16

Local run on 2026-09-26 with the pinned official GNM asset: **99 passed, 1 Windows-only test skipped**. Ruff, wheel/source and add-on builds passed. Tests add duplicate constraints, near-site warnings, count/exclusion-based regularization, changed-data LOO keys and stable plane/reflection checks.

All six remote jobs passed for code commit `3fdc7355dcbe527d3029113fb86b39d558ae56ae`:

| Check | Evidence |
| --- | --- |
| Python 3.10 / 3.12 on Linux / Windows | All four test/lint/build jobs passed; [run 36234424209](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36234424209). |
| Blender 4.5.0 on Linux / Windows | Both integration jobs passed; [run 36234424218](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36234424218). |
| Built wheel outside the source tree | Official-model strict adaptive fit with one excluded landmark: 47 retained, lambda = 48/47 = 1.0212765957446808. |

Both Blender logs contain `BLENDER_MIXED_FRAGMENTS_PRESERVED_PASS`, `BLENDER_DUPLICATE_CORRESPONDENCE_PASS`, `BLENDER_BAD_INTERPRETER_PREVENTED`, `BLENDER_EXTERNAL_FIT_IMPORT_CANCEL_PASS` and `BLENDER_SMOKE_PASS`. The mixed-fragment fixture is one transformed mesh with separate right-cranial, nasal and left-mandibular groups. It checks independent mandibular-plane use, exact source preservation, normals, repeated generation, mixed-side rejection, preserved-surface precedence, inferred-marker flags and collective recentering. This synthetic geometry tests software behavior; no patient/specimen-specific anatomical or interactive workstation validation is implied.

## Evidence for 5.0.0rc2 / add-on 15

Local execution on 2026-09-26, Linux x86_64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, trimesh 5.1.0: **83 passed, 1 skipped** with the pinned official model. The skipped test reproduces native Windows error 193 and requires Windows. Ruff, wheel/source build and the installable add-on ZIP build passed.

New coverage checks the PDF's 21 rows / 32 positions, the 48-site union, distinct anatomical definitions, unique exterior GNM candidates and mirror pairs, the Pogonion correction, exclusion from numerical fitting while retaining documentation, provenance warnings, strict mapping review, interpreter/dependency validation and Unicode argument forwarding. Synthetic fitting is a software check, not anatomical validation.

All six remote jobs passed for code commit `59bbbadf459c44039921a9c85132b10ef26c01bb` on 2026-09-26:

| Check | Evidence |
| --- | --- |
| Python 3.10 / 3.12 on Linux / Windows | All four test, lint and packaging jobs passed; [run 36219201946](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36219201946). Windows Python 3.12: 82 passed, 2 skipped (POSIX symlink and separately provisioned model tests); native CreateProcess error 193 reproduced and handled. |
| Blender 4.5.0, Linux and Windows | Both integration jobs passed, official build `8cb6b388974a`; [run 36219201964](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36219201964). |
| Built wheel outside the source tree | Strict 48-marker reconstruction with the official asset passed; synthetic final RMSE below 0.001 mm. |

Both Blender logs contain `BLENDER_BAD_INTERPRETER_PREVENTED`, `BLENDER_EXTERNAL_FIT_IMPORT_CANCEL_PASS` and `BLENDER_SMOKE_PASS`. The script exercises 27-to-48 migration without losing placements/depths/overrides, the Paper 32 profile, rejection of the invalid script-as-interpreter selection before any run starts, environment checks, fitting/import in a Romanian path, marker exclusion and cancellation. The Windows runner uses Windows Server 2025 and external Python 3.12.10. These are headless software checks, not interactive workstation acceptance or scientific accuracy validation.

## Previous evidence: 5.0.0rc1

Local execution on 2026-09-25, Linux x86_64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, trimesh 5.1.0.

| Check | Evidence / status |
| --- | --- |
| Automated numerical/input/pipeline/packaging tests | 59 passed, including the official model integration test; see commands below |
| Official GNM asset identity | SHA-256 matches the pinned asset; 17,821 vertices, 253 identity dimensions |
| Complete reconstruction from official mean-model synthetic markers | Passed; produces statistical/final OBJ, displacement PLY, TXT and JSON |
| Direct neutral-model parity with upstream GNM NumPy implementation | Three seeded coefficient vectors; maximum coordinate deviation below 0.000016 mm; [machine-readable result](upstream_parity.json) |
| Outer holdout evaluation on synthetic official-model markers | Executed; software sanity check only |
| Reconstruction without network | Socket connection entry point blocked in the end-to-end test; runtime fitting contains no downloader |
| Python build and complete add-on ZIP | Built; vendored Python sources compile; final wheel checked outside the source tree |
| Python matrix on GitHub Actions | All four Windows/Linux × Python 3.10/3.12 test/build jobs passed; [run](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36188214492) |
| Blender runtime/headless integration | **Passed in Blender 4.5.0 Linux**, build `8cb6b388974a`: ZIP registration twice, depth update, official model, v3/manual vertex export, external fitting/import and cancellation; [run](https://github.com/vatrion360/GNM-Craniofacial-Approximation-Pipeline/actions/runs/36188214530) |
| Interactive Blender Windows/macOS/Linux acceptance | **Pending** |
| Independent paired skull/face accuracy or recognition | **Not performed; no subject data supplied** |

The linked remote runs tested commit `bd220b93617dd6dd49d5d07124376838be18d052` on 2026-09-25. The Python-only matrix omits the optional official-asset test; that asset is exercised locally and by the dedicated Blender integration job. Blender was unavailable in the local environment, so its runtime check was performed on the GitHub runner. The job log contains both `BLENDER_SMOKE_PASS` and `BLENDER_EXTERNAL_FIT_IMPORT_CANCEL_PASS`.

A synthetic test with targets derived from the same statistical model is expected to fit closely. It is not an empirical accuracy study. The parity result only checks neutral identity evaluation against upstream, not anatomical validity.

## Reproduce engineering tests

```bash
python -m pip install '.[dev]'
# Set GNM_MODEL_PATH to the reviewed official model to include integration.
python -m pytest -q
python -m ruff check cranio addon_v13.py gnm_reconstruct.py tools tests
python -m build
python tools/build_addon.py
```

Optional direct upstream parity (only for development; adds upstream dependencies):

```bash
python -m pip install absl-py 'etils[enp,epath]'
python tools/check_upstream_parity.py --upstream vendor/GNM --npz models/gnm_head.npz --output outputs/parity.json
```

With the model environment variable set, run:

```bash
blender --background --factory-startup --python-exit-code 1 --python tools/blender_smoke.py
```

The ordinary Python test suite does not import `bpy`; passing it cannot establish Blender compatibility. CI includes a Python matrix and Blender 4.5.0 Linux/Windows integration jobs. The latter verify the official model checksum and exercise the ZIP, marker exchange, external fitting/import and cancellation. Linked successful runs provide evidence only for their recorded revision. Set `GNM_EXTERNAL_PYTHON` to the external environment's Python executable to include fitting/import/cancellation in the local Blender script.

## Evidence for 5.2.0a12 / add-on 21.1.0 (unified landmark catalog)

Local execution on Windows 11, Python 3.12 (`.venv`), Blender 5.0, with the reviewed official GNM asset. These are software checks on synthetic geometry, not anatomical validation.

| Gate | Result |
| --- | --- |
| `pytest -q -rs` with `GNM_MODEL_PATH` | 1733 passed, 3 skipped (environment only: POSIX virtualenv symlink, two hosts without symlink creation) |
| Offline regression against the local baseline | `Matched 2 case(s)` |
| `tools/build_addon.py` | `dist/gnm_cranio-5.2.0a12.zip` built |
| Blender 5.0 `tools/blender_smoke.py` | `BLENDER_SMOKE_PASS` (it also runs the craniometry, depth, direction, extended-reference, feature, finalize, fragment, performance, scenario, surface-origin and tissue check modules) |
| Blender 5.0 `tools/blender_catalog_checks.py` | `BLENDER_CATALOG_PASS`; `BLENDER_CATALOG_INIT_PASS: 80 markers, no depth, no marker set, no Table 2 operator` |
| Blender 5.0 `tools/blender_workflow_checks.py` | `BLENDER_WORKFLOW_PASS` |

How the gates are run (PowerShell, from `v21`):

```powershell
$env:GNM_MODEL_PATH=(Resolve-Path models\gnm_head.npz).Path
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -rs
.\.venv\Scripts\python.exe scripts/run_baseline.py --suite examples/regression/suite.json --model models/gnm_head.npz --compare <local baseline>
.\.venv\Scripts\python.exe tools/build_addon.py
$blender = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender_smoke.py
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender_catalog_checks.py
```

The checked-in `baseline/5.0.0rc10` is a Linux snapshot and already differs by about 1e-13 on Windows before any change. Record a local baseline from the unchanged base commit with `--record` and compare against it (see [offline baseline](OFFLINE_BASELINE.md)). `tools/blender_catalog_checks.py` covers a fresh factory-startup Blender with the new ZIP: **Add Missing Markers** yields 80 markers without depths.

Migration of a real pre-catalog scene is checked separately, because it needs a `.blend` saved by the old add-on (commit `5cd5590`, add-on 21.0.10):

```powershell
git worktree add --detach $env:TEMP\gnm-baseline 5cd5590
.\.venv\Scripts\python.exe $env:TEMP\gnm-baseline\tools\build_addon.py
$env:GNM_MODEL_PATH=(Resolve-Path models\gnm_head.npz).Path
& $blender --background --factory-startup --python-exit-code 1 --python tools/make_legacy_scene.py -- $env:TEMP\gnm-baseline\dist\<old add-on ZIP> $env:TEMP\legacy-case
.\.venv\Scripts\python.exe tools/build_addon.py
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender_legacy_scene_checks.py -- $env:TEMP\legacy-case\legacy_case.blend
```

`tools/make_legacy_scene.py` imports nothing from this branch; `tools/blender_legacy_scene_checks.py` prints `BLENDER_LEGACY_SCENE_PASS` only when every check ran (counts, labels, values, B1 legacy confirmation, receipts, review, tissue table, stamp). `tools/select_landmark_candidates.py` reproduces the 32 new vertices; its test is skipped when the model is absent.

## Blender manual acceptance checklist

Run this on each advertised Blender/OS pair and record exact versions, asset hash and outcomes:

- Install only the ZIP; enable/disable/re-enable; ensure no missing `cranio` imports or duplicate handlers.
- Import mm, cm and metre copies of a known mesh; compare calibrated world-mm measurements and source orientation.
- Place/move/delete markers, edit a tissue depth, modify a vertex correspondence, undo/redo, save/reload; confirm marker geometry and v3 export agree.
- Verify v3 round trip preserves bone position, target, manually selected vertex and tissue source; test a legitimate origin point.
- Load model and inspect ghost locations, dual viewports and side convention. Document anatomical correspondence review separately.
- Run external fitting in paths containing spaces and Romanian characters; verify new case folder, successful log/report and imported world-mm mesh alignment.
- Cancel a long run, close/reload the file, and disable the add-on while a run is active. Check process termination, released logs and no stale result import.
- Stop optional preview; confirm timer/handler cleanup and expected UI pauses for expensive previews.
- Repeat with partial skulls, missing mandible, reversed normals, malformed marker data and missing model/dependencies. Failure must be explicit; originals must remain intact.

## Independent scientific validation programme

The [manual validation case ledger](validation_protocol.md) implements the case freeze and reporting steps. Its synthetic checks are not subject-level validation.

1. Define intended population, age range, preservation state and use case before testing. Separate method development from a locked external subject test set. Keep subjects disjoint; do not split vertices of the same subject across train and test and call it independent validation.
2. Acquire appropriately governed, paired skull/face data in a consistent physical frame. Document segmentation, pose, expression, imaging resolution, tissue compression, dental status and missing anatomy. No additional scanning is implied by this software.
3. Have independent specialists annotate predefined bone/skin landmarks with documented definitions. Quantify repeatability/interobserver error and distinguish measured from inferred/mirrored points.
4. Lock correspondence map, tissue sources/directions, regularisation, dense masks, exclusion rules and optional correction settings before evaluating the external subjects. Include rigid-mean and marker-only baselines; perform ablations for each refinement.
5. Evaluate anatomically corresponding landmarks plus region-specific surface distances in mm, with a declared alignment protocol. Separate fitting error from held-out error. Do not permit unconstrained post-hoc registration that erases clinically/anatomically meaningful shape or scale errors.
6. Report subject-level distributions, mean/median/RMSE/p95, signed regional bias where meaningful, failures and uncertainty intervals for aggregate statistics. Use subject-level resampling. Investigate systematic subgroup differences and underrepresented cases without unsupported generalisation.
7. Quantify sensitivity to landmark placement, FSTT choice/direction, missing bone, model/prior selection and scan resolution. Only call a range calibrated uncertainty after testing empirical coverage on unseen subjects.
8. If recognisability is an objective, use a separately designed blinded protocol with distractors and appropriate chance/baseline comparison. Geometric closeness alone does not establish identification performance.
9. Publish the protocol, provenance, exclusions, software/model versions and results. Report unsuccessful cases. Define acceptance thresholds prospectively for the intended application rather than inventing a universal millimetre guarantee.

Until these gates are completed, this is a **release candidate for supervised research**, not a validated forensic identification system or a certified clinical product.
