# Skin follows skull

An opt-in second round of the fit. It keeps the fitted skin out of the bone and pulls the face toward the tissue depths of the case's own markers. Design: [specs/2026-11-29-skull-following-skin-design.md](superpowers/specs/2026-11-29-skull-following-skin-design.md).

## What it does

The feature runs three steps after the usual marker fit.

1. **In the model (step 1).** The tissue depth field gives eligible skin vertices extra solver observations. Each sampled vertex gets a `NORMAL` row toward bone + d(s) along the bone normal. Every other eligible vertex gets a `MINIMUM` row at bone + max(0, d − 2σ). The rows around one marker share one observation's worth of weight, `min(1, 1/|S_k|)`, so the field never outweighs the markers it comes from. Skin–bone correspondences are recomputed for 3 passes. The solver itself is unchanged.
2. **Outside the model (step 2).** A displacement spline moves the skin toward the field targets, where the model cannot reach. It uses the K(r) = −r kernel with an affine tail and smoothing c·σ². The smoothing c is chosen per case by GCV on a fixed grid. The correction applies only when the RMS of the field and marker z scores exceeds 1. It acts on the eligible vertices and the face-zone markers, and fades to zero over 3 mesh rings. Markers enter with the normal part of their residual only (σₙ, one degree of freedom), like the field rows: the correction shapes the surface and never drags a marker vertex along it. Tangential misfit stays visible in C1 on the final face.
3. **Projection (step 3).** Every `skin_exterior` vertex below its clearance moves out along the bone normal. The clearance is max(0, d − 2σ) where the field exists, and 0 elsewhere. The lift spreads over 2 rings with a taper, and up to 5 unsmoothed passes finish the job. Marker vertices never move: a marker below its clearance is reported as a conflict.

## The depth field

- **Inputs.** It comes only from this case's markers that are in the fit, `FULL` or `NORMAL`, with an entered depth and σ, and an observed bone point (`bone_status = observed`). `MINIMUM` markers only bound depth from below, so they stay out of the mean.
- **Weights.** A marker feeds a bone point s within the radius **R** with weight (1 − (r/R)²)², where r is the distance from s to the marker's bone point. R is the only scale and has no default.
- **Zones.** Only markers on the skin vertex's GNM face zone (`*_region`), or on a neighbouring zone, count. A marker on unzoned skin (Eurion, Opisthion) does not feed the field.
- **Depth mismatch.** A marker whose entered depth differs from the distance of its skin target to the nearest bone by more than 2 × its own σₙ feeds neither the field nor the correction of step 2. It stays in the fit, and the report and warnings name it (`depth_mismatch`). The field assumes skin at d(s) above the nearest bone; a depth measured along another direction would pull the skin into a fold. Intraoral points such as Ectomolare, whose skin lies over the mandible, are the usual case.
- **Value.** d(s) is the weighted mean of the marker depths. σ(s)² is the weighted mean of the marker σ² plus the weighted spread of their depths. With no marker in range there is no value and nothing is applied, unless a background table is set.
- **Background table (opt-in).** A tissue table chosen for the case (sex and BMI class, for example the De Greef 2006 tables) continues the field where the case has no marker, so the skin follows the skull at a population distance instead of only staying out of the bone.
  - **Where the table depths sit.** Each table row sits at the bone point nearest to its catalog marker's GNM vertex on the markers-only fit. Each reaches 2 R, against R for a case marker.
  - **How the two fields blend.** The case field d_c and the table field d_t blend by the case's own kernel weight W_c: α = min(1, W_c / 0.5), d = α·d_c + (1 − α)·d_t. The variance is that of the mixture: α·σ_c² + (1 − α)·σ_t² + α(1 − α)(d_c − d_t)².
  - **Near a case marker, the case alone.** Within about 0.54 R of a case marker (W_c ≥ 0.5) the depth is the case's alone, so an entered depth is never mixed with the table. Between and beyond the case markers the value passes smoothly to the table, and the edge at R disappears.
  - **What travels with the case.** The rows travel in the document (`skull_follow.background`: table id, SHA-256, rows), so the CLI and Blender build the same field.
