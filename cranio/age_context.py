"""Operator-declared age intervals: a tissue-table audit, never a fitting target.

Bounds imply neither a distribution nor a confidence level. Operator review is
not independent validation. All unknown scientific values stay null.

The declared range also decides the applicability of the Guyomarc'h 2012 eye rule
(cranio.rules.eyes): its eyes enter the fit only with a declared lower bound of at
least 18 years. The age changes no target, sigma or tissue value; an unreviewed
estimate or an upper bound past 95 years is noted, not refused.
"""
import argparse
import copy
import hashlib
import json
import math
import re
from pathlib import Path
from .tissue import _json, load_table

KEY = 'age_at_death_estimate'
LIMITATION = ('Soft-tissue ageing is not modelled. No age parameter is inferred for GNM. '
              'Age-range overlap alone does not establish table applicability or accuracy; '
              'no table is selected and no target or fit is changed by this audit.')
# The method of an age typed at the Case step: the interval is the only thing the operator declared.
STEP_METHOD = 'Operator-declared interval, Case step'
_YEARS = re.compile(r'\s*(\d{1,3})(?:\s*[-\u2013\u2014]\s*(\d{1,3}))?\s*(?:years?|yrs?|(?:de\s+)?ani)?\s*', re.IGNORECASE)
_MAX_TYPED_YEARS = 120


def empty_estimate() -> dict:
    """Template with no invented age, method or source."""
    return dict(schema_version=1, range_years=None, method=None, source=None, reviewed=False)


def validate_estimate(value: dict | None) -> dict | None:
    """Validate a closed versioned declaration and return an independent copy."""
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != set(empty_estimate()):
        raise ValueError(f'{KEY}: expected fields {sorted(empty_estimate())}')
    if type(value['schema_version']) is not int or value['schema_version'] != 1:
        raise ValueError(f'{KEY}: schema_version must be 1')
    if type(value['reviewed']) is not bool:
        raise ValueError(f'{KEY}: reviewed must be boolean')
    bounds = value['range_years']
    if bounds is not None:
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError(f'{KEY}: range_years must contain two bounds or be null')
        for number in bounds:
            try:
                valid = type(number) in (int, float) and math.isfinite(number) and number >= 0
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError(f'{KEY}: bounds must be finite nonnegative numbers')
        if bounds[0] > bounds[1]:
            raise ValueError(f'{KEY}: lower bound exceeds upper bound')
    for key in ('method', 'source'):
        if value[key] is not None and not isinstance(value[key], str):
            raise ValueError(f'{KEY}: {key} must be text or null')
        text = ' '.join((value[key] or '').split()).casefold()
        if value['reviewed'] and (text in {'', 'unknown', 'unspecified', 'not reported',
                                         'not recorded', 'unavailable', 'null', 'none', 'n/a'}
                                  or text.startswith('todo')):
            raise ValueError(f'{KEY}: reviewed estimate requires documented {key}')
    if value['reviewed'] and bounds is None:
        raise ValueError(f'{KEY}: reviewed estimate requires range_years')
    return copy.deepcopy(value)


def parse_years(text: str) -> list[int] | None:
    """The years typed at the Case step, '30' or '30-35' with an optional unit; anything else is not guessed."""
    match = _YEARS.fullmatch(text)
    if match is None:
        return None
    lower = int(match[1])
    upper = lower if match[2] is None else int(match[2])
    return [lower, upper] if lower <= upper <= _MAX_TYPED_YEARS else None


def step_estimate(text: str) -> dict | None:
    """The age typed at the Case step as an unreviewed declaration, or None when it names no years."""
    years = parse_years(text)
    return None if years is None else dict(empty_estimate(), range_years=years, method=STEP_METHOD, source=text)


def is_step_estimate(estimate: dict | None) -> bool:
    """An age typed at the Case step. A reviewed assessment is documented, whatever its method says."""
    return estimate is not None and estimate['method'] == STEP_METHOD and not estimate['reviewed']


def years_text(bounds) -> str:
    """'30' or '30\u201335'."""
    lower, upper = (f'{bound:g}' for bound in bounds)
    return lower if lower == upper else f'{lower}\u2013{upper}'


def _case(metadata: dict) -> dict:
    case = metadata.get('case_metadata')
    if case is None:
        return {}
    if not isinstance(case, dict):
        raise ValueError('Case metadata must be a JSON object')
    return case


def is_declared(metadata: dict) -> bool:
    """Distinguish an explicitly unknown age from the unchanged legacy path."""
    return KEY in metadata or KEY in _case(metadata)


