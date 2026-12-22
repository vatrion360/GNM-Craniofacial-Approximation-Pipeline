# Nose and eye constructions

The `cranio/constructions/` package draws forensic constructions from bone points in
world mm: three for the nose and one for the eyes. The nose constructions are
**diagnostic only**: they are drawn and reported, and the fitted face is compared with
them, but they never move the face. The eye construction (Guyomarc'h et al. 2012) can
**enter the fit**, with one observation per eye, when the case asks for it. The rules,
their registry rows and the verification gate are in
[ANATOMICAL_RULES](ANATOMICAL_RULES.md#construction-rules-and-the-verification-gate).

This is engineering of published constructions, not an anatomical validation of the
reconstructed face.

## The methods

| Method (rule ID) | What it predicts | Inputs | Source state | Use |
|---|---|---|---|---|
| Guyomarc'h et al. 2012 (`eyes_guyomarch_2012`), proportional variant | The most anterior point of each eyeball (oa) | 12 craniometry points: `po`, `or`, `d`, `ec`, `sk`, `dlom`, both sides | Verified on the article PDF supplied by the author | In the fit when enabled |
| Gerasimov, interpretation of Ullrich & Stephan 2011 (`nose_gerasimov_ullrich_stephan_2011`) | Pronasale at the tangent intersection | Bone positions of Nasion, Rhinion, Acanthion and both PiriformAperture markers; skull samples when prepared | Not verified | Diagnostic |
| Rynn 2010 (`nose_rynn_2010`) | Pronasale from the PA/PV regressions | Bone positions of Nasion, Rhinion, Acanthion, Subspinale, Prosthion, Inion, Bregma | Not verified | Diagnostic |
| Tedeschi-Oliveira 2016 (`nose_tedeschi_oliveira_2016`) | Pronasale at the right-angle apex over Rhinion-Prosthion, in the midsagittal plane | Bone positions of Nasion, Rhinion, Prosthion (Acanthion, Subspinale refine the plane) | Not verified | Diagnostic |

The three nose formulas are interpretations of a third-party guide set, rewritten from
their definitions and tested on hand-computed cases; they are **not yet checked on the
primary articles**. Their results always carry the label `source not verified`. The
Tedeschi-Oliveira apex is isosceles, a choice of the source folder: the method only
requires a right angle at pronasale. Gerasimov is computed after the fit, in the fitted
pose frame, as before; its estimate therefore depends on the pose.

### The Guyomarc'h frame

- FH is the least-squares plane through `po_R`, `po_L`, `or_R`, `or_L` (the article's
  four-point plane, not the three-point Frankfort plane of the reference frame).
- *Left* is `po_L - po_R` projected on FH. The article does not specify the sagittal
  orientation; this is an interpretation, and every report row says so.
- *Superior* is the FH normal, signed so that `sk` lies above `or`; an orbit whose `sk`
  is not above its `or` is refused (`sk_L is not above or_L: left/right labels mirrored
  or sk/or misplaced`). *Anterior* is signed by the dacrya: from the porion midpoint
  towards `d`. An `ec` that is not lateral to its `d` is refused too.
- OBH = (sk - or) on the superior axis; OBB = |ec - d|. oa solves three planes: 44.1 %
  of OBH below `sk`, 57.6 % of OBB lateral of `d`, 51.3 % of OBH anterior of `dlom`.
- An OBH or OBB outside the article's sample range is noted (for example
  `OBH_L = 50.0 mm outside the article sample range [28.4, 45.6]`), not refused.
- The published standard errors (1.4 mm superoinferior, 1.3 mm mediolateral, 2.3 mm
  anteroposterior; 375 living adults, French clinical CT) are **reference text only**.

## Putting the eyes in the fit

The eyes enter the fit only when every condition below holds; otherwise they stay out
and the report says why.

1. **The 12 orbital points.** In the craniometry panel, **Add Extended Bone References
   (+16)** adds `sk_R`/`sk_L` (supraconchion, "The highest point on the orbital rim") and
   `dlom_R`/`dlom_L` ("The deepest point on the lateral orbital rim") beside `po`, `or`,
   `d` and `ec`. Place all 12 on a **registered bone source** and confirm each one. A
   point counts only when it is `observed`, its definition is reviewed and its bone
   source is current (the geometry hash at placement equals the current one). Markers
   never stand in for these points (`MidSupraorbital_*` is not `sk`).
2. **Both sigmas.** In **Eyes (Guyomarc'h 2012)**, enter `σ anteroposterior (mm)` and
   `σ frontal plane (mm)`. Both are empty (0) by default: nothing is assumed, and an eye
   without them reports `sigma not entered`.
3. **Eyes in the fit.** Tick **Eyes in the fit**. The setting and the sigmas live in the
   craniometry document, block `feature_rules.eyes_guyomarch_2012` (`in_fit`,
   `sigma_ap_mm`, `sigma_frontal_mm`). With the defaults the block is omitted, so a case
   that never used the eyes keeps its document and SHA-256.
4. **A declared adult age.** Its lower bound must be at least 18 years (the article
   sample is 18-95). It opens the rule and nothing else: it does not move the eye targets
   and does not age the face. In Blender it comes from one of two places, and the panel
   says which:
   - **the Case step**: years typed in **Declared age interval**, as `30`, `30-35`,
     `30 years` or `30 de ani`. Any other text (`adult`, `>50`) is not guessed;
   - **an age file** named in **Age assessment JSON** (the case's
     `age_at_death_estimate`). A chosen file decides alone, even before it is read. It is
     read only by explicit actions: tissue **Apply**, the marker export and the guided
     **Run diagnostics**. The live preview and the panel use the declaration last read,
     and only while the scene still names that file.

   An unreviewed estimate (the Case step age always is one), or an upper bound above 95
   years, is noted in the eye rows, not refused.

The exported marker CSV v4 carries the craniometry document and the age, so the CLI
needs no extra option: `python gnm_reconstruct.py --input markers.csv ...` rebuilds the
same eye observations (or pass `--craniometry craniometry.json`). Each eye becomes one
`FULL` observation on its corneal-apex vertex (17303 left, 17689 right, official GNM v3
topology only), with the construction's anterior axis as normal, `σn` = the
anteroposterior sigma and `σt` = the frontal-plane sigma. Eye observations never count
towards the marker minimum.

**Different ages give different fits.** A CLI `--case-metadata` file whose age the
package does not carry can put the eyes in the CLI fit although Blender left them out
(no age was read there). The CLI report records the declaration it read; give both
sides the same one. A CSV and a case file that declare different ages are refused,
except that a documented age replaces one typed at the Case step
([AGE_CONTEXT](AGE_CONTEXT.md)).

**Live preview and the age.** Editing the Case step age asks for a new live fit while
the eyes are in the fit. Editing the age file does not refresh the live preview until an
explicit action reads it again (the preview never reads files). Run Apply, the export or
diagnostics after changing it.

## Report rows

The CLI JSON report has `feature_constructions.eyes` (left, then right) and
`feature_constructions.nose` (Gerasimov, Rynn, Tedeschi-Oliveira); the text report
prints the same rows. Blender shows the same content in the live panel (the eye lines in
**Eyes (Guyomarc'h 2012)**, the layer lines under **Constructions**), read from the last
preview result.

### Eye rows

| Field | Meaning |
|---|---|
| `side`, `label` | `L`/`R`; `Guyomarch2012_OculusAnterius_Left` / `_Right` (the solver label) |
| `status` | `in_fit`, `not_in_fit` or `excluded` (removed by `--exclude-outliers`) |
| `reason` | Why the eye is not in the fit; null in the fit |
| `predicted_mm` | The oa target in world mm |
| `fitted_mm` | The corneal vertex of the **exported face** (`face.obj`), world mm |
| `residual_axes_mm` | Fitted minus predicted on the `superoinferior`, `mediolateral` and `anteroposterior` axes of the construction |
| `z` | The C1 z of the eye observation in the solver fit |
| `axes`, `measures` | The Guyomarc'h axes; OBH, OBB per side and the FH fit RMS |
| `notes` | The sagittal interpretation, sample-range and age notes; with profile refinement, that `fitted_mm` comes from the refined face while `z` is the solver's |
| `source` | `source verified` / `source not verified` |

The reasons an eye stays out:

| Reason | What to do |
|---|---|
| `eyes not enabled for the fit` | Tick **Eyes in the fit** (or leave the eyes out) |
| `sigma not entered` | Enter both sigmas |
| `bone point refused: sk_L (definition not reviewed), ...` | Place, confirm or re-place the named points; `missing or stale bone source` means the source geometry changed or the CSV has no current manifest |
| `construction failed: ...` | The 12 points give no valid frame (mirrored or misplaced labels, coincident porions) |
| `age not declared` | Enter the age in years at the Case step, or choose an age file that names a range, and run diagnostics. For a CSV that was not reviewed in Blender, `--case-metadata` can give the age to the CLI. A reviewed case goes back to Blender: the eyes would change the reviewed face |
| `declared age below 18 years` | The rule is valid for adults only: leave the eyes out |
| `missing: ...` | A point of that side is absent |
| `rule not authorized for the fit: ...` | The registry row lost its verified source or tested implementation |
| `excluded by --exclude-outliers (z = ...)` | The CLI removed the eye as the worst flagged observation |

When the eyes are enabled but an eye stays out, the CLI also adds one warning naming
each such eye and its reason. A C1-flagged eye blocks finalize and the guided Accept
step like a flagged marker, but its message names its own remedy (an eye observation
cannot be repositioned or excluded with a reason): `Guyomarc'h eye observation exceeds
its fit limit: check the 12 orbital points and the eye sigmas, or turn the eyes off`.

### Nose rows

| Field | Meaning |
|---|---|
| `method`, `source` | The rule ID; always `source not verified` in this release |
| `predicted_mm` | The predicted pronasale, world mm (null when the construction is unavailable) |
| `deviation_mm` | Pronasale of the fitted face (vertex 12296, official topology only) minus the prediction: `norm`, `world` and `axes` (on the construction's own axes: Rynn `anterior`/`inferior`/`lateral`, Tedeschi-Oliveira `anterior`/`superior`/`lateral`, Gerasimov `superior`/`anterior` of the fitted pose) |
| `axes`, `measures`, `primitives`, `missing`, `notes` | The construction itself; `notes` say where the Gerasimov upper tangent came from |

The deviation describes how far the statistical face lies from each construction. It is
not an error of the face: none of these constructions is ground truth.

## The construction layer in Blender

Each preview result redraws one collection per method and case,
`GNM_CONSTR_<method>_<case>`: points as 1 mm empties, segments and plane outlines as
edge-only meshes, so a construction never blocks a bone pick. The layer is cleared when
the preview stops or the add-on unloads, and it never enters the fit, the face export or
the bone sources. It replaces the former cyan Gerasimov ghost.

The layer has **one toggle per method** under **Constructions**; it ignores **Show GNM
Ghosts**, which still controls only the marker ghosts. The eye layer is drawn only while
the eyes are in the fit. Scenes with their own collections (another case, a Full Copy)
have their own layers; scenes that share collections (a Linked Copy) share one.

The live preview stays within its 100 ms budget with the eyes and all layers on: its
snapshot reuses a bone source's geometry digest until that source changes or the frame
changes, so a large skull is hashed once rather than at every refit. Finalize, the
offline fit, diagnostics and the exports always hash the current geometry.

## Limits

- The corneal-apex vertices 17303/17689 and the porion-based sagittal orientation await
  the author's confirmation, as listed in the design.
- No gaze direction, no eye-shape control and no population restriction: the article has
  no ethnicity data; its sample is described in the report.
- A full left/right relabelling of all 12 points is not detected on its own; check the
  labels against the skull.
- Only one Guyomarc'h variant (proportional) is implemented; the article's regressions
  and the other eye and nose methods of the guide set are not.