- **Eligible vertices.** `skin_exterior` vertices on a face zone receive the field, except:
  - vertices in `upper_lip`, `lower_lip`, `eye_sockets`, `ears` or `mouth_sock`;
  - marker and eye vertices;
  - vertices whose closest bone point is on an open mesh boundary;
  - vertices whose bone lies farther than d(s) + 12 mm.

## What it does not do

- **Unzoned skin** (vault, nape, neck) gets no field, with or without a table: it is only kept out of the bone. Tissue there, such as the temporalis, is not modelled.
- **Approximate table points.** Skin-defined points of a table (lips, chin, cheek) map only approximately to bony catalog markers. De Greef's cheek point "Supra M2" (about 25 mm), mapped to Ectomolare, thickens the cheeks.
- **Soft parts** that do not follow the bone are not shaped, apart from the no-skin-in-bone rule: the nose tip, the vermilion, the eyelids and the ears.
- **Validation.** It is not validated on CT pairs, and the C2/C3 thresholds are not calibrated on real faces.

## Turning it on

| Where | How |
|---|---|
| Case document (authoritative) | `skull_follow = {"enabled": true, "radius_mm": R}` in the craniometry document, plus `"background": {...}` when a table is set. It is written only while the feature is on, so an older document keeps its SHA-256. |
| CLI | `--skull-follow --depth-radius-mm R [--skull-follow-table table.csv]`, with `--skull` and `--skull-normals-reviewed`. The flags apply only to a document without the block; flags that disagree with the block are an error. |
| Blender | **Skin follows skull** panel in step 6, GNM head and fit: the switch, **Field radius R (mm)** (0 = not entered) and **Background tissue table** (empty = case markers only). |

**In Blender:**
- **The bone** is every enabled registered bone source at the current manifest. Every one needs reviewed normals.
- **The offline run** writes `observed_bones.obj` from the same sources, and the CSV v4 carries the document block and `fit_settings.skull_follow`.
- **The live preview** runs step 1 on a sample of 100 vertices. **Finalize** runs steps 1–3, and a marker past its C1 limit after the correction blocks it.
- **The guided workflow** uses the same function. Its export refuses a CSV that turns the feature on, or changes it, compared with the reviewed fit.

With the feature off, the face, document hashes, CSVs and report `config` are unchanged.

## Outputs and report

- **`face_statistical.obj`** is the face of step 1; **`face.obj`** is the face after step 3.
- **`face_skull_follow_correction.ply`** maps the out-of-model displacement (face.obj − step 1).
- **The JSON key `skull_follow`** holds:
  - R and the field markers;
  - the eligible count, the sample and the field rows;
  - step 2: whether it was applied, why, the GCV scale and the RMS z;
  - step 3: C2 before and after, the moved count, conflicts and open-boundary skips;
  - `c1_after`, the C1 z of every marker on the final face;
  - the out-of-model displacement: max, mean, % of skin moved, % of eligible vertices moved more than their σ, and per zone;
  - the timings.
- **The text report** has a matching section. The warnings name conflicts, markers flagged after the correction, open boundaries and skin left inside the bone.

**C2** counts the `skin_exterior` vertices within 30 mm of the bone that are more than 0.05 mm inside it. The closest point is exact on the bone triangles. The inside/outside sign uses the face normal inside a triangle, and the angle-weighted pseudo-normal on an edge or vertex, so it is correct at sharp creases. With `--skull`, every run reports this count for the exported face as `skin_in_bone` in the JSON report, also when skin follows skull is off. It is informative: it blocks nothing, and a bone the count cannot read leaves it `not assessed`, with the reason.

## The author's manual case with the background table (29.11.2026, R = 20 mm)

