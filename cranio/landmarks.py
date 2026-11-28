# -*- coding: utf-8 -*-
"""Registru anatomic UNIC pentru landmarkurile craniofaciale.

Sursa de adevar partajata de addon-ul Blender (addon_v12.py) si de
pipeline-ul de reconstructie (gnm_reconstruct.py). Contine NUMAI date
anatomice independente de modelul statistic: etichete, latura,
ponderi de incredere, perechi pentru verificari de consistenta,
hinturi de plasare, grupuri protejate si offseturi de regiuni dense.

Legatura dintre etichete si indecsii de vertex ai unui model concret
(ex. GNM Head v3.0) NU sta aici - este responsabilitatea backend-ului
(vezi cranio.backend.gnm_backend).

Everything here is derived from the unified catalog (cranio/catalog.py); no tissue
depth is supplied by default - depths exist only when the user enters them.
Weights are relative influence controls, not probabilities or inverse variances.
See docs/SCIENCE.md and docs/SPECIALIST_WORKFLOW.md before casework.
"""

from .catalog import BY_ID, CATALOG, MARKERS, canonical_label

LANDMARK_ORDER = [lm.id for lm in MARKERS]


def side_of(label: str) -> int:
    """-1 pentru *_Right (dreapta), +1 pentru *_Left (stanga), 0 altfel."""
    label = canonical_label(label)
    if label.endswith('_Right'):
        return -1
    if label.endswith('_Left'):
        return 1
    return 0


def pair_label(label: str):
    """Eticheta perechii contralaterale (Right<->Left) sau None pentru mediani."""
    row = BY_ID.get(canonical_label(label))
    return row.mirror if row is not None else None


def bilateral_pairs():
    """Lista de perechi (dreapta, stanga) in ordinea catalogului."""
    return [(lm.id, lm.mirror) for lm in MARKERS if lm.side == 'right']


# Ponderi de incredere per landmark: influenta relativa, nu probabilitate.
CONFIDENCE_WEIGHTS = {lm.id: lm.weight for lm in MARKERS}
DEFAULT_CONFIDENCE = 0.7

# Perechi de referinta pentru verificarea consistentei plasarii markerilor:
# bilaterale (latime) + lantul median facial (inaltime/profundime).
CONSISTENCY_PAIRS = bilateral_pairs() + [
    ('Nasion', 'Rhinion'), ('Rhinion', 'Nasospinale'), ('Nasospinale', 'Prosthion'),
    ('Prosthion', 'Pogonion'), ('Pogonion', 'Gnathion'), ('Nasion', 'Pogonion'),
    ('Dacryon_Right', 'Infraorbitale_Right'), ('Dacryon_Left', 'Infraorbitale_Left'),
    ('Nasion', 'Menton'), ('Pogonion', 'Menton'), ('Prosthion', 'Infradentale'),
]

# Indicatii de plasare (engleza; ajung in avertismente si rapoarte).
PLACEMENT_HINTS = {lm.id: lm.placement_hint for lm in MARKERS if lm.placement_hint}

# Grupuri de vertecsi fara ancore anatomice (niciun landmark, nici os
# direct): campul TPS interpolat le deformeaza nerealist -> amortizate.
PROTECTED_GROUPS = ("eyes", "eye_interiors", "mouth_sock",
                    "upper_lip", "lower_lip")

MANDIBULAR_LANDMARKS = frozenset(lm.id for lm in MARKERS if lm.mandibular)

# A4.1: optional bone references, separate from tissue-depth/skin-fit markers.
# TODO(verify-source): missing definitions and all new mappings remain unconfigured.
REFERENCE_CATALOG_REVISION = 'extended-bone-references-v1'


def _existing(code):
    """ID of the catalog marker sharing this craniometry code and bone equivalence, else None."""
    for lm in MARKERS:
        if lm.craniometry_code == code and lm.bone_equivalent:
            return lm.id
    return None


