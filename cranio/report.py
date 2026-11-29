# -*- coding: utf-8 -*-
"""Human-readable diagnostics and the versioned machine-readable audit trail."""

import datetime
import os

import numpy as np
from .validation import rmse, residual_metrics, sha256_file


def offline_qc_summary(report):
    """Describe the checks evidenced by a completed statistical fit, including older reports."""
    from .check_policy import _geometry
    quality = report.get('geometry_quality') or {}
    gate = _geometry(report)
    descriptions = {'pass': 'passed full checks', 'block': 'needs review', 'warn': 'basic checks only',
                    'not_assessed': 'incomplete'}
    clearance = quality.get('final', {}).get('bone_clearance') or {}
    samples = clearance.get('sample_indices')
    scope = (f'bone clearance sample count: {len(samples)}' if samples and clearance.get('status') != 'not_assessed'
             else 'bone clearance not assessed')
    converged = report.get('solver', {}).get('converged')
    fields = [f"QC: {descriptions['block' if converged is False else gate['status']]}", scope]
    if converged is False:
        fields.append('solver did not converge')
    if report.get('warnings'):
        fields.append(f"{len(report['warnings'])} report warnings")
    return ' · '.join(fields)


def _sigma_text(provenance):
    declared = provenance.get('declared')
    text = f"Sigma source: {provenance['sigma_source']}"
    if declared:
        text += (f" (declared for the whole case: sigma_n = {declared['sigma_n_mm']:g} mm, "
                 f"sigma_t = {declared['sigma_t_mm']:g} mm)")
    return text


def _point(values):
    return '(' + ', '.join(f'{v:.1f}' for v in values) + ')'


def _feature_lines(feature_report):
    """One section per nose construction and one for the Guyomarc'h eyes, each with its source label."""
    from .eye_observations import CORNEA_VERTEX
    from .rules.eyes import PUBLISHED_SEE_NOTE
    lines = ['', 'Nose constructions (diagnostic only; they never enter the fit), world mm:']
    for row in feature_report['nose']:
        notes = [note for note in row['notes'] if note != 'source not verified']
        lines.append(f"  {row['method']} [{row['source']}]")
        if row['predicted_mm'] is None:
            lines.append('    unavailable - ' + ('; '.join(notes) or 'no prediction'))
            continue
        lines.append(f"    predicted pronasale = {_point(row['predicted_mm'])}")
        deviation = row['deviation_mm']
        if deviation is not None:
            parts = ', '.join(f'{name} {value:+.1f}' for name, value in deviation['axes'].items())
            lines.append(f"    fitted pronasale (vertex 12296) minus prediction: {deviation['norm']:.1f} mm ({parts})")
        if row['measures']:
            lines.append('    measures: ' + ', '.join(f'{name} = {value:.1f}'
                                                       for name, value in row['measures'].items()))
        lines.extend(f'    note: {note}' for note in notes)
    eyes = feature_report['eyes']
    lines.extend(['', f"Eyes: Guyomarc'h 2012 oculus anterius on the corneal apex [{eyes[0]['source']}], world mm:"])
    notes = []
    for row in eyes:
        head = f"  {row['label']} (vertex {CORNEA_VERTEX[row['side']]}): "
        if row['status'] == 'in_fit':
            residual = row['residual_axes_mm']
            lines.append(head + f"in fit; target {_point(row['predicted_mm'])}, z = {row['z']:.2f}")
            lines.append('    fitted minus target: ' + ', '.join(f'{name} {residual[name]:+.2f}' for name in (
                'superoinferior', 'mediolateral', 'anteroposterior')) + ' mm')
        else:
            lines.append(head + f"not in fit: {row['reason']}")
        side = [f'{name} = {value:.1f} mm' for name, value in row['measures'].items()
                if name.endswith('_' + row['side'])]
        if side:
            lines.append('    ' + ', '.join(side))
        for note in row['notes']:
            if note not in notes:
                notes.append(note)
    lines.extend(f'  note: {note}' for note in notes)
    lines.append(f'  {PUBLISHED_SEE_NOTE}; the fit uses only the sigmas entered in the craniometry document')
    return lines


