"""Explicit v3/v4 marker interchange in world millimetres; legacy v1/v2 readable."""
import csv
import io
import json
from typing import NamedTuple

import numpy as np
from .catalog import canonical_label, canonicalize_keys
from .landmarks import CONFIDENCE_WEIGHTS, DEFAULT_CONFIDENCE
from .validation import finite_array
from .export import atomic_text

V2_MAGIC = "# gnm-marker-csv v2"
V3_MAGIC = "# gnm-marker-csv v3"
V4_MAGIC = "# gnm-marker-csv v4"
V3_FIELDS = ["label", "vertex", "placed", "x", "y", "z", "weight",
             "bone_x", "bone_y", "bone_z", "tissue_depth_mm", "tissue_source",
             "use_for_fit", "bone_status", "mapping_reviewed", "mapping_source", "marker_notes", "bone_source_id", "bone_source_geometry_sha256", "bone_anatomy", "articulation_reviewed"]
V4_FIELDS = V3_FIELDS + ["sigma_n_mm", "sigma_t_mm", "constraint", "normal_x", "normal_y", "normal_z"]
CONSTRAINT_NAMES = ("FULL", "NORMAL", "MINIMUM")


def _optional_sigma(value, name):
    """A declared sigma: empty or 0 means not entered (spec 5.3); otherwise finite and positive."""
    if value in ("", None):
        return None
    sigma = float(value)
    if sigma == 0:
        return None
    if not np.isfinite(sigma) or sigma < 0:
        raise ValueError(f"{name} must be finite and positive, or empty or 0 when not entered")
    return sigma


def _v4_fields(row):
    """sigma_n_mm, sigma_t_mm, constraint and normal of a v4 row; empty cells mean not entered."""
    constraint = (row.get("constraint") or "").strip() or "FULL"
    if constraint not in CONSTRAINT_NAMES:
        raise ValueError(f"unknown constraint {constraint!r}; expected one of {', '.join(CONSTRAINT_NAMES)}")
    cells = [row.get("normal_" + axis, "") for axis in "xyz"]
    normal = None
    if any(c not in ("", None) for c in cells):
        if any(c in ("", None) for c in cells):
            raise ValueError("normal needs all of normal_x, normal_y and normal_z")
        normal = [float(c) for c in cells]
        length = float(np.linalg.norm(normal)) if np.all(np.isfinite(normal)) else float("nan")
        if not length >= 0.5:
            raise ValueError("normal must be finite with length at least 0.5")
    return {"sigma_n_mm": _optional_sigma(row.get("sigma_n_mm"), "sigma_n_mm"),
            "sigma_t_mm": _optional_sigma(row.get("sigma_t_mm"), "sigma_t_mm"),
            "constraint": constraint, "normal": normal}


class MarkerTarget(NamedTuple):
    label: str
    vertex: int
    xyz: np.ndarray
    weight: float


