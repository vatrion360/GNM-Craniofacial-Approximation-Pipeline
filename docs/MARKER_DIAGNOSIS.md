# Marker diagnosis (review aid)

A marker past its C1 limit blocks Finalize. The diagnosis says why each flagged marker misfits and, where a different correspondence might fit, proposes a vertex. It never changes a correspondence or the fit by itself.

## What it reports

For every flagged marker, the residual on the fitted (statistical) face is split along the marker normal and in the tangent plane:

| Class | Meaning | What to review |
|---|---|---|
| `tangential` (tangential > 2 × normal) | The model vertex mapped to the label lies beside the target on the surface | The correspondence; a proposal is offered |
| `normal` (normal > 2 × tangential) | The target lies outside or inside the fitted skin along its normal | The placement, the entered depth and its direction; no vertex can fix it |
| `mixed` | Both | Both; a proposal may be offered |

**The proposal:**
- **Which vertex.** The nearest `skin_exterior` vertex to the target that no other marker uses.
- **When it is offered.** Only when it brings the target closer by at least the marker's own tangential σ (σₙ without one). A smaller gain is within the declared tolerance.
- **Why it is only a proposal.** The fit changes after a remapping, so every proposal needs review.

## Where

- **CLI:** `--marker-diagnosis` adds the key `marker_diagnosis` to the JSON report and a section to the text report. Off by default; without it the report is unchanged. With skin follows skull, the markers flagged after the correction are diagnosed too.
- **Blender (step 7, GNM head and fit, live section):**
  - **Diagnose Flagged Markers** runs on the face Finalize would store, so its rows are those of the CLI on the exported package.
  - Each proposal has a button **#vertex (now → proposed mm)**. It sets only the marker's vertex override and leaves the correspondence **unreviewed**, so you still confirm it.
  - The full table goes to the text block `GNM_Marker_Diagnosis_<case>`.

## The author's manual case (29.11.2026, skin follows skull, R = 20 mm)

- **The flagged markers:** 42 in all, of which 22 mostly tangential, 18 mixed and 2 mostly normal (Rhinion, Asterion_R). 38 vertex proposals.
- **Largest tangential misfits:** Lambda 29 mm, Ectomolare L/R 19–22 mm, Zygion L/R 12–20 mm, PiriformAperture L/R 12–13 mm, Orbitale R 10 mm, Dacryon L/R 9–10 mm.
- **Placement or depth to review:** Opisthion is off by 52 mm along its normal.
- **No global cause.** The tangential misfits point outward in 19 markers, inward in 17 and sideways in 6, and their mean vector (about 2 mm) is small against the mean misfit (9.6 mm). This is not a common pose or scale error: the misfits are local, so per-marker review is the right remedy.
