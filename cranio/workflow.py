"""Data-only predicates shared by Blender, CSV interchange and diagnostics."""
import csv
import hashlib
import json
import math
from dataclasses import dataclass

from .catalog import BY_ID, MARKERS, canonical_label
from .checks import JAW_OPEN, open_jaw_pairs, pairs_text
from .mapping import correspondence_key, GNM_V3_VERTEX_COUNT
from . import donor_distances
from .craniometry import bone_length_targets, has_chord_rows
from .solver import SOLVER_REVISION

DONOR_REVISION = 2
DISTANCE_DONOR_REVISION = 3
EXACT_DONOR_REVISION = 4
DONOR_REVISIONS = (1, DONOR_REVISION, DISTANCE_DONOR_REVISION, EXACT_DONOR_REVISION)
DONOR_METHOD = 'manual_donor'
SOLVER_METHOD = 'gnm_statistical'
# The schema of a solver state in the reordered workflow. A case recorded before it (schema 1, the
# eight-step workflow) is refused, not migrated; a signed manual donor state keeps schema 1 (R13).
SOLVER_STATE_SCHEMA = 2
OLD_CASE = 'Case created with an earlier version of the add-on: start a new case'
# Keys add-on 22.0 added to the donor distance rows; a donor state signed before never held them.
_LATER_DISTANCE_KEYS = ('sigma_confirmed',)


def solver_settings():
    """Settings of a guided state fitted by the unified solver; the donor-only settings stay out."""
    return dict(solver_revision=SOLVER_REVISION, diagnostic_revision=3, placement_revision=1,
                correspondence_revision=1)


def donor_distance_rows(rows):
    """Donor distance rows as the donor state recorded them before add-on 22.0 (copies; R13)."""
    return [{key: value for key, value in row.items() if key not in _LATER_DISTANCE_KEYS} for row in rows]


def legacy_confidence(label):
    """The catalog confidence that add-ons before 22.0 used as a marker's default weight.

    Only the frozen donor state of a signed case uses it, so that its input digest and its replay
    stay exactly as signed. It never reaches the unified solver.
    """
    from .landmarks import CONFIDENCE_WEIGHTS, DEFAULT_CONFIDENCE
    return float(CONFIDENCE_WEIGHTS.get(canonical_label(label), DEFAULT_CONFIDENCE))


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(data.encode('utf8')).hexdigest()


@dataclass(frozen=True)
class Issue:
    message: str
    label: str = ''
    warning: bool = False
    step: str = ''              # key of the step that fixes it, when that is another step
    detail: str = ''            # names and values shown under the message, never translated


def case_checks(state):
    for key, title in CASE_FIELDS:
        if not state['case'].get(key, '').strip():
            yield Issue(title)


CASE_FIELDS = (
    ('case_id', 'Case ID'), ('protocol_id', 'Protocol / revision'), ('observer_id', 'Operator'),
    ('modality', 'Scan modality'), ('acquisition_posture', 'Acquisition posture'),
    ('sex_range', 'Declared sex assessment'), ('age_range', 'Declared age interval'),
    ('donor_id', 'Donor ID'), ('donor_hash', 'Donor SHA-256'))


def skull_checks(state):
    skull = state['skull']
    if not skull['metric']:
        yield Issue('Set metric scale to 0.001')
    if not skull['sources']:
        yield Issue('Register the observed skull')
    for fragment in skull['unregistered']:
        yield Issue('Register fragment: ' + fragment)
    length = skull['measured_mm']
    if length is None or skull['known_mm'] <= 0 or abs(length - skull['known_mm']) > skull['tolerance_mm']:
        yield Issue('Check the known length')
    if not skull['laterality']:
        yield Issue('Review anatomical left and right')


CRANIOMETRY_INCOMPLETE = ('A craniometry entry is incomplete or invalid. The preview, diagnostics and export '
                          'wait for it')


