# GNM craniofacial approximation

Forensic approximation of a face on a measured skull: the operator places bone markers with soft-tissue depths, and a statistical head model (GNM) is fitted to them, in Blender or from the command line.

## Workflow

**Case** (RO: *caz*):
One skull under approximation with everything recorded about it: protocol data, skull meshes, craniometry, markers, fit and exports.
_Avoid_: project, session

**Step** (RO: *pas*):
One stage of the operator's workflow, identified by a stable name; its number is only its current position. The steps are Case, Skull, Craniometry, Markers, Marker checks, Musculature, GNM head and fit, Anatomical information, Export.
_Avoid_: tab, panel, phase

**Optional step**:
A step whose findings are warnings only and never block the next step or the export (Musculature, Anatomical information).

**Old case**:
A case recorded by an add-on before the nine-step workflow; it is refused, not migrated.
_Avoid_: legacy case, migrated case

## Markers

**Marker**:
A labelled skull landmark with its bone point, skin target, entered soft-tissue depth and uncertainties.
_Avoid_: landmark (for the whole record), point

**Bone-side checks**:
Marker checks that need only the skull and the entered values: placement, normal, depth, σ, exclusions, bilateral widths, pose geometry. They run before the GNM head is loaded.
_Avoid_: review (for this subset)

**Model-side checks**:
Marker checks that need the GNM head: correspondence, donor region protection, the fitted-face diagnosis.

**Correspondence**:
The GNM vertex a marker label maps to; reviewed in the GNM head and fit step.
_Avoid_: mapping (in UI text), donor vertex

**σₙ / σₜ** (normal / tangential sigma):
A marker's declared uncertainty, in mm, perpendicular to the bone and along the bone surface.
_Avoid_: omega, tolerance (that is the craniometric σ)

## Musculature

**Muscle set**:
The muscle meshes of one case, bound to that case's skull. Generic in shape; placement belongs to the specific skull.
_Avoid_: muscle catalog, muscle atlas (the atlas is the source, not the set)