def read_marker_csv(csv_path, index_to_label, label_to_vertex):
    with open(csv_path, encoding="utf-8-sig", newline="") as stream:
        lines = stream.read().splitlines(keepends=True)
    if not lines:
        raise ValueError("Marker CSV is empty")
    version = {V2_MAGIC: 2, V3_MAGIC: 3, V4_MAGIC: 4}.get(lines[0].strip(), 1)
    metadata = {"version": version}
    if version > 1:
        if len(lines) < 2 or not lines[1].lstrip().startswith("#"):
            raise ValueError("Versioned CSV requires a JSON metadata line")
        try:
            meta = json.loads(lines[1].lstrip()[1:].strip())
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid marker metadata: {exc}") from exc
        if not isinstance(meta, dict):
            raise ValueError("Marker metadata must be a JSON object")
        metadata.update(meta)
        metadata["version"] = version
    if version >= 3 and (metadata.get("units") != "mm" or
                         metadata.get("coordinate_space") != "world"):
        raise ValueError(f"v{version} requires units='mm' and coordinate_space='world'")
    if metadata.get("units", "mm") != "mm":
        raise ValueError("Marker units must be mm; explicitly convert before fitting")
    origin_policy=None
    if 'face_origins' in metadata or 'face_origin_policy' in metadata:
        from . import surface_origin as origin
        if version<3:
            raise ValueError('Face provenance requires v3 marker rows')
        if 'face_origin_policy' in metadata:
            origin_policy=origin.policy(metadata['face_origin_policy'])
            if origin_policy['case_id']!=metadata.get('case_id') or not isinstance(metadata.get('face_origin_base_weights'),dict):
                raise ValueError('Origin factors require matching case and pre-factor weights')
    face_origins = metadata.get('face_origins', {})
    face_base_weights = metadata.get('face_origin_base_weights', {})
    if isinstance(face_origins, dict):
        face_origins = canonicalize_keys(face_origins)
    if isinstance(face_base_weights, dict):
        face_base_weights = canonicalize_keys(face_base_weights)
    start = 2 if version > 1 else 0
    while start < len(lines) and (lines[start].lstrip().startswith('#') or not lines[start].strip()):
        start += 1
    reader = csv.DictReader(io.StringIO(''.join(lines[start:])), strict=True)
    try:
        fields = reader.fieldnames or []
        parsed = list(reader)
    except csv.Error as exc:
        raise ValueError(f'Malformed CSV: {exc}') from exc
    if len(fields) != len(set(fields)):
        raise ValueError('CSV has duplicate column headers')
    required = {"label", "vertex", "placed", "x", "y", "z", "weight"} if version >= 3 else {
        "gnm_landmark_index", "x", "y", "z"}
    if version == 4:
        required |= set(V4_FIELDS[len(V3_FIELDS):])
    if not required.issubset(reader.fieldnames or []):
        raise ValueError(f"CSV is missing required columns: {sorted(required)}")
    targets, skipped, seen_labels, seen_vertices = [], [], set(), set()
    bones, records = {}, {}
    # The add-on exports a marker whose bone is placed but whose depth is not entered with placed=0
    # and its bone point in unused_bones_mm: report the missing depth, not a missing placement.
    bone_only = metadata.get('unused_bones_mm')
    bone_only = set(canonicalize_keys(bone_only)) if isinstance(bone_only, dict) else set()
    for line_number, row in enumerate(parsed, 1):
        try:
            use_for_fit = True
            if None in row:
                raise ValueError("extra columns")
            if version >= 3:
                label = row["label"].strip()
                if not label:
                    raise ValueError("empty label")
                if canonical_label(label) in seen_labels:
                    raise ValueError(f"duplicate label {label}")
                seen_labels.add(canonical_label(label))
                if row["placed"] not in ("0", "1"):
                    raise ValueError("placed must be 0 or 1")
                if row["placed"] == "0":
                    skipped.append((canonical_label(label), "bone placed, depth not entered"
                                    if canonical_label(label) in bone_only else "not placed"))
                    continue
                vertex = int(row["vertex"])
                weight = float(row["weight"])
                enabled = row.get('use_for_fit') or '1'
                if enabled not in ('0', '1'):
                    raise ValueError('use_for_fit must be 0 or 1')
                use_for_fit = enabled == '1'
            else:
                enc = int(row["gnm_landmark_index"])
                label = index_to_label.get(enc)
                if label is None:
                    raise ValueError(f"unknown legacy index {enc}; export explicit v3 labels")
                if label in seen_labels:
                    raise ValueError(f"duplicate label {label}")
                seen_labels.add(label)
                vertex = label_to_vertex[label]
                weight = CONFIDENCE_WEIGHTS.get(label, DEFAULT_CONFIDENCE)
            xyz = finite_array([float(row[a]) for a in ("x", "y", "z")], label, (3,))
            if version < 3 and np.all(np.abs(xyz) < 1e-9):
                skipped.append((label, "legacy unplaced origin sentinel"))
                continue
            if vertex < 0 or (use_for_fit and vertex in seen_vertices):
                raise ValueError(f"negative or duplicate vertex {vertex}")
            if not np.isfinite(weight) or not 0 < weight <= 1:
                raise ValueError("weight must be finite and in (0, 1]")
            if version >= 3:
                review = row.get('mapping_reviewed') or ''
                if review not in ('', '0', '1'):
                    raise ValueError('mapping_reviewed must be 0 or 1 when specified')
                bone_status = row.get('bone_status') or 'unspecified'
                if bone_status not in ('unspecified', 'observed', 'reconstructed', 'inferred'):
                    raise ValueError('invalid bone_status')
                record = {'use_for_fit': use_for_fit, 'bone_status': bone_status,
                          'mapping_reviewed': None if review == '' else review == '1',
                          'mapping_source': row.get('mapping_source') or 'unspecified',
                          'marker_notes': row.get('marker_notes') or '',
                          'vertex': vertex, 'target_xyz_mm': xyz.tolist()}
                values = [row.get("bone_" + axis, "") for axis in "xyz"]
                if any(v not in ("", None) for v in values):
                    bone = finite_array([float(v) for v in values], f"{label} bone", (3,))
                    bones[label] = bone.tolist()
                    record["bone_xyz_mm"] = bone.tolist()
                depth = row.get("tissue_depth_mm", "")
                if depth not in ("", None):
                    depth = float(depth)
                    if not np.isfinite(depth) or depth < 0:
                        raise ValueError("tissue_depth_mm must be finite and nonnegative")
                    record["tissue_depth_mm"] = depth
                    if label in bones and not np.isclose(np.linalg.norm(xyz - bones[label]), depth,
                                                         atol=0.05, rtol=0):
                        raise ValueError("bone-to-target distance differs from tissue_depth_mm")
                record["tissue_source"] = row.get("tissue_source", "") or "unspecified"
                for name in ('bone_source_id', 'bone_source_geometry_sha256', 'bone_anatomy'):
                    record[name] = row.get(name) or ''
                articulation = row.get('articulation_reviewed') or ''
                if articulation not in ('', '0', '1'):
                    raise ValueError('articulation_reviewed must be 0 or 1')
                record['articulation_reviewed'] = None if articulation == '' else articulation == '1'
                if 'guided_scenario' in metadata:
                    record['csv_base_weight'] = weight
                if 'face_origins' in metadata or 'face_origin_policy' in metadata:
                    origins = face_origins
                    if not isinstance(origins,dict):
                        raise ValueError('Face origins must be an object keyed by marker label')
                    cl = canonical_label(label)
                    if cl in origins:
                        record['face_origin']=origin.validate_receipt(origins[cl],record)
                    if origin_policy and use_for_fit:
                        if cl not in origins:
                            raise ValueError('Active provenance policy requires a face receipt for each included marker')
                        kind=record['face_origin']['origin']
                        f=1. if kind=='original' else origin_policy[kind]['weight_factor']
                        base=face_base_weights.get(cl)
                        if f is None or type(base) not in (int,float) or not 0<base<=1 or weight!=base*f:
                            raise ValueError('CSV weight differs from the configured origin factor')
                        record.update(weight_before_origin_factor=base,origin_weight_factor=f)
                if version == 4:
                    record.update(_v4_fields(row))
                records[label] = record
            if not use_for_fit:
                skipped.append((canonical_label(label), 'documentation only (use_for_fit=0)'))
                continue
            seen_vertices.add(vertex)
            targets.append(MarkerTarget(canonical_label(label), vertex, xyz, weight))
        except (TypeError, KeyError, ValueError) as exc:
            raise ValueError(f"CSV data row {line_number}: {exc}") from exc
    metadata["bone_positions_mm"] = bones
    metadata["marker_records"] = records
    if 'workflow' in metadata:
        from .workflow import validate_exchange
        validate_exchange(metadata, parsed, records)
    # Legacy aliases are resolved only after the stored digests have been checked.
    bones = canonicalize_keys(bones)
    records = canonicalize_keys(records)
    metadata["bone_positions_mm"] = bones
    metadata["marker_records"] = records
    for key in ('face_origins', 'face_origin_base_weights'):
        if isinstance(metadata.get(key), dict):
            metadata[key] = canonicalize_keys(metadata[key])
    from .marker_audit import require_unique_landmarks, audit_landmarks
    labels, vertices = [t.label for t in targets], [t.vertex for t in targets]
    require_unique_landmarks(labels, vertices, [t.xyz for t in targets])
    metadata['landmark_audit'] = audit_landmarks(
        labels, vertices, bones={label: bones[label] for label in labels if label in bones})
    if version < 3:
        metadata["legacy_assumptions"] = "world millimetres; origin means unplaced; no bone positions"
    return targets, skipped, metadata


