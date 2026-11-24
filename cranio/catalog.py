"""Unified landmark catalog: one bundled data file, validated at import.

Standard library only. Labels unknown to the catalog (case-specific markers) pass
through `canonical_label` unchanged.
"""
from dataclasses import dataclass
import json
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parent / 'data' / 'landmarks.json'
REVISION = 'landmark-catalog-v1'
# Frozen literal: recognised as an automatically filled legacy depth source.
LEGACY_TABLE2_SOURCE = ('Rangel-de Lazaro et al. 2026, Table 2 p.30; DOI:10.4995/var.2024.24796; '
                        'normal female; Southwestern Native American; Rhine 1983 via Taylor 2001')
LEGACY_AUTO_DEPTH_SOURCES = frozenset({'legacy-unvalidated', LEGACY_TABLE2_SOURCE})
# No source at all, as older code wrote it next to a placeholder depth (compared after strip/casefold).
PLACEHOLDER_SOURCES = frozenset({'', 'unspecified'})

SIDES = ('right', 'left', 'midline')
ROLES = ('marker', 'bone_reference')
TYPES = ('I', 'II', 'III', None)
VERTEX_STATUSES = ('inherited_needs_review', 'candidate_needs_review', 'not_applicable')


@dataclass(frozen=True)
class Landmark:
    id: str
    name: str
    abbr: str
    side: str
    mirror: 'str | None'
    type: 'str | None'
    role: str
    definition: 'str | None'
    definition_source: 'str | None'
    gnm_vertex: 'int | None'
    vertex_status: str
    vertex_rule: str
    weight: 'float | None'
    mandibular: bool
    placement_hint: 'str | None'
    aliases: 'tuple[str, ...]'
    craniometry_code: 'str | None'
    bone_equivalent: bool


_FIELDS = tuple(Landmark.__dataclass_fields__)
# field -> (accepted types, nullable)
_KINDS = dict(id=(str, False), name=(str, False), abbr=(str, False), side=(str, False), mirror=(str, True),
              type=(str, True), role=(str, False), definition=(str, True), definition_source=(str, True),
              gnm_vertex=(int, True), vertex_status=(str, False), vertex_rule=(str, False),
              weight=((int, float), True), mandibular=(bool, False), placement_hint=(str, True),
              aliases=(list, False), craniometry_code=(str, True), bone_equivalent=(bool, False))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def _row(raw, index):
    where = f'landmark #{index}'
    if type(raw) is not dict:
        raise ValueError(f'{where}: not an object')
    if set(raw) != set(_FIELDS):
        raise ValueError(f'{where}: fields differ from the schema: {sorted(set(raw) ^ set(_FIELDS))}')
    where = f'landmark {raw["id"]!r}' if isinstance(raw['id'], str) else where
    for field, (kinds, nullable) in _KINDS.items():
        value = raw[field]
        if value is None:
            if not nullable:
                raise ValueError(f'{where}: {field} must not be null')
            continue
        bad_bool = isinstance(value, bool) and kinds not in (bool,)
        if bad_bool or not isinstance(value, kinds):
            raise ValueError(f'{where}: {field} has the wrong type')
        if isinstance(value, str) and not value.strip():
            raise ValueError(f'{where}: {field} is empty')
    aliases = raw['aliases']
    if any(type(a) is not str or not a for a in aliases):
        raise ValueError(f'{where}: aliases must be non-empty strings')
    if raw['side'] not in SIDES:
        raise ValueError(f'{where}: unknown side {raw["side"]!r}')
    if raw['role'] not in ROLES:
        raise ValueError(f'{where}: unknown role {raw["role"]!r}')
    if raw['type'] not in TYPES:
        raise ValueError(f'{where}: unknown type {raw["type"]!r}')
    if raw['vertex_status'] not in VERTEX_STATUSES:
        raise ValueError(f'{where}: unknown vertex_status {raw["vertex_status"]!r}')
    if (raw['side'] == 'midline') != (raw['mirror'] is None):
        raise ValueError(f'{where}: only midline rows have no mirror')
    if raw['role'] == 'marker':
        if raw['gnm_vertex'] is None or raw['gnm_vertex'] < 0 or raw['weight'] is None or raw['weight'] < 0:
            raise ValueError(f'{where}: a marker needs a vertex and a weight')
        if raw['vertex_status'] == 'not_applicable':
            raise ValueError(f'{where}: a marker needs a reviewable vertex status')
    elif raw['gnm_vertex'] is not None or raw['weight'] is not None or raw['vertex_status'] != 'not_applicable':
        raise ValueError(f'{where}: a bone reference has no vertex or weight')
    code = raw['craniometry_code']
    if code is not None:
        expected = {'right': '_R', 'left': '_L', 'midline': ''}[raw['side']]
        if code != raw['abbr'] + expected:
            raise ValueError(f'{where}: craniometry_code {code!r} does not follow abbr and side')
    if raw['bone_equivalent'] and (code is None or raw['role'] != 'marker'):
        raise ValueError(f'{where}: bone_equivalent needs a craniometry code on a marker')
    return Landmark(**{**raw, 'aliases': tuple(aliases)})


