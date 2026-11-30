"""Opt-in, uncalibrated input-error propagation through the unified statistical solver.

Not a posterior sampler or an anatomical confidence estimator. Each draw refits
rigid pose (scale 1) and identity on observations that carry the declared sigma.
Marker-only statistical fitting; no dense constraints, craniometry chords or local TPS.
"""
import argparse
import copy
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np

from .catalog import canonicalize_keys
from .identity import active_components
from .observations import from_csv
from .pipeline import _RetiredOption
from .solver import MAX_ITERATIONS, SOLVER_REVISION, build_prior, solve
from .validation import finite_array, has_documented_tissue_source, validate_points


def placement_config(document: dict, labels: list[str]) -> dict:
    """Validate per-coordinate isotropic placement SDs, without filling unknowns.

    SD is NOT a 3-D repeat-placement distance or its standard deviation. Conversion
    from repeat-session data needs a separately justified statistical model.
    """
    if not isinstance(document, dict) or set(document) != {'schema_version', 'placement'}:
        raise ValueError('Placement config requires only schema_version and placement')
    if type(document['schema_version']) is not int or document['schema_version'] != 1:
        raise ValueError('Unsupported placement config schema_version')
    rows = document['placement']
    if isinstance(rows, dict):
        rows = canonicalize_keys(rows)
    if not isinstance(rows, dict) or set(rows) - set(labels):
        raise ValueError('Placement contains unknown or excluded marker labels')
    result = {}
    for label in labels:
        row = rows.get(label, {'sigma_mm': None, 'source': None})
        if not isinstance(row, dict) or set(row) != {'sigma_mm', 'source'}:
            raise ValueError(f'{label}: placement requires sigma_mm and source')
        sigma, source = row['sigma_mm'], row['source']
        if sigma is not None:
            try:
                valid = type(sigma) in (int, float) and math.isfinite(sigma) and sigma >= 0
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError(f'{label}: sigma_mm must be finite and nonnegative, or null')
            if not has_documented_tissue_source(source):
                raise ValueError(f'{label}: configured placement SD requires a source/assumption statement')
        if source is not None and not isinstance(source, str):
            raise ValueError(f'{label}: placement source must be text or null')
        result[label] = copy.deepcopy(row)
    return result


def _truncated_depths(rng, location, sd, samples):
    """Sample N(location, sd) conditional on depth >= 0 by rejection, not clipping.

    location >= 0 guarantees acceptance probability >= 1/2. The finite iteration
    guard protects execution; it is not an anatomical threshold. Supplied values
    describe the UNTRUNCATED parent, not the resulting distribution's moments.
    """
    values = np.broadcast_to(location, (samples, len(location))).copy()
    active = sd > 0
    if active.any():
        draw = rng.normal(location[active], sd[active], size=(samples, int(active.sum())))
        for _ in range(1000):
            reject = draw < 0
            if not reject.any():
                break
            _, columns = np.nonzero(reject)
            draw[reject] = rng.normal(location[active][columns], sd[active][columns])
        else:
            raise RuntimeError('Truncated-normal rejection sampler failed to finish')
        values[:, active] = draw
    return finite_array(values, 'sampled depths')


def _fit_record(solution, labels):
    """Replayable numeric output and convergence diagnostics; the scale is always 1."""
    residual = {m.label: m.residual_mm for m in solution.markers}
    return dict(coefficients=solution.coefficients.tolist(), scale=1.0,
                rotation=solution.rotation.tolist(), translation_mm=solution.translation.tolist(),
                prior_strength=solution.prior_strength, residuals_mm=[residual[x] for x in labels],
                converged=solution.converged, stop_reason='converged' if solution.converged else 'iteration_cap',
                iterations=solution.iterations, flagged=list(solution.flagged))


