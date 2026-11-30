"""Bone surface mesh: validated container, canonical rounding, OBJ reader."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True, eq=False)
class BoneMesh:
    """Triangle mesh of the bone: vertices (V,3) float64, triangles (F,3) int64."""

    vertices: np.ndarray
    triangles: np.ndarray

    def __post_init__(self):
        v = np.array(self.vertices, dtype=np.float64)
        t = np.array(self.triangles, dtype=np.int64)
        if v.ndim != 2 or v.shape[1] != 3:
            raise ValueError("vertices must have shape (V, 3)")
        if t.ndim != 2 or t.shape[1] != 3:
            raise ValueError("triangles must have shape (F, 3)")
        if not np.all(np.isfinite(v)):
            raise ValueError("vertices must be finite")
        if len(t) and (t.min() < 0 or t.max() >= len(v)):
            raise ValueError("triangle indices out of range")
        v.setflags(write=False)
        t.setflags(write=False)
        object.__setattr__(self, "vertices", v)
        object.__setattr__(self, "triangles", t)


def canonical_bone_mesh(vertices, triangles) -> BoneMesh:
    """Round coordinates exactly like ``export.export_obj`` (``:.6f``).

    The mesh used in Blender then carries the same bits as the OBJ read by
    the CLI through :func:`read_bone_obj`.
    """
    v = np.asarray(vertices, dtype=np.float64).reshape(-1, 3)
    rounded = np.array([[float(f"{x:.6f}") for x in row] for row in v],
                       dtype=np.float64).reshape(-1, 3)
    return BoneMesh(rounded, np.asarray(triangles, dtype=np.int64).reshape(-1, 3))


def read_bone_obj(path) -> BoneMesh:
    """NumPy-only OBJ reader: ``v`` and triangular ``f`` lines, 1-based."""
    verts, tris = [], []
    with open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "v":
                if len(parts) < 4:
                    raise ValueError(f"{path}:{lineno}: malformed vertex line")
                verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif parts[0] == "f":
                if len(parts) != 4:
                    raise ValueError(f"{path}:{lineno}: only triangular faces are supported")
                idx = [int(tok.split("/")[0]) for tok in parts[1:]]
                if min(idx) < 1:
                    raise ValueError(f"{path}:{lineno}: face indices must be positive")
                tris.append([i - 1 for i in idx])
    return BoneMesh(np.array(verts, dtype=np.float64).reshape(-1, 3),
                    np.array(tris, dtype=np.int64).reshape(-1, 3))
