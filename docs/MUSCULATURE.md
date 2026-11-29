# Musculature step (generic atlas, diagnostic)

The musculature step adds the head muscles as a reconstruction stage. It shows them layer by layer, in Blender and in staged captures, and checks the fitted face against them zone by zone. The muscles are a generic atlas (BodyParts3D 3.0) transferred onto the case's skull: they are **estimated**, never measured. The step never changes the face, the fit or Finalize. Design: [specs/2026-11-29-musculature-step-design.md](superpowers/specs/2026-11-29-musculature-step-design.md).

## 1. The case muscle set

The muscles come from the author's atlas-transfer tool, which runs outside this repository: `fit_test_skull.py` (affine ICP and a thin-plate warp on atlas bones), `build_muscle_scene.py` (contact correction in Blender) and `verify_muscle_scene.py` (exports `meshes_contact_corrected/`).

Turn that output into a case muscle set:

```
python tools/muscle_set_from_transfer.py <transfer-folder> <skull.ply|.obj> --output <case>/muscle_set
```

- **Mesh choice.** The tool takes `meshes_contact_corrected/` when it exists, otherwise `meshes/`. It records which one in `transfer.contact_corrected`, and the report warns when the set is uncorrected.
- **`muscle_set.json`** records:
  - the atlas, its license and citation;
  - the transfer: tool, method, the SHA-256 of the report and script;
  - the target bone;
  - per muscle: FMA, side, layer (`01_Masticatie`, `02_Mimica_profunda`, `03_Mimica_superficiala`, `04_Scalp`), the SHA-256 of the file, status `estimated_generic` and a review field.
- **A changed mesh** blocks the set.
- **The target bone** is matched geometrically, within 0.01 mm: vertex and triangle counts, topology hash, bounding box, mean and a 1024-vertex sample. The same skull read from the float32 PLY, from an exported OBJ or from the Blender scene differs by about 4e-6 mm, so an exact hash would wrongly reject it. Other bone geometry makes the set **stale**: it is reported with the reason and not measured.
- **License.** BodyParts3D is CC BY-SA 2.1 Japan. Muscle sets are case data and never part of this repository or the add-on ZIP. A package that carries a set carries that license.

## 2. Blender

**Musculature (generic atlas)** is the panel of step 6, Musculature (optional; it never blocks). The check runs on the fitted face, so it needs the GNM head of step 7:

- **Register Muscle Set** imports the set as objects marked `gnm_muscle`, one collection per layer, with the layer colours. They can never be registered as observed bone. The panel shows whether the set is current, stale or blocked, against the enabled bone sources.
- **The layer toggles** (01–04) show or hide each collection.
- **Check Musculature** fits the face that Finalize would store (after skin follows skull, when it is on) and runs the zonal check. The summary goes to the panel and the full report to the text block `GNM_Musculature_<case>`.
- **Run Offline** copies a registered set into the package and passes `--muscles`. When no bone OBJ was written for the run, it writes the enabled bone sources as `observed_bones.obj`.
- **Approximation Record → Reconstruction stages (muscles)** adds 7 stages × 3 views to the standardized captures:
  - `00_craniu`;
  - `01`–`04` (one muscle layer added each time);
  - `05_piele_transparenta` (skin at 50 % opacity);
  - `06_piele`.
  The skull and the muscle set come from the saved run's pinned `--skull` and `--muscles` inputs, and the run's set must have been current. Every muscle stage carries the label "Generic atlas (BodyParts3D 3.0), estimated transfer". Captures without this option are unchanged.

## 3. CLI

`--muscles <muscle_set.json>` needs `--skull` with reviewed normals. The set is read and hash-checked before the fit. After export, the check runs on `face.obj`, and the run produces:
- `face_muscle_gap.ply`: the signed skin-to-muscle distance, negative where the muscle lies outside the skin. Grey vertices have no muscle within 30 mm;
- the JSON key `musculature`;
- a text section in the report;
- warnings.

Without the flag, nothing changes.

## 4. What the check measures

| Measure | How |
|---|---|
| **Per marker** | The bone-to-skin ray of each fitted marker (observed bone, entered depth) is intersected exactly with the muscles. Each muscle's hits pair into intervals. The **first continuous layer** starts within G = 3 mm of the bone and grows while the next muscle starts within 3 mm, so a thick muscle never breaks it. The report also gives the layer for G = 2 and 5 mm. Statuses: `no_muscle`, `consistent`, `muscle_exceeds_depth` (the entered depth does not hold the generic muscle) and `muscle_outside_skin` (the face does not cover it). |
| **Per muscle and zone** | The share of muscle vertices outside the skin by more than 0.05 mm, with max and p95, grouped by the GNM zone of the nearest skin point. Unzoned skin is grouped by the muscle under it. The test uses the exact closest point and the pseudo-normal sign, on a deterministic sample of up to 4000 vertices per muscle; vertices over open skin boundaries are skipped. A muscle with more than 10 % outside gives a warning. |
| **Per muscle, in bone** | The share of vertices more than 0.5 mm inside the bone (searched within 10 mm), a measure of the transfer quality. |

## 5. The author's manual case (29.11.2026, contact-corrected set, 47 muscles)

| | Plain fit | Skin follows skull, R = 20 mm |
|---|---|---|
| Markers: consistent / beyond depth / outside skin / no muscle | 27 / 0 / 3 / 29 | 27 / 1 / 2 / 29 |
| Flagged markers | Dacryon L/R, Eurion_R outside the skin | Dacryon_L beyond its depth; Eurion L/R outside the skin |
| Temporalis outside the skin | right 9.5 % (max 4.5 mm), left 14.1 % (max 4.3 mm) | right 7.5 % (max 6.3 mm), left 13.8 % (max 5.2 mm; 21.4 mm before the correction used normal-only marker residuals) |
| Left buccinator outside the skin | 0 % | 0 % (8.5 %, max 25.0 mm, before the depth-mismatch rule: the fold near Ectomolare_Left) |
| Largest share inside the bone | 3.8 % (left depressor anguli oris) | same |
| Run time (CLI) | 30 s, about 25 s of it the check | 39 s |

What the case shows:
- **Hollow temples.** The muscles confirm that the face is too hollow at the temples: the temporalis pokes through the skin with either fit.
- **The Ectomolare fold.** The muscles flagged the fold that skin follows skull left near Ectomolare_Left. Leaving depth-mismatched markers out of the field and the correction removed it.
- **The rule works.** The first-continuous-layer rule removes the FrontomalareOrbitale false alarms of the earlier cylinder method.

## Limits

- **The atlas is one individual,** registered by surface proximity, not by anatomical correspondence. The insertions are not annotated.
- **What is missing:** fat, the parotid and fibre directions.
- **What the checks are:** plausibility signals for review, not anatomical validation.
- **The transfer stays external.** Moving it into the pipeline (case landmarks, the mandible on its own transform) and using the muscles as a fit constraint are later phases.
