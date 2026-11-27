# Marker CSV v3 and v4

Version 4 (5.3.0a1) adds the sigma, constraint and normal columns of the unified solver ([below](#csv-v4-sigma-constraint-and-normal)). Everything on this page about v3 applies to v4, which is v3 plus six columns.

CSV coordinates are **skin targets** in millimetres in the Blender world frame. Bone landmarks are separate columns. The pipeline does not silently convert units or infer bone positions by subtracting a population average.

```csv
# gnm-marker-csv v3
# {"version":3,"units":"mm","coordinate_space":"world","model_sha256":"<64-character model SHA-256>"}
label,vertex,placed,x,y,z,weight,bone_x,bone_y,bone_z,tissue_depth_mm,tissue_source
Nasion,12319,1,0,100,26,1,0,100,20,6,"Operator-reviewed source and measurement definition"
```

The numeric example is illustrative, **not a recommended tissue depth**.

| Field | Contract |
| --- | --- |
| `label` | Unique nonempty catalog ID (old labels are read through aliases) or operator label |
| `vertex` | Explicit nonnegative vertex index; manual Blender picks survive export |
| `placed` | `1` or `0`; the origin is a valid placed point |
| `x,y,z` | Finite target coordinates; required for placed rows |
| `weight` | Explicit multiplier w in `(0,1]` of the marker's precision (precision w/σ²), default 1; not a confidence probability. In v4 it holds only a weight the user set (or the face-origin factor). From v1-v3 files only the face-origin factor is kept; the catalog confidence weights are ignored by the fit |
| `bone_x,bone_y,bone_z` | Either all present and finite, or all absent |
| `tissue_depth_mm` | Optional nonnegative value; when bone coordinates are present, must match target distance within 0.05 mm |
| `tissue_source` | Review note citing study/table/landmark definition or explicit operator assumption |
| `use_for_fit` | Optional `1`/`0`; default `1`. A placed row with `0` is retained in metadata/bone diagnostics but excluded from pose and identity fitting |
| `bone_status` | `observed`, `reconstructed`, `inferred`, or `unspecified` (default); records repaired/mirrored or missing bone |
| `mapping_reviewed` | Optional `1`/`0`; blank means not recorded. `--strict` rejects explicit `0` for included targets |
| `mapping_source` | Candidate-map revision or `operator-selected`; describes the skin correspondence, distinct from tissue provenance |
| `marker_notes` | Operator notes on placement, measurement direction, restoration and assumptions |

The additional columns are backward-compatible additions to v3. Older v3 files remain readable; missing review fields are not invented. New exports include case notes and cranial-modification status. Per-row sources determine which tissue values were actually used.

`model_sha256` identifies the **actual model archive**, including topology. It is checked when supplied and required by `--strict`. The metadata may carry acquisition, observer and tissue-table details; it is copied to the run report. Avoid direct identifiers in shared case metadata.

Suggested case metadata: case pseudonym, scan modality/resolution, source units, known calibration measurement, observer ID, placement date, tissue study DOI/table, measurement direction, cohort applicability, mean vs individual estimate, tissue variance/measurement repeatability, damaged/mirrored regions and manual assumptions. A single free-text citation is not proof that the selected value/landmark is appropriate.

## Marker catalog: one set of 80 positions

`cranio/data/landmarks.json` is the single source for a marker's identity, scientific name, abbreviation, type, side, mirror partner, definition, GNM vertex and old labels. There is **one marker set of 80 positions**: the 48 positions of earlier versions, renamed to scientific names with `_Right` / `_Left`, plus 32 positions from the author's craniometric landmark table. The former Extended 48, Paper 32 and Legacy 27 selector is gone. The catalog is a menu, not a checklist: a case needs only the markers it uses (see below). Midline points have no suffix; right is negative x in GNM.

"Existing" keeps the vertex of earlier versions (Pogonion is 12261, see the [PDF protocol](PDF_PROTOCOL.md)). "New" is a candidate chosen by geometric rules on the neutral GNM template; `tools/select_landmark_candidates.py` reproduces all 32 vertices exactly, and the historical output stays in `docs/superpowers/specs/2026-11-23-landmark-candidates.json`. T is the type from the author's table; a dash means the position is not in that table. Condylion (`co_R` / `co_L`) is also in the catalog, as a bone reference without a GNM vertex.

| ID (right / left) | Abbr. | T | GNM vertex | Old label (alias) | Status |
|---|---|---|---|---|---|
| `Nasion` | n | I | 12319 | — | existing |
| `Rhinion` | rhi | I | 12310 | — | existing |
| `Glabella` | g | II | 12337 | — | existing |
| `Pogonion` | pg | III | 12261 | — | existing |
| `Gnathion` | gn | III | 12258 | — | existing |
| `Gonion_Right` / `Gonion_Left` | go | II | 8737 / 2609 | `Gonion_Dr` / `Gonion_St` | existing |
| `Ectoconchion_Right` / `Ectoconchion_Left` | ec | II | 7426 / 1298 | `Orbita_Dr_Ext` / `Orbita_St_Ext` | existing |
| `Dacryon_Right` / `Dacryon_Left` | d | I | 11027 / 4899 | `Orbita_Dr_Int` / `Orbita_St_Int` | existing |
| `MidSupraorbital_Right` / `MidSupraorbital_Left` | mso | II | 7566 / 1438 | `Supraorbitale_Dr` / `Supraorbitale_St` | existing |
| `Infraorbitale_Right` / `Infraorbitale_Left` | io | — | 9903 / 3775 | `Infraorbitale_Dr` / `Infraorbitale_St` | existing |
| `Zygion_Right` / `Zygion_Left` | zy | III | 10002 / 3874 | `Zygion_Dr` / `Zygion_St` | existing |
| `Alare_Right` / `Alare_Left` | al | III | 10105 / 3977 | `Alare_Dr` / `Alare_St` | existing |
| `Eurion_Right` / `Eurion_Left` | eu | — | 7765 / 1637 | `Eurion_Dr` / `Eurion_St` | existing |
| `Vertex` | v | III | 12398 | `Vertex_VarfCap` | existing |
| `Nasospinale` | ns | — | 12298 | `Nasospinale_BazaNas` | existing |
| `Prosthion` | pr | II | 12276 | `Prosthion_BuzaSup` | existing |
| `Acanthion` | ans | — | 12297 | — | existing |
| `PiriformAperture_Right` / `PiriformAperture_Left` | pa | — | 10215 / 4087 | `Piriform_Dr` / `Piriform_St` | existing |
| `Supraglabella` | sg | — | 12335 | — | existing |
| `Midphiltrum` | mp | — | 12274 | — | existing |
| `Infradentale` | id | II | 12284 | `Infradentale_BuzaInf` | existing |
| `Supramentale` | sm | II | 12266 | — | existing |
| `Menton` | me | III | 12346 | — | existing |
| `FrontalEminence_Right` / `FrontalEminence_Left` | fe | — | 7073 / 945 | `FrontalEminence_Dr` / `FrontalEminence_St` | existing |
| `Orbitale_Right` / `Orbitale_Left` | or | II | 10880 / 4752 | `Suborbitale_Dr` / `Suborbitale_St` | existing |
| `InferiorMalar_Right` / `InferiorMalar_Left` | im | — | 7529 / 1401 | `InferiorMalar_Dr` / `InferiorMalar_St` | existing |
| `LateralOrbit_Right` / `LateralOrbit_Left` | lo | — | 7600 / 1472 | `LateralOrbit_Dr` / `LateralOrbit_St` | existing |
| `Supraglenoid_Right` / `Supraglenoid_Left` | sgl | — | 11114 / 4986 | `Supraglenoid_Dr` / `Supraglenoid_St` | existing |
| `Ectomolare_Right` / `Ectomolare_Left` | ecm | III | 7491 / 1363 | `SupraM2_Dr` / `SupraM2_St` | existing |
| `Midmasseter_Right` / `Midmasseter_Left` | mm | — | 11258 / 5130 | `Midmasseter_Dr` / `Midmasseter_St` | existing |
| `SubM2_Right` / `SubM2_Left` | ecm2_inf | — | 10025 / 3897 | `SubM2_Dr` / `SubM2_St` | existing |
| `Asterion_Right` / `Asterion_Left` | ast | I | 8469 / 2341 | — | new |
| `Auriculare_Right` / `Auriculare_Left` | au | II | 11007 / 4879 | — | new |
| `Basion` | ba | II | 12432 | — | new |
| `Bregma` | b | I | 12395 | — | new |
| `Coronale_Right` / `Coronale_Left` | co | III | 9805 / 3677 | — | new |
| `FrontomalareAnterior_Right` / `FrontomalareAnterior_Left` | fma | III | 7638 / 1510 | — | new |
| `FrontomalareOrbitale_Right` / `FrontomalareOrbitale_Left` | fmo | II | 10838 / 4710 | — | new |
| `FrontomalareTemporale_Right` / `FrontomalareTemporale_Left` | fmt | III | 7462 / 1334 | — | new |
| `Frontotemporale_Right` / `Frontotemporale_Left` | ft | II | 8400 / 2272 | — | new |
| `Incision` | inc | II | 12282 | — | new |
| `Inion` | i | II | 12436 | — | new |
| `Lambda` | l | I | 12444 | — | new |
| `Mastoidale_Right` / `Mastoidale_Left` | ms | II | 8980 / 2852 | — | new |
| `Maxillofrontale_Right` / `Maxillofrontale_Left` | mf | I | 6646 / 518 | — | new |
| `Opisthion` | o | II | 12441 | — | new |
| `Opisthocranion` | op | III | 12460 | — | new |
| `Porion_Right` / `Porion_Left` | po | II | 11154 / 5026 | — | new |
| `Subspinale` | ss | II | 12283 | — | new |
| `Zygomaxillare_Right` / `Zygomaxillare_Left` | zm | III | 7540 / 1412 | — | new |
| `Zygoorbitale_Right` / `Zygoorbitale_Left` | zo | II | 10878 / 4750 | — | new |

### Old labels (aliases)

Every old label in the table above is an alias of its catalog ID. One function, `canonical_label`, resolves aliases at each reading boundary: CSV v1, v2 and v3, case metadata (face origins, directions, reviews, proposals), tissue tables, direction manifests, reviewed maps, placement files and the open-time scene migration. Export writes catalog IDs only. `LANDMARKS_V11` / `LANDMARKS_V12` stay frozen, to decode v1/v2 indices; their labels pass through the aliases.

## No default tissue depths

No depth is built in: the user enters the value of every marker. Earlier versions pre-filled depths (5.0 mm and the VAR 2026 Table 2 values) and could not tell an automatic value from one entered deliberately. Removed: the marker sets Paper 32 and Legacy 27, **Apply Table 2 Tissue Depths**, the bundled tables `legacy_hardcoded.json` and `var2026_table2.json`, `landmark_vertex_map.json`, `build_landmark_map.py` and `tools/verify_tissue_migration.py`. Tables you supply yourself (`cranio.tissue`, an explicit file path) still work. The dense-region and scalp offsets (`brow_median` 5.0, `punte_nazala` 3.0, `zigomatic` 8.5, `infraorbital` 7.0, `barbie` 10.0, `scalp` 5.0 mm) are not marker values; they moved unchanged to `cranio/data/dense_regions.json`.

## What a "used marker" means

A marker is **used** when it is placed, has an entered depth and is included in the fit. Only used markers enter the fit, the minimum counts (at least 4 placed constraints, at least 3 complete non-collinear targets) and the guided-workflow checks.

| State of the marker in the case | In the fit | What the guided flow asks |
| --- | --- | --- |
| Not placed, or absent from the scene | no | nothing |
| Placed on bone, no depth | no | "to complete", informative only; never blocks export |
| Placed, depth entered, included (**used**) | yes | correspondence review, then σ, direction and source; blocks export when incomplete |
| Placed, depth entered, explicitly excluded | no | the written reason for the exclusion |

A marker without a depth is informative only. **Add Missing Markers** adds the absent rows as unplaced, so it adds no requirements, and a guided case does not turn red because of the new positions.

## Old values and how to confirm them

Scenes and CSV files written before the catalog may hold depths that the software filled in automatically (source `legacy-unvalidated`, or the Table 2 source string `Rangel-de Lazaro et al. 2026, Table 2 p.30; DOI:10.4995/var.2024.24796; normal female; Southwestern Native American; Rhine 1983 via Taylor 2001`). Such a value cannot be told from a deliberate one, so it is treated as **old, unconfirmed** (Romanian: "veche, neconfirmată"):

- it stays visible with its number and is never deleted;
- it stays out of the fit and does not position the preview target; the marker behaves as "placed, no depth";
- at step 5, **Confirm** keeps the value and its source as an entered value for the selected marker, and **Confirm all legacy values** (the count is shown) does the same for all of them;
- editing the value by hand confirms it implicitly;
- a depth with a documented source counts as entered by the user.

**No source is not a confirmation.** Older code also wrote rows with no source: a step 4 marker copied from craniometry got 0.0 mm and the source `unspecified`. A depth whose source is empty or `unspecified` (spaces and letter case ignored) is never entered automatically. Above 0 mm it is shown as an old, unconfirmed value, as above; at 0.0 mm the marker is simply "placed, no depth", with no legacy value shown. The value and the source are kept either way.

An old default depth of 5.0 mm that was never written, on a placed marker, appears as an unconfirmed legacy value. Unplaced markers carry no old default depth, because it was never applied to them. The same rule applies at every reading boundary: the opened scene, an imported CSV v3 and case metadata.

**Offline fit (CLI).** `gnm_reconstruct.py` applies the same rule to a CSV v3. A placed row whose source is automatic (`legacy-unvalidated` or the Table 2 string), or empty / `unspecified` with a depth above 0, is fitted only if the metadata `confirmed_legacy_depths` lists it, or if you pass `--accept-legacy-depths` (`PipelineConfig.accept_legacy_depths`). Otherwise it is skipped with the reason `unconfirmed legacy depth`: it appears under `skipped` and in the warnings of the run report. If too few markers remain, the run stops with an error that names the option. A depth replaced through `--tissue-table` / `--tissue-labels` is no longer the old value and is fitted. `--strict` rejects these rows outright, both automatic sources included, even when confirmed. A row with no source and an explicit 0.0 mm is the placeholder older craniometry copies wrote: it is skipped with the reason `depth not entered (0.0 mm placeholder)` unless `confirmed_legacy_depths` lists it or you pass `--accept-legacy-depths`. A row with no depth at all is fitted as before; `--strict` rejects it as an undocumented source. The standalone analyses `python -m cranio.evaluation`, `python -m cranio.uncertainty` and `python -m cranio.linear_uncertainty` apply the same rule through the same shared check and take the same `--accept-legacy-depths` option. Exports from this add-on list every entered depth that needs it in `confirmed_legacy_depths`, so they fit without the option.

## Scene migration on open

A scene saved by an older add-on is migrated once when it is opened; afterwards it carries the stamp `gnm_landmark_catalog`. The migration is journaled: if it fails, the scene is rolled back exactly as saved, and it can be retried. Marker labels and objects (`GNM_OS_`, `GNM_PIELE_`, `GNM_BAT_`) are renamed to catalog IDs, together with every scene key that refers to a label (correspondence, craniometry links, proposal queue, guided state, recorded articulation poses). Review digests are preserved: renaming alone invalidates no correspondence, diagnostic, acceptance or second review. No value is deleted. Proposal snapshots and pending articulation previews made before the migration must be regenerated.

## Anatomical review required

The 32 new vertices are candidates (`candidate_needs_review`); the inherited 48 stay `inherited_needs_review`. Do not treat any vertex as a validated bone/skin correspondence. Each of the following **needs anatomical review**:

1. **Basion and Opisthion** have no natural skin point. Their candidates lie on the nape, on the horizontal posterior ray, 7.6 mm apart. If the author's literature measures differently, only the rule and the two vertices change.
2. **Auriculare**: the skin directly over the meatus is covered by the auricle. The candidate is on the pretragal attachment line, about 16 mm anterior.
3. **Porion** is on the surface of the concha (the GNM ear).
4. **Near pairs**: Frontomalare Orbitale and Frontomalare Anterior (about 3.5 mm), Zygoorbitale and Orbitale (2.9 mm), Subspinale and Midphiltrum (2.0 mm), Incision (stomion) and Infradentale (6.4 mm).
5. **Ectoconchion and Dacryon** sit on the eye corners (exocanthion and endocanthion, official GNM landmarks 36 and 39), not above the bony margin.
6. **Prosthion (12276) and Infradentale (12284)** are in the `upper_lip` / `lower_lip` groups, declared protected.
7. **Template tilt**: the GNM template is tilted -8.2 degrees from the Frankfurt horizontal; the selection rules account for it.

Skin chords on the template, for plausibility: n-b 117.2 mm; b-l 116.2; g-op 194.0 (head length); ft-ft 101.3; fmt-fmt 115.1; eu-eu 155.6; zy-zy 135.4.

## Validation

V3 exports are written to a temporary file beside the destination, closed and
read with the same CSV validator as the offline pipeline before atomic replacement.
Serialization, validation or replacement failures preserve the previous destination
and remove the temporary file. An empty or partly placed session can still be
exported; model bounds, fit sufficiency and scientific review remain separate checks.
Legacy v2 writing also uses atomic replacement; its legacy-index validation remains
the reader's responsibility because it requires a mapping.

The reader rejects duplicate labels or included target vertices, unknown legacy encodings, incomplete/malformed metadata, non-finite coordinates, incompatible units, invalid weights and inconsistent bone/skin distances. The pipeline additionally checks included vertex bounds, at least four usable noncollinear targets, file collisions and the model hash. Documentation-only rows are retained in `marker_metadata.marker_records`; they do not enter the fitting arrays.

Three markers may orient a preview, but do not make a well-constrained approximation. Four is a numerical minimum, not an anatomical sufficiency criterion. Anatomically distributed midline and bilateral points are required for meaningful review.

### CSV v3 metadata added by the unified catalog

| Key | Content |
| --- | --- |
| `unused_bones_mm` | Bone points `[x, y, z]` of markers that are placed but have no entered depth, by label. These markers are exported with `placed=0` (no skin target); the reader takes their bone points from this metadata. |
| `legacy_depths` | Unconfirmed legacy values, by label: `depth_mm`, `source` and `target_mm`. They stay unconfirmed on import. |
| `confirmed_legacy_depths` | Catalog IDs of entered depths whose source alone would leave them unconfirmed (an automatic legacy source, or no source): the user confirmed or typed them. They are entered values again on import, and the offline fit uses them. |

The reader accepts old labels through aliases, and export writes catalog IDs only. The columns are unchanged. In Blender, **Import marker bone points (CSV v3)** restores bone points from `unused_bones_mm`. The offline fit applies the confirmation rule above. Exports no longer carry `tissue_reference`: no Table 2 depth is applied, so it described nothing in the file.

## CSV v4: sigma, constraint and normal

A v4 file starts with `# gnm-marker-csv v4` and has the v3 columns plus:

| Field | Contract |
| --- | --- |
| `sigma_n_mm` | Uncertainty along the surface normal, in mm, above 0. An empty cell (or 0) means not entered |
| `sigma_t_mm` | Uncertainty in the tangent plane, in mm, above 0. May be empty for `NORMAL` and `MINIMUM`; not entered for `FULL` otherwise |
| `constraint` | `FULL` (3 directions: normal and both tangents), `NORMAL` (the normal direction only; the tangent is free) or `MINIMUM` (the normal direction, active only while the skin is short of the target). **An empty cell is read as `FULL`.** |
| `normal_x`, `normal_y`, `normal_z` | Surface normal; all three or none, length at least 0.5. Required when σn differs from σt or the constraint is not `FULL`. When missing, the normal is derived from the bone point to the target (depth above 0); otherwise the marker is skipped with a stated reason |

No sigma is ever assumed: a marker with no sigma is skipped with the reason `sigma not entered` and the report lists it, as for a marker with no depth. The weight of a marker is w/σ², so the effective sigma is σ/√w. The metadata of a v4 file records the fit settings used at export (`fit_settings`: prior multiplier, demographic prior weight when a prior is selected, identity subspace, digests of the prior and of the craniometry document), a `sigma_declaration` list when a case-wide sigma was declared, and the exported craniometry document. The CLI warns when its own settings differ from the recorded ones.

**Case-wide declaration.** A v1-v3 file has no sigma. The CLI needs `--sigma-n-mm X --sigma-t-mm Y` (both above 0, together; refused on a v4 file and on a guided-workflow file that carries its own sigma); the report records the source as declared by the user for the whole case. Without it the fit is refused and the message names both ways: the declaration or a v4 re-export. In Blender, **Declare Case Sigma** fills the markers that still have no sigma, keeps those already entered and records each declaration.

**Guided-workflow files** (v3 `manual_donor` or v4) carry the sigma, constraint and normal of each marker in `meta.workflow`; the CLI reads them from there.

**Flagged markers.** The solver does not remove markers. A marker whose z (the residual in units of its sigma) exceeds 4.03 (`FULL`) or 3.29 (`NORMAL`, `MINIMUM`) is flagged: the CLI status becomes `needs_review`; with `--exclude-outliers` the worst one is removed, refitted and reported, and so on. In Blender a flagged marker blocks the exports that produce a face until it is repositioned or excluded with a written reason.

**Chords with a confirmed sigma.** A reviewed craniometry chord enters the fit only with a sigma of its own (confirmed by the user); a chord without sigma is skipped with its reason. The legacy 2 mm default counts as unconfirmed until the user confirms or changes it.

**Donor replay.** A signed guided case made with the earlier donor method (revisions 1-4) reproduces its signed face through `python -m cranio.donor_fit` (Blender does it automatically while the inputs match the signature). `gnm_reconstruct.py` on such a file gives the solver face and warns, in the console and the report, naming `python -m cranio.donor_fit --input <csv>`. Replay of a real 21.0.10 case matches within 1e-6 mm, not byte for byte.

**Retired options.** `--regularization`, `--lambda-*`, `--max-iter`, `--local-correction`, the dense options, `--measurement-weight`, `--depth-weighting` and the others in the [CHANGELOG, section 5.3.0a1](../CHANGELOG.md) stop with an explanation.

## Legacy migration

v1/v2 `gnm_landmark_index,x,y,z` remain supported. Encoded indices are decoded using the inherited tables, including the historical Rhinion correction. `(0,0,0)` retains its old unplaced meaning; v1 has no unit metadata and therefore assumes world mm with a warning. These formats cannot preserve arbitrary manual picks or bone coordinates.

For an existing `.blend`, install the new ZIP, select the reviewed model, inspect every target/direction, document tissue sources, then export v4. Do not relabel a v1 file as v3: missing information cannot be recovered reliably. Legacy CSVs cannot drive the offline nasal bone diagnostic.

**Add Missing Markers** preserves placed objects, manually entered depths and manual vertex selections. The default Pogonion candidate changes from the lower-lip vertex 12284 to chin candidate 12261. Explicit v3/manual indices remain authoritative; review existing cases deliberately. New sites need anatomical review; the PDF does not supply GNM correspondences. See [PDF protocol](PDF_PROTOCOL.md).

## Additional v3 provenance fields in 5.0.0rc4

Optional `bone_source_id`, `bone_source_geometry_sha256`, `bone_anatomy` and `articulation_reviewed` (0/1) link each placement to an evaluated observed source. CSV metadata contains the source manifest, raw file hashes, transforms and case/observer/protocol IDs. Missing fields remain readable for migration; frozen protocols require complete provenance. Quoted multiline notes are retained; duplicate headers are rejected. Reviewed reusable JSON maps and precedence are specified in [SCIENTIFIC_HARDENING](SCIENTIFIC_HARDENING.md).

## Direction provenance in 5.0.0rc5

The optional `marker_orientation` metadata preserves the applied local-normal estimate and current direction for each placed marker, with source hash, radius, diagnostics and UTC time. Manual point/direction edits are flagged by `matches_current_marker=false`. It survives offline report export without changing CSV coordinate fields or the fitter. See [MARKER_NORMALS](MARKER_NORMALS.md).

## Manual depth adjustments in 5.0.0rc9

Optional `marker_depth_adjustments` metadata maps marker labels to a history of
manual percentage edits (UTC, operation, percentage, before/after mm and previous
tissue source). The edited values are already reflected in placed targets and
depths. The offline pipeline must not apply the percentage again. This provenance
does not validate an anatomical or BMI relationship. See [the Blender workflow](MARKER_DEPTH_ADJUSTMENT.md).


## Optional extended bone-reference metadata (A4.1)

The opt-in catalogue stores additional bone records inside `craniometry` metadata,
not as new skin-target CSV rows. Definition text/source and review state accompany
each new position. CSV v3 and the original marker sets remain unchanged. Earlier
software may reject the newly registered bone codes; use the updated package for
extended documents. See [the catalogue and workflow](EXTENDED_BONE_REFERENCES.md).

### Optional reference-frame snapshot

A4.2 adds `craniometry.reference_frame` only after explicit frame computation.
It retains world-mm transforms, selected bone observations/configuration, provenance,
residuals and optional conditional placement sensitivity. Blender marks changed
inputs `stale` on export and blocks their use for views/captures. This metadata
does not transform CSV targets or change offline fitting. See [reference-frame
workflow](REFERENCE_FRAME.md); old CSV formats and frame-free exports are unchanged.

### Feature bone references (A4.3)

Explicit feature initialization adds `pr`, `pg`, `go_R`, `go_L` to craniometry
metadata, with reviewed bone definitions and existing-marker associations. It
adds no skin-target CSV rows and no default fit constraints. New codes require
the updated reader; old CSV formats remain readable. Feature results are a
separate, explicitly generated `skull_features.json`, not automatically applied
to fitting. See [cranial feature protocol](CRANIAL_FEATURES.md).