def craniometry_checks(state):
    """The chord rows the craniometry gives the fit, and the age its eye rule needs."""
    if state['skull'].get('craniometry_problem'):           # only in a state built to be drawn
        yield Issue(CRANIOMETRY_INCOMPLETE, detail=state['skull']['craniometry_problem'])
    for row in state['skull'].get('donor_distances', []):
        problem = donor_distances.issue(row, GNM_V3_VERTEX_COUNT)
        if problem:
            yield Issue(f"{row['name']}: {problem}")
    if state['skull'].get('craniometry'):
        for message, detail in bone_length_targets(state['skull']['craniometry']):
            yield Issue(message, warning=True, detail=detail)
    yield from eye_age_checks(state)


def eye_age_checks(state):
    """With the eyes in the fit: a missing age, or a Case step age that contradicts the age file.

    The state does not record whether an age file is chosen (a new key would change the digest of
    every reviewed case), so the first message names both places.
    """
    skull = state['skull']
    if 'eye_age_range_years' not in skull:
        return
    from .age_context import parse_years, years_text
    used, typed = skull['eye_age_range_years'], parse_years(state['case'].get('age_range', ''))
    if used is None and typed is None:
        yield Issue('Eyes in the fit: no age in years. Enter it at the Case step (30 or 30-35). '
                    'If an age file is chosen, run diagnostics to read it', warning=True, step='case')
    elif used is None:
        yield Issue('Eyes in the fit: the chosen age file is not read or has no range. '
                    'Run diagnostics to read it, or clear the file to use the Case step age', warning=True)
    elif typed is not None and (typed[1] < used[0] or used[1] < typed[0]):
        yield Issue('The Case step and the age file name different ages. The eyes use the file', warning=True,
                    step='case', detail=f'{years_text(typed)} \u00b7 {years_text(used)}')


def depth_entered(row):
    """A typed depth, 0.0 included; None is the only 'not entered'."""
    return row.get('depth') is not None


def is_used(row):
    """Placed, included and with a depth: the only markers that carry requirements."""
    return bool(row.get('included', True) and row.get('placed') and depth_entered(row))


_MENU = frozenset(lm.id for lm in MARKERS)


def _carries_values(state, label):
    """Unbound (pre-correspondence) states never required custom markers to be reviewed or valued."""
    return state['settings'].get('correspondence_revision') == 1 or canonical_label(label) in _MENU


def donor_checks(state):
    if not state['donor_verified']:
        yield Issue('Load and verify the GNM donor')
    rows = state['markers']
    vertices = set()
    bound = state['settings'].get('correspondence_revision') == 1
    for label, row in rows.items():
        if not is_used(row) or not _carries_values(state, label):
            continue
        if bound and row['vertex'] is not None and (
                type(row['vertex']) is not int or not 0 <= row['vertex'] < GNM_V3_VERTEX_COUNT):
            yield Issue('Vertex outside the GNM donor', label)
        elif (row['vertex'] is None or not row['mapping_reviewed'] or
              (bound and row.get('mapping_receipt') != correspondence_key(label, row['vertex'], state['case']['donor_hash']))):
            yield Issue('Review skin correspondence', label)
        elif row['vertex'] in vertices:
            yield Issue('Duplicate donor vertex', label)
        else:
            vertices.add(row['vertex'])


def placement_errors(row):
    if not row.get('included', True):
        return
    if not row.get('placed'):
        yield 'Place marker'
    elif row.get('placement_issue'):
        yield row['placement_issue']
    elif not row['normal_reviewed']:
        yield 'Review surface normal'
    if row and not row['kind']:
        yield 'Choose landmark type'


def marker_checks(state):
    for label, row in state['markers'].items():
        if is_used(row):
            for reason in placement_errors(row):
                yield Issue(reason, label)


VALUE_FIELDS = ('depth', 'direction', 'dx', 'dy', 'dz', 'sigma_n', 'sigma_t', 'source', 'note')