With the De Greef 2006 male normal-BMI table, 36 table depths join the 39 case field markers:

| | Case markers only | With the table |
|---|---|---|
| Eligible skin vertices (with a depth value) | 3555 | 4120 (+16 %) |
| C2 | 1 | 1 |
| Out-of-model displacement | max 15.0 mm, mean 2.66 mm, 42.5 % of skin | max 16.6 mm, mean 2.88 mm, 44.3 % of skin |
| Largest changes (mean, mm) | cheeks 3.2 / 4.1, chin 3.4, parotid 1.9 / 2.4 | cheeks 6.3 / 6.0, chin 4.7, parotid 2.3 / 2.9 |
| C1 flagged on the final face | 41 | 41 |

The gain is in the gaps: parotid, cheek and chin skin, which no case marker reached within R, now follows the bone at the population depth. The cheeks thicken most, partly from the approximate Supra M2 → Ectomolare mapping above.

## The author's manual case (29.11.2026, R = 20 mm)

From `tools/skull_follow_manual_check.py` on the medieval skull, replaying the recorded prior settings:

| | Off | On |
|---|---|---|
| C2 (of 8825 skin vertices within 30 mm) | 161 (> 1 mm: 69, > 2 mm: 17, > 5 mm: 0) | 1, the fixed Eurion_Left marker (0.97 mm inside; reported) |
| Field | — | 39 markers (Ectomolare L/R and Infradentale left out as depth mismatches), 2000 `NORMAL` rows plus `MINIMUM` rows on the other eligible vertices |
| Correction | — | applied, GCV scale 0.032, RMS z 2.87 |
| Out-of-model displacement | — | max 15.0 mm, mean 2.66 mm over moved skin, 42.5 % of skin moved; temples 5.5 / 10.8 mm, cheeks 10.3 / 15.0 mm |
| Conflicts | — | Eurion_L and FrontomalareOrbitale_L (markers never move) |
| C1 on the final face | — | 41 markers past their limit (43 on the plain fit): tangential misfit is reported, not dragged away |

- **The baseline.** The design quoted a baseline of 169. With the exact closest point and the pseudo-normal sign it is 161. A single face normal at edges gives 187, because it wrongly counts skin as inside at concave creases.
- **Timings** (CLI environment, NumPy 2.3): 5.4 s for the whole fit (step 1: 2.3 s, step 2: 1.3 s, step 3: 1.8 s), plus about 1 s to index the 445k-triangle skull.
- **Live preview.** Each live tick with the feature on runs two solves: about 170 ms in Blender 5.0, against 100 ms for the plain preview. The author accepted this to keep the live step deterministic; see [PERFORMANCE](PERFORMANCE.md).

## Limits

- **Holes and fragments.** On a skull with holes or fragments, a vertex whose closest bone point lies on an open boundary is neither given field rows nor projected, because its sign is unreliable. The report counts these vertices.
- **Depth measured away from the normal.** The depth of a marker measured along a direction far from the bone normal does not match the closest-point distance (for example, intraoral points such as Ectomolare). Such a marker is left out of the field and the correction, so it stays unmoved and usually flagged for C1, which blocks Finalize until it is reviewed. Before this rule, Ectomolare dragged the cheek into a fold of up to 25 mm.
- **Tangential marker misfit.** Where the GNM cannot place a marker's vertex on its target, the misfit stays: the correction only moves skin along the marker normal. On the manual case, entering the whole residual (as before 29.11.2026) dragged Zygion_R 22.4 mm sideways and pushed the left temple into the temporalis; normal-only residuals keep that deformation out, and those markers stay flagged for C1, which blocks Finalize until they are reviewed.
- **Shared code.** The core (`cranio/skull_follow/`) is NumPy only and shared by the CLI and Blender. Blender and the CLI give the same face bit for bit in one runtime, and within 0.001 mm across runtimes.
