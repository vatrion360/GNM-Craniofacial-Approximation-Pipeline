"""Case settings of "skin follows skull" (spec 5.1). Standard library only.

The case craniometry document holds the authoritative block

    skull_follow = {'enabled': True, 'radius_mm': R}                       # case markers only
    skull_follow = {'enabled': True, 'radius_mm': R, 'background': {...}}  # plus a tissue table

written only while the feature is on, so the hash of every older document stays the same.
R has no default. ``background`` (opt-in) holds the operator's tissue table as
{'table_id', 'table_sha256', 'rows': {catalog id: {'depth_mm', 'sd_mm'}}}: the population depths
that continue the field where the case has no marker (background.py). The CLI flags
--skull-follow, --depth-radius-mm and --skull-follow-table are used only for a document without
the block; a flag that disagrees with the block is an error.
"""
import math

BLOCK = 'skull_follow'
FIELDS = ('enabled', 'radius_mm')
OPTIONAL = ('background',)
BACKGROUND_FIELDS = ('table_id', 'table_sha256', 'rows')


def _radius_ok(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def validate_background(background):
    """Raise ValueError unless ``background`` is a table id, its SHA-256 and at least one row
    {'depth_mm': finite >= 0, 'sd_mm': finite > 0}."""
    if not isinstance(background, dict) or set(background) != set(BACKGROUND_FIELDS):
        raise ValueError(f'{BLOCK} background must hold exactly: {", ".join(BACKGROUND_FIELDS)}')
    if not isinstance(background['table_id'], str):
        raise ValueError(f'{BLOCK} background table_id must be text')
    sha = background['table_sha256']
    if not isinstance(sha, str) or len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
        raise ValueError(f'{BLOCK} background table_sha256 must be a lowercase SHA-256')
    rows = background['rows']
    if not isinstance(rows, dict) or not rows:
        raise ValueError(f'{BLOCK} background rows must name at least one marker')
    for label, row in rows.items():
        if (not isinstance(label, str) or not isinstance(row, dict) or set(row) != {'depth_mm', 'sd_mm'}
                or not _number(row['depth_mm']) or row['depth_mm'] < 0
                or not _number(row['sd_mm']) or row['sd_mm'] <= 0):
            raise ValueError(f'{BLOCK} background row {label!r} needs depth_mm >= 0 and sd_mm > 0')
    return background


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_block(block):
    """Raise ValueError unless ``block`` is {'enabled': bool, 'radius_mm': finite > 0} plus an
    optional valid ``background``."""
    if (not isinstance(block, dict) or not set(FIELDS) <= set(block)
            or not set(block) <= set(FIELDS) | set(OPTIONAL)):
        raise ValueError(f'{BLOCK} must hold exactly: {", ".join(FIELDS)} (and optionally background)')
    if 'background' in block:
        validate_background(block['background'])
    if type(block['enabled']) is not bool:
        raise ValueError(f'{BLOCK} enabled must be true or false')
    if not _radius_ok(block['radius_mm']):
        raise ValueError(f'{BLOCK} radius_mm must be a finite number above 0 (mm); there is no default')
    return block


def document_block(document):
    """The validated block of a case document, or None when it has none."""
    if not isinstance(document, dict) or BLOCK not in document:
        return None
    return validate_block(document[BLOCK])


def with_block(document, enabled, radius_mm=None, background=None):
    """A copy of ``document`` with the block written when on and removed when off."""
    out = {k: v for k, v in document.items() if k != BLOCK}
    if enabled:
        block = {'enabled': True, 'radius_mm': radius_mm}
        if background is not None:
            block['background'] = background
        out[BLOCK] = validate_block(block)
    return out


def check_flags(skull_follow, depth_radius_mm, background=None):
    """The CLI flags on their own: R or a table without the switch, or the switch without R, is refused."""
    if background is not None and not skull_follow:
        raise ValueError('--skull-follow-table needs --skull-follow')
    if type(skull_follow) is not bool:
        raise ValueError('skull_follow must be boolean')
    if depth_radius_mm is not None and not _radius_ok(depth_radius_mm):
        raise ValueError('--depth-radius-mm must be a finite number above 0 (mm)')
    if depth_radius_mm is not None and not skull_follow:
        raise ValueError('--depth-radius-mm needs --skull-follow')
    if skull_follow and depth_radius_mm is None:
        raise ValueError('--skull-follow needs --depth-radius-mm: the radius R has no default')


def resolve(document, skull_follow=False, depth_radius_mm=None, background=None):
    """The settings this fit uses: {'enabled': True, 'radius_mm': R[, 'background': {...}]} or None.

    The document block is authoritative; flags apply only without it, and flags that
    disagree with it raise ValueError. ``background`` is a block built from --skull-follow-table.
    """
    check_flags(skull_follow, depth_radius_mm, background)
    if background is not None:
        validate_background(background)
    block = document_block(document)
    if block is not None:
        if skull_follow and (not block['enabled'] or float(depth_radius_mm) != float(block['radius_mm'])
                             or (background is not None and background != block.get('background'))):
            raise ValueError('--skull-follow/--depth-radius-mm/--skull-follow-table disagree with the skull_follow '
                             'block of the case document, which is authoritative; remove the flags or change the '
                             'document')
        return dict(block) if block['enabled'] else None
    if skull_follow:
        out = {'enabled': True, 'radius_mm': float(depth_radius_mm)}
        if background is not None:
            out['background'] = background
        return out
    return None