def value_errors(row):
    # NORMAL and MINIMUM fit the normal direction only; their tangent is free, so sigma_t is optional.
    free_tangent = row.get('constraint') in ('NORMAL', 'MINIMUM')
    for field, title in [('depth', 'Enter depth'), ('sigma_n', 'Enter positive normal sigma'),
                         ('sigma_t', 'Enter positive tangent sigma')]:
        value = row.get(field)
        if field == 'sigma_t' and free_tangent and value is None:
            continue
        if value is None or not math.isfinite(value) or value < 0 or (field != 'depth' and value == 0):
            yield title
    if row.get('direction') not in ('NORMAL', 'VECTOR'):
        yield 'Choose direction'
    elif row['direction'] == 'VECTOR':
        vector = [row.get(k) for k in ('dx', 'dy', 'dz')]
        if any(v is None or not math.isfinite(v) for v in vector) or math.hypot(*vector) < 1e-8:
            yield 'Enter a nonzero world direction'
    if not row.get('source', '').strip():
        yield 'Enter tissue source'
    if not row.get('note', '').strip():
        yield 'Enter value note'


def value_checks(state):
    for label, row in state['markers'].items():
        if row.get('included', True) and row.get('placed') and not depth_entered(row):
            yield Issue('Enter depth to use this marker', label, warning=True)
        elif is_used(row) and _carries_values(state, label):
            errors = list(value_errors(row))
            if errors:
                yield Issue(', '.join(errors), label)


def marker_status(row):
    """First actionable marker status shared by the list and viewport objects.

    Bone-side only: the GNM correspondence is reviewed in the GNM head step (model-side checks)."""
    if not row['included']:
        return 'Excluded'
    reason = next(placement_errors(row), '')
    if reason == 'Place marker':
        return 'Unplaced'
    if not depth_entered(row):
        return 'Depth not entered'
    if row.get('placement_issue'):
        return 'Checking placement source' if reason == 'Checking placement source' else 'Check placement'
    if reason:
        return reason
    if any(value_errors(row)):
        return 'Missing values'
    if not row['target_consistent']:
        return 'Check target'
    return 'Ready'


# Two used markers this close weigh one region twice in the fit: a warning, never a blocker.
NEAR_BONE_MM = 4.0
NEAR_GNM_MM = 4.0
# Catalog markers whose GNM skin vertices lie closer than NEAR_GNM_MM on the GNM v3 mean face
# (tests/test_near_pairs.py recomputes this list from the official asset).
GNM_NEAR_PAIRS = (('Acanthion', 'Nasospinale'), ('Midphiltrum', 'Subspinale'), ('Acanthion', 'Subspinale'),
                  ('Orbitale_Left', 'Zygoorbitale_Left'), ('Orbitale_Right', 'Zygoorbitale_Right'),
                  ('FrontomalareAnterior_Left', 'FrontomalareOrbitale_Left'),
                  ('FrontomalareAnterior_Right', 'FrontomalareOrbitale_Right'))
NEAR_BONE = ('Bone point within 4 mm of another used marker: the two weigh this region twice; '
             'keep one or check both placements')
NEAR_GNM = ('Maps to nearly the same GNM skin point as another used marker: the two weigh this region '
            'twice; keep one or check both')


def near_pair_checks(state):
    """Warnings for used markers that nearly coincide: their bone points (this case) or their
    catalog GNM vertices (when neither correspondence was changed)."""
    used = sorted((label, row) for label, row in state['markers'].items() if is_used(row))
    found = {}
    for i, (a, row_a) in enumerate(used):
        if row_a.get('bone') is None:
            continue
        for b, row_b in used[i + 1:]:
            if row_b.get('bone') is not None and math.dist(row_a['bone'], row_b['bone']) < NEAR_BONE_MM:
                found.setdefault(a, NEAR_BONE)
                found.setdefault(b, NEAR_BONE)
    by_id = {canonical_label(label): (label, row) for label, row in used}
    for pair in GNM_NEAR_PAIRS:
        rows = [by_id.get(key) for key in pair]
        if all(r is not None and r[1].get('vertex') == BY_ID[key].gnm_vertex for r, key in zip(rows, pair)):
            for label, _ in rows:
                found.setdefault(label, NEAR_GNM)
    for label in sorted(found):
        yield Issue(found[label], label, warning=True)


