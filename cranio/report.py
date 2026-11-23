# -*- coding: utf-8 -*-
"""Human-readable diagnostics and the versioned machine-readable audit trail."""

import datetime
import os

import numpy as np
from .validation import rmse, residual_metrics, sha256_file
from .landmarks import default_tissue_records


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


def write_stats(path, cfg, targets, skipped, scale, lam_used, fit_info,
                res_align, res_fit, res_final, clamped_mags, field, c,
                warnings_list, extra, dense_report=None, lm_regions=None,
                consistency=None, excluded_auto=None, nasal_report=None, craniometry_report=None,
                profile_report=None):
    """Raport complet de reconstructie (reproductibilitate / publicatie).

    ``cfg`` este un PipelineConfig (are aceleasi nume de attribute ca
    vechiul obiect ``args`` din v3.1).
    """
    loo_table, history, dense_stats = fit_info
    diagnostics = fit_info.diagnostics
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
    if excluded_auto:
        lines.append("Automatically excluded markers (--exclude-outliers):")
        for label, res in excluded_auto:
            lines.append(f"  - {label}: residual at first fit {res:.1f} mm")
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
    lines.append(f"Stage 1 - Initial alignment residuals; final scale = {scale:.4f} "
                 f"(RMS = {rmse(res_align):.2f} mm)")
    lines.append(f"Stage 2 - Statistical fit: lambda = {lam_used:g}, "
                 f"|c|max = {np.abs(c).max():.2f} sigma, "
                 f"|c|mean = {np.abs(c).mean():.2f} sigma, "
                 f"RMS = {rmse(res_fit):.2f} mm")
    if profile_report is not None:
        lines.append('  Following solver convergence/history/clip diagnostics describe the BASELINE fit before profile refinement.')
    lines.append(f"  Solver converged: {diagnostics['converged']}; stop: {diagnostics['stop_reason']}")
    identity = diagnostics['identity_fit']
    lines.append(f"  Identity subspace: {cfg.identity_subspace}; active {identity['active_components']}/{identity['total_components']}; "
                 f"inactive: {identity['inactive_policy']}; clipped active: {identity['clipped_active_count']}")
    if loo_table:
        lines.append("  Conditional fixed-pose LOO tuning (model-space mean distance -> lambda; NOT independent validation):")
        for err, lam in loo_table:
            marker = "  <-- chosen" if lam == lam_used else ""
            lines.append(f"    {err:7.2f} mm  lambda={lam:g}{marker}")
    lines.append(f"  Fit convergence (iter, scale, RMS mm, |c|max):")
    for it, s, rms, cmax in history:
        lines.append(f"    it={it:2d}  scale={s:.4f}  RMS={rms:6.2f}  |c|max={cmax:.2f}")
    lines.append(f"Stage 3 - Local correction (face cap = "
                 f"{cfg.face_cap_mm:g} mm, scalp = "
                 f"{cfg.max_correction_mm:g} mm, protected-zone damping = "
                 f"x{cfg.protect_damping:g}): "
                 f"mean = {np.linalg.norm(field, axis=1).mean():.2f} mm, "
                 f"max = {np.linalg.norm(field, axis=1).max():.2f} mm, "
                 f"final RMS at markers = {rmse(res_final):.2f} mm")
    if profile_report is not None:
        lines.extend(['', 'Optional reviewed profile refinement: ' + profile_report['status'],
                      profile_report['interpretation'],
                      f"  Maximum final marker displacement: {profile_report['final_marker_max_displacement_mm']:.6f} mm"])
        for row in profile_report['points']:
            lines.append(f"  {row['label']} [v{row['vertex']}]: before {row['before_mm']:.6f}, "
                         f"candidate {row['candidate_mm']:.6f}, final {row['final_mm']:.6f} mm; SD {row['sd_mm']:.6f} mm")
    if dense_report:
        lines.append("")
        lines.extend(dense_report)
    if nasal_report:
        lines.append("")
        lines.extend(nasal_report)
    if craniometry_report is not None:
        lines.extend(['', 'Cranial measurements (bone chords, world mm):'])
        for row in craniometry_report['bone_measurements']:
            value = 'unavailable' if row['bone_mm'] is None else f"{row['bone_mm']:.3f} mm"
            lines.append(f"  {row['measurement']:9s} {value:>16s} | {row['status']} | reviewed={row['definition_reviewed']} | source_current={row['sources_current']}")
        lines.append(f"Reviewed skin-distance control strength: {craniometry_report['weight']:g}")
        for row in craniometry_report['final_skin']:
            lines.append(f"  {row['measurement']}: skin target {row['target_mm']:.3f}, final {row['fitted_skin_mm']:.3f}, residual {row['residual_mm']:+.3f} mm ({row['target_mode']})")
        for row in craniometry_report['skipped_controls']:
            lines.append(f"  skipped {row['measurement']}: {row['reason']}")
        lines.append(craniometry_report['interpretation'])
    lines.append("")
    lines.append(f"{'Landmark':22s} {'Region':14s} {'Vertex':>7s} "
                 f"{'Alignment':>9s} {'Fit':>9s} {'Final':>9s} {'Prescribed':>10s}")
    lines.append("-" * 90)
    for (label, vid, _, _), ra, rf, rn, cm in zip(
            targets, res_align, res_fit, res_final, clamped_mags):
        reg = lm_regions.get(label, "-") if lm_regions else "-"
        lines.append(f"{label:22s} {reg:14s} {vid:7d} {ra:8.2f}  {rf:8.2f}  "
                     f"{rn:8.2f}  {cm:9.2f}")
    lines.append("-" * 74)
    if extra:
        lines.append("")
        lines.append(extra)
    if warnings_list:
        lines.append("")
        lines.append("WARNINGS:")
        for w in warnings_list:
            lines.append(f"  [!] {w}")
    catalogue = default_tissue_records()
    lines.extend(['', 'Bundled tissue defaults (not attribution of case targets):', catalogue['interpretation']])
    for table in catalogue['tables']:
        lines.append(f"  {table['id']} revision {table['revision']}; provenance={table['provenance']}; SHA-256={table['sha256']}")
        lines.append(f"    Citation: {table['citation'] or 'unknown / TODO(verify-source)'}")
        lines.append(f"    {len(table['warnings'])} missing-data/availability diagnostics; see JSON bundled_tissue_defaults.")
    lines.append("\nInterpretation: marker residuals measure fit, not reconstruction accuracy.\nThe heatmap shows local displacement, NOT uncertainty or error to a known face.\nLocal correction uses the 3-D polyharmonic kernel (-r), with an affine tail.")
    from .export import atomic_text
    with atomic_text(path) as f:
        f.write("\n".join(lines))