def load_catalog(path=CATALOG_PATH):
    """Read and validate a catalog file; any violation raises ValueError."""
    def reject(value):
        raise ValueError(f'Non-finite JSON number: {value}')
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=_unique_object,
                          parse_constant=reject)
    except json.JSONDecodeError as error:
        raise ValueError(f'Catalog is not valid JSON: {error}') from error
    if type(data) is not dict or set(data) != {'revision', 'landmarks'}:
        raise ValueError('Catalog must hold exactly revision and landmarks')
    if data['revision'] != REVISION:
        raise ValueError(f'Unsupported catalog revision {data["revision"]!r}')
    if type(data['landmarks']) is not list:
        raise ValueError('landmarks must be a list')
    rows = tuple(_row(raw, index) for index, raw in enumerate(data['landmarks']))

    by_id = {}
    for lm in rows:
        if lm.id in by_id:
            raise ValueError(f'Duplicate landmark id {lm.id!r}')
        by_id[lm.id] = lm
    names = {}
    for lm in rows:
        for alias in lm.aliases:
            if alias in by_id or alias in names:
                raise ValueError(f'Alias {alias!r} is not unique or collides with an id')
            names[alias] = lm.id
    vertices = [lm.gnm_vertex for lm in rows if lm.gnm_vertex is not None]
    if len(vertices) != len(set(vertices)):
        raise ValueError('GNM vertices must be unique')
    codes = [lm.craniometry_code for lm in rows if lm.craniometry_code]
    if len(codes) != len(set(codes)):
        raise ValueError('Craniometry codes must be unique')
    for lm in rows:
        if lm.mirror is None:
            continue
        other = by_id.get(lm.mirror)
        if other is None or other.mirror != lm.id or {lm.side, other.side} != {'right', 'left'}:
            raise ValueError(f'Mirror of {lm.id!r} is not symmetric')
    markers = [lm for lm in rows if lm.role == 'marker']
    if rows[:len(markers)] != tuple(markers):
        raise ValueError('Bone references must follow all markers')
    return rows


CATALOG = load_catalog()
MARKERS = tuple(lm for lm in CATALOG if lm.role == 'marker')
BY_ID = {lm.id: lm for lm in CATALOG}
_ALIASES = {alias: lm.id for lm in CATALOG for alias in lm.aliases}


def canonical_label(name):
    """Catalog ID for an ID or an old alias; anything else is returned unchanged."""
    return _ALIASES.get(name, name)


def auto_depth_source(source):
    """A source older versions wrote together with an automatic depth."""
    return isinstance(source, str) and source.strip() in LEGACY_AUTO_DEPTH_SOURCES


def placeholder_source(source):
    """No source: missing, '' or 'unspecified' (spaces and case ignored)."""
    return source is None or (isinstance(source, str) and source.strip().casefold() in PLACEHOLDER_SOURCES)


def depth_needs_confirmation(source, depth_mm):
    """B1 (spec 5.4c): a depth older code may have written, not the user; never entered automatically.

    An automatic legacy source, or no source with a depth above 0.0 mm. No source with
    0.0 mm (or no depth) is a placeholder, not a value.
    """
    return auto_depth_source(source) or (placeholder_source(source) and depth_mm is not None and depth_mm > 0)


def canonicalize_keys(mapping):
    """Re-key a mapping with canonical labels; two keys naming one landmark raise ValueError."""
    result = {}
    for key, value in mapping.items():
        label = canonical_label(key)
        if label in result:
            raise ValueError(f'Duplicate landmark {label!r} (key {key!r} repeats an earlier key)')
        result[label] = value
    return result
