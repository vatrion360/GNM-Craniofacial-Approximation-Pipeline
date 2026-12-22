# -*- coding: utf-8 -*-
"""Fluxul complet de reconstructie end-to-end (Etapele 0-4).

Asambleaza modulele pachetului cranio intr-un singur apel:
    run_pipeline(PipelineConfig) -> cod de iesire (0 = succes, 2 = fatal).

Folosit atat de CLI (gnm_reconstruct.py), cat - in perspectiva M5 - de
addon-ul Blender. Nu depinde de argparse si nu stie nimic de bpy.
Fitul trece prin solverul statistic unificat (cranio.solver): scara 1,
sigma per marker, fara lambda adaptiv, IRLS, TPS sau constrangeri dense.
"""

import argparse
from dataclasses import replace
import os
from pathlib import Path

import logging

import numpy as np

logger = logging.getLogger(__name__)

from .acceptance import evaluate
from .backend import GNMBackend
from .checks import check_landmark_consistency, check_side_swap, open_jaw_pairs, placement_warnings
from .config import PipelineConfig
from .eye_observations import (CORNEA_VERTEX, EYE_LABELS, GNM_V3_VERTEX_COUNT, RULE_ID as EYE_RULE_ID,
                               eye_observations, eyes_in_fit, residual_axes_mm)
from .export import export_heatmap_ply, export_obj
from .geometry import gerasimov_pronasale, load_skull_samples
from .io_csv import read_marker_csv
from .observations import from_csv
from .report import write_stats
from .report import write_run_json
from .solver import build_prior, posed_mean, solve
from .validation import has_documented_tissue_source, sha256_file, validate_points
from . import age_context, craniometry

# Options removed in 5.3.0a1 (unified solver). gnm_reconstruct.py refuses each one.
_PRIOR = 'the identity prior now has one fixed multiplier; use --prior-strength (default 1)'
_TPS = 'the local TPS correction was removed; face.obj is the statistical solver face'
_DENSE = ('dense skull constraints were removed; --skull only checks the marker-skull distance '
          'and the skin-bone clearance')
_LOSS = 'this loss term was removed from the solver'
RETIRED_OPTIONS = {
    '--regularization': _PRIOR, '--lambda-base': _PRIOR, '--lambda-min': _PRIOR, '--lambda-max': _PRIOR,
    '--max-iter': 'the solver has a fixed cap of 50 Gauss-Newton iterations',
    '--tolerance': 'the solver uses fixed convergence tolerances',
    '--clip-sigma': 'identity coefficients are no longer clipped; acceptance criterion C3 flags implausible ones',
    '--local-correction': _TPS, '--skip-tps': _TPS, '--max-correction-mm': _TPS, '--face-cap-mm': _TPS,
    '--protect-damping': _TPS, '--tps-scalp-centres': _TPS, '--tps-face-centres': _TPS,
    '--scalp-offset-mm': _DENSE, '--dense-weight': _DENSE, '--dense-samples': _DENSE, '--no-face-dense': _DENSE,
    '--no-dense-fit': _DENSE, '--no-dense-tps': _DENSE, '--dense-max-rows': _DENSE, '--dense-nose-weight': _DENSE,
    '--symmetry-weight': _LOSS, '--distance-weight': _LOSS, '--prior-soft-sigma': _LOSS, '--prior-soft-weight': _LOSS,
    '--measurement-weight': 'reviewed craniometry chords enter the fit with their own sigma; there is no global weight',
    '--depth-weighting': 'the per-marker sigma (v4 columns, or --sigma-n-mm/--sigma-t-mm) replaces SD depth weighting',
}