def confirmed_legacy_labels(metadata):
    """Catalog IDs in `confirmed_legacy_depths`: depths the user entered or confirmed (B1).

    Older exports may lack the key, or list old labels.
    """
    confirmed = metadata.get('confirmed_legacy_depths') or []
    if not isinstance(confirmed, list) or not all(isinstance(label, str) for label in confirmed):
        raise ValueError('confirmed_legacy_depths must list marker labels')
    return {canonical_label(label) for label in confirmed}


LEGACY_SKIP_REASON = 'unconfirmed legacy depth'
PLACEHOLDER_SKIP_REASON = 'depth not entered (0.0 mm placeholder)'


def unentered_depth_reasons(metadata):
    """B1 (spec 5.4c): rows whose depth the user did not enter, label -> skip reason.

    Read before a tissue table may replace a depth. An automatic legacy source, or no
    source with a depth above 0, is an unconfirmed legacy value; no source with an
    explicit 0.0 mm is the placeholder older code wrote. Rows without a depth are untouched.
    """
    from .catalog import depth_needs_confirmation, placeholder_source
    reasons = {}
    for label, record in metadata.get('marker_records', {}).items():
        source, depth = record.get('tissue_source'), record.get('tissue_depth_mm')
        if depth_needs_confirmation(source, depth):
            reasons[label] = LEGACY_SKIP_REASON
        elif placeholder_source(source) and depth == 0.0:
            reasons[label] = PLACEHOLDER_SKIP_REASON
    return reasons