def jaw_checks(state):
    """One warning when the markers of the fit read as an open mandible.

    The targets are those of guided_solver.observations_from_state, so the CLI judges the same markers.
    The rule needs no GNM vertex: a marker without one still counts. A half-entered row is left out.
    """
    from .guided_solver import observations_from_state
    rows = {label: dict(row, vertex=row.get('vertex') or 0) for label, row in state['markers'].items()
            if row.get('target') is not None}
    observations, _ = observations_from_state(dict(markers=rows))
    pairs = open_jaw_pairs({obs.label: obs.target for obs in observations})
    if pairs:
        yield Issue(JAW_OPEN, warning=True, step='skull', detail=pairs_text(pairs))


def review_checks(state):
    yield from jaw_checks(state)
    yield from near_pair_checks(state)
    for label, row in state['markers'].items():
        if not row['included'] and row['placed'] and depth_entered(row) and not row['exclusion'].strip():
            yield Issue('Document exclusion', label)
        if is_used(row) and not row['target_consistent']:
            yield Issue('Reapply depth and direction to target', label)
    placed = [r for r in state['markers'].values() if is_used(r)]
    if len(placed) < 4:
        yield Issue('At least four placed constraints are required')
    elif sum(r['constraint'] == 'FULL' for r in placed) < 3:
        yield Issue('Pose needs three full-position constraints')


def diagnostic_checks(state):
    report = state.get('diagnostic') or {}
    if not report or report.get('inputs') != input_digest(state):
        yield Issue('Run diagnostics for the current inputs')
        return
    for finding in report['findings']:
        yield Issue(finding['message'], finding.get('label', ''),
                    warning=bool(not finding.get('blocking') and state.get('acknowledgement', '').strip()
                                 and state.get('accepted_report') == digest(report)))


def input_digest(state):
    return digest({k: state[k] for k in ('case', 'skull', 'donor_verified', 'markers', 'settings')})


METHOD_CHANGED = ('The fit method changed to the GNM statistical solver; the face will differ from the previous '
                  'donor result. The signed bundle on disk is unchanged.')


def moved_to_solver(state):
    """An earlier manual donor case now fitted by the solver: its stored diagnostic is a donor report."""
    report = state.get('diagnostic')
    return state.get('method') == SOLVER_METHOD and isinstance(report, dict) and 'donor_revision' in report


def is_signed_donor_case(state):
    """A manual donor case accepted for exactly its current inputs; it replays through donor_fit.

    Signed: donor revision 1 to 4 (no solver revision), an accepted report equal to the digest of
    the stored diagnostic, and that diagnostic computed for the current inputs. Any edit changes
    the input digest, so an edited case is no longer signed and moves to the unified solver.
    """
    settings = state.get('settings') or {}
    report = state.get('diagnostic')
    accepted = state.get('accepted_report')
    return bool(state.get('method', DONOR_METHOD) == DONOR_METHOD and 'solver_revision' not in settings
                and settings.get('donor_revision', 1) in DONOR_REVISIONS
                and isinstance(report, dict) and accepted and accepted == digest(report)
                and report.get('inputs') == input_digest(state))


@dataclass(frozen=True)
class Step:
    """One workflow step. ``key`` is its identity; its number is only its position in STEPS."""
    key: str
    title: str
    check: object
    optional: bool = False      # findings never block the next step or the export


