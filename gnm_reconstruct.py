#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline craniofacial approximation CLI.

Fits pose and neutral GNM identity to reviewed world-mm targets with the unified
statistical solver (scale fixed at 1, per-marker sigma). See CHANGELOG 5.3.0a1 for
the retired lambda, IRLS, TPS and dense-constraint options.
"""

import argparse
import sys

from cranio.backend import default_npz_path
from cranio.config import PipelineConfig
from cranio.pipeline import RETIRED_OPTIONS, _RetiredOption, run_pipeline


def parse_args(argv=None) -> PipelineConfig:
    parser = argparse.ArgumentParser(
        description="GNM facial reconstruction from craniofacial markers (Blender addon CSV).")
    parser.add_argument("--input", required=True,
                        help="World-mm marker CSV v4 (per-marker sigma); v3 and legacy v1/v2 need --sigma-n-mm/--sigma-t-mm")
    parser.add_argument("--output", default=None,
                        help="Output OBJ (default: <input>_reconstructie.obj)")
    parser.add_argument("--output-error-mesh", default=None,
                        help="PLY heatmap of the displacement from the posed mean face (default: <output>_heatmap.ply)")
    parser.add_argument("--output-stats", default=None,
                        help="TXT statistics report (default: <output>_statistici.txt)")
    parser.add_argument("--output-json", default=None, help="JSON reproducibility report")
    parser.add_argument("--output-statistical", default=None,
                        help="Copy of the output OBJ, kept for tools that read it")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic skull sampling seed")
    parser.add_argument("--overwrite", action="store_true", help="Explicitly replace previous outputs")
    parser.add_argument("--strict", action="store_true", help="Require a v3 or v4 CSV, model hash, documented tissue sources and no explicitly unreviewed included mappings")
    parser.add_argument("--accept-legacy-depths", action="store_true",
                        help="Also fit depths an older version filled in (automatic legacy source, or no source with "
                             "a depth above 0) that the CSV does not list in confirmed_legacy_depths; skipped by default")
    parser.add_argument("--npz", default=default_npz_path(),
                        help="Path to gnm_head.npz")
    parser.add_argument('--sigma-n-mm', type=float, default=None,
                        help='Case-wide sigma along the surface normal (mm) for a CSV without per-marker sigma; '
                             'needs --sigma-t-mm too. Refused for a v4 CSV')
    parser.add_argument('--sigma-t-mm', type=float, default=None,
                        help='Case-wide tangential sigma (mm), declared together with --sigma-n-mm')
    parser.add_argument('--prior-strength', type=float, default=1.0,
                        help='Multiplier of the identity prior (default 1)')
    parser.add_argument('--identity-subspace', choices=('all', 'head'), default='all',
                        help='Fit all components (default), or only named head components; eyes/teeth fixed at zero')
    parser.add_argument("--exclude", nargs="+", default=[], metavar="LABEL",
                        help="Marker labels manually excluded from the fit (e.g. --exclude Pogonion Rhinion)")
    parser.add_argument("--exclude-outliers", action="store_true",
                        help="Exclude the flagged marker with the largest z and refit, repeatedly, until none is "
                             "flagged; each exclusion is reported. By default flagged markers are only reported")
    parser.add_argument("--skull", default=None,
                        help="Skull (STL/OBJ) from the same Blender scene as the CSV (world, mm): marker-skull "
                             "distance check, skin-bone QC and bone profile for the nasal diagnostic")
    parser.add_argument('--prior', default=None)
    parser.add_argument('--prior-compare', action='store_true',
                        help='Paired no-prior/prior fits in a fresh output bundle; requires prior and justification')
    parser.add_argument('--prior-justification', default=None,
                        help='Operator rationale for the experimental identity prior; required for prior-compare')
    parser.add_argument('--landmark-map', default=None)
    parser.add_argument('--protocol', default=None)
    parser.add_argument('--case-metadata', default=None)
    parser.add_argument('--profile-constraint', default=None,
                        help='Reviewed segmented profile JSON; opt-in fixed-pose identity refinement (marker-only)')
    parser.add_argument('--anomaly-policy', help='Case-bound descriptive bone screens and optional marker actions (JSON)')
    parser.add_argument('--craniometry', default=None,
                        help='Case craniometry JSON in world mm; otherwise uses embedded CSV metadata')
    parser.add_argument('--prior-weight', type=float, default=1.0,
                        help='Multiplier of the demographic prior selected with --prior; refused without --prior')
    parser.add_argument('--skull-normals-reviewed', action="store_true")
    parser.add_argument('--skull-follow', action='store_true',
                        help='Skin follows skull: field observations from the case markers, a sigma-smoothed '
                             'out-of-model correction and a final no-skin-in-bone projection. Needs --skull, '
                             '--skull-normals-reviewed and --depth-radius-mm; the case document block wins')
    parser.add_argument('--marker-diagnosis', action='store_true',
                        help='Explain each flagged marker (normal vs tangential misfit) and propose the nearest free '
                             'skin vertex for a tangential one; a review aid, nothing is changed')
    parser.add_argument('--depth-radius-mm', type=float, default=None,
                        help='Radius R (mm) within which a marker feeds the tissue depth field; no default')
    parser.add_argument('--skull-follow-table', default=None,
                        help='Tissue table (CSV or JSON; sex and BMI class) whose depths form a population surface '
                             '(radius 2 R) continuing the field between and beyond the case markers; near a case '
                             'marker the case alone sets the depth; needs --skull-follow')
    parser.add_argument('--skull-flip-normals', action="store_true")
    parser.add_argument('--geometry-qc', default='basic')
    parser.add_argument('--require-qc', action="store_true")
    parser.add_argument('--case-posture', help='Explicit case acquisition posture label; unknown by default, never inferred from CT')
    parser.add_argument('--tissue-table', help='Path of your own tissue-table JSON; selection alone preserves all targets')
    parser.add_argument('--tissue-labels', nargs='+', default=[], help='Explicit labels whose case depths/targets may be replaced')
    parser.add_argument('--tissue-axis', choices=('unconfigured', 'existing', 'source'), default='unconfigured',
                        help='Existing-axis sensitivity assumption or explicit reviewed source-direction manifest')
    parser.add_argument('--tissue-directions', help='Reviewed world-mm direction manifest JSON; requires tissue-axis source')
    parser.add_argument('--tissue-compare', help='Comma-separated paths of your own table JSON files; needs tissue-labels and fresh output prefix')
    for option in RETIRED_OPTIONS:
        parser.add_argument(option, action=_RetiredOption)
    args = parser.parse_args(argv)

    return PipelineConfig(
        input=args.input,
        case_posture=args.case_posture, tissue_table=args.tissue_table, tissue_labels=args.tissue_labels,
        tissue_axis=args.tissue_axis, tissue_directions=args.tissue_directions, tissue_compare=args.tissue_compare,
        prior=args.prior,
        prior_compare=args.prior_compare,
        prior_justification=args.prior_justification,
        landmark_map=args.landmark_map,
        protocol=args.protocol,
        case_metadata=args.case_metadata,
        craniometry=args.craniometry, anomaly_policy=args.anomaly_policy,
        profile_constraint=args.profile_constraint,
        prior_weight=args.prior_weight,
        skull_normals_reviewed=args.skull_normals_reviewed,
        skull_flip_normals=args.skull_flip_normals,
        skull_follow=args.skull_follow,
        depth_radius_mm=args.depth_radius_mm,
        skull_follow_table=args.skull_follow_table,
        marker_diagnosis=args.marker_diagnosis,
        geometry_qc=args.geometry_qc,
        require_qc=args.require_qc,

        output=args.output,
        output_error_mesh=args.output_error_mesh,
        output_stats=args.output_stats,
        output_json=args.output_json,
        output_statistical=args.output_statistical,
        seed=args.seed,
        overwrite=args.overwrite,
        strict=args.strict,
        accept_legacy_depths=args.accept_legacy_depths,
        npz=args.npz,
        skull=args.skull,
        identity_subspace=args.identity_subspace,
        sigma_n_mm=args.sigma_n_mm,
        sigma_t_mm=args.sigma_t_mm,
        prior_strength=args.prior_strength,
        exclude=args.exclude,
        exclude_outliers=args.exclude_outliers,
    )


def main(argv=None) -> int:
    import logging
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    # Every marker CSV, guided-workflow ones included (v3 manual_donor, v4 gnm_statistical), runs the
    # unified solver. A signed donor face is replayed only with: python -m cranio.donor_fit
    return run_pipeline(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
