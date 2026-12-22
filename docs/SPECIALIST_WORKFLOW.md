> **Historical (5.3.0a1).** The `--local-correction` paragraph describes an option removed in 5.3.0a1. See [CHANGELOG, section 5.3.0a1](../CHANGELOG.md).

# Specialist workflow

## Guided donor workflow in Blender

Open **3D View → Sidebar → GNM Markers**. The numbered tabs select a step.
**Next step** checks the current and preceding steps. Select a blocker to
activate its marker. **Show all affected markers** expands grouped findings.
The interface follows Blender’s language preference, including Romanian.
Steps 1–5 need only the skull and the values you enter. The GNM head enters
at step 6. Anatomical information (7) is optional: its findings never block
the next step or the export. A case saved by an add-on before this workflow is
refused when opened. Start a new case with
**New case**; the old scene stays in the file unchanged.

1. **Case** records the case, operator, acquisition conditions, declared age
   interval and sex assessment, and donor identity. Write the age in years, as
   `30` or `30-35`: with the eyes in the fit it opens the eye rule, valid from
   18 years. It does not age the face
   ([NOSE_EYE_CONSTRUCTIONS](NOSE_EYE_CONSTRUCTIONS.md)).
2. **Skull** registers the observed meshes and checks metric scale. Pick the
   two endpoints of a known length with the eyedropper beside A and B: a click
   on the registered skull puts the endpoint on the nearest vertex of the
   clicked triangle (two existing objects can be chosen instead). Enter the
   reference distance and its tolerance. Record the laterality review. The
   mandible articulation and the anatomical reference frame are here too.
3. **Craniometry** holds the cranial measurements (Table 3), the cranial
   features and the eyes. A distance constraint needs its tolerance σ. A ticked
   distance that is not filled in yet is named here with the missing entry, and
   a warning names a right–left distance that leaves no room for soft tissue
   ([CRANIOMETRY](CRANIOMETRY.md)).