def _markers_checks(state):
    """Placement (bone side) and the entered values of every used marker."""
    yield from marker_checks(state)
    yield from value_checks(state)


def _gnm_checks(state):
    """Model-side checks: the verified GNM head, the reviewed correspondences, then the diagnostic."""
    yield from donor_checks(state)
    yield from diagnostic_checks(state)


def _none(state):
    return ()


# The workflow order, declared once. Everything else names a step by its key. The steps before the
# GNM head need only the skull and the entered values (bone-side checks).
STEPS = (Step('case', 'Case', case_checks), Step('skull', 'Skull', skull_checks),
         Step('craniometry', 'Craniometry', craniometry_checks), Step('markers', 'Markers', _markers_checks),
         Step('marker_checks', 'Marker checks', review_checks),
         Step('gnm_fit', 'GNM head and fit', _gnm_checks),
         Step('anatomy', 'Anatomical information', _none, optional=True),
         Step('export', 'Export', _none))
KEYS = tuple(step.key for step in STEPS)
LAST = KEYS[-1]                 # the export step: it also lists the first earlier blocker
# Steps that offer the manual preview (a guided-solver GNM fit: it needs the GNM head and the
# reviewed correspondences, so it sits beside the live preview).
PREVIEW_STEPS = ('gnm_fit',)


def number(key):
    """The 1-based position of the step ``key``."""
    return KEYS.index(key) + 1


def step_key(n):
    """The key of the step at position ``n`` (1-based)."""
    return STEPS[n - 1].key


def panel_id(key):
    """The Blender id of the sidebar panel of step ``key``; specialist panels name it as their parent."""
    return f'GNM_PT_workflow_{number(key)}'


def at_step(context, key):
    """Whether the Blender scene of ``context`` shows the step ``key`` (False without the workflow
    and for a refused old case)."""
    w = getattr(context.scene, 'workflow', None)
    return w is not None and not getattr(w, 'refused', False) and step_key(w.step) == key


def require_correspondences(state):
    """Raise on the first model-side blocker (the GNM head and its reviewed correspondences)."""
    for issue in donor_checks(state):
        if not issue.warning:
            raise ValueError(f"Step {number('gnm_fit')} — {issue.label} {issue.message}".strip())


def evaluate(state):
    issues = [list(step.check(state)) for step in STEPS]
    earlier = next((i for step, group in zip(STEPS[:-1], issues[:-1]) if not step.optional
                    for i in group if not i.warning), None)
    if earlier:
        issues[-1].append(earlier)
    return issues


def require_ready(state, through=None):
    """Raise on the first blocker of the steps up to ``through`` (a key or a position; default:
    every step before the export). Optional steps never block."""
    last = number(through) if isinstance(through, str) else through or number(LAST) - 1
    for n, (step, group) in enumerate(zip(STEPS[:last], evaluate(state)[:last]), 1):
        if step.optional:
            continue
        for issue in group:
            if not issue.warning:
                raise ValueError(f'Step {n} — {issue.label} {issue.message}'.strip())


def read_values(stream, labels):
    """Validate the entire label-keyed edit before Blender mutates any RNA."""
    reader = csv.DictReader(stream)
    fields = ('label', *VALUE_FIELDS)
    if sorted(reader.fieldnames or []) != sorted(fields):
        raise ValueError('Unexpected values CSV header')
    rows = {}
    for line, row in enumerate(reader, 2):
        label = row.pop('label')
        if label not in labels or label in rows or None in row or None in row.values():
            raise ValueError(f'Invalid or duplicate row at line {line}: {label}')
        for key in ('depth', 'dx', 'dy', 'dz', 'sigma_n', 'sigma_t'):
            value = float(row[key]) if row[key].strip() else None
            if value is not None and (not math.isfinite(value) or abs(value) > 1e30 or
                    (key == 'depth' and value < 0) or (key.startswith('sigma') and value <= 0)):
                raise ValueError(f'{label}: invalid {key}')
            row[key] = value
        if row['direction'] not in ('', 'NORMAL', 'VECTOR'):
            raise ValueError(f'{label}: unknown direction')
        if row['direction'] == 'VECTOR' and any('world direction' in e for e in value_errors(row)):
            raise ValueError(f'{label}: invalid world direction')
        rows[label] = row
    if not rows:
        raise ValueError('Empty values CSV')
    return rows