def gate_unentered_depths(targets, metadata, reasons, *, accept=False, replaced=()):
    """Keep a depth the user did not enter only if confirmed in the CSV or explicitly accepted.

    Shared by every offline reader so they agree with Blender. A label a selected table
    replaced is no longer that depth. Returns (kept targets, skipped [(label, reason)], warnings).
    """
    confirmed = confirmed_legacy_labels(metadata)
    pending = {reason: [t.label for t in targets if reasons.get(t.label) == reason
                        and t.label not in replaced and t.label not in confirmed]
               for reason in (LEGACY_SKIP_REASON, PLACEHOLDER_SKIP_REASON)}
    titles = {LEGACY_SKIP_REASON: 'Unconfirmed legacy depths',
              PLACEHOLDER_SKIP_REASON: '0.0 mm placeholder depths without a source'}
    warnings, dropped = [], {}
    for reason, labels in pending.items():
        if not labels:
            continue
        if accept:
            warnings.append(f'{titles[reason]} fitted (--accept-legacy-depths): ' + ', '.join(labels))
        else:
            warnings.append(f'{titles[reason]} skipped; confirm or enter them in Blender, or pass '
                            '--accept-legacy-depths: ' + ', '.join(labels))
            dropped.update(dict.fromkeys(labels, reason))
    kept = [t for t in targets if t.label not in dropped]
    return kept, [(t.label, dropped[t.label]) for t in targets if t.label in dropped], warnings


def write_marker_csv_v3(csv_path, rows, metadata=None):
    """Validate the serialized v3 interchange before atomically publishing it.

    Model bounds, fit sufficiency and scientific approval remain separate.
    """
    meta = dict(metadata or {})
    meta.update(version=3, units="mm", coordinate_space="world")
    with atomic_text(csv_path, validate=lambda path: read_marker_csv(path, {}, {})) as stream:
        stream.write(V3_MAGIC + "\n# " + json.dumps(meta, sort_keys=True, ensure_ascii=False,
                                                   allow_nan=False) + "\n")
        writer = csv.DictWriter(stream, fieldnames=V3_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return meta


def write_marker_csv_v4(csv_path, rows, metadata=None):
    """Validate the serialized v4 interchange (v3 plus sigma, constraint and normal) before publishing."""
    meta = dict(metadata or {})
    meta.update(version=4, units="mm", coordinate_space="world")
    with atomic_text(csv_path, validate=lambda path: read_marker_csv(path, {}, {})) as stream:
        stream.write(V4_MAGIC + "\n# " + json.dumps(meta, sort_keys=True, ensure_ascii=False,
                                                   allow_nan=False) + "\n")
        writer = csv.DictWriter(stream, fieldnames=V4_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return meta


def write_marker_csv_v2(csv_path, rows, metadata=None):
    meta = {"version": 2, "units": "mm", **(metadata or {})}
    with atomic_text(csv_path) as stream:
        stream.write(V2_MAGIC + "\n# " + json.dumps(meta, ensure_ascii=False,
                                                  allow_nan=False) + "\n")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["gnm_landmark_index", "x", "y", "z"])
        writer.writerows(sorted(rows))
    return meta


def load_csv_targets(csv_path, index_to_label, label_to_vertex):
    targets, skipped, _ = read_marker_csv(csv_path, index_to_label, label_to_vertex)
    return targets, skipped
