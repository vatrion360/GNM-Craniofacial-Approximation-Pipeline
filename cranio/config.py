# -*- coding: utf-8 -*-
"""Configuratia completa a unei rulari de reconstructie (PipelineConfig).

Inlocuieste imprastierea de argumente argparse din v3.1: un singur obiect
de date, cu aceleasi nume de attribute ca vechiul ``args``, care traverseaza
pipeline-ul si ajunge intact in raport (reproductibilitate).
"""

import os
import math
from dataclasses import dataclass, field
from typing import List, Optional

from .backend import default_npz_path


@dataclass
class PipelineConfig:
    """Validated inputs and settings exported verbatim in each run report."""

    # Intrari/iesiri
    input: str = ""
    output: Optional[str] = None
    output_error_mesh: Optional[str] = None
    output_stats: Optional[str] = None
    output_json: Optional[str] = None
    output_statistical: Optional[str] = None
    npz: str = field(default_factory=default_npz_path)
    skull: Optional[str] = None

    # Explicit scenarios: no table or replacement by default.
    tissue_table: Optional[str] = None
    case_posture: Optional[str] = None
    tissue_labels: List[str] = field(default_factory=list)
    tissue_axis: str = 'unconfigured'
    tissue_directions: Optional[str] = None
    tissue_compare: Optional[str] = None

    # Unified statistical solver (5.3.0a1): s = 1, per-marker sigma, prior multiplier
    identity_subspace: str = 'all'
    # Case-wide sigma declaration, only for CSVs without per-marker sigma (v1-v3); never a default.
    sigma_n_mm: Optional[float] = None
    sigma_t_mm: Optional[float] = None
    prior_strength: float = 1.0
    exclude: List[str] = field(default_factory=list)
    exclude_outliers: bool = False          # sequential exclusion of the marker with the largest z

    craniometry: Optional[str] = None
    profile_constraint: Optional[str] = None
    seed: int = 42                          # skull surface sampling
    overwrite: bool = False
    strict: bool = False
    prior: Optional[str] = None
    prior_compare: bool = False
    prior_justification: Optional[str] = None
    landmark_map: Optional[str] = None
    protocol: Optional[str] = None
    case_metadata: Optional[str] = None
    prior_weight: float = 1.0
    skull_normals_reviewed: bool = False
    skull_flip_normals: bool = False
    # Skin follows skull (opt-in): the case document block wins; these apply without one.
    skull_follow: bool = False
    depth_radius_mm: Optional[float] = None
    # Optional tissue table whose depths continue the field where the case has no marker.
    skull_follow_table: Optional[str] = None
    # Opt-in review aid: why each flagged marker misfits, with a reviewable vertex proposal.
    marker_diagnosis: bool = False
    geometry_qc: str = 'basic'
    require_qc: bool = False
    anomaly_policy: Optional[str] = None
    # Opt-in: fit depths older versions wrote (B1) without a confirmation recorded in the CSV.
    accept_legacy_depths: bool = False


    def validate(self):
        if type(self.prior_compare) is not bool:
            raise ValueError('prior_compare must be boolean')
        if type(self.accept_legacy_depths) is not bool:
            raise ValueError('accept_legacy_depths must be boolean')
        if self.prior_compare or self.prior_justification is not None:
            from .prior_compare import validate_request
            validate_request(self)
        from .tissue_context import normalized_posture
        normalized_posture(self.case_posture)
        if self.tissue_axis not in ('unconfigured', 'existing', 'source'):
            raise ValueError('Unknown tissue axis policy')
        if self.tissue_table and self.tissue_compare:
            raise ValueError('Choose tissue-table OR tissue-compare')
        if not isinstance(self.tissue_labels, list) or any(not isinstance(x, str) or not x for x in self.tissue_labels):
            raise ValueError('tissue_labels must be a list of nonempty labels')
        if len(set(self.tissue_labels)) != len(self.tissue_labels):
            raise ValueError('Duplicate tissue replacement labels')
        if self.tissue_labels and not (self.tissue_table or self.tissue_compare):
            raise ValueError('tissue-labels requires a table')
        if self.tissue_labels and self.tissue_axis == 'unconfigured':
            raise ValueError('Explicit --tissue-axis existing or source required for replacement')
        if self.tissue_axis == 'source' and (not self.tissue_directions or not self.tissue_labels):
            raise ValueError('Source direction mode requires --tissue-directions and --tissue-labels')
        if self.tissue_directions and self.tissue_axis != 'source':
            raise ValueError('--tissue-directions requires --tissue-axis source')
        tissue_inputs = []
        if self.tissue_table:
            from .tissue import table_path
            tissue_inputs.append(table_path(self.tissue_table))
            if not tissue_inputs[0].is_file():
                raise ValueError(f'Tissue table not found: {self.tissue_table}')
        if self.profile_constraint and (self.skull or self.prior or self.exclude_outliers or self.protocol
                                        or self.tissue_compare):
            raise ValueError('Profile refinement currently requires marker-only statistical fitting: '
                             'no skull, prior, automatic exclusion, tissue comparison or frozen protocol')
        if self.identity_subspace not in ('all', 'head'):
            raise ValueError('identity_subspace must be all or head')
        if not self.input or not os.path.isfile(self.input):
            raise ValueError(f"Marker input not found: {self.input}")
        if not os.path.isfile(self.npz):
            raise ValueError(f"Model not found: {self.npz}; see docs/INSTALL.md")
        if self.skull and not os.path.isfile(self.skull):
            raise ValueError(f"Skull not found: {self.skull}")
        for name in ('prior', 'landmark_map', 'protocol', 'case_metadata', 'craniometry', 'tissue_directions', 'profile_constraint', 'anomaly_policy', 'skull_follow_table'):
            if getattr(self, name) and not os.path.isfile(getattr(self, name)):
                raise ValueError(f'{name} not found: {getattr(self, name)}')
        if self.skull and not self.skull_normals_reviewed:
            raise ValueError('Review exterior bone normals and supply --skull-normals-reviewed')
        if type(self.marker_diagnosis) is not bool:
            raise ValueError('marker_diagnosis must be boolean')
        from .skull_follow.settings import check_flags
        check_flags(self.skull_follow, self.depth_radius_mm)
        if self.skull_follow_table and not self.skull_follow:
            raise ValueError('--skull-follow-table needs --skull-follow')
        if self.skull_follow and not self.skull:
            raise ValueError('--skull-follow requires --skull with reviewed normals (--skull-normals-reviewed)')
        if self.skull_flip_normals and not self.skull:
            raise ValueError('--skull-flip-normals requires --skull')
        if self.geometry_qc not in ('basic', 'full') or ((self.protocol or self.require_qc) and self.geometry_qc != 'full'):
            raise ValueError('Protocol/required QC needs --geometry-qc full')
        for name in ('prior_strength', 'prior_weight'):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if self.prior_weight != 1 and not self.prior:
            raise ValueError('--prior-weight needs --prior: it multiplies the demographic prior only, so '
                             'without one it would change nothing; remove it or select the prior file')
        if not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        from .validation import validate_outputs
        validate_outputs([self.input, self.npz, self.skull, self.prior, self.landmark_map, self.protocol, self.case_metadata, self.craniometry, self.tissue_directions, self.profile_constraint, self.anomaly_policy, self.skull_follow_table, *tissue_inputs],
                         [self.output, self.output_error_mesh, self.output_stats,
                          self.output_json, self.output_statistical], self.overwrite)

    def fill_default_outputs(self):
        """Completeaza caile de iesire implicite din numele intrarii."""
        for name in ("input", "npz", "skull", "output", "output_stats", "output_error_mesh",
                     "output_json", "output_statistical", "prior", "landmark_map", "protocol", "case_metadata", "craniometry", "tissue_table", "tissue_directions", "profile_constraint", "anomaly_policy", "skull_follow_table"):
            value = getattr(self, name)
            if value is not None:
                setattr(self, name, os.fspath(value))
        if self.output is None:
            base, _ = os.path.splitext(self.input)
            self.output = base + "_reconstructie.obj"
        if self.output_error_mesh is None:
            base, _ = os.path.splitext(self.output)
            self.output_error_mesh = base + "_heatmap.ply"
        if self.output_stats is None:
            base, _ = os.path.splitext(self.output)
            self.output_stats = base + "_statistici.txt"
        base, _ = os.path.splitext(self.output)
        if self.output_json is None:
            self.output_json = base + "_report.json"
        if self.output_statistical is None:
            self.output_statistical = base + "_statistical.obj"