class _RetiredOption(argparse.Action):
    """Refuse an option removed in 5.3.0a1 with an explanation, never ignore it."""

    def __init__(self, option_strings, dest, **kwargs):
        super().__init__(option_strings, dest, nargs='*', default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    def __call__(self, parser, namespace, values, option_string=None):
        parser.error(f'{option_string} was retired in 5.3.0a1: {RETIRED_OPTIONS[option_string]}. '
                     'See CHANGELOG.md, section 5.3.0a1.')


_MINIMUM_MARKERS = 4
_SKULL_SAMPLES = 200000  # skull surface samples for the distance check and skin-bone QC
_PROFILE_CLIP_SIGMA = 3.0  # profile refinement safeguard; the solver itself has no clip

_PRONASALE_VID = 12296  # iBUG 30 = varful nasului (nu e in LABEL_TO_VERTEX)
# Interval plauzibil pentru distanta estimare->Rhinion (sanity check).
_GERASIMOV_DIST_RANGE_MM = (10.0, 60.0)
_GERASIMOV = 'nose_gerasimov_ullrich_stephan_2011'
_NOT_VERIFIED = 'source not verified'
EYE_REFINED_NOTE = ('fitted_mm and residual_axes_mm: the exported face after profile refinement; '
                    'z: the solver fit before refinement')
EYES_LEFT_OUT = "Guyomarc'h eyes are enabled for the fit, but left out: "


def _eye_age_remedy(estimate, metadata):
    """What to do about the age the eye rule misses, for the declaration and the CSV of this run.

    A chosen age file overrules the Case step and conflicts with another file, so only the file itself helps.
    A reviewed case goes back to Blender: --case-metadata would put the eyes in a face nobody reviewed.
    """
    from .tissue_context import reviewed_with_eyes
    again = '; then run diagnostics again and export'
    if estimate is not None:
        return ('. The age file has no range in years. Add it to the file, or clear the file in Blender to use the '
                'years of the Case step' + again)
    if reviewed_with_eyes(metadata):
        return '. The case was reviewed without an age. Enter the years in Blender at the Case step' + again
    return '. Enter the age in years at the Case step before the export, or pass --case-metadata'


def _source_labels():
    """Registry rule id -> 'source verified' or 'source not verified', for the report."""
    from .rules import load_registry, source_labels
    return source_labels(load_registry())


def _upper_tangent_note(points_aligned, skull_aligned):
    """Where the Gerasimov upper tangent came from; a Nasion->Rhinion fallback is exploratory only."""
    p = points_aligned
    upper = gerasimov_pronasale(p['Nasion'], p['Rhinion'], p['Acanthion'], p['PiriformAperture_Right'],
                                p['PiriformAperture_Left'], profile_pts=skull_aligned)['upper']
    if not upper['fallback']:
        return f"upper tangent: {upper['n_points']} profile points"
    if upper['n_points'] > 0:
        return (f"upper tangent: isotropic profile (anisotropy {upper['anisotropy']:.1f} < 2.0)"
                " - Nasion->Rhinion direction")
    return 'upper tangent: no skull samples - Nasion->Rhinion direction'


def _nose_constructions(bone_world, bone_aligned, skull_aligned, rotation, translation, pronasale, sources):
    """Report rows for the three nose constructions, Gerasimov first; diagnostic only, never in the fit.

    Rynn 2010 and Tedeschi-Oliveira 2016 use the bone marker positions in world mm; Gerasimov keeps
    today's inputs in the fitted pose frame. `pronasale` is vertex 12296 of the final face in world mm
    (None outside the official topology); `deviation_mm` is it minus the prediction, decomposed on the
    construction's own axes. A failed construction is reported, never raised.
    """
    from .constructions import nose
    from .constructions.frames import deviation
    from .rules import engine
    gerasimov_inputs = dict(points_aligned=bone_aligned, skull_points_aligned=skull_aligned,
                            rotation=rotation, translation=translation)
    methods = ((_GERASIMOV, gerasimov_inputs, lambda: nose.gerasimov(**gerasimov_inputs)),
               ('nose_rynn_2010', {'points': bone_world}, lambda: nose.rynn_2010(bone_world)),
               ('nose_tedeschi_oliveira_2016', {'points': bone_world},
                lambda: nose.tedeschi_oliveira_2016(bone_world)))
    rows = []
    for rule_id, inputs, build in methods:
        row = dict(method=rule_id, source=sources[rule_id], predicted_mm=None, deviation_mm=None,
                   axes={}, measures={}, primitives=[], missing=[], notes=[])
        rows.append(row)
        try:
            result = engine.predict(rule_id, inputs, use='diagnostic')
            construction = build().as_dict()
        except ValueError as exc:
            row['notes'] = [f'construction failed: {exc}']
            if row['source'] == _NOT_VERIFIED:
                row['notes'].append(_NOT_VERIFIED)
            continue
        row.update({key: construction[key] for key in ('axes', 'measures', 'primitives', 'missing')})
        row['notes'] = list(result.notes)
        if not bone_world:
            row['notes'].append('no explicit bone positions in the marker CSV')
        if result.prediction is None:
            continue
        if rule_id == _GERASIMOV:
            row['notes'].append(_upper_tangent_note(bone_aligned, skull_aligned))
        tip = np.asarray(result.prediction.value, dtype=np.float64)
        row['predicted_mm'] = tip.tolist()
        if pronasale is None:
            row['notes'].append('deviation not assessed: vertex 12296 is the pronasale only in the '
                                'official GNM v3 topology')
            continue
        row['deviation_mm'] = deviation(pronasale, tip, construction['axes'])
    return rows


def _marker_count(observations):
    """Markers among the solver observations; eye observations never count towards the minimum."""
    return sum(1 for obs in observations if obs.label not in EYE_LABELS)


def _fit_settings_warnings(settings, current):
    """One warning when the CLI settings differ from the `fit_settings` exported with the markers."""
    if settings is None:
        return []
    if not isinstance(settings, dict):
        raise ValueError('fit_settings in the marker CSV must be a JSON object')
    differ = [f'{key} = {settings[key]!r} in the CSV, {value!r} here'
              for key, value in current.items() if key in settings and settings[key] != value]
    if not differ:
        return []
    return ['Fit settings differ from those recorded with the markers, so this face can differ from the '
            'exported one: ' + '; '.join(differ)]


def _skull_follow_correction_path(cfg):
    output = Path(cfg.output)
    return output.with_name(output.stem + '_skull_follow_correction.ply')


def _skull_follow_bone(cfg):
    """The --skull mesh as the shared NumPy BoneMesh, rounded like export_obj (C6 with Blender)."""
    from .skull_follow.mesh import BoneMesh, canonical_bone_mesh, read_bone_obj
    if str(cfg.skull).lower().endswith('.obj'):
        bone = read_bone_obj(cfg.skull)
    else:
        import trimesh
        mesh = trimesh.load(cfg.skull, process=False)
        if isinstance(mesh, trimesh.Scene):
            mesh = mesh.to_geometry()
        bone = canonical_bone_mesh(np.asarray(mesh.vertices), np.asarray(mesh.faces))
    if cfg.skull_flip_normals:
        bone = BoneMesh(bone.vertices, bone.triangles[:, ::-1])
    return bone


def _skin_in_bone(cfg, model, vertices, counted=None):
    """C2 of the exported face: skin_exterior vertices inside the --skull bone. An informative count: a bone
    or a model it cannot read leaves it unassessed, with the reason, and never stops the run.

    ``counted`` is the number skin-follows-skull already measured on this face.
    """
    from .skull_follow import projection, run
    reason = None
    if not cfg.skull:
        reason = 'no bone supplied (--skull)'
    elif counted is None:
        try:
            counted = projection.c2_count(model, vertices, run.index_for(_skull_follow_bone(cfg)))
        except Exception as exc:
            reason = f'{type(exc).__name__}: {exc}'
    return dict(count=counted, reason=reason, tolerance_mm=projection.C2_TOLERANCE_MM,
                within_mm=projection.C2_SET_DISTANCE_MM)


def _skull_follow_warnings(report):
    out = []
    step2, step3 = report['step2'], report['step3']
    if step3['c2_after']:
        out.append(f"Skin follows skull: {step3['c2_after']} skin vertices remain inside the bone after the "
                   "projection (fixed marker vertices or open bone boundaries); see the skull_follow report")
    if step3['conflicts']:
        out.append('Skin follows skull: marker vertices below their clearance (markers never move): ' + ', '.join(
            f"{c['label'] or c['vertex']} ({c['signed_mm']:.2f} mm, needs {c['delta_min_mm']:.2f})"
            for c in step3['conflicts']))
    if step3['open_boundary_skipped']:
        out.append(f"Skin follows skull: {step3['open_boundary_skipped']} vertices over open bone boundaries were "
                   "not projected (holes or fragments in the skull mesh)")
    flagged = [row['label'] for row in report['c1_after'] if row['flagged']]
    if flagged:
        out.append('Skin follows skull: markers past their C1 limit on the final face: ' + ', '.join(flagged))
    if report.get('depth_mismatch'):
        out.append('Skin follows skull: markers whose entered depth differs from the distance of their target to '
                   'the nearest bone by more than 2 sigma feed neither the depth field nor the correction (they '
                   'stay in the fit): ' + ', '.join(
                       f"{row['label']} ({row['depth_mm']:.1f} mm entered, "
                       f"{'no bone near' if row['closest_mm'] is None else format(row['closest_mm'], '.1f') + ' mm to bone'})"
                       for row in report['depth_mismatch']))
    if not report['field_marker_count']:
        out.append('Skin follows skull: no marker feeds the depth field (observed bone, entered depth, FULL or '
                   'NORMAL, on a face zone); only the no-skin-in-bone projection applied')
    return out


def _skull_follow_summary(report):
    step2, step3, oom = report['step2'], report['step3'], report['out_of_model']
    scale = 'none' if step2['scale'] is None else f"{step2['scale']:.4g}"
    return (f"    field: {report['field_marker_count']} markers, {report['eligible_count']} eligible vertices, "
            f"{report['passes']} passes; correction {step2['reason']} (GCV scale {scale}, RMS z "
            f"{step2['rms_z']:.2f}); C2 {step3['c2_before']} -> {step3['c2_after']}; out-of-model max "
            f"{oom['max_mm']:.2f} mm, mean {oom['mean_mm']:.2f} mm")


def _signed_donor_warnings(state, csv_path):
    """R16/R21: a signed manual donor case gets the solver face here; say so and name the replay."""
    from .workflow import DONOR_METHOD, is_signed_donor_case
    if not isinstance(state, dict) or state.get('method') != DONOR_METHOD or not is_signed_donor_case(state):
        return []
    message = ('This CSV holds a signed manual donor case. gnm_reconstruct.py fits it with the unified statistical '
               'solver, so this face differs from the signed donor face. To reproduce the signed face, run: '
               f'python -m cranio.donor_fit --input {csv_path}')
    logger.warning(f"[!] {message}")
    return [message]


def run_pipeline(cfg: PipelineConfig) -> int:
    """Public API: user input failures return 2, including missing dependencies."""
    try:
        if cfg.anomaly_policy and (cfg.protocol or cfg.prior_compare or cfg.tissue_compare):
            raise ValueError('Anomaly policies are not supported in frozen protocols or batch comparisons; use a separate fit')
        if cfg.prior_compare:
            from .prior_compare import run_comparison
            return run_comparison(cfg)
        if cfg.tissue_compare:
            from .tissue_compare import run_comparison
            return run_comparison(cfg)
        return _run_pipeline(cfg)
    except (ValueError, OSError, ImportError, np.linalg.LinAlgError) as exc:
        logger.error(f"[FATAL ERROR] {exc}")
        return 2


def _run_pipeline(cfg: PipelineConfig) -> int:
    """Ruleaza pipeline-ul complet. Returneaza 0 (succes) sau 2 (fatal)."""
    cfg.fill_default_outputs()
    cfg.validate()
    input_hashes = {path: sha256_file(path) for path in (cfg.input, cfg.npz, cfg.skull, cfg.prior, cfg.landmark_map, cfg.protocol, cfg.case_metadata, cfg.craniometry, cfg.tissue_directions, cfg.profile_constraint, cfg.anomaly_policy) if path}
    tissue_table = None
    if cfg.tissue_table:
        from .tissue import load_table, table_path
        tissue_table = load_table(cfg.tissue_table)
        input_hashes[str(table_path(cfg.tissue_table))] = tissue_table.sha256
    directions = None
    if cfg.tissue_directions:
        from .tissue_directions import load_directions
        directions = load_directions(cfg.tissue_directions)
        if directions.sha256 != input_hashes[cfg.tissue_directions]:
            raise ValueError('Direction manifest changed during loading')
    warnings_list = []

    backend = GNMBackend(cfg.npz)
    label_to_vertex = backend.landmark_vertex_map

    prior_data = None
    if cfg.prior:
        from .prior import load_prior
        prior_data = load_prior(cfg.prior, backend.load().identity_dim)
    if cfg.landmark_map:
        from .mapping import read_reviewed_map
        label_to_vertex = dict(label_to_vertex, **read_reviewed_map(cfg.landmark_map, input_hashes[cfg.npz], backend.load().vertex_count))
    # --- Etapa 0: incarcare si verificari ---------------------------------
    logger.info(f"[0] Loading CSV: {cfg.input}")
    targets, skipped, _csv_meta = read_marker_csv(
        cfg.input, backend.index_to_label, label_to_vertex)
    # A guided-workflow CSV (v3 manual_donor or v4 gnm_statistical) is fitted here too: sigma comes from
    # the v4 columns or the workflow metadata. Only python -m cranio.donor_fit replays a signed donor face.
    warnings_list.extend(_signed_donor_warnings(_csv_meta.get('workflow'), cfg.input))
    # B1 (spec 5.4c), read before a tissue table may replace a depth: values older versions wrote.
    from .io_csv import LEGACY_SKIP_REASON, gate_unentered_depths, unentered_depth_reasons
    unentered = unentered_depth_reasons(_csv_meta)
    label_to_vertex = dict(label_to_vertex, **{target.label: target.vertex for target in targets})
    from .tissue_context import with_case_metadata
    _csv_meta = with_case_metadata(_csv_meta, cfg.case_metadata)
    from .age_context import is_declared, describe_age
    _csv_meta.pop('age_context', None)  # Derived audit is always recomputed.
    if is_declared(_csv_meta):
        # Reporting only: validate before fitting even when no table is selected.
        _csv_meta['age_context'] = describe_age(_csv_meta, tissue_table)
        if tissue_table is None:
            warnings_list.extend(_csv_meta['age_context']['warnings'])
    document = _csv_meta.get('craniometry')
    if document is not None:
        craniometry.validate_document(document)
    if cfg.craniometry:
        external = craniometry.load_document(cfg.craniometry)
        # Derived export tables are recomputed, never treated as authoritative inputs.
        external.pop('measurements', None)
        if document is not None and {k: v for k, v in document.items() if k != 'measurements'} != external:
            raise ValueError('External and embedded craniometry disagree; select one authoritative case document')
        document = external
    craniometry_sha256 = None
    if document is not None:
        craniometry.measure(document)
        craniometry_sha256 = craniometry.document_sha256(document)
        if document.get('case_id') and _csv_meta.get('case_id') and document['case_id'] != _csv_meta['case_id']:
            raise ValueError('Craniometry case ID does not match marker CSV')
        if _csv_meta.get('bone_sources') is not None:
            # Keep the raw input in the CSV/file hash; evaluate availability against
            # the current export manifest rather than a stale auxiliary manifest.
            document = dict(document, bone_sources=_csv_meta['bone_sources'])
        _csv_meta['craniometry'] = document
    # Skin follows skull (spec 5.1): the case document block is authoritative, the flags apply without one.
    from .skull_follow import settings as skull_follow_settings
    background = None
    if cfg.skull_follow_table:
        from . import tissue
        from .skull_follow.background import background_block
        raw = Path(cfg.skull_follow_table).read_bytes()
        table = (tissue.import_csv(cfg.skull_follow_table) if cfg.skull_follow_table.lower().endswith('.csv')
                 else tissue.parse_table(raw).document)
        background = background_block(table, raw)
    skull_follow = skull_follow_settings.resolve(document, cfg.skull_follow, cfg.depth_radius_mm, background)
    if skull_follow is not None and not cfg.skull:
        raise ValueError('Skin follows skull is enabled for this case: supply --skull with reviewed normals '
                         '(--skull-normals-reviewed)')
    correction_ply = _skull_follow_correction_path(cfg)
    if skull_follow is not None and correction_ply.exists() and not cfg.overwrite:
        raise ValueError(f'Output already exists: {correction_ply}; use --overwrite')
    model_hash = input_hashes[cfg.npz]
    recorded_hash = _csv_meta.get("model_sha256")
    if recorded_hash and recorded_hash != model_hash:
        raise ValueError("Marker model SHA-256 does not match the selected model")
    if _csv_meta["version"] < 3:
        warnings_list.append("Legacy CSV assumes world mm and loses bone positions, overrides and tissue provenance; export v4.")
    if not recorded_hash:
        warnings_list.append("Marker CSV has no model SHA-256; manually verify topology/correspondences.")
    # C6: the CSV records the settings that belong to "the same inputs" as the exported face.
    # prior_weight multiplies the strength only with a demographic prior (solver.build_prior).
    warnings_list.extend(_fit_settings_warnings(_csv_meta.get('fit_settings'), dict(
        prior_strength=cfg.prior_strength, prior_weight=cfg.prior_weight if cfg.prior else None,
        identity_subspace=cfg.identity_subspace,
        prior_sha256=input_hashes.get(cfg.prior) if cfg.prior else None, craniometry_sha256=craniometry_sha256,
        skull_follow=skull_follow)))
    if cfg.exclude:
        excl = set(cfg.exclude)
        skipped.extend((t[0], "manually excluded (--exclude)")
                       for t in targets if t[0] in excl)
        targets = [t for t in targets if t[0] not in excl]
        unknown = excl - {t[0] for t in targets} - {l for l, _ in skipped}
        if unknown:
            warnings_list.append(
                "--exclude: labels not found in the CSV: " + ", ".join(sorted(unknown)))
    _csv_meta.pop('anomaly_screen', None)  # Never trust a derived result from CSV.
    if cfg.anomaly_policy:
        from .anomaly import screen, load_policy, report_text
        policy = load_policy(cfg.anomaly_policy)
        targets, omitted, audit = screen(policy, _csv_meta, document, targets,
                                         [t.label for t in targets] + [label for label, _ in skipped])
        if sha256_file(cfg.anomaly_policy) != input_hashes[cfg.anomaly_policy]:
            raise ValueError('Anomaly policy changed during loading')
        skipped.extend(omitted)
        _csv_meta['anomaly_screen'] = audit
        logger.info(report_text(audit))
    if tissue_table is not None:
        from .tissue_application import apply_table
        targets, _csv_meta, selection = apply_table(targets, _csv_meta, tissue_table, cfg.tissue_labels, cfg.tissue_axis, directions, cfg.case_posture)
        warnings_list.extend(tissue_table.warnings)
        warnings_list.extend(selection['context']['warnings'])
        if selection['replaced_labels']:
            warnings_list.append(selection['interpretation'])
            from .marker_audit import require_unique_landmarks, audit_landmarks
            require_unique_landmarks([t.label for t in targets], [t.vertex for t in targets], [t.xyz for t in targets])
            _csv_meta['landmark_audit'] = audit_landmarks([t.label for t in targets], [t.vertex for t in targets],
                bones={k: v for k, v in _csv_meta.get('bone_positions_mm', {}).items() if k in {t.label for t in targets}})
        else:
            warnings_list.append('Tissue table selected only: no replacement labels; all case targets preserved')
    records = _csv_meta.get("marker_records", {})
    # B1: a depth an older version wrote, not the user, is fitted only once confirmed
    # (confirmed_legacy_depths) or explicitly accepted, as in Blender. A value the selected
    # table replaced is no longer that depth.
    replaced = set((_csv_meta.get('tissue_application') or {}).get('replaced_labels', ()))
    legacy_rows = [t.label for t in targets if unentered.get(t.label) == LEGACY_SKIP_REASON and t.label not in replaced]
    if cfg.strict and legacy_rows:
        raise ValueError('Strict preflight rejects depths that older versions filled in (automatic legacy source, '
                         'or no source with a depth above 0): ' + ', '.join(legacy_rows))
    targets, gated, gate_warnings = gate_unentered_depths(targets, _csv_meta, unentered,
                                                          accept=cfg.accept_legacy_depths, replaced=replaced)
    skipped.extend(gated)
    warnings_list.extend(gate_warnings)
    warnings_list.extend(_csv_meta.get('landmark_audit', {}).get('warnings', []))
    unreviewed = [t.label for t in targets if not has_documented_tissue_source(
        records.get(t.label, {}).get("tissue_source"))]
    if unreviewed:
        warnings_list.append("Unreviewed tissue sources: " + ", ".join(unreviewed))
    unreviewed_map = [t.label for t in targets if records.get(t.label, {}).get('mapping_reviewed') is False]
    if unreviewed_map:
        warnings_list.append('Operator has not reviewed skin correspondences: ' + ', '.join(unreviewed_map))
    repaired = [t.label for t in targets if records.get(t.label, {}).get('bone_status') in ('reconstructed', 'inferred')]
    if repaired:
        warnings_list.append('Fitting includes repaired/inferred bone landmarks: ' + ', '.join(repaired))
    if any('10.4995/var.2024.24796' in r.get('tissue_source', '') for r in records.values()):
        warnings_list.append('VAR 2026 Table 2 uses a normal-female Southwestern Native American reference. Review applicability; this is not a universal tissue table or independent validation.')
    if _csv_meta.get('cranial_modification') == 'present':
        warnings_list.append('Intentional cranial modification recorded: general GNM identity variation may not represent the altered vault. Review vault constraints and preserve the original anatomy.')
    if cfg.strict and (_csv_meta["version"] < 3 or not recorded_hash or unreviewed or unreviewed_map):
        raise ValueError("Strict preflight requires a v3 or v4 CSV, matching model hash, recorded tissue sources and no explicitly unreviewed skin correspondences")
    # Declared sigma only (spec 5.3): v4 columns or the case-wide --sigma-n-mm/--sigma-t-mm pair.
    observations, sigma_skipped, sigma_provenance = from_csv(
        targets, _csv_meta, sigma_n_mm=cfg.sigma_n_mm, sigma_t_mm=cfg.sigma_t_mm)
    skipped.extend(sigma_skipped)
    if _csv_meta['version'] != 4 and cfg.anomaly_policy:
        # A reviewed anomaly reduction is an explicit, case-bound multiplier. A v4 observation already
        # carries it in its weight; from v1-v3 only the face-origin factor was read, so apply the recorded
        # factor here (never after / before, which would bring back the CSV catalog weight in rounding).
        factors = {label: row['factor'] for label, row in _csv_meta['anomaly_screen']['changes'].items()
                   if row['factor'] is not None}
        observations = [replace(obs, weight=obs.weight * factors.get(obs.label, 1.)) for obs in observations]
    fitted = {obs.label for obs in observations}
    targets = [t for t in targets if t.label in fitted]
    if sigma_provenance['ignored_csv_weights']:
        warnings_list.append('The marker weights of this CSV were not used: a v1-v3 file carries catalog confidence '
                             'weights (v1/v2 from the reader, v3 in its weight column), which never reach the fit; '
                             'only a face-origin factor is kept as the multiplier w.')
    for label, reason in skipped:
        logger.info(f"    - excluded {label}: {reason}")
    if _marker_count(observations) < _MINIMUM_MARKERS:
        hint = (f" {len(gated)} skipped as unconfirmed legacy depths or 0.0 mm placeholders: confirm or "
                "enter them in Blender, or pass --accept-legacy-depths." if gated else "")
        if sigma_skipped:
            hint += f" {len(sigma_skipped)} skipped without sigma or surface normal."
        logger.error(f"[FATAL ERROR] Too few valid markers ({_marker_count(observations)}). "
              f"At least {_MINIMUM_MARKERS} are required (>=10 recommended).{hint}")
        return 2
    if len(targets) < 10:
        warnings_list.append(
            f"Only {len(targets)} valid markers (<10) - the reconstruction "
            f"will be weakly constrained and dominated by the statistical "
            f"mean.")

    logger.info(f"[0] Loading GNM model: {cfg.npz}")
    if cfg.protocol:
        from .protocol import validate_protocol
        _csv_meta['protocol_review'] = validate_protocol(cfg, _csv_meta, targets, model_hash)
    model = backend.load()
    # Guyomarc'h 2012 eyes (spec 5.4): one observation per eye, from the authoritative craniometry
    # document only (None without one). Each row says why its eye is or is not in the fit; eye
    # observations never count towards the marker minimum. As for the chords, the current CSV
    # manifest decides whether a bone source is current, never the document's own bone_sources.
    age = age_context.resolve(_csv_meta)['estimate']
    age_range = None if age is None or age['range_years'] is None else tuple(age['range_years'])
    eye_document = None if document is None else dict(document, bone_sources=_csv_meta.get('bone_sources', []))
    eye_obs, eye_rows = eye_observations(eye_document, age_range, vertex_count=model.vertex_count,
                                         age_reviewed=None if age is None else age['reviewed'])
    sources = _source_labels()
    for row in eye_rows:
        row.update(source=sources[EYE_RULE_ID], fitted_mm=None, z=None, residual_axes_mm=None)
    observations = observations + eye_obs
    profile_prepared = None
    profile_report = None
    if cfg.profile_constraint:
        import json
        from .profile import prepare
        with open(cfg.profile_constraint, encoding='utf-8') as stream:
            profile_prepared = prepare(json.load(stream), model, model_hash, _csv_meta)
    from .identity import active_components
    active_identity = active_components(model, cfg.identity_subspace)
    mu, triangles = model.mu, model.triangles
    lm_idx = np.array([t[1] for t in targets], dtype=np.int64)
    if np.any(lm_idx < 0) or np.any(lm_idx >= model.vertex_count):
        raise ValueError("Marker vertex outside model topology")
    # Explicit v3 mappings are authoritative for the consistency check too.
    label_to_vertex = {t.label: t.vertex for t in targets}
    targets_xyz = np.array([t[2] for t in targets], dtype=np.float64)
    validate_points(targets_xyz, "marker targets", minimum=_MINIMUM_MARKERS)
    prior = build_prior(prior_data, active_identity, cfg.prior_strength, cfg.prior_weight)

    def chords_for(included):
        """Chords from the case document against the included markers; an excluded endpoint skips its chord."""
        if document is None or not craniometry.has_chord_rows(document):
            return [], []
        # The current CSV manifest, not just a self-consistent older JSON,
        # determines whether the source geometry is still the same case.
        current = dict(document, bone_sources=_csv_meta.get('bone_sources', []))
        return craniometry.resolve_chords(current, [t.label for t in included], [t.vertex for t in included],
                                          [t.xyz for t in included], records,
                                          _csv_meta.get('bone_positions_mm', {}), model_hash)

    chords, chords_skipped = chords_for(targets)
    if profile_prepared is not None and chords:
        raise ValueError('Profile refinement requires marker-only fitting; this case has bone chords')

    # Verificare de consistenta a plasarii (distante inter-landmark vs
    # template): markerii suspecti sunt semnalati INAINTE de orice fit.
    cons_rows, cons_suspect = check_landmark_consistency(
        targets, mu, label_to_vertex)
    # The same rule as the marker checks of the Blender workflow: catalog vertices, markers of the fit.
    jaw_pairs = open_jaw_pairs({t.label: t.xyz for t in targets})
    if cons_rows:
        n_flag = sum(1 for r in cons_rows if r[5])
        logger.info(f"[0] Placement consistency check: {len(cons_rows)} pairs, "
              f"{n_flag} suspect")
        for a, b, dc, dg, dev, flag in cons_rows:
            if flag:
                logger.info(f"    [!] {a} - {b}: {dc:.1f} mm vs {dg:.1f} mm "
                      f"expected ({dev:+.0%})")
        warnings_list.extend(placement_warnings(cons_rows, cons_suspect, jaw_pairs))

    # --- Craniu (optional): distanta marker-craniu, QC piele-os, profil osos ---
    sk_points = sk_normals = None
    if cfg.skull:
        if not os.path.exists(cfg.skull):
            logger.error(f"[FATAL ERROR] The skull file does not exist: {cfg.skull}")
            return 2
        logger.info(f"[0] Loading skull: {cfg.skull}")
        from scipy.spatial import cKDTree
        _, sk_points, sk_normals = load_skull_samples(
            cfg.skull, _SKULL_SAMPLES, seed=cfg.seed, flip_normals=cfg.skull_flip_normals)
        # Sanity: markerii (piele = os + adancime) trebuie sa fie aproape de
        # suprafata craniului; altfel probabil spatii/unitati diferite.
        d_check, _ = cKDTree(sk_points).query(targets_xyz)
        if float(np.median(d_check)) > 30.0:
            warnings_list.append(
                f"Median marker->skull distance is "
                f"{np.median(d_check):.1f} mm (>30) - the skull is probably "
                f"not in the same space/units as the CSV!")

    # --- Etapa 1: fit statistic (solverul unificat) ------------------------
    logger.info(f"[1] Statistical fit: unified solver, {_marker_count(observations)} markers, "
                f"{len(eye_obs)} eye observations, {len(chords)} chords, prior multiplier {prior.strength:g}")
    solution = solve(model, observations, chords, prior)
    # --exclude-outliers (spec 5.4): drop the flagged marker with the largest z, refit, repeat.
    excluded = []
    eye_row = {row['label']: row for row in eye_rows}
    while cfg.exclude_outliers and solution.flagged:
        worst = max((m for m in solution.markers if m.flagged), key=lambda m: m.z)
        observations = [obs for obs in observations if obs.label != worst.label]
        if worst.label in EYE_LABELS:
            # An eye observation leaves the fit alone: the markers and chords stay as they are.
            eye_row[worst.label].update(status='excluded', z=worst.z,
                                        reason=f'excluded by --exclude-outliers (z = {worst.z:.2f})')
            logger.info(f"    [!] Excluded the eye observation {worst.label} (z = {worst.z:.2f} > "
                        f"{worst.limit:g}); refitting")
            solution = solve(model, observations, chords, prior)
            continue
        excluded.append(dict(label=worst.label, z=worst.z, limit=worst.limit, constraint=worst.constraint,
                             residual_mm=worst.residual_mm))
        targets = [t for t in targets if t.label != worst.label]
        logger.info(f"    [!] Excluded {worst.label} (z = {worst.z:.2f} > {worst.limit:g}); refitting")
        if _marker_count(observations) < _MINIMUM_MARKERS:
            logger.error(f"[FATAL ERROR] After outlier exclusion only {_marker_count(observations)} markers "
                         f"remain (minimum {_MINIMUM_MARKERS}).")
            return 2
        chords, chords_skipped = chords_for(targets)
        solution = solve(model, observations, chords, prior)
    # --- Skin follows skull (opt-in, spec 5.7): steps 1-3 on the final observation set --------
    skull_follow_result = None
    if skull_follow is not None:
        from .skull_follow.run import SkullFollowSettings, skull_follow_fit
        logger.info(f"[1] Skin follows skull: R = {skull_follow['radius_mm']:g} mm")
        skull_follow_result = skull_follow_fit(
            model, observations, chords, prior, _skull_follow_bone(cfg), records,
            _csv_meta.get('bone_positions_mm', {}), SkullFollowSettings.from_block(skull_follow))
        solution = skull_follow_result.statistical
        warnings_list.extend(_skull_follow_warnings(skull_follow_result.report))
        logger.info(_skull_follow_summary(skull_follow_result.report))
    fitted_markers = {m.label: m for m in solution.markers}
    for row in eye_rows:
        if row['status'] == 'in_fit':
            row['z'] = fitted_markers[row['label']].z  # C1 z of the solver fit (spec 5.4)
    # An enabled eye that stays out of the fit (age, sigma, refused point, construction failure,
    # exclusion) is named in the warnings too, not only in its report row.
    left_out = [row for row in eye_rows if row['status'] != 'in_fit']
    if eyes_in_fit(eye_document) and left_out:
        no_age = any(row['reason'] == 'age not declared' for row in left_out)
        warnings_list.append(EYES_LEFT_OUT + '; '.join(f"{row['label']} ({row['reason']})" for row in left_out)
                             + (_eye_age_remedy(age, _csv_meta) if no_age else ''))
    if excluded:
        warnings_list.append('Automatically excluded markers (--exclude-outliers), in order: ' + ', '.join(
            f"{row['label']} (z = {row['z']:.2f} > {row['limit']:g})" for row in excluded)
            + '. Check their placement in Blender.')
        if len(targets) < 10:
            warnings_list.append(f"After outlier exclusion {len(targets)} markers remain (<10) - "
                                 f"weakly constrained reconstruction.")
    if chords_skipped:
        warnings_list.append('Chords skipped: ' + '; '.join(f'{name} ({reason})' for name, reason in chords_skipped))
    if document is not None:
        warnings_list.extend(f'{message}: {detail}' for message, detail in craniometry.bone_length_targets(document))
    labels = [t.label for t in targets]
    lm_idx = np.array([t.vertex for t in targets], dtype=np.int64)
    targets_xyz = np.array([t.xyz for t in targets], dtype=np.float64)
    rot, trans = solution.rotation, solution.translation
    logger.info(f"    converged = {solution.converged} after {solution.iterations} iterations, "
                f"|beta|max = {np.abs(solution.coefficients).max():.2f} sigma")

    swapped = check_side_swap(targets, rot, trans, 1.0)
    if swapped:
        warnings_list.append(
            "Markers suspected of Left/Right swap: "
            + ", ".join(swapped) + ". Check placement in Blender.")

    coefficients = solution.coefficients
    v_final = solution.vertices if skull_follow_result is None else skull_follow_result.final_vertices
    if profile_prepared is not None:
        from .profile import refine
        coefficients, profile_report = refine(
            model, solution.coefficients, 1.0, rot, trans, np.array([obs.vertex for obs in observations]),
            np.array([obs.weight for obs in observations]), profile_prepared,
            clip_sigma=_PROFILE_CLIP_SIGMA, active=active_identity)
        _csv_meta['profile_constraint'] = profile_report
        v_final = model.generate(coefficients) @ rot.T + trans
        warnings_list.append('Profile refinement: ' + profile_report['status'] +
                             '; reviewed training constraints, not anatomical validation. '
                             'The solver diagnostics and acceptance criteria describe the fit before refinement.')
    # The eye residuals are measured on the exported face (face.obj), as the nose deviations are;
    # with profile refinement that face differs from the solver's, whose z the row keeps.
    for row in eye_rows:
        if row['status'] != 'in_fit':
            continue
        fitted_mm = np.asarray(v_final[CORNEA_VERTEX[row['side']]], dtype=np.float64)
        row.update(fitted_mm=fitted_mm.tolist(), residual_axes_mm=residual_axes_mm(row, fitted_mm))
        if profile_prepared is not None:
            row['notes'].append(EYE_REFINED_NOTE)
    posed = posed_mean(model, solution)
    displacement = np.linalg.norm(v_final - posed, axis=1)
    res_final = np.linalg.norm(v_final[lm_idx] - targets_xyz, axis=1)

    acceptance = evaluate(model, solution, observations)
    for flag in acceptance['flags']:
        warnings_list.append('Acceptance ' + flag)
    skin_in_bone = _skin_in_bone(cfg, model, v_final, None if skull_follow_result is None
                                 else skull_follow_result.report['step3']['c2_after'])
    from .quality import geometry_quality
    quality = geometry_quality(posed, v_final, v_final, triangles, cfg.geometry_qc,
        skin_mask=model.group_mask('skin_exterior') if 'skin_exterior' in model.vertex_group_names else None,
        skull_points=sk_points, skull_normals=sk_normals)
    quality['solver_converged'] = solution.converged
    quality['acceptance_flags'] = list(acceptance['flags'])
    if acceptance['flags']:
        quality['status'] = 'needs_review'
    if quality['status'] == 'needs_review':
        warnings_list.append('Geometry/solver QC requires review; inspect the JSON diagnostics')
    if cfg.geometry_qc == 'full' and quality['final']['bone_clearance'].get('status') == 'not_assessed':
        warnings_list.append('Full QC incomplete: observed-bone clearance was not assessed')
    _csv_meta['geometry_quality'] = quality
    measurement_report = None
    if document is not None:
        measurement_report = dict(protocol=craniometry.PROTOCOL, bone_measurements=craniometry.measure(document),
            chords=solution.to_dict()['chords'], skipped_chords=[dict(name=n, reason=r) for n, r in chords_skipped],
            interpretation='Bone chords are unchanged input observations; each fitted chord enters the solver with '
                           'its own sigma. Chord residuals are training diagnostics, not accuracy or calibrated uncertainty.')
        _csv_meta['craniometry_result'] = measurement_report
    # --- Etapa 2: export ---------------------------------------------------
    if any(sha256_file(path) != digest for path, digest in input_hashes.items()):
        raise ValueError("An input changed during fitting; no outputs have been published")
    for path in (cfg.output, cfg.output_error_mesh, cfg.output_stats, cfg.output_json, cfg.output_statistical):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    # Invalidate an older completion record before replacing any of its outputs.
    if cfg.overwrite and Path(cfg.output_json).exists():
        Path(cfg.output_json).unlink()
    # face_statistical.obj stays, identical to face.obj, for downstream tools that read it; with
    # skin follows skull it is the in-model face of step 1 and face.obj the face after step 3.
    logger.info(f"[2] Export statistical OBJ: {cfg.output_statistical}")
    export_obj(cfg.output_statistical, v_final if skull_follow_result is None else solution.vertices, triangles)
    logger.info(f"[2] Export OBJ: {cfg.output}")
    export_obj(cfg.output, v_final, triangles)
    if skull_follow_result is not None:
        logger.info(f"    Export skull-follow correction PLY (out-of-model displacement): {correction_ply}")
        export_heatmap_ply(str(correction_ply), v_final, triangles,
                           np.linalg.norm(skull_follow_result.correction, axis=1))
    logger.info(f"    Export heatmap PLY (displacement from the posed mean): {cfg.output_error_mesh}")
    export_heatmap_ply(cfg.output_error_mesh, v_final, triangles, displacement)

    # --- Marker diagnosis (opt-in review aid; never changes a correspondence) --
    diagnosis_report = None
    if cfg.marker_diagnosis:
        from .marker_diagnosis import diagnose
        flagged = set(solution.flagged)
        if skull_follow_result is not None:
            from .skull_follow.run import flagged_after
            flagged |= set(flagged_after(skull_follow_result.report))
        diagnosis_report = diagnose(model, solution.vertices, observations, solution.markers,
                                    sorted(flagged - set(EYE_LABELS)))
        for row in diagnosis_report['rows']:
            row['mapping_source'] = records.get(row['label'], {}).get('mapping_source')
        logger.info(f"[2] Marker diagnosis: {diagnosis_report['counts']}, {diagnosis_report['proposals']} proposals")

    # --- Nose constructions (diagnostic, post-fit) ------------------------
    # BONE marker positions only, never skin targets; lengths stay in world mm. Gerasimov alone is
    # computed in the fitted pose frame, as before (spec 5.2).
    bone_world = {label: np.asarray(xyz, dtype=np.float64)
                  for label, xyz in _csv_meta.get("bone_positions_mm", {}).items() if label in labels}
    bone_aligned = {label: (xyz - trans) @ rot for label, xyz in bone_world.items()}
    nose_rows = _nose_constructions(
        bone_world, bone_aligned, None if sk_points is None else (sk_points - trans) @ rot, rot, trans,
        v_final[_PRONASALE_VID] if model.vertex_count == GNM_V3_VERTEX_COUNT else None, sources)
    gerasimov = nose_rows[0]
    if 'dist_rhinion_mm' in gerasimov['measures']:
        d_ger = gerasimov['measures']['dist_rhinion_mm']
        lo, hi = _GERASIMOV_DIST_RANGE_MM
        if not (lo <= d_ger <= hi):
            warnings_list.append(
                f"The Gerasimov pronasale estimate is implausible "
                f"(distance to Rhinion {d_ger:.1f} mm, outside "
                f"[{lo:g}..{hi:g}]) - check the placement of the nasal "
                f"landmarks (Acanthion/PiriformAperture/Nasion/Rhinion).")
        deviation = gerasimov['deviation_mm']
        logger.info(f"[2] Gerasimov diagnostic: estimate->Rhinion dist {d_ger:.1f} mm"
                    + ('' if deviation is None else f", deviation vs final fit {deviation['norm']:.1f} mm"))
    feature_constructions = dict(eyes=eye_rows, nose=nose_rows)

    extra = None
    extra_parts = []
    if cfg.anomaly_policy:
        extra_parts.append(report_text(_csv_meta['anomaly_screen']))
    if tissue_table is None and 'age_context' in _csv_meta:
        from .age_context import age_text
        extra_parts.append(age_text(_csv_meta['age_context']))
    if cfg.prior_justification is not None:
        extra_parts.append('Experimental identity prior justification (operator supplied): '+cfg.prior_justification)
    if tissue_table is not None:
        selection = _csv_meta['tissue_application']
        from .tissue_context import context_text
        extra_parts.append(context_text(selection['context']))
        extra_parts.append(f"Tissue table: {selection['table']['id']} revision {selection['table']['revision']}; "
                           f"citation={selection['table']['citation']}; SHA256={tissue_table.sha256}; "
                           f"status={selection['status']}; replaced={', '.join(selection['replaced_labels']) or 'none'}; "
                           f"axis={cfg.tissue_axis}; source direction enforced={selection['source_direction_enforced']}.")
    if extra_parts:
        extra = "\n".join(extra_parts)
    write_stats(cfg.output_stats, cfg, targets, skipped, observations, solution, coefficients, acceptance,
                res_final, warnings_list, extra, active_count=len(prior.active) if prior.active is not None
                else model.identity_dim, consistency=cons_rows, excluded=excluded,
                feature_report=feature_constructions, craniometry_report=measurement_report,
                profile_report=profile_report, sigma_provenance=sigma_provenance,
                skull_follow_report=None if skull_follow_result is None else skull_follow_result.report, diagnosis_report=diagnosis_report,
                skin_in_bone=skin_in_bone if cfg.skull else None)
    logger.info(f"    Statistics: {cfg.output_stats}")
    write_run_json(cfg, _csv_meta, model_hash, targets, skipped, excluded, observations, solution, coefficients,
                   acceptance, res_final, displacement, warnings_list, sigma_provenance, chords_skipped,
                   feature_constructions=feature_constructions,
                   skull_follow=None if skull_follow_result is None else dict(
                       skull_follow_result.report, correction_ply=dict(
                           path=os.path.abspath(correction_ply), sha256=sha256_file(str(correction_ply)))), marker_diagnosis=diagnosis_report,
                   jaw_open_pairs=jaw_pairs, skin_in_bone=skin_in_bone)
    logger.info(f"    Reproducibility report: {cfg.output_json}")
    logger.info("Done.")
    return 3 if (cfg.require_qc or cfg.protocol) and quality['status'] != 'passed_full_checks' else 0
