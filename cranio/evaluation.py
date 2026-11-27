"""Independent landmark holdout checks on the unified statistical solver.

The excluded target NEVER enters pose fitting or coefficient fitting: each fold refits the
solver on the remaining observations, with their declared sigma. This tests generalisation
to landmark targets; it does not measure facial identity, population validity or accuracy
to an independently known face.
"""
import argparse
import json
from dataclasses import replace

import numpy as np
from .backend import GNMBackend
from .export import atomic_text
from .io_csv import read_marker_csv
from .identity import active_components
from .observations import from_csv
from .pipeline import _RetiredOption
from .solver import Prior, solve
from .validation import residual_metrics, sha256_file


def landmark_holdout(model, observations, prior=Prior(), identity_subspace='all'):
    """Leave one observation out, refit pose and identity with `solve`, predict the held-out vertex."""
    observations = list(observations)
    if len(observations) < 5:
        raise ValueError('holdout needs at least 5 observations')
    prior = replace(prior, active=active_components(model, identity_subspace))
    predictions, errors, converged = [], [], []
    for held_out, obs in enumerate(observations):
        kept = observations[:held_out] + observations[held_out + 1:]
        solution = solve(model, kept, prior=prior)
        predicted = solution.vertices[obs.vertex]
        predictions.append(predicted)
        errors.append(float(np.linalg.norm(predicted - np.asarray(obs.target, dtype=float))))
        converged.append(bool(solution.converged))
    return {'method': 'outer leave-one-landmark-out with pose and identity refitted by the unified solver',
            'identity_subspace': identity_subspace,
            'units': 'mm', 'metrics': residual_metrics(errors), 'errors_mm': errors,
            'predictions_mm': np.asarray(predictions).tolist(), 'fold_converged': converged,
            'interpretation': 'Generalisation to provided marker targets; not independent face accuracy'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    parser.add_argument('--npz', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--sigma-n-mm', type=float, default=None,
                        help='Case-wide normal sigma (mm) for a CSV without per-marker sigma; needs --sigma-t-mm')
    parser.add_argument('--sigma-t-mm', type=float, default=None,
                        help='Case-wide tangential sigma (mm), declared together with --sigma-n-mm')
    parser.add_argument('--prior-strength', type=float, default=1.0,
                        help='Multiplier of the identity prior rows (default 1)')
    for option in ('--regularization', '--max-iter'):
        parser.add_argument(option, action=_RetiredOption)
    parser.add_argument('--identity-subspace', choices=('all', 'head'), default='all')
    parser.add_argument('--accept-legacy-depths', action='store_true',
                        help='Also use depths older versions wrote and the user never confirmed (B1)')
    args = parser.parse_args(argv)
    try:
        from .io_csv import gate_unentered_depths, unentered_depth_reasons
        from .validation import validate_outputs
        validate_outputs([args.input, args.npz], [args.output])
        backend = GNMBackend(args.npz)
        targets, skipped, metadata = read_marker_csv(args.input, backend.index_to_label, backend.landmark_vertex_map)
        targets, gated, warnings = gate_unentered_depths(targets, metadata, unentered_depth_reasons(metadata),
                                                         accept=args.accept_legacy_depths)
        observations, sigma_skipped, _ = from_csv(targets, metadata, sigma_n_mm=args.sigma_n_mm,
                                                  sigma_t_mm=args.sigma_t_mm)
        skipped = skipped + gated + sigma_skipped
        digest = sha256_file(args.npz)
        if metadata.get('model_sha256') and metadata['model_sha256'] != digest:
            raise ValueError('Marker/model SHA-256 mismatch')
        model = backend.load()
        if not args.prior_strength > 0:
            raise ValueError('--prior-strength must be positive')
        result = landmark_holdout(model, observations, Prior(strength=args.prior_strength),
                                  identity_subspace=args.identity_subspace)
        result.update(labels=[x.label for x in observations], skipped=skipped, warnings=warnings,
                      input_sha256=sha256_file(args.input), model_sha256=digest)
        with atomic_text(args.output) as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
        print(args.output)
        return 0
    except (ValueError, OSError, np.linalg.LinAlgError) as exc:
        print(f'[FATAL ERROR] {exc}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