def choose(first: dict | None, second: dict | None) -> dict | None:
    """The declaration that counts of two; ValueError when both are documented, or both typed, and differ.

    An age typed at the Case step gives way to a documented one that names an interval.
    """
    if first is None or second is None or first == second:
        return second if first is None else first
    typed = [is_step_estimate(estimate) for estimate in (first, second)]
    if typed[0] == typed[1]:
        raise ValueError('Conflicting age_at_death_estimate declarations')
    step, documented = (first, second) if typed[0] else (second, first)
    return step if documented['range_years'] is None else documented


def resolve(metadata: dict) -> dict:
    """The declared age of the CSV and its case metadata, without averaging; see choose for two of them."""
    declarations = dict(csv=validate_estimate(metadata.get(KEY)),
                        case_metadata=validate_estimate(_case(metadata).get(KEY)))
    try:
        estimate = choose(*declarations.values())
    except ValueError as exc:
        raise ValueError(f'{exc}; reconcile CSV/case metadata') from None
    return dict(estimate=copy.deepcopy(estimate), declarations=declarations)


def _replaced_warnings(case: dict) -> list[str]:
    """Name an age typed at the Case step that a documented one with other years replaced."""
    if case['estimate'] is None or is_step_estimate(case['estimate']):
        return []
    years = case['estimate']['range_years']
    return [f"Case step age {years_text(typed['range_years'])} replaced by the documented case age {years_text(years)}"
            for typed in case['declarations'].values() if is_step_estimate(typed) and typed['range_years'] != years]


def describe_age(metadata: dict, table=None) -> dict:
    """Compare inclusive reported intervals without selecting or applying a table."""
    case = resolve(metadata)
    estimate = case['estimate']
    bounds = estimate['range_years'] if estimate else None
    reference = table.document['age_range_years'] if table else None
    intersection = None
    if bounds is None:
        status = 'no_estimate'
    elif not estimate['reviewed']:
        status = 'unreviewed_estimate'
    elif table is None:
        status = 'no_table_selected'
    elif reference is None:
        status = 'table_age_unknown'
    else:
        lo, hi = max(bounds[0], reference[0]), min(bounds[1], reference[1])
        intersection = [lo, hi] if lo <= hi else None
        status = ('outside_reported_range' if intersection is None else
                  'within_reported_range' if reference[0] <= bounds[0] and bounds[1] <= reference[1]
                  else 'partial_overlap')
    warnings = _replaced_warnings(case)
    if status != 'within_reported_range':
        warnings.append(f'Age assessment: {status}; review case estimate and tissue-table source. No age correction applied.')
    warnings.append(LIMITATION)
    return dict(schema_version=1, case=case, table=table.record() if table else None,
                source_file=copy.deepcopy(metadata.get('age_estimate_source_file')),
                table_range_years=copy.deepcopy(reference), comparison=status,
                intersection_years=intersection, warnings=warnings, interpretation=LIMITATION)


def age_text(record: dict) -> str:
    """Render supplied bounds, method and source, including explicit unknowns."""
    age = record['case']['estimate'] or empty_estimate()
    return (f"Age at death: range_years={age['range_years']}; reviewed={age['reviewed']}; "
            f"method={age['method']!r}; source={age['source']!r}.\n"
            f"Tissue age range_years={record['table_range_years']}; comparison={record['comparison']}.\n"
            + LIMITATION)


def load_case_age(path: str | Path) -> dict:
    """Hash the same bytes that are parsed. Other case fields are not imported.

    Blender calls this only on Apply/export, never during redraw or live fitting.
    """
    raw = Path(path).read_bytes()
    document = _json(raw.decode('utf-8-sig'))
    if not isinstance(document, dict) or KEY not in document:
        raise ValueError(f'Age case document must contain {KEY}')
    return {KEY: validate_estimate(document[KEY]),
            'age_estimate_source_file': dict(name=Path(path).name, sha256=hashlib.sha256(raw).hexdigest())}


def main(argv=None) -> int:
    """Create an unknown template or audit explicitly listed source tables."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    template = sub.add_parser('template')
    template.add_argument('--output', required=True)
    compare = sub.add_parser('compare')
    compare.add_argument('--case-metadata', required=True)
    compare.add_argument('--tables', nargs='+', required=True, help='Paths of your own table JSON files')
    compare.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try:
        output = Path(args.output)
        if output.exists() or output.is_symlink():
            raise ValueError('Output exists; choose a new path')
        if args.command == 'template':
            result = {KEY: empty_estimate()}
        else:
            metadata = load_case_age(args.case_metadata)
            tables = [load_table(source) for source in args.tables]
            result = dict(schema_version=1, case_metadata=metadata,
                          comparisons=[describe_age(metadata, table) for table in tables],
                          interpretation=LIMITATION)
        from .export import atomic_text
        with atomic_text(output) as stream:
            json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False)
            stream.write('\n')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
