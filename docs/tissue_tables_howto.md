> **Historical (5.3.0a1).** The remark on `dense_regions.json` describes dense offsets removed in 5.3.0a1. See [CHANGELOG, section 5.3.0a1](../CHANGELOG.md).

# Versioned tissue tables: data exchange (A1.1)

The data-exchange module described here does not move markers. The separate
[A1.3 scenario workflow](TISSUE_SCENARIOS.md) now provides explicit selected-marker
application and offline comparison; source-direction enforcement remains pending.

This module validates structure, not scientific accuracy or applicability. It
performs no fitting, table selection in Blender, marker movement, weighting,
direction conversion or uncertainty simulation. A loaded/imported table never
overrides a case's manually recorded depths or coordinates. No tissue table is
bundled any more (see the last section): you supply your own file.

## Create, inspect and exchange

```bash
python -m cranio.tissue template --id my_table --output my_table.json
python -m cranio.tissue inspect my_table.json
python -m cranio.tissue export-csv --input my_table.json --output my_table.csv
python -m cranio.tissue import-csv --input my_table.csv --output checked_table.json
```

CLI outputs must be new files unless `--overwrite` is explicit. Even with that
flag, replacing the input is forbidden. Writers validate before atomic replacement;
failed writes preserve an existing destination. The Python writer API provides
atomic replacement; its caller is responsible for deciding overwrite policy.

`load_table(Path(...))` reads an explicit local file. A bare string identifier is
rejected (the bundled tables were removed); there is no download or remote
schema resolution. The wheel and Blender ZIP include the schema. Runtime uses
standard-library code and existing NumPy helpers, not jsonschema/SciPy/TensorFlow.

## Schema and metadata

The authoritative schema is `cranio/data/tissue/schema.json` (schema version 1,
units mm). Its deliberately restricted JSON Schema subset is evaluated by the
shared module. Unsupported schema keywords/references fail closed. Unknown data
fields fail validation, to catch misspellings rather than silently lose metadata.

Every table contains `id`, `revision`, `provenance`, `citation`, `doi`,
`measurement_method`, `posture`, `sex`, `age_range_years`, `ancestry_label`, `n`,
`notes`, `landmarks` and `regions`. Preserve cohort labels as the source states
them. Enter a full citation when verified; never fabricate bibliographic details.
Unknown scientific fields use JSON `null`, not zero, an empty string or a guessed
value. Use `TODO(verify-source)` notes for unresolved source review. A revision
identifies curated data; changing values requires a new revision by the curator.

Each landmark/region row requires `central_mm` (nullable). Optional fields are:

| Field | Contract |
| --- | --- |
| `estimator` | mean / median / shorth / 75-shormax / null; descriptive, never calculated from another estimator |
| `sd_mm` | nonnegative or null; missing SD warns; zero SD warns that inverse-variance weighting is undefined |
| `p10_mm`, `p90_mm` | nonnegative or null; P10 cannot exceed P90 |
| `n` | positive integer or null; optional row-specific sample count |
| `measurement_direction` | bone_normal / vertical / sagittal / other / null; metadata only in A1.1 |
| `direction_notes` | explain the reference frame/sign or an `other` direction; nullable |
| `provenance` | legacy_hardcoded / source_transcription / user_supplied; inherited from table when absent |
| `notes` | free text |

Directions must eventually be interpreted in a reviewed case frame. Merely storing
`vertical` or `sagittal` here does not define a vector. Missing SD does not produce
a default variance. No range thresholds, tissue depths or source coefficients
are generated. Negative values, NaN/Inf, booleans as numbers, duplicate JSON keys,
duplicate CSV labels and malformed rows are rejected.

## CSV format (not marker CSV)

This is **tissue-table CSV v1**, independent of marker-coordinate CSV v11/v12/v2/v3.
It begins with `# gnm-tissue-table-csv v1`, then `# ` followed by one-line JSON
metadata excluding the row collections. The third line is the header. Exported
columns are `scope,label,central_mm,estimator,sd_mm,p10_mm,p90_mm,n,measurement_direction,direction_notes,notes,provenance`.
`scope` is `landmarks` or `regions`. Blank scientific cells mean null; blank
provenance inherits the table value. Only scope, label and central_mm columns
are mandatory. UTF-8, quoted commas and multiline notes round-trip. Decimal
numbers use a period; convert other spreadsheets explicitly before import.

`inspect` prints the normalized table and an audit record containing its ID,
revision, citation, provenance, exact source-file SHA-256 and warnings. Library
callers must surface `TissueTable.warnings`; validation warnings are returned,
not printed at import time. The hash records source bytes, so a formatting-only
change also changes it. `document` returns a detached copy; writing/reloading an
edited document produces a new record. This infrastructure does not certify
transcription, cohort suitability or anatomical correspondence.

## Bundled tables were removed (5.2.0a12)

Earlier versions shipped two tables, `legacy_hardcoded` (27 marker depths, five
facial region offsets and the scalp offset) and `var2026_table2` (the 32 positions
of VAR 2026 Table 2). They are gone, together with **Apply Table 2 Tissue Depths**,
the marker sets Paper 32 / Legacy 27, `landmark_vertex_map.json`,
`build_landmark_map.py` and `tools/verify_tissue_migration.py`. No marker depth is
built in: the user enters every value (see [MARKERS](MARKERS.md)). Only
`cranio/data/tissue/schema.json` remains in that folder. The tables you supply
(`--tissue-table FILE`, `--tissue-compare FILE,FILE`, or the Blender local JSON
choice) are read once per run; a bare ID such as `var2026_table2` is rejected with
a message that says so.

The provenance value `legacy_hardcoded` stays valid in the schema, because the
numerical heuristics that carry it (check policy, tolerances) and the dense-region
offsets still use it. Those offsets are not marker values. `brow_median` 5.0,
`punte_nazala` 3.0, `zigomatic` 8.5, `infraorbital` 7.0, `barbie` 10.0 and the
scalp 5.0 mm moved unchanged to `cranio/data/dense_regions.json`, so the dense fit
is identical to before. The historical engineering comparison of the former
defaults (`tests/fixtures/tissue_defaults_24d3706.json` and the migration helper)
was removed with the data it compared; the task notes `TASK_A1_4` to `TASK_A1_6`
describe that earlier procedure and are kept as history. Offline fitting uses the
CSV's world-mm targets, never targets rebuilt from a catalogue.