def write_stats(path, cfg, targets, skipped, observations, solution, coefficients, acceptance, res_final,
                warnings_list, extra, *, active_count, consistency=None, excluded=None, feature_report=None,
                craniometry_report=None, profile_report=None, sigma_provenance=None, skull_follow_report=None,
                musculature_report=None, diagnosis_report=None):
    """Raport complet de reconstructie (reproductibilitate / publicatie).

    ``cfg`` este un PipelineConfig; ``solution`` este rezultatul lui cranio.solver.solve.
    """
    from .solver import SOLVER_REVISION
    markers = {m.label: m for m in solution.markers}
    sigmas = {obs.label: obs for obs in observations}
    fit_residuals = np.array([markers[t.label].residual_mm for t in targets])
    lines = []
    lines.append("=== GNM Craniofacial Approximation Diagnostics ===")
    lines.append(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Input CSV: {os.path.abspath(cfg.input)}")
    lines.append(f"Model: {os.path.abspath(cfg.npz)}")
    lines.append(f"OBJ mesh: {os.path.abspath(cfg.output)}")
    lines.append("")
    lines.append(f"Markers used: {len(targets)}")
    if skipped:
        lines.append("Excluded markers:")
        for label, reason in skipped:
            lines.append(f"  - {label}: {reason}")
    if excluded:
        lines.append("Automatically excluded markers (--exclude-outliers), in order:")
        for row in excluded:
            lines.append(f"  - {row['label']}: z = {row['z']:.2f} (limit {row['limit']:g}), "
                         f"residual {row['residual_mm']:.2f} mm")
    if consistency:
        lines.append("")
        lines.append("Placement consistency check (CSV distances vs GNM "
                     "template scaled to the median ratio):")
        lines.append(f"{'Pair':48s} {'CSV':>8s} {'GNM*':>8s} {'Dev':>7s}")
        for a, b, dc, dg, dev, flag in consistency:
            mark = "  SUSPECT" if flag else ""
            lines.append(f"{(a + ' - ' + b):48s} {dc:8.1f} {dg:8.1f} "
                         f"{dev * 100:+6.0f}%{mark}")
    lines.append("")
    if sigma_provenance is not None:
        lines.append(_sigma_text(sigma_provenance))
    lines.append(f"Statistical fit (unified solver {SOLVER_REVISION}, scale fixed at 1): "
                 f"converged = {solution.converged} after {solution.iterations} iterations; "
                 f"prior multiplier = {solution.prior_strength:g}")
    lines.append(f"  |beta|max = {np.abs(solution.coefficients).max():.2f} sigma, "
                 f"|beta|mean = {np.abs(solution.coefficients).mean():.2f} sigma, "
                 f"marker RMS = {rmse(fit_residuals):.2f} mm")
    lines.append(f"  Identity subspace: {cfg.identity_subspace}; active {active_count}/{len(solution.coefficients)}")
    if solution.minimum_active:
        lines.append(f"  MINIMUM markers active at the solution: {', '.join(solution.minimum_active)}")
    if profile_report is not None:
        lines.append('  The solver diagnostics and acceptance criteria describe the fit BEFORE profile refinement.')
    lines.append("  Acceptance: " + ", ".join(
        f"{key.upper()} {acceptance[key]['status']}" for key in ('c1', 'c3', 'c4', 'c5', 'c6')))
    for flag in acceptance['flags']:
        lines.append(f"    [!] {flag}")
    if profile_report is not None:
        lines.extend(['', 'Optional reviewed profile refinement: ' + profile_report['status'],
                      profile_report['interpretation'],
                      f"  Maximum final marker displacement: {profile_report['final_marker_max_displacement_mm']:.6f} mm"])
        for row in profile_report['points']:
            lines.append(f"  {row['label']} [v{row['vertex']}]: before {row['before_mm']:.6f}, "
                         f"candidate {row['candidate_mm']:.6f}, final {row['final_mm']:.6f} mm; SD {row['sd_mm']:.6f} mm")
    if feature_report is not None:
        lines.extend(_feature_lines(feature_report))
    if craniometry_report is not None:
        lines.extend(['', 'Cranial measurements (bone chords, world mm):'])
        for row in craniometry_report['bone_measurements']:
            value = 'unavailable' if row['bone_mm'] is None else f"{row['bone_mm']:.3f} mm"
            lines.append(f"  {row['measurement']:9s} {value:>16s} | {row['status']} | reviewed={row['definition_reviewed']} | source_current={row['sources_current']}")
        lines.append('Chords in the fit (skin vertex pairs, own sigma):')
        for row in craniometry_report['chords']:
            lines.append(f"  {row['name']}: target {row['target_mm']:.3f}, fitted {row['fitted_mm']:.3f}, "
                         f"residual {row['residual_mm']:+.3f} mm (sigma {row['sigma_mm']:g} mm)")
        for row in craniometry_report['skipped_chords']:
            lines.append(f"  skipped {row['name']}: {row['reason']}")
        lines.append(craniometry_report['interpretation'])
    if skull_follow_report is not None:
        lines.extend(_skull_follow_lines(skull_follow_report))
    if musculature_report is not None:
        lines.extend(_musculature_lines(musculature_report))
    if diagnosis_report is not None:
        from .marker_diagnosis import text_lines
        lines.extend(text_lines(diagnosis_report))
    lines.append("")
    lines.append(f"{'Landmark':22s} {'Vertex':>7s} {'Type':>8s} {'sigma_n':>8s} {'z':>7s} "
                 f"{'Limit':>6s} {'Fit':>9s} {'Final':>9s}")
    lines.append("-" * 84)
    for t, final in zip(targets, res_final):
        marker, obs = markers[t.label], sigmas[t.label]
        flag = "  FLAG" if marker.flagged else ""
        lines.append(f"{t.label:22s} {t.vertex:7d} {marker.constraint:>8s} {obs.sigma_n:8.2f} {marker.z:7.2f} "
                     f"{marker.limit:6.2f} {marker.residual_mm:8.2f}  {final:8.2f}{flag}")
    lines.append("-" * 84)
    if extra:
        lines.append("")
        lines.append(extra)
    if warnings_list:
        lines.append("")
        lines.append("WARNINGS:")
        for w in warnings_list:
            lines.append(f"  [!] {w}")
    lines.append("\nInterpretation: marker residuals and z measure fit against the declared sigma, not reconstruction "
                 "accuracy.\nThe heatmap shows the displacement from the mean face in the fitted pose, NOT uncertainty "
                 "or error to a known face.")
    from .export import atomic_text
    with atomic_text(path) as f:
        f.write("\n".join(lines))


def _musculature_lines(r):
    """Text section of the musculature check (diagnostic; spec 5.3)."""
    s = r['set']
    lines = ['', f"Musculature: {r['label']} (diagnostic, never changes the face):",
             f"  set {s['manifest_sha256'][:12]}: {s['muscle_count']} muscles, {s['reviewed']} reviewed; atlas "
             f"{s['atlas']['name']} {s['atlas']['version']} ({s['atlas']['license']}); contact corrected "
             f"{s['transfer'].get('contact_corrected')}; state {r['status']['state']}"]
    for reason in r['status']['reasons']:
        lines.append(f'  not measured: {reason}')
    if r['markers']:
        c = r['marker_counts']
        lines.append(f"  markers: {c['consistent']} consistent, {c['muscle_exceeds_depth']} muscle beyond the entered "
                     f"depth, {c['muscle_outside_skin']} muscle outside the skin, {c['no_muscle']} without muscle "
                     f"(first continuous layer, G = {r['constants']['G_mm']:g} mm)")
        for row in r['markers']:
            if row['status'] in ('muscle_exceeds_depth', 'muscle_outside_skin'):
                skin = 'n/a' if row['skin_mm'] is None else f"{row['skin_mm']:.1f}"
                lines.append(f"    {row['label']:26s} muscle {row['muscle_mm']:5.1f} mm, depth {row['depth_mm']:5.1f} mm, "
                             f"skin {skin} mm: {row['status'].replace('_', ' ')} ({', '.join(row['muscles'])})")
        worst = sorted(r['muscles'], key=lambda m: -m['outside_fraction'])[:8]
        lines.append('  muscles outside the skin (largest share first):')
        for m in worst:
            lines.append(f"    {m['name']:44s} {100 * m['outside_fraction']:5.1f}% (max {m['outside_max_mm']:.1f} mm); "
                         f"inside bone {100 * m['in_bone_fraction']:.1f}%")
    return lines


def _skull_follow_lines(r):
    """Text section of the skin-follows-skull report (spec 5.5-5.6)."""
    step2, step3, oom = r['step2'], r['step3'], r['out_of_model']
    scale = 'none' if step2['scale'] is None else f"{step2['scale']:.4g}"
    lines = ['', f"Skin follows skull (radius R = {r['radius_mm']:g} mm):",
             f"  depth field: {r['field_marker_count']} markers; {r['eligible_count']} eligible skin vertices; "
             f"sample {r['field_sample']}; {r['passes']} correspondence passes",
             f"  step 1 rows: {r['field_rows']['normal']} NORMAL, {r['field_rows']['minimum']} MINIMUM; "
             f"{r['field_rows']['flagged']} field rows past their z limit (reported, never blocking)",
             f"  step 2 correction: {step2['reason']}; GCV scale {scale}; RMS z {step2['rms_z']:.2f} over "
             f"{step2['point_count']} points",
             f"  step 3 projection: C2 (skin > {0.05:g} mm inside bone, within 30 mm) {step3['c2_before']} -> "
             f"{step3['c2_after']}; {step3['moved_count']} vertices moved, max lift {step3['max_lift_mm']:.2f} mm; "
             f"{step3['open_boundary_skipped']} skipped over open bone boundaries",
             f"  out-of-model displacement: max {oom['max_mm']:.2f} mm, mean {oom['mean_mm']:.2f} mm over moved "
             f"skin; {oom['percent_skin_moved']:.1f}% of skin moved; {oom['percent_vertices_over_sigma']:.1f}% of "
             "eligible vertices moved more than their field sigma"]
    for row in r.get('depth_mismatch') or []:
        closest = 'no bone near' if row['closest_mm'] is None else f"{row['closest_mm']:.2f} mm to the nearest bone"
        lines.append(f"  depth mismatch: {row['label']} entered {row['depth_mm']:.2f} mm, target {closest} "
                     f"(> {r.get('depth_mismatch_sigmas', 2):g} sigma): not in the field or the correction")
    for c in step3['conflicts']:
        lines.append(f"  conflict: marker {c['label'] or c['vertex']} at {c['signed_mm']:.2f} mm, clearance "
                     f"{c['delta_min_mm']:.2f} mm (markers never move)")
    flagged = [row['label'] for row in r['c1_after'] if row['flagged']]
    lines.append('  C1 on the final face: ' + (', '.join(flagged) + ' past the limit' if flagged else 'no marker flagged'))
    for zone, row in oom['per_zone'].items():
        lines.append(f"    {zone:26s} max {row['max_mm']:6.2f} mm, mean {row['mean_mm']:5.2f} mm")
    lines.append('  The field comes from this case\'s markers only; unzoned skin (vault, temporal fossa, nape, '
                 'neck) only keeps out of the bone. Not validated on CT pairs.')
    return lines


def write_run_json(cfg, metadata, model_hash, targets, skipped, excluded, observations, solution, coefficients,
                   acceptance, final, displacement, warnings_list, sigma_provenance, chords_skipped, *,
                   feature_constructions=None, skull_follow=None, musculature=None, marker_diagnosis=None):
    """Machine-readable audit trail. Written last; its presence marks completion."""
    import json
    import platform
    from dataclasses import asdict
    from importlib.metadata import version, PackageNotFoundError
    from . import __version__
    from .export import atomic_text
    from .solver import SOLVER_REVISION

    from .provenance import implementation_manifest, numerical_environment
    software = {"pipeline": __version__, "python": platform.python_version(),
                "platform": platform.platform()}
    for package in ("numpy", "scipy", "trimesh"):
        try:
            software[package] = version(package)
        except PackageNotFoundError:
            software[package] = None
    software['implementation'] = implementation_manifest()
    software['numerical_environment'] = numerical_environment()
    outputs = {name: {"path": os.path.abspath(getattr(cfg, name)),
                      "sha256": sha256_file(getattr(cfg, name))}
               for name in ("output", "output_statistical", "output_error_mesh", "output_stats")}
    inputs = {"markers": {"path": os.path.abspath(cfg.input), "sha256": sha256_file(cfg.input)},
              "model": {"path": os.path.abspath(cfg.npz), "sha256": model_hash}}
    if cfg.skull:
        inputs["skull"] = {"path": os.path.abspath(cfg.skull), "sha256": sha256_file(cfg.skull)}
    for name in ('prior', 'landmark_map', 'protocol', 'case_metadata', 'craniometry', 'tissue_directions', 'profile_constraint', 'anomaly_policy', 'muscles'):
        if getattr(cfg, name):
            inputs[name] = dict(path=os.path.abspath(getattr(cfg, name)), sha256=sha256_file(getattr(cfg, name)))
    if cfg.tissue_table:
        from .tissue import table_path
        inputs['tissue_table'] = dict(path=str(table_path(cfg.tissue_table).resolve()),
                                     sha256=metadata['tissue_application']['table']['sha256'])
    markers = {m.label: m for m in solution.markers}
    sigmas = {obs.label: obs for obs in observations}
    fit = np.array([markers[t.label].residual_mm for t in targets])
    excluded = [dict(row) for row in excluded]
    report = {
        "schema_version": 2, "status": "completed", "units": "mm",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "scientific_status": "research software; no subject-level forensic validation supplied",
        "software": software, "config": asdict(cfg), "inputs": inputs, "outputs": outputs,
        "marker_metadata": metadata,
        "transform": {"convention": "world = scale * (model_mm @ rotation.T) + translation_mm",
                      "scale": 1.0, "rotation": solution.rotation.tolist(),
                      "translation_mm": solution.translation.tolist()},
        "identity_coefficients": np.asarray(coefficients).tolist(),
        # The prior multiplier (lambda in the design); kept under the name record and comparison tools read.
        "lambda": float(solution.prior_strength),
        "lambda_selection": {"method": "fixed prior multiplier", "prior_strength": cfg.prior_strength,
                             "prior_weight": cfg.prior_weight if cfg.prior else None,
                             "independent_validation": False},
        "metrics": {"statistical_fit": residual_metrics(fit), "final_fit": residual_metrics(final),
                    "displacement_from_posed_mean": residual_metrics(displacement)},
        "metric_interpretation": "Training marker fit and displacement only; neither accuracy nor calibrated uncertainty.",
        "local_correction": {"enabled": False, "status": "removed in 5.3.0a1"},
        "solver": solution.to_dict() | {"revision": SOLVER_REVISION},
        "acceptance": acceptance,
        "sigma_provenance": sigma_provenance,
        "chords_skipped": [list(row) for row in chords_skipped],
        "geometry_quality": metadata.get("geometry_quality"),
        "craniometry": metadata.get("craniometry_result"),
        # {'eyes': Guyomarc'h rows (in the fit when enabled), 'nose': diagnostic rows (never in the fit)}.
        "feature_constructions": feature_constructions,
        "landmarks": [{"label": t.label, "vertex": t.vertex, "target_mm": t.xyz.tolist(),
                       "weight": sigmas[t.label].weight, "sigma_n_mm": sigmas[t.label].sigma_n,
                       "sigma_t_mm": sigmas[t.label].sigma_t, "constraint": markers[t.label].constraint,
                       "z": markers[t.label].z, "limit": markers[t.label].limit,
                       "flagged": markers[t.label].flagged, "fit_mm": float(b), "final_mm": float(c)}
                      for t, b, c in zip(targets, fit, final)],
        # auto_excluded keeps the name record and comparison tools read; empty without --exclude-outliers.
        "skipped": skipped, "auto_excluded": excluded, "warnings": warnings_list,
    }
    if cfg.exclude_outliers:
        report['excluded_markers'] = excluded
    if not cfg.anomaly_policy:
        report['config'].pop('anomaly_policy')
    if not cfg.accept_legacy_depths:
        # Recorded only when used, so reports and baselines from before the option compare equal.
        report['config'].pop('accept_legacy_depths')
    if not cfg.skull_follow:
        report['config'].pop('skull_follow')
        report['config'].pop('depth_radius_mm')
    if skull_follow is not None:
        from .skull_follow.run import json_safe
        report['skull_follow'] = json_safe(skull_follow)
    if not cfg.muscles:
        report['config'].pop('muscles')
    if musculature is not None:
        from .skull_follow.run import json_safe
        report['musculature'] = json_safe(musculature)
    if not cfg.marker_diagnosis:
        report['config'].pop('marker_diagnosis')
    if marker_diagnosis is not None:
        from .skull_follow.run import json_safe
        report['marker_diagnosis'] = json_safe(marker_diagnosis)
    with atomic_text(cfg.output_json) as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
