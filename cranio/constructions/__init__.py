"""Immutable result types for forensic nose and eye constructions."""
from dataclasses import dataclass, field

PRIMITIVE_KINDS = ('point', 'segment', 'plane')
PRIMITIVE_ROLES = ('input', 'axis', 'measure', 'prediction')


@dataclass(frozen=True)
class Primitive:
    """A drawable construction element.

    ``coordinates`` holds one point for ``point``, two for ``segment`` and
    ``(origin, unit_normal)`` for ``plane``.
    """
    name: str
    kind: str
    role: str
    coordinates: tuple

    def as_dict(self):
        return {'name': self.name, 'kind': self.kind, 'role': self.role,
                'coordinates': [list(map(float, p)) for p in self.coordinates]}


@dataclass(frozen=True)
class Construction:
    """Outcome of one construction: predictions plus the geometry behind them."""
    method: str
    predicted: dict
    primitives: tuple
    axes: dict
    measures: dict
    missing: tuple = field(default=())
    notes: tuple = field(default=())

    def as_dict(self):
        return {
            'method': self.method,
            'predicted': {k: list(map(float, v)) for k, v in self.predicted.items()},
            'primitives': [p.as_dict() for p in self.primitives],
            'axes': {k: list(map(float, v)) for k, v in self.axes.items()},
            'measures': {k: float(v) for k, v in self.measures.items()},
            'missing': list(self.missing),
            'notes': list(self.notes),
        }
