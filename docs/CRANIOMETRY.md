# Cranial measurements and reviewed skin-distance controls

Interchange protocol `table3-chords-v1`. Manual donor distance controls are available from add-on 21.0.8.

## Using a measured length without tissue markers

From 21.0.10, choose **Add missing counterpart markers** in step 3 or 4 to populate missing placements from a saved case. Dacryon right and left correspond to the medial orbital bone sites. For an uncatalogued counterpart, choose the step 4 marker for the case and apply the placement. The step 4 list **Placed points from Craniometry** also shows the bone-only sites.

In a case signed with the earlier donor method, the manual donor fits each included full 3D target at the peg tip by default. A normal-only target fixes the projected position, and a minimum target sets a lower bound. A target incompatible with an enabled protected region is flagged during diagnostics. Disabling **Fit skin to marker tips** restores the weighted solution. Historical exported CSVs select their recorded solver.

Every distance with **Use in fit** ticked enters the fit with its own tolerance σ, once you have entered it. There is no separate switch and no global strength. Its target is a length on the skin: the measured bone chord plus the case adjustment. Neither endpoint requires a tissue marker.

1. In step 3, initialize the bone references. Select a catalogued reference or enter a name and choose **Add case point**. Place each endpoint on the observed skull and confirm its definition and position.
2. Select a measurement and choose **Add distance from selected measurement**. Its two bone points are editable. Either can be a case point. The panel shows their straight-line distance in world millimetres.
3. Choose two vertices on the GNM surface. **Pick on donor** uses the GNM head loaded in step 6. You can also enter its zero-based vertex indices. These endpoints are independent of the tissue marker list.
4. Set the signed length adjustment and tolerance. The target on the skin equals the measured bone length plus this adjustment. Zero requests the measured length itself, a negative adjustment a shorter one; on a right–left distance neither leaves room for soft tissue at the ends, so the Craniometry step and the offline report warn about both. The operator supplies this case-specific relationship. The software does not estimate a tissue correction from the bone endpoints.
5. Preview and run the diagnostics in step 6 to see the target, fitted length and signed residual. The distances are solved together with the markers, the pose and the identity, so they compete with the markers and with each other; the tolerance controls their influence. The same inputs are written to CSV v4 for the offline fit.

Placing Nasion, Glabella, Nasospinale, either Eurion or either Zygion also places the corresponding step 4 bone marker. Catalogued extended references with an existing counterpart use that marker. Check the construction used for Nasospinale. In step 4, review the normal and expand **Values for this marker** to enter its data. An independent step 4 placement is preserved with a message. Choose **Apply this position to step 4** to replace it. Clearing the measurement leaves its copied marker available.

