"""Median time of the live-preview solve (cranio.preview.fit_preview) at 8, 48 and 80 markers.

Synthetic engineering fixture: model-mean vertices displaced by seeded noise, one
isotropic sigma, FULL constraints. It times the solver, not anatomy. Set
OPENBLAS_NUM_THREADS=1 before Python for comparable numbers. The design budget is 100 ms.
"""
import argparse
import json
from pathlib import Path
import platform
import statistics
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

BUDGET_MS = 100.
SETTINGS = dict(identity_subspace='all', prior_strength=1., prior_weight=1.)


def snapshot(model, count, seed, noise_mm=.5, sigma_mm=1.):
    rng = np.random.default_rng(seed)
    verts = np.linspace(0, model.vertex_count - 1, count).astype(int)
    targets = model.mu[verts].astype(float) + rng.normal(size=(count, 3)) * noise_mm
    return dict(labels=[f'P{i}' for i in range(count)], verts=verts, targets=targets, weights=[1.] * count,
                sigma_n=[sigma_mm] * count, sigma_t=[sigma_mm] * count, constraints=['FULL'] * count,
                normals=[None] * count, chords=[])


def median_ms(model, count, repeats, seed):
    from cranio.preview import fit_preview
    snap = snapshot(model, count, seed)
    fit_preview(model, snap, SETTINGS)  # warm-up, not timed
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        solution, _ = fit_preview(model, snap, SETTINGS)
        times.append((time.perf_counter() - start) * 1000.)
    return statistics.median(times), min(times), max(times), bool(solution.converged)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--npz', required=True)
    parser.add_argument('--repeats', type=int, default=20)
    parser.add_argument('--seed', type=int, default=48)
    parser.add_argument('--markers', type=int, nargs='+', default=[8, 48, 80])
    args = parser.parse_args(argv)
    from cranio.backend import GNMBackend
    model = GNMBackend(args.npz).load(dtype=np.float32)
    rows = []
    for count in args.markers:
        median, low, high, converged = median_ms(model, count, args.repeats, args.seed)
        rows.append(dict(markers=count, median_ms=round(median, 2), min_ms=round(low, 2),
                         max_ms=round(high, 2), converged=converged, within_budget=median <= BUDGET_MS))
    print(json.dumps(dict(repeats=args.repeats, budget_ms=BUDGET_MS, numpy=np.__version__,
                          python=platform.python_version(), platform=platform.platform(),
                          rows=rows), indent=2))
    return 0 if all(row['within_budget'] for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