4. **Markers** places each included marker and enters its values. **Add
   missing markers** adds the catalogue markers not yet in the case, unplaced;
   markers copied from Craniometry and entered values are kept, and a marker
   kept under an older spelling is not added twice. Select its
   landmark type and constraint, inspect the estimated normal and record the
   review. Replacing a placement or changing its recorded normal requires
   another review.
   The bone point, target, peg and donor ghost are small meshes that share a
   status colour, shown through a status material in the default Solid view
   (and through the object colour in Object Color mode). Grey means unplaced,
   blue means excluded, and amber indicates pending source verification or
   missing values. Red calls for review of placement, landmark type, normal
   or target. Green means that the marker is ready on the bone side; its GNM
   correspondence is reviewed at step 6. The list names the issue.
   Select the landmark type according to the protocol's definition of the bone
   point. Type I locates it at an anatomical junction, type II by local
   curvature, and type III by its position relative to a reference, such as
   an endpoint used to measure maximum width. The constraint separately
   controls how the fit uses that marker. [Bookstein, Morphometric Tools for Landmark Data](https://www.cambridge.org/core/books/abs/morphometric-tools-for-landmark-data/retrospect-and-prospect/F1AD2DBA463A2C5E2EE7C285DA001DB7)
   **Values for this marker** takes a depth in mm, surface normal or explicit
   world direction, both positive sigmas in mm, a source and a note. Normal σ
   is the uncertainty of the depth along the bone normal; from a tissue table
   it is the SD of the depth for the declared group or, with only the 10th and
   90th percentiles, (p90 − p10) / 2.56 under a normal distribution. Tangent σ
   is how precisely the point can be located on the bone, larger for type II
   and III landmarks; NORMAL and MINIMUM markers do not need it.
   Legacy tissue depths remain visible. Entering a manual depth and direction
   applies them to the skin target. A bilateral copy is independent and
   editable. A copied normal uses the partner’s surface normal. An explicit
   world vector is copied literally and may need reorientation. The values CSV
   accepts partial tables by label, including incomplete rows. Blank fields
   clear the corresponding manual inputs. Import checks the whole table before
   applying edits.
5. **Marker checks** exposes targets, bilateral widths, depth differences,
   exclusions, unilateral minimum-thickness constraints and dental
   consistency. For an included marker with a reviewed normal, the panel
   resolves the current bone-to-target offset into a signed normal component
   and a tangential length. For example, a 5 mm target can have +4 mm along the
   normal and 3 mm in the tangent plane. These numbers describe the target
   before fitting. Both sigmas use this same surface frame, including when
   a world vector sets the direction of depth.
   Each excluded marker needs a reason. The three full-position anchors needed
   for similarity alignment must be non-collinear, and the complete set of
   fitted donor centres must contain four noncoplanar points.
   A warning (never a blocker) names two used markers that nearly coincide:
   bone points closer than 4 mm, or catalog markers whose GNM skin vertices
   lie closer than 4 mm on the mean face (Acanthion, Nasospinale and
   Subspinale; Midphiltrum and Subspinale; Orbitale and Zygoorbitale;
   Frontomalare anterior and orbital). Both weigh one region twice in the
   fit: keep one, or check that both placements are intended.
   Another warning says that the mandible seems open, from the distances between
   the cranium and mandible markers
   ([MANDIBLE_ARTICULATION](MANDIBLE_ARTICULATION.md)).
6. **GNM head and fit** loads the local GNM v3 archive and verifies its hash and
   triangle topology. Select a row
   to inspect its atlas card and donor vertex. Confirming the correspondence
   records the label, vertex and donor checksum. Picking selects the nearest
   corner of the clicked donor triangle and records that choice. Reload the
   model to apply external JSON map edits. Each changed correspondence needs
   review. The live preview and the manual preview may run before every
   correspondence is reviewed; Run diagnostics, Finalize and the export need
   them all reviewed. Skin follows skull, the pose sensitivity and the marker
   diagnosis are here. **Run diagnostics** fits the case and checks it.
   Inspect findings and record the reason for accepting any that remain.
   Editing the inputs invalidates the diagnostic review.
   **Run Offline Fit and Import** leaves its result in this panel, and it stays
   there after the file is saved and reopened: the criteria C1 and C3–C6, a
   button for each marker over its limit, the mandible warning, the number of
   skin vertices in the bone and the other warnings of the report. The bone is
   checked only when the run receives it (**Include registered bones offline**,
   or skin follows skull); otherwise the count reads *not assessed*. **Previous
   result · inputs changed** means that the case was edited after the run. This
   result does not replace **Run diagnostics** and blocks nothing by itself.
7. **Anatomical information** (optional) shows the nose and eye
   constructions, the anatomical rules and the post-fit presentation.
8. **Export** writes a ZIP with a world-mm OBJ, displacement PLY, marker CSV
   v3, JSON review and a reviewer checklist with SHA-256 hashes. A second
   specialist can record a review here. The checklist records whether it took
   place. Reopen a saved case and reload its GNM archive to resume fitting.

The manual solver uses a similarity-aligned neutral GNM donor and a Gaussian
radial basis displacement field. The normal and tangent sigmas weight their
respective residuals. A normal-only constraint supplies one observation.
A unilateral minimum acts when skin falls short along the surface normal.
Protected vertices retain their aligned donor positions. The initial RBF
radius (35 mm), field scale (10 mm), and alert level (3 σ) are editable
engineering settings. The live timing reports the last evaluation and mesh
update on the current machine. Full diagnostics run on demand.

Fold screening counts triangles whose area normal collapsed or reversed
relative to the aligned donor. The diagnostic also checks contact between exterior
skin triangles on the aligned donor and on the result. It skips pairs that
share a vertex. The reviewer can find the original GNM face indices of every
new pair in `diagnostic.self_contacts.new_face_pairs` in the exported review.
The comparable-face count covers faces with area on both surfaces. A partial
check requires a review note. If the candidate budget runs out, the
new-pair count is unavailable. Bone screening uses the signed nearest surface
at exterior skin vertices and separately records sources with unreviewed
normals. Open fragments limit the interpretation of this check. The vertex
displacement screen uses the nearest included site's normal and sigmas.
The report also records marker residuals, fixed-pose influence (mean leverage
over observed directions), and RMS distance to the linear GNM identity span.
These quantities describe this fit. Anatomical accuracy requires independent
reference data.

To reproduce a reviewed manual OBJ from the exported v3 CSV, use a new
output filename.

```bash
python gnm_reconstruct.py --input markers.csv --npz models/gnm_head.npz --output donor.obj
```

**Expert** exposes the existing tissue scenarios, fragment tools, ICP,
statistical live/offline fitting and documentation tools. The following
sections describe the specialist procedures, including the statistical path.

## Case preparation

1. Keep the unedited scan and acquisition metadata. Work on a copy. Record scan modality/resolution, surface extraction threshold if known, source units and repairs. This software begins with an existing skull mesh; it does not validate segmentation.
2. Import into Blender with explicit mm/cm/m. Check at least one known length and the right/left labels. The scene contract is metric scale 0.001, with world coordinates in millimetres.
3. Preserve true asymmetry. If a partial skull is mirrored, mark the repaired regions and distinguish measured landmarks from inferred ones. Do not treat both mirrored sides as independent observations. Selective restoration creates separate inferred patches and preserves the observed sources. Register each donor/central fragment explicitly; see [mixed fragments](FRAGMENT_RESTORATION.md).
4. Load the reviewed GNM model. Check correspondence positions on the neutral skin mesh. A topology hash verifies model identity, not anatomical homology.

## Marker and tissue review

Place well-distributed midline and bilateral landmarks on stable, preserved bone. The automatic normal-based offset is an initial construction, not an anatomical rule. Review local normals around sharp ridges, orbital margins, thin nasal bones and openings. Use **Preview Normal** and **Reorient Selected** for existing markers; see [local-normal method and limits](MARKER_NORMALS.md). Local curvature or reversed normals can send the target in the wrong direction.

For each placed marker, document the tissue source/table/definition and why it applies. Adjust the tissue distance and inspect the resulting target. Depth edits update existing target/peg geometry; manually moving the target inconsistently with the recorded depth prevents export. The active marker's **Tissue source / method** field is exported. The defaults remain explicitly unvalidated until reviewed.

Do not conflate bony and soft-tissue landmark names. Review especially the inherited orbit/canthus, nasospinale/subnasale, prosthion/lip, alare and piriform correspondences. Use **Pick GNM Vertex** only after deciding the desired homologous target; v3 preserves that choice.

Export v3. Check the list of used/skipped markers and the bone and skin coordinates. A `0,0,0` target is valid in v3. Four landmarks are a solver minimum, not an acceptable anatomical protocol by themselves.

## First fit

Use the default statistical fit with no local correction and no dense constraints. In Blender, configure the external Python environment and run **Run Offline Fit and Import**, or use:

```bash
python gnm_reconstruct.py --input case/markers.csv --npz models/gnm_head.npz --output case/run01/face.obj --strict
```

The strict option checks provenance fields only. It cannot determine whether the cited tissue values, anatomy or case protocol are sound.

Inspect the fit in frontal, lateral and three-quarter views, together with the skull. Check laterality, scale, chin/mandibular angle, nasal bridge, orbital region, lips, ears, internal anatomy and exposed bone. Run `--geometry-qc full` for nonadjacent exterior contact checks and sampled bone clearance; inspect its stated scope and warnings. These checks do not prove anatomical validity or complete solid containment. Compare the mesh with the actual markers; do not use the colour of confidence ghosts as an empirical confidence interval.

## Diagnose before adding flexibility

Read the TXT and JSON reports. Review high residuals, clipped coefficients, few landmarks and consistency warnings. A distance from the population mean is not by itself a placement error: inspect the specimen before changing an unusual observation.

Use explicit `--exclude LABEL` only for documented reasons. `--exclude-outliers` is a residual-based numerical heuristic that can remove real atypical anatomy; it is disabled by default. The report retains excluded labels and errors. Do not select exclusions to improve a reported performance score.

Evaluate landmark generalisation separately:

```bash
python -m cranio.evaluation --input case/markers.csv --npz models/gnm_head.npz --output case/holdout.json --regularization 30
```

With `--regularization auto`, tuning is repeated within each training fold. This can take longer. The outer held-out target never determines that fold's pose, identity or tuning. Holdout still tests imposed target positions, not accuracy against the deceased individual's face.

## Optional refinements

**Dense constraints:** export a copy of the skull in the same world-mm coordinates as the markers, without axis conversion. `--skull` uses sampled nearest-surface constraints and fixed regional offsets. Start with `--no-face-dense` for damaged facial bone. Check all normals and retained correspondence counts. A partial or hollow skull can match an unintended surface. These heuristics require their own validation.

**Local correction:** `--local-correction` enables a bounded 3-D radial deformation after the fit. Compare `face_statistical.obj` with `face.obj`. Large changes or a visually smoother fit do not establish accuracy. Coplanar or duplicate centres fail explicitly; do not bypass the check. The displacement map exposes how much local correction was applied, not uncertainty.

**Nasal tangent diagnostic:** requires five explicit bone landmarks. It is informational only and uses pose-aligned axes. Its fallback direction is exploratory. Neither a plausible pronasale nor a small deviation from the fit validates the nose shape.

## Archive and review

Keep the original scan, edited `.blend`, exported skull used for dense fitting, v3 CSV, five output artifacts, run log, environment/model provenance, tissue sources, exclusions, observer notes and all manual edits made after fitting. An OBJ modified after export is a new derived artifact and will no longer match the manifest hash.

Have a second specialist review the landmark definitions, correspondence map, tissue sources, damaged/reconstructed regions and plausible alternative appearances. Before operational forensic use, complete the independent paired-data and interobserver programme in [VALIDATION](VALIDATION.md). A claim of identity requires an appropriate separate identification method; this approximation alone is not that evidence.