def validate_exchange(meta, csv_rows, records):
    """A reviewed workflow and its ordinary v3/v4 rows describe the same fit.

    A solver state carries the craniometry document its chords come from: the CSV holds that same
    document (its reference-frame snapshot apart), or, when the state has none, a document without
    chord rows. A v4 row also matches the state in sigma, constraint and surface normal.
    """
    state = meta['workflow']
    try:
        if state.get('method') == SOLVER_METHOD and state.get('schema') != SOLVER_STATE_SCHEMA:
            raise ValueError(OLD_CASE)
        if (meta['version'] not in (3, 4) or state['schema'] != (1 if state['method'] == DONOR_METHOD
                                                                 else SOLVER_STATE_SCHEMA)
                or state['method'] not in (DONOR_METHOD, SOLVER_METHOD)
                or state['case']['donor_hash'] != meta['model_sha256']
                or any(state['case'][k] != meta[k] for k in ('case_id', 'observer_id', 'protocol_id'))
                or set(state['markers']) != {r['label'] for r in csv_rows}
                or state['diagnostic']['geometry'] != {s['id']: s['geometry_sha256'] for s in meta['bone_sources']}):
            raise ValueError('Inconsistent workflow metadata')
        require_ready(state)
        distances = state['skull'].get('donor_distances', [])
        document = meta.get('craniometry', {})
        recorded = document.get('donor_distances', [])
        if state['method'] == DONOR_METHOD:
            recorded = donor_distance_rows(recorded)
        if distances != recorded:
            raise ValueError('Donor distances differ from the craniometry record')
        if state['method'] == SOLVER_METHOD:
            own = state['skull'].get('craniometry')
            if own is not None and _without_frame(own) != _without_frame(meta.get('craniometry')):
                raise ValueError('Craniometry document differs from the one the workflow fitted')
            if own is None and has_chord_rows(document):
                raise ValueError('Craniometry chords were not part of the reviewed workflow fit')
            from .eye_observations import eyes_in_fit
            if own is None and eyes_in_fit(document):
                raise ValueError('Eyes in the fit were not part of the reviewed workflow fit')
            if own is not None and eyes_in_fit(own):
                _check_eye_exchange(meta, state, own)
            from .skull_follow.settings import resolve as skull_follow
            if own is None and skull_follow(document) is not None:
                raise ValueError('Skin follows skull was not part of the reviewed workflow fit')
            if own is not None and skull_follow(own) is not None:
                geometry = state['diagnostic']['geometry']
                if any(geometry.get(row['id']) != row['geometry_sha256'] for row in own.get('bone_sources', [])):
                    raise ValueError('Skin-follows-skull bone sources differ from the reviewed source geometry')
        if distances:
            points = {point['code']: point for point in document['points']}
            for control in distances:
                a, b = control['endpoints']
                if not math.isclose(math.dist(a['xyz_mm'], b['xyz_mm']), control['bone_mm'], abs_tol=1e-7):
                    raise ValueError('Donor distance differs from the measured chord')
                for endpoint in (a, b):
                    point = points[endpoint['code']]
                    if (point['status'] != 'observed' or not point['definition_reviewed']
                            or any(point[key] != endpoint[key] for key in ('xyz_mm', 'source_id', 'source_geometry_sha256'))
                            or state['diagnostic']['geometry'].get(point['source_id']) != point['source_geometry_sha256']):
                        raise ValueError('Donor distance endpoint differs from reviewed bone geometry')
        for csv_row in csv_rows:
            label = csv_row['label']
            row = state['markers'][label]
            record = records.get(label)
            if (bool(row['placed']) and depth_entered(row)) != (record is not None):
                raise ValueError(f'{label}: workflow placement differs from CSV')
            weight = float(csv_row['weight'])
            if (row['included'] != (csv_row['use_for_fit'] == '1')
                    or not _same_weight(state, label, row['weight'], weight, meta['version'])
                    or row['vertex'] != (int(csv_row['vertex']) if csv_row['vertex'] else None)
                    or (state['settings'].get('correspondence_revision') == 1 and
                        row['mapping_reviewed'] != (csv_row['mapping_reviewed'] == '1'))):
                raise ValueError(f'{label}: workflow constraints differ from CSV')
            if record is None:
                continue
            if state['settings'].get('placement_revision') == 1 and row['included']:
                uid, placed_hash = row['bone_source_id'], row['placement_sha256']
                geometry = state['diagnostic']['geometry']
                if (not uid or not placed_hash or record['bone_source_id'] != uid
                        or record['bone_status'] != row['bone_status']
                        or record['bone_source_geometry_sha256'] != placed_hash
                        or ((row['bone_status'] == 'observed' or uid in geometry) and geometry.get(uid) != placed_hash)):
                    raise ValueError(f'{label}: placement differs from reviewed source geometry')
            if (row['included'] != record['use_for_fit'] or row['vertex'] != record['vertex']
                    or row['bone'] != record['bone_xyz_mm'] or row['target'] != record['target_xyz_mm']
                    or row['mapping_reviewed'] != record['mapping_reviewed']
                    or (row['included'] and (row['depth'] != record['tissue_depth_mm']
                                             or row['source'] != record['tissue_source']))):
                raise ValueError(f'{label}: workflow inputs differ from CSV')
            if meta['version'] == 4:
                surface = row['normal'] if row['normal'] is not None and math.hypot(*row['normal']) >= .5 else None
                if (record['sigma_n_mm'] != row['sigma_n'] or record['sigma_t_mm'] != row['sigma_t']
                        or record['constraint'] != row['constraint']
                        or record['normal'] != (None if surface is None else list(surface))):
                    raise ValueError(f'{label}: workflow sigma, constraint or normal differs from CSV')
    except (AttributeError, TypeError, KeyError, IndexError) as exc:
        raise ValueError('Malformed guided workflow metadata') from exc