def monte_carlo_identity(model, targets, metadata, *, placement=None, samples=200, seed=0,
                         allow_partial=False, table=None, depth_labels=(), axis_policy='unconfigured',
                         directions=None, identity_subspace='all', sigma_n_mm=None, sigma_t_mm=None,
                         prior=None, prior_variants=('off',), prior_strength=1.0) -> dict:
    """Refit paired, seeded perturbations without modifying caller inputs.

    Coordinates/errors are world mm. Placement independently translates bone/skin
    endpoint pairs while keeping axes fixed. Depth sampling explicitly selects
    table labels. Missing requested SDs fail unless allow_partial; null terms are
    then held fixed, listed as omitted and never relabelled zero/calibrated.
    At least one SD must be supplied. Prior scenarios share draws, never pooled.

    Each fit is `solve` on observations built by `observations.from_csv` with the declared sigma
    (v4 columns, reviewed workflow metadata, or --sigma-n-mm/--sigma-t-mm). A marker without sigma
    is skipped and listed in `sigma_skipped`; the perturbation model is unchanged.

    Returns JSON-compatible replay records, not meshes (A2.2) or coverage (A2.4).
    """
    if type(samples) is not int or samples < 2 or type(seed) is not int or seed < 0:
        raise ValueError('samples must be an integer >= 2; seed a nonnegative integer')
    if (isinstance(prior_strength, bool) or not isinstance(prior_strength, (int, float))
            or not math.isfinite(prior_strength) or prior_strength <= 0):
        raise ValueError('prior_strength must be finite and positive')
    if type(allow_partial) is not bool:
        raise ValueError('allow_partial must be boolean')
    if not isinstance(metadata, dict):
        raise ValueError('Marker metadata must be an object')
    if not isinstance(prior_variants, (list, tuple)):
        raise ValueError('prior_variants must be a list/tuple')
    variants = tuple(prior_variants)
    if not variants or any(v not in ('off', 'on') for v in variants) or len(set(variants)) != len(variants):
        raise ValueError('prior_variants must contain distinct off/on choices')
    if ('on' in variants) != (prior is not None):
        raise ValueError('Supply a prior exactly when an on variant is requested')
    if prior is not None and (not isinstance(prior, dict) or not {'mean', 'scale'} <= set(prior)):
        raise ValueError('Prior requires mean and scale')
    observations, sigma_skipped, sigma_provenance = from_csv(
        targets, metadata, sigma_n_mm=sigma_n_mm, sigma_t_mm=sigma_t_mm)
    fitted = {obs.label for obs in observations}
    targets = [t for t in targets if t.label in fitted]
    labels = [t.label for t in targets]
    indices = np.asarray([t.vertex for t in targets])
    if (any(not isinstance(s, str) or not s.strip() for s in labels) or len(set(labels)) != len(labels)
            or len(np.unique(indices)) != len(indices)):
        raise ValueError('Distinct nonempty labels and distinct vertices are required')
    original = validate_points([t.xyz for t in targets], 'original targets')
    weights = finite_array([obs.weight for obs in observations], 'weights', (len(targets),))
    if placement is not None and isinstance(placement, dict) and isinstance(placement.get('placement'), dict):
        # A row for a marker the fit skipped (sigma or normal missing) is dropped, never an error;
        # the skip reason is recorded in sigma_skipped. A label absent from the CSV still raises.
        skipped_labels = {label for label, _ in sigma_skipped}
        rows = canonicalize_keys(placement['placement'])
        placement = dict(placement, placement={k: v for k, v in rows.items() if k not in skipped_labels})
    config = placement_config(placement if placement is not None else
                              dict(schema_version=1, placement={}), labels)
    if 'face_origin_policy' in metadata:
        from .surface_origin import apply_sd
        config=apply_sd(config,metadata)
    if (not isinstance(depth_labels, (list, tuple)) or any(not isinstance(x, str) for x in depth_labels)
            or len(set(depth_labels)) != len(depth_labels)):
        raise ValueError('depth_labels must be a distinct list/tuple of labels')
    if depth_labels and table is None:
        raise ValueError('Depth sampling requires an explicit tissue table')
    if directions is not None and axis_policy != 'source':
        raise ValueError('Direction manifest requires source-axis mode')
    if not depth_labels and (table is not None or directions is not None or axis_policy != 'unconfigured'):
        raise ValueError('Table/direction options require explicit depth_labels')
    active = active_components(model, identity_subspace)
    planned, application = targets, None
    if depth_labels:
        from .tissue_application import apply_table
        planned, _, application = apply_table(targets, metadata, table, depth_labels, axis_policy, directions)
    central = finite_array([t.xyz for t in planned], 'central targets', original.shape)
    missing = [f'placement:{label}' for label in labels if config[label]['sigma_mm'] is None]
    warnings = ['Uncalibrated input-error propagation; not posterior or facial-accuracy confidence.',
                'Independent isotropic placement and independent depth errors are modelling assumptions; '
                'axes, correspondences, skull geometry and model basis are held fixed.',
                'Marker-only statistical fit: no dense rows, craniometry constraints or local TPS correction.']
    if not depth_labels:
        warnings.append('Depth variation not requested: all recorded skin depths/targets held fixed.')
    rows = {} if table is None else table.document['landmarks']
    depth_rows = []
    for label in depth_labels:
        row = rows[label]
        if row['sd_mm'] is None:
            missing.append(f'depth:{label}')
        elif row['estimator'] != 'mean':
            raise ValueError(f'{label}: Gaussian depth sampling requires a supplied mean; '
                             'median/shorth/75-shormax/unknown are not converted to means')
        depth_rows.append(dict(label=label, parent_location_mm=row['central_mm'],
                               parent_sd_mm=row['sd_mm'], estimator=row['estimator'],
                               status='omitted_missing_sd' if row['sd_mm'] is None else 'configured'))
    if missing and not allow_partial:
        raise ValueError('Uncalibrated/missing error inputs: '+', '.join(missing)+
                         '. Supply SDs or explicitly allow_partial for conditional sensitivity only.')
    known = [r['sigma_mm'] for r in config.values()] + [r['parent_sd_mm'] for r in depth_rows]
    if all(value is None for value in known):
        raise ValueError('No error SD is configured; no ensemble can be labelled uncertainty')
    if missing:
        warnings.append('Conditional sensitivity only; omitted errors held fixed: '+', '.join(missing))
    if not any(value is not None and value > 0 for value in known):
        warnings.append('All configured SDs are zero: deterministic replay, not evidence of certainty.')
    if application is not None:
        warnings.extend(table.warnings)
        warnings.extend(application['context']['warnings'])
        warnings.append(application['interpretation'])
    if sigma_skipped:
        warnings.append('Skipped, not fitted: ' + ', '.join(f'{label} ({reason})' for label, reason in sigma_skipped))
    if metadata.get('version') not in (3, 4):
        warnings.append('Legacy CSV: bone positions and provenance unavailable; placement-only analysis.')
    warnings.extend(metadata.get('landmark_audit', {}).get('warnings', []))
    records = metadata.get('marker_records', {})
    unreviewed = [label for label in labels if records.get(label, {}).get('mapping_reviewed') is not True]
    if unreviewed:
        warnings.append('Mapping review absent/not confirmed: '+', '.join(unreviewed))
    # Generate once with a local, explicit generator so prior scenarios are paired.
    rng = np.random.Generator(np.random.PCG64(seed))
    sigmas = np.array([config[label]['sigma_mm'] or 0.0 for label in labels])
    placement_draws = rng.normal(size=(samples, len(labels), 3)) * sigmas[None, :, None]
    depths = _truncated_depths(rng, np.array([r['parent_location_mm'] for r in depth_rows]),
                              np.array([r['parent_sd_mm'] or 0.0 for r in depth_rows]), samples)
    sample_targets = np.broadcast_to(central, (samples, *central.shape)).copy() + placement_draws
    if application is not None:
        for column, item in enumerate(application['replacements']):
            index = labels.index(item['label'])
            sample_targets[:, index] += (depths[:, column]-item['after_mm'])[:, None]*np.array(item['axis_world'])
    finite_array(sample_targets, 'sample targets')
    output = {}
    for variant in variants:
        fit_prior = build_prior(None if variant == 'off' else prior, active, prior_strength)
        def fit(points):
            return solve(model, [replace(obs, target=tuple(float(c) for c in point))
                                 for obs, point in zip(observations, points)], prior=fit_prior)
        baseline = _fit_record(fit(central), labels)
        results = []
        for index, points in enumerate(sample_targets):
            try:
                results.append(_fit_record(fit(points), labels))
            except (ValueError, np.linalg.LinAlgError) as exc:
                # Never drop failures or retry until a convenient draw fits.
                raise ValueError(f'{variant} sample {index}: fit failed; ensemble aborted: {exc}') from exc
        nonconverged = [i for i, r in enumerate(results) if not r['converged']]
        output[variant] = dict(baseline=baseline, samples=results,
            numerical_status='nonconverged' if nonconverged or not baseline['converged'] else 'converged',
            nonconverged_indices=nonconverged)
        if nonconverged or not baseline['converged']:
            warnings.append(f'Prior {variant}: baseline converged={baseline["converged"]}; '
                            f'{len(nonconverged)}/{samples} draws did not converge; retained and flagged.')
    from . import __version__
    return dict(schema_version=1, method='marker_error_propagation', calibration_status='uncalibrated',
                analysis_status='partial_conditional_sensitivity' if missing else 'configured_input_propagation',
                units='world_mm', samples=samples, seed=seed, rng='PCG64',
                software=dict(cranio=__version__, numpy=np.__version__),
                labels=labels, vertex_indices=indices.tolist(), weights=weights.tolist(),
                settings=dict(identity_subspace=identity_subspace, allow_partial=allow_partial,
                    prior_variants=list(variants), prior_strength=float(prior_strength), prior_weight=1.0,
                    solver_revision=SOLVER_REVISION, max_iterations=MAX_ITERATIONS, sigma=sigma_provenance),
                sigma_skipped=[list(row) for row in sigma_skipped],
                prior_parameters=None if prior is None else dict(mean=np.asarray(prior['mean']).tolist(),
                                                                 scale=np.asarray(prior['scale']).tolist()),
                placement=config, depth_distribution='parent normal truncated at zero by rejection',
                depth_parameters=depth_rows, omitted_error_inputs=missing, tissue_application=application,
                original_targets_mm=original.tolist(), central_targets_mm=central.tolist(),
                placement_draws_mm=placement_draws.tolist(), depth_draws_mm=depths.tolist(),
                target_draws_mm=sample_targets.tolist(), variants=output, warnings=warnings)