def write_run_json(cfg, metadata, model_hash, targets, skipped, excluded_auto,
                   scale, rot, trans, coefficients, lam, fit_info,
                   alignment, fit, final, field, warnings_list):
    """Machine-readable audit trail. Written last; its presence marks completion."""
    import json
    import platform
    from dataclasses import asdict
    from importlib.metadata import version, PackageNotFoundError
    from . import __version__
    from .export import atomic_text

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
    for name in ('prior', 'landmark_map', 'protocol', 'case_metadata', 'craniometry', 'tissue_directions', 'profile_constraint', 'anomaly_policy'):
        if getattr(cfg, name):
            inputs[name] = dict(path=os.path.abspath(getattr(cfg, name)), sha256=sha256_file(getattr(cfg, name)))
    if cfg.tissue_table:
        from .tissue import table_path
        inputs['tissue_table'] = dict(path=str(table_path(cfg.tissue_table).resolve()),
                                     sha256=metadata['tissue_application']['table']['sha256'])
    loo, history, dense_history = fit_info
    mode = str(cfg.regularization).lower()
    lambda_selection = {
        "method": ("conditional fixed-pose landmark LOO" if mode == "auto"
                   else "adaptive marker count" if mode == "adaptive" else "fixed"),
        "scores_model_space_mm": loo,
        "independent_validation": False,
    }
    if mode == "adaptive":
        from .regularization import REFERENCE_MARKERS
        lambda_selection["adaptive"] = {
            "included_marker_count": len(targets), "reference_marker_count": REFERENCE_MARKERS,
            "base": cfg.lambda_base, "minimum": cfg.lambda_min, "maximum": cfg.lambda_max,
            "interpretation": "Count-based heuristic; not calibrated anatomical uncertainty",
        }
    correction = np.linalg.norm(field, axis=1)
    report = {
        "schema_version": 2, "status": "completed", "units": "mm",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "scientific_status": "research software; no subject-level forensic validation supplied",
        "software": software, "config": asdict(cfg), "inputs": inputs, "outputs": outputs,
        "marker_metadata": metadata,
        "bundled_tissue_defaults": default_tissue_records(),
        "transform": {"convention": "world = scale * (model_mm @ rotation.T) + translation_mm",
                      "scale": float(scale), "rotation": rot.tolist(), "translation_mm": trans.tolist()},
        "identity_coefficients": coefficients.tolist(), "lambda": float(lam),
        "metrics": {"alignment": residual_metrics(alignment), "statistical_fit": residual_metrics(fit),
                    "final_fit": residual_metrics(final), "local_displacement": residual_metrics(correction)},
        "metric_interpretation": "Training marker fit and displacement only; neither accuracy nor calibrated uncertainty.",
        "local_correction": {"enabled": not cfg.skip_tps, "kernel": "linear (-r), degree=1 in 3D",
                             "heatmap_max_mm": float(correction.max())},
        "lambda_selection": lambda_selection,
        "iteration_history": history,
        "solver": fit_info.diagnostics,
        "geometry_quality": metadata.get("geometry_quality"),
        "craniometry": metadata.get("craniometry_result"),
        "dense_history": [[n, d if np.isfinite(d) else None] for n, d in dense_history],
        "landmarks": [{"label": t.label, "vertex": t.vertex, "target_mm": t.xyz.tolist(),
                       "weight": t.weight, "alignment_mm": float(a), "fit_mm": float(b), "final_mm": float(c)}
                      for t, a, b, c in zip(targets, alignment, fit, final)],
        "skipped": skipped, "auto_excluded": excluded_auto, "warnings": warnings_list,
    }
    if not cfg.anomaly_policy:
        report['config'].pop('anomaly_policy')
    for row, weight in zip(report['landmarks'], fit_info.diagnostics['final_irls_weights']):
        row['baseline_final_irls_weight' if cfg.profile_constraint else 'final_irls_weight'] = weight
    with atomic_text(cfg.output_json) as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