The catalogue follows Table 3 in the supplied article,
[DOI 10.4995/var.2024.24796](https://doi.org/10.4995/var.2024.24796), which attributes
definitions to White, Black & Folkens (2012), *Human Osteology*, third edition.
The article's numbers describe its specimen, which has intentional cranial
modification. **None is a default, population mean or fitting target.**

The full White text has not been independently verified for this implementation.
The operator must select and record the osteometric convention before casework.
[CoRA's public measurement protocol](https://docs.coracore.org/en/latest/print_cora_docs/)
was used to cross-check names and to identify convention differences below.

## Catalogue and anatomical limits

All values are **3-D straight-line endpoint distances in world millimetres**.
The operator localizes extrema, reviews the midsagittal plane and ensures that
caliper/breadth endpoints follow the chosen protocol. The software does not find
extrema on broken surfaces, enforce a caliper orientation, or infer missing bone.

| Key | Measurement | Bone endpoints |
| --- | --- | --- |
| ec-ec | Biorbital breadth | Right/left ectoconchion |
| d-d | Interorbital breadth | Right/left dacryon |
| ba-n | Cranial base length | Basion–nasion |
| g-op | Maximum cranial length | Glabella–opisthocranion |
| eu-eu | Maximum cranial breadth | Right/left eurion |
| zy-zy | Bizygomatic breadth | Right/left zygion |
| ba-b | Basion–bregma | Basion–bregma |
| al-al | Nasal aperture breadth | Right/left bony alare |
| n-ns | Nasal aperture height, endpoint-chord variant | Nasion–nasospinale |
| fmt-fmt | Upper facial breadth | Right/left frontomalare temporale |
| ft-ft | Minimum frontal breadth | Right/left frontotemporale |
| n-b | Frontal chord | Nasion–bregma |
| b-l | Parietal chord | Bregma–lambda |
| l-o | Occipital chord | Lambda–opisthion |

There are 22 unique reference points. `R` and `L` mean the individual's right
and left. The article's `ftm-ftm` spelling is accepted as an alias of `fmt-fmt`;
duplicate alias/canonical entries are rejected. **Opisthion (`o`) differs from
opisthocranion (`op`); bregma differs from vertex; nasospinale differs from
acanthion.** Dacryon and ectoconchion are bone references, not eye canthi.

The nasal-height convention deserves explicit attention: CoRA describes an
average of the two nasion-to-inferior-aperture distances. This release instead
reports the selected `n`–`ns` endpoint chord. Those constructions are not
interchangeable on asymmetric anatomy. The `ns` reference requires a localization
note when reviewed in Blender. Do not label this value as a validated implementation
of every published nasal-height protocol. Sutural chords should use bone-surface
level rather than a depression in the suture.

Each measurement records preservation (`observed`, `reconstructed`, `unspecified`
or `missing`), anatomical review, source-hash currency and degeneracy separately.
A measurement on reconstructed bone is retained as documentation. Its value
does not become observed evidence. A missing endpoint produces a null distance,
with the missing codes listed. No contralateral completion takes place.

## Blender workflow

1. Install the complete release ZIP. Use Metric scale **0.001**, register the
   preserved bone meshes, and record case/observer/protocol identifiers.
2. Open **GNM Markers → Cranial Measurements (Table 3)** and choose
   **Add 22 Bone References / 14 Measurements**. Repeating this preserves placements.
3. Select a reference and use **Place Bone Reference**, then click the registered
   bone. Alternatively select an existing marker in the main panel and choose
   **Link Selected Marker**. Linking reuses its bone point and requires anatomical
   review; names alone never establish equivalence.
4. Check its definition, preservation and localization notes, then choose
   **Confirm Definition / Position**. Moving the point invalidates that position's
   review. A changed source mesh/transform requires re-placement and review.
5. Read distances in the list. **Show / Hide Selected Chord** displays the selected
   segment and follows its current endpoints. **Export Measurements JSON** works
   without a loaded GNM asset for measurement-only work. Existing files require
   explicit replacement. The JSON contains raw points, source hashes and all 14
   recomputed measurements. Marker CSV export also embeds the raw document.

For an optional skin-distance control, select a measurement and enable **Use
skin-distance control**. Bind both endpoints to included skin markers anchored
less than 1 mm from the corresponding bone references. Each marker requires a
reviewed GNM vertex, a tissue source and observed bone. Both cranial references
must have current source hashes and reviewed definitions. Enter the method, the
predicted skin distance, the tolerance σ and the influence; explicitly confirm the
bone-to-skin mapping. Measurement alone does not change the face: a ticked
measurement enters the fit only after its tolerance has been entered. The tolerance
has no default.

### Endpoint metadata errors (18.0.2)

The former message `needs observed bone, reviewed mapping and a tissue source`
combined three different marker checks. The resolver now lists the failing
fields for both endpoints of the rejected pair. An observed marker with an
unreviewed skin correspondence no longer receives a bone-provenance complaint.
The panel exposes **Bone provenance**, **Skin correspondence reviewed** and
**Tissue source / method** directly under **Endpoint marker review**. These are
the same marker properties shown in the main panel; editing either view changes
the same record. Cranial-reference review and pair-level mapping review remain
separate. The inline checks read metadata only; current source geometry and
the strictly submillimetre bone anchor are still checked when a fit is requested.

Legacy markers can retain `legacy-unvalidated` tissue sources and unconfirmed
skin correspondences. Eurion's inherited 5 mm depth had no documented source in
the registry; since the unified catalog it is shown as an unconfirmed legacy value
until you confirm or replace it (see [MARKERS](MARKERS.md)). Document
the actual source/method and inspect the correspondence before confirming it.
Blank, whitespace-only, non-text and reserved source placeholders are rejected.
No review, tissue depth or source is supplied automatically by this patch.
Until a control is documented, disable its **Use skin-distance control**.
The measurement points and values are retained. The fitting
solver and the source/anchor requirements are unchanged.

New anatomy without an existing skin marker can use **Create a custom skin
control**. Supply an explicit GNM skin vertex, positive tissue depth and source.
The new `Cranio_<code>` marker uses the current local-normal estimator and starts
excluded and unreviewed. Inspect its direction and skin correspondence in the
main marker panel before inclusion. No built-in correspondence or depth is
invented for bregma, lambda, etc. Custom controls require preserved external
bone; basion/opisthion controls are unsupported.

Two target modes are available:

- **Distance between reviewed skin targets (refused by the fit):** calculated from
  the existing skin targets, so it is not an independent observation. The unified
  solver refuses it: it would count the markers twice.
- **Documented skin-distance prediction:** an explicit case-specific predicted
  *skin* distance. Record the equation/reference, applicability and tolerance in
  the method field. The software does not supply a skull-to-skin prediction model
  or a universal multiplier. Ticking a measurement whose mode was never chosen selects
  this one; unticking it restores the row, so a look at a measurement does not change a
  reviewed case.
  A right–left prediction shorter than the bone, or at most 0.5 mm longer, is named as a
  warning: the skin would be pulled to the bone width or inside it. For `ec-ec` only a
  prediction within 0.5 mm of the bone length is named: its GNM vertices are the outer
  corners of the eyes, inside the orbital rims, so a shorter skin distance can be right.

A ticked measurement that is not filled in yet is named at the Craniometry step with
the missing entry; the preview, the diagnostics and the export wait for it.

The three measurements involving basion/opisthion (`ba-n`, `ba-b`, `l-o`) remain
bone-only because this release has no defensible exterior-skin correspondence.
All other controls are conditional on operator review, not prevalidated anatomy.
This is a skin SSM, not a joint skull–face model. A genuinely joint approach needs
additional skull-shape information and a validated relationship to the face;
see [Madsen et al. (2018)](https://shapemodelling.cs.unibas.ch/gravis-site-archive/publications/2018/2018_Madsen_Probabilistic_Joint_Face-Skull_CVPR_2018.pdf).

## Offline interface and reproducibility

The Blender offline button embeds the same point/control snapshot. CLI usage,
after the above review:

```bash
python gnm_reconstruct.py --input case/markers.csv --npz models/gnm_head.npz \
  --output case/face.obj --sigma-n-mm 1 --sigma-t-mm 1
```

A separate
`--craniometry case/craniometry.json` may be supplied when the CSV has no embedded
document. Conflicting embedded/external documents are rejected. Case IDs must
agree when provided; an active fit requires the same model SHA-256 and current
source hashes in the marker CSV. Units are never guessed or converted silently.
`--measurement-weight` is retired (5.3.0a1): there is no global strength.

JSON `craniometry` contains all bone measurements, active/skipped controls and
skin residuals after initial alignment, and the final fit.
TXT provides the bone table and final skin residuals. The raw document remains
under `marker_metadata.craniometry`; input file hashes, model identity, coefficients,
transform, version and settings are recorded by the existing report. Source
changes invalidate the control. Manual or automatic marker exclusion removes
dependent controls before refitting. Frozen protocols include control selection,
endpoint labels, target mode, method, tolerance and influence, while subject
coordinates and predicted values remain case observations.

## Shared numerical contract

`cranio.craniometry.resolve_controls` is the shared anatomical/provenance gate.
`cranio.solver.solve` is the only fit implementation used by preview
and offline (5.3.0a1; chords enter with their own confirmed sigma and `influence`). For each approved pair, the residual row is

\[
(\|x_a-x_b\|-L^*)/\sigma_j,
\]

with \(L^*\) the reviewed length (or the bone chord plus the declared offset) and \(\sigma_j\) the chord's own sigma in mm, scaled by its `influence` (default 1) as a documented multiplier. Chords are linearized at each Gauss-Newton iteration and solved jointly with pose and identity; scale stays 1. A chord enters the fit exactly when it is enabled and its sigma has been entered or confirmed; otherwise it is skipped with the reason. A larger sigma weakens a chord; it is not a calibrated uncertainty. Residuals are reported against 2\(\sigma_j\) (criterion C4).

(Adaptive lambda and conditional LOO were removed in 5.3.0a1; the prior
multiplier is fixed at 1.) The augmented distance objective is not
validated or cross-validated. Independent
subject-level validation and sensitivity analysis are needed before fixing
weights for a blinded protocol. Pair targets derived from markers are dependent
data and must not be counted again as independent evidence.

The statistical and final faces are the same since the local correction was removed. The skull mesh and the original bone observations
are not deformed by this feature. No facial-accuracy improvement is established
by the software regressions.
