"""Case settings of "skin follows skull" (spec 5.1). Standard library only.

The case craniometry document holds the authoritative block

    skull_follow = {'enabled': True, 'radius_mm': R}

written only while the feature is on, so the hash of every older document stays the same.
R has no default. The CLI flags --skull-follow and --depth-radius-mm are used only for a
document without the block; a flag that disagrees with the block is an error.
"""
import math

BLOCK = 'skull_follow'
FIELDS = ('enabled', 'radius_mm')


def _radius_ok(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def validate_block(block):
    """Raise ValueError unless ``block`` is {'enabled': bool, 'radius_mm': finite > 0}."""
    if not isinstance(block, dict) or set(block) != set(FIELDS):
        raise ValueError(f'{BLOCK} must hold exactly: {", ".join(FIELDS)}')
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


def with_block(document, enabled, radius_mm=None):
    """A copy of ``document`` with the block written when on and removed when off."""
    out = {k: v for k, v in document.items() if k != BLOCK}
    if enabled:
        out[BLOCK] = validate_block({'enabled': True, 'radius_mm': radius_mm})
    return out


def check_flags(skull_follow, depth_radius_mm):
    """The CLI flags on their own: R without the switch, or the switch without R, is refused."""
    if type(skull_follow) is not bool:
        raise ValueError('skull_follow must be boolean')
    if depth_radius_mm is not None and not _radius_ok(depth_radius_mm):
        raise ValueError('--depth-radius-mm must be a finite number above 0 (mm)')
    if depth_radius_mm is not None and not skull_follow:
        raise ValueError('--depth-radius-mm needs --skull-follow')
    if skull_follow and depth_radius_mm is None:
        raise ValueError('--skull-follow needs --depth-radius-mm: the radius R has no default')


def resolve(document, skull_follow=False, depth_radius_mm=None):
    """The settings this fit uses: {'enabled': True, 'radius_mm': R} or None (off).

    The document block is authoritative; flags apply only without it, and flags that
    disagree with it raise ValueError.
    """
    check_flags(skull_follow, depth_radius_mm)
    block = document_block(document)
    if block is not None:
        if skull_follow and (not block['enabled'] or float(depth_radius_mm) != float(block['radius_mm'])):
            raise ValueError('--skull-follow/--depth-radius-mm disagree with the skull_follow block of the case '
                             'document, which is authoritative; remove the flags or change the document')
        return dict(block) if block['enabled'] else None
    if skull_follow:
        return {'enabled': True, 'radius_mm': float(depth_radius_mm)}
    return None
