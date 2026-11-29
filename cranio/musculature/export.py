"""The skin-to-muscle gap map as a coloured PLY (diagnostic)."""
import numpy as np

from ..export import atomic_text

NO_MUSCLE = 9999.0          # gap_mm written where no muscle lies within the map distance


def _colour(gap, scale):
    """Red where the muscle lies outside the skin, white at contact, blue as the gap grows; grey: none."""
    if not np.isfinite(gap):
        return 160, 160, 160
    x = float(np.clip(gap / scale, -1.0, 1.0))
    if x < 0:
        return 255, int(255 * (1 + x)), int(255 * (1 + x))
    return int(255 * (1 - x)), int(255 * (1 - .6 * x)), 255


def export_gap_ply(path, vertices, triangles, gap, scale_mm=30.0):
    with atomic_text(path) as f:
        f.write('ply\nformat ascii 1.0\n')
        f.write('comment units mm; skin-to-muscle gap of a generic atlas transfer (estimated); '
                'negative = muscle outside the skin; not uncertainty or accuracy\n')
        f.write(f'comment color_scale_mm {scale_mm:.9g}; gap_mm {NO_MUSCLE:g} = no muscle within the map distance\n')
        f.write(f'element vertex {len(vertices)}\n')
        f.write('property float x\nproperty float y\nproperty float z\n')
        f.write('property uchar red\nproperty uchar green\nproperty uchar blue\n')
        f.write('property float gap_mm\n')
        f.write(f'element face {len(triangles)}\n')
        f.write('property list uchar int vertex_indices\nend_header\n')
        for v, g in zip(vertices, gap):
            r, gr, b = _colour(g, scale_mm)
            value = g if np.isfinite(g) else NO_MUSCLE
            f.write(f'{v[0]:.6f} {v[1]:.6f} {v[2]:.6f} {r} {gr} {b} {value:.6f}\n')
        for t in triangles:
            f.write(f'3 {t[0]} {t[1]} {t[2]}\n')
