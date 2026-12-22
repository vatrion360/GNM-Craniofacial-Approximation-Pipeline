# Optional age-at-death assessment (A6)

This is a descriptive audit of operator-supplied metadata. It does not estimate
age from a skull, modify GNM identity/expression, simulate ageing, change tissue
depths or select a tissue table. Overlapping age ranges do not establish biological
applicability or reconstruction accuracy. Other source criteria still need review.
The age has one effect on the fit: it opens the Guyomarc'h eye rule, valid for adults
only, when the case enables it ([NOSE_EYE_CONSTRUCTIONS](NOSE_EYE_CONSTRUCTIONS.md)).
It never makes the face look older.

## Declare the case assessment

Create an empty case document, without overwriting an existing file:

```bash
python -m cranio.age_context template --output case_age.json
```

The template contains exactly this optional field:

```json
{
  "age_at_death_estimate": {
    "schema_version": 1,
    "range_years": null,
    "method": null,
    "source": null,
    "reviewed": false
  }
}
```

Replace `range_years` with two inclusive, finite, nonnegative bounds only when an
assessment supplies them. Record its method and source (for example, a local
assessment identifier and its methodological reference). Unknowns stay `null`.
No default age, midpoint, distribution, confidence level, adult cutoff or plausible
upper bound is invented. A point estimate can be recorded with equal bounds but
must not be interpreted as certainty. `reviewed: true` requires a range and
non-placeholder method/source; this is operator review, not independent validation.
Additional fields inside the estimate are rejected to catch misspelled inputs.

Pass this document using the existing pipeline option:

```bash
python gnm_reconstruct.py --input markers.csv --npz models/gnm_head.npz --output outputs/face.obj --case-metadata case_age.json
```

A v3 marker CSV can also carry `age_at_death_estimate` in its metadata. If the CSV
and external case document contain different non-null declarations, the run fails
before fitting. Differences in source, method or review status count as conflicts;
no declaration is averaged or silently preferred.

The one exception is an age typed at the **Case** step of the Blender workflow
(method `Operator-declared interval, Case step`, never reviewed). A documented
declaration that names a range replaces it, and the report names both intervals when
they differ. One without a range does not. The run still stops when the CSV comes from
a guided case whose reviewed fit already used the typed age for the eyes and the
document names another range: run without `--case-metadata`, or choose the file in
Blender, run diagnostics again and export.

An external document with no age
(or a null age) does not erase an existing nested case estimate. Remove/reconcile
an old declaration explicitly when correcting it. Other external case fields keep
their existing precedence. Duplicate JSON keys and non-finite constants in external
case documents are rejected rather than silently accepted.

## Inspect table ranges before choosing a scenario

```bash
python -m cranio.age_context compare --case-metadata case_age.json --tables table_a.json table_b.json --output age_comparison.json
```

`--tables` accepts local JSON paths in the requested order (no table is bundled). The
output includes each table's citation, revision, SHA-256 and reported age range,
the case-file hash, raw declarations, interval intersection and interpretation.
Existing output paths are refused. Equal inputs produce byte-identical comparison
JSON; no timestamp is added. The command does not run any fit or pick a winner.

| Comparison | Meaning |
|---|---|
| `no_estimate` | No case range was supplied |
| `unreviewed_estimate` | Case range retained but not screened against a table |
| `no_table_selected` | A reviewed estimate exists, but no table was selected |
| `table_age_unknown` | Selected table has no supplied age range |
| `within_reported_range` | Entire case interval lies within the table interval |
| `partial_overlap` | Intervals intersect but the case interval is not contained |
| `outside_reported_range` | Intervals do not intersect |

Endpoints are inclusive: touching at one bound is an intersection, not evidence
of applicability. There is no probability score, interpolation or automatic choice.
A table whose age range is unknown stays `table_age_unknown`. This change does not
fill it; source-verified metadata is required.

Selecting `--tissue-table` in a fit adds this comparison to the existing tissue
context. It still requires the existing explicit label/axis controls to replace
any depths. Without a table, the case estimate is reported with
`no_table_selected`. JSON stores `marker_metadata.age_context`; TXT includes the
range, method, source and the limitation that soft-tissue ageing is not modelled.
No age field means no age audit or extra warnings on the legacy/default path.

## Blender

The tissue panel has an optional **Age assessment JSON** file field, empty by
default. Select the case document above. Reading happens only on explicit tissue
**Apply** or marker/offline **Export**, never during redraw or live fitting.
Choosing or clearing the file moves no marker. With the eyes in the fit it can change
the face, because the age opens or closes the eye rule: the live preview fits again, and
the case needs new diagnostics. The guided **Run diagnostics** then reads the file too.

The tissue audit uses this file alone. The text typed in **Declared age interval** at
the Case step is not compared with a tissue table. With the eyes in the fit and no file
chosen, `30`, `30-35`, `30 years` or `30 de ani` there opens the eye rule, and the marker
CSV carries it as an unreviewed declaration.

Apply records a snapshot of the age comparison and source-file hash in the
existing marker history. Editing the file later cannot rewrite that history.
A subsequent Apply uses the new file. Exports embed the current assessment and
its source-file hash into v3 CSV, so the offline pipeline does not depend on that
file still being available. A missing/malformed selected file fails the action;
existing marker state and an existing CSV remain intact. The path is stored in
`.blend`; distribute the JSON with the scene if later actions need it, or clear
the field to stop supplying current age metadata. Historical records remain.

No CT validation, automatic age-based table selection, age-conditioned prior or
ageing model is introduced. The numerical fit and its defaults remain unchanged.