def main(argv=None) -> int:
    """Standalone opt-in CLI; existing pipeline/add-on defaults are untouched."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('input', 'npz', 'output'):
        parser.add_argument('--'+name, required=True)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--repeatability', help='Same-case B2.4 placement_error.json (requires a justified model)')
    parser.add_argument('--paired-iid-isotropic-reason', help='Justification for the single-pair isotropic sensitivity model')
    inputs.add_argument('--placement', help='Placement error JSON; missing values remain unconfigured')
    parser.add_argument('--samples', type=int, default=200)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--sigma-n-mm', type=float, default=None,
                        help='Case-wide normal sigma (mm) for a CSV without per-marker sigma; needs --sigma-t-mm')
    parser.add_argument('--sigma-t-mm', type=float, default=None,
                        help='Case-wide tangential sigma (mm), declared together with --sigma-n-mm')
    parser.add_argument('--prior-strength', type=float, default=1.0,
                        help='Multiplier of the identity prior rows (default 1)')
    parser.add_argument('--allow-partial', action='store_true')
    parser.add_argument('--tissue-table')
    parser.add_argument('--depth-labels', nargs='+', default=[])
    parser.add_argument('--tissue-axis', choices=('existing', 'source'), default='unconfigured')
    parser.add_argument('--tissue-directions')
    for option in ('--regularization', '--max-iter'):
        parser.add_argument(option, action=_RetiredOption)
    parser.add_argument('--identity-subspace', choices=('all', 'head'), default='all')
    parser.add_argument('--prior')
    parser.add_argument('--prior-variants', nargs='+', choices=('off', 'on'), default=['off'])
    parser.add_argument('--accept-legacy-depths', action='store_true',
                        help='Also use depths older versions wrote and the user never confirmed (B1)')
    args = parser.parse_args(argv)
    try:
        from .backend import GNMBackend
        from .export import atomic_text
        from .io_csv import read_marker_csv
        from .prior import load_prior
        from .tissue import _json, load_table, table_path
        from .tissue_directions import load_directions
        from .validation import sha256_file, validate_outputs
        if bool(args.repeatability) != (args.paired_iid_isotropic_reason is not None):
            raise ValueError('Use --repeatability and --paired-iid-isotropic-reason together')
        paths = [p for p in (args.input, args.npz, args.placement, args.repeatability, args.prior, args.tissue_directions,
                            table_path(args.tissue_table) if args.tissue_table else None) if p]
        validate_outputs(paths, [args.output])
        hashes = {str(p): sha256_file(p) for p in paths}
        backend = GNMBackend(args.npz)
        targets, skipped, metadata = read_marker_csv(args.input, backend.index_to_label, backend.landmark_vertex_map)
        if metadata.get('model_sha256') and metadata['model_sha256'] != hashes[args.npz]:
            raise ValueError('Marker/model SHA-256 mismatch')
        from .catalog import canonical_label
        from .io_csv import gate_unentered_depths, unentered_depth_reasons
        # A depth a selected table replaces (--depth-labels) is no longer the unentered one.
        replaced = {canonical_label(label) for label in args.depth_labels} if args.tissue_table else set()
        targets, gated, gate_warnings = gate_unentered_depths(
            targets, metadata, unentered_depth_reasons(metadata), accept=args.accept_legacy_depths, replaced=replaced)
        skipped = skipped + gated
        prior = load_prior(args.prior, backend.load().identity_dim) if args.prior else None
        placement = _json(Path(args.placement).read_text(encoding='utf-8-sig')) if args.placement else None
        if args.repeatability:
            from .repeatability import for_uncertainty
            # Only the markers the fit keeps get a placement row; skipped ones are reported by the run.
            kept, _, _ = from_csv(targets, metadata, sigma_n_mm=args.sigma_n_mm, sigma_t_mm=args.sigma_t_mm)
            fitted_labels = [obs.label for obs in kept]
            placement = for_uncertainty(_json(Path(args.repeatability).read_text(encoding='utf-8-sig')),
                fitted_labels, metadata, args.paired_iid_isotropic_reason)
        result = monte_carlo_identity(backend.load(), targets, metadata,
            placement=placement,
            samples=args.samples, seed=args.seed, allow_partial=args.allow_partial,
            table=load_table(args.tissue_table) if args.tissue_table else None, depth_labels=args.depth_labels,
            axis_policy=args.tissue_axis,
            directions=load_directions(args.tissue_directions) if args.tissue_directions else None,
            identity_subspace=args.identity_subspace, prior=prior, prior_variants=args.prior_variants,
            sigma_n_mm=args.sigma_n_mm, sigma_t_mm=args.sigma_t_mm, prior_strength=args.prior_strength)
        result['warnings'].extend(gate_warnings)
        result.update(input_hashes=hashes, marker_metadata=metadata, skipped=skipped,
                      prior_record=None if prior is None else dict(sha256=prior['sha256'],
                          mean=prior['mean'].tolist(), scale=prior['scale'].tolist()))
        if args.repeatability:
            result['repeatability_model'] = dict(method='paired_iid_isotropic_single_pair',
                input_sha256=hashes[args.repeatability], rationale=args.paired_iid_isotropic_reason,
                interpretation='Conditional scenario from one pair per site; not a calibrated placement SD.')
            result['warnings'].append(result['repeatability_model']['interpretation'])
        import platform
        from . import solver
        result['implementation'] = dict(python=platform.python_version(), platform=platform.platform(),
            uncertainty_sha256=sha256_file(__file__), solver_sha256=sha256_file(solver.__file__))
        if not metadata.get('model_sha256'):
            result['warnings'].append('CSV model hash missing; correspondence compatibility not verified.')
        if any(sha256_file(p) != digest for p, digest in hashes.items()):
            raise ValueError('An input changed during sampling; refusing to publish')
        validate_outputs(paths, [args.output])
        with atomic_text(args.output) as stream:
            json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write('\n')
        print(args.output)
        for warning in result['warnings']:
            print('WARNING: '+warning)
        return 0
    except (ValueError, OSError, np.linalg.LinAlgError, RuntimeError) as exc:
        print(f'Uncertainty analysis unavailable: {exc}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