BONE_REFERENCE_EXTENSIONS = {}
for _code, _name, _side, _frame_only in (
    ('ss', 'Subspinale (A)', 0, False),
    ('sm', 'Supramentale (B)', 0, False),
    ('id', 'Infradentale', 0, False),
    ('me', 'Menton', 0, False),
    ('po_R', 'Porion right', -1, True),
    ('po_L', 'Porion left', 1, True),
    ('or_R', 'Orbitale right', -1, False),
    ('or_L', 'Orbitale left', 1, False),
    ('co_R', 'Condylion right', -1, False),
    ('co_L', 'Condylion left', 1, False),
    ('zm_R', 'Zygomaxillare right', -1, False),
    ('zm_L', 'Zygomaxillare left', 1, False),
):
    _marker = _existing(_code)
    _row = BY_ID[_marker] if _marker else None
    BONE_REFERENCE_EXTENSIONS[_code] = dict(
        name=_name, side=_side, definition_text=_row.definition if _row else None,
        definition_source=(_row.definition_source if _row else None),
        definition_status='needs_expert_review', existing_marker=_marker,
        # True means the catalogue identifies an EXISTING potential skin marker;
        # it does not certify its vertex, direction or tissue-table applicability.
        skin_correspondent=_marker is not None, reference_frame_only=_frame_only,
        fit_target=False, gnm_vertex=None, tissue_depth_mm=None, sd_mm=None,
        mapping_status='reuse_existing_requires_review' if _marker is not None else 'not_configured',
        revision=REFERENCE_CATALOG_REVISION)


# A4.3: optional bone counterparts; reuse existing skin sites, never duplicate them.
FEATURE_REFERENCE_EXTENSIONS = {}
for _code, _name, _side in (
    ('pr', 'Prosthion (bone)', 0),
    ('pg', 'Pogonion (bone)', 0),
    ('go_R', 'Gonion right', -1),
    ('go_L', 'Gonion left', 1),
):
    _marker = _existing(_code)
    _row = BY_ID[_marker]
    FEATURE_REFERENCE_EXTENSIONS[_code] = dict(
        name=_name, side=_side, definition_text=_row.definition,
        definition_source=_row.definition_source,
        definition_status='needs_expert_review', existing_marker=_marker,
        skin_correspondent=True, reference_frame_only=False, fit_target=False,
        gnm_vertex=None, tissue_depth_mm=None, sd_mm=None,
        mapping_status='reuse_existing_requires_review', revision='feature-bone-references-v1')
# Orbital bone references used by the eyeball construction (Guyomarc'h et al. 2012).
ORBIT_REFERENCE_EXTENSIONS = {}
for _code, _name, _side, _text, _source in (
    ('sk_R', 'Supraconchion right', -1, 'The highest point on the orbital rim',
     "Guyomarc'h et al. 2012, J Forensic Sci 57(5):1271-1275, Table 1 (after Br\u00e4uer 1988)"),
    ('sk_L', 'Supraconchion left', 1, 'The highest point on the orbital rim',
     "Guyomarc'h et al. 2012, J Forensic Sci 57(5):1271-1275, Table 1 (after Br\u00e4uer 1988)"),
    ('dlom_R', 'Deepest lateral orbital margin right', -1, 'The deepest point on the lateral orbital rim',
     "Guyomarc'h et al. 2012, J Forensic Sci 57(5):1271-1275, Table 1 (after Stephan & Davidson 2008)"),
    ('dlom_L', 'Deepest lateral orbital margin left', 1, 'The deepest point on the lateral orbital rim',
     "Guyomarc'h et al. 2012, J Forensic Sci 57(5):1271-1275, Table 1 (after Stephan & Davidson 2008)"),
):
    ORBIT_REFERENCE_EXTENSIONS[_code] = dict(
        name=_name, side=_side, definition_text=_text, definition_source=_source,
        definition_status='needs_expert_review', existing_marker=None,
        skin_correspondent=False, reference_frame_only=False, fit_target=False,
        gnm_vertex=None, tissue_depth_mm=None, sd_mm=None,
        mapping_status='not_configured', revision='orbit-bone-references-v1')
REFERENCE_EXTENSIONS = {**BONE_REFERENCE_EXTENSIONS, **FEATURE_REFERENCE_EXTENSIONS, **ORBIT_REFERENCE_EXTENSIONS}