def _check_eye_exchange(meta, state, document):
    """The CLI rebuilds the eye observations from the CSV: same age, same bone-source hashes as the guided fit."""
    from .age_context import resolve
    estimate = resolve(meta)['estimate']
    declared = None if estimate is None or estimate['range_years'] is None else list(estimate['range_years'])
    if state['skull'].get('eye_age_range_years') != declared:
        raise ValueError('Age declaration differs from the one the workflow fitted the eyes with; '
                         'run diagnostics again')
    geometry = state['diagnostic']['geometry']
    if any(geometry.get(row['id']) != row['geometry_sha256'] for row in document.get('bone_sources', [])):
        raise ValueError('Eye bone sources differ from the reviewed source geometry')


def _without_frame(document):
    """A craniometry document without its reference-frame snapshot, which the export adds (R19)."""
    if not isinstance(document, dict):
        return document
    return {key: value for key, value in document.items() if key != 'reference_frame'}


def _same_weight(state, label, recorded, written, version):
    """The CSV weight is the state's, except in a v4 export of a signed donor case.

    There the state keeps the weight its donor fit used, while the v4 column holds the explicit
    multiplier (1 when not set): equal, or the state's weight is the column times the legacy
    catalog confidence that replaced that default 1.
    """
    if recorded == written:
        return True
    return (version == 4 and state['method'] == DONOR_METHOD
            and recorded == written * legacy_confidence(label))
