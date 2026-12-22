# -*- coding: utf-8 -*-
"""Verificari de consistenta a plasarii markerilor (Etapa 0).

Ruleaza INAINTE de orice fit, ca sa prinda erorile tipice de plasare
(ex. Dacryon la centrul orbitei, Pogonion confundat cu Gnathion).
"""

import math
from statistics import median

import numpy as np

from .catalog import canonical_label
from .landmarks import CONSISTENCY_PAIRS, MANDIBULAR_LANDMARKS, PLACEMENT_HINTS, side_of

# The consistency pairs that join the cranium to the mandible: an open mandible lengthens them.
JAW_PAIRS = tuple((a, b) for a, b in CONSISTENCY_PAIRS
                  if (a in MANDIBULAR_LANDMARKS) != (b in MANDIBULAR_LANDMARKS))
# Distances between the catalog GNM v3 skin vertices of every consistency pair, on the mean face, in mm.
# Frozen because the marker checks run before the GNM head is loaded; tests/test_jaw_check.py recomputes
# them from the official asset.
REFERENCE_DISTANCES_MM = {
    ('Gonion_Right', 'Gonion_Left'): 129.33, ('Ectoconchion_Right', 'Ectoconchion_Left'): 87.66,
    ('Dacryon_Right', 'Dacryon_Left'): 36.76, ('MidSupraorbital_Right', 'MidSupraorbital_Left'): 41.85,
    ('Infraorbitale_Right', 'Infraorbitale_Left'): 51.38, ('Zygion_Right', 'Zygion_Left'): 135.4,
    ('Alare_Right', 'Alare_Left'): 33.6, ('Eurion_Right', 'Eurion_Left'): 155.56,
    ('PiriformAperture_Right', 'PiriformAperture_Left'): 24.93,
    ('FrontalEminence_Right', 'FrontalEminence_Left'): 60.71, ('Orbitale_Right', 'Orbitale_Left'): 61.6,
    ('InferiorMalar_Right', 'InferiorMalar_Left'): 60.38, ('LateralOrbit_Right', 'LateralOrbit_Left'): 101.66,
    ('Supraglenoid_Right', 'Supraglenoid_Left'): 148.2, ('Ectomolare_Right', 'Ectomolare_Left'): 101.12,
    ('Midmasseter_Right', 'Midmasseter_Left'): 132.66, ('SubM2_Right', 'SubM2_Left'): 98.01,
    ('Asterion_Right', 'Asterion_Left'): 125.75, ('Auriculare_Right', 'Auriculare_Left'): 146.82,
    ('Coronale_Right', 'Coronale_Left'): 139.45,
    ('FrontomalareAnterior_Right', 'FrontomalareAnterior_Left'): 103.71,
    ('FrontomalareOrbitale_Right', 'FrontomalareOrbitale_Left'): 98.84,
    ('FrontomalareTemporale_Right', 'FrontomalareTemporale_Left'): 115.14,
    ('Frontotemporale_Right', 'Frontotemporale_Left'): 101.28,
    ('Mastoidale_Right', 'Mastoidale_Left'): 127.29, ('Maxillofrontale_Right', 'Maxillofrontale_Left'): 25.68,
    ('Porion_Right', 'Porion_Left'): 140.58, ('Zygomaxillare_Right', 'Zygomaxillare_Left'): 83.61,
    ('Zygoorbitale_Right', 'Zygoorbitale_Left'): 55.97, ('Nasion', 'Rhinion'): 29.31,
    ('Rhinion', 'Nasospinale'): 27.82, ('Nasospinale', 'Prosthion'): 14.48, ('Prosthion', 'Pogonion'): 35.86,
    ('Pogonion', 'Gnathion'): 12.64, ('Nasion', 'Pogonion'): 101.52,
    ('Dacryon_Right', 'Infraorbitale_Right'): 39.24, ('Dacryon_Left', 'Infraorbitale_Left'): 39.1,
    ('Nasion', 'Menton'): 120.97, ('Pogonion', 'Menton'): 25.94, ('Prosthion', 'Infradentale'): 13.21,
}
_JAW_TOLERANCE = .20
_JAW_MINIMUM_PAIRS = 2          # one long pair is common on closed mouths; two are not
_JAW_MINIMUM_REFERENCE = 4      # pairs that do not cross the jaw, needed for the scale of the case
JAW_OPEN = ('The mandible seems open: the distances below, between cranium and mandible, are much longer than on '
            'the GNM reference. Check the mandible articulation at the Skull step. If the mandible is fused to the '
            'cranium in the mesh, separate it first. If the occlusion is correct, check the placement of these '
            'markers.')


def open_jaw_pairs(targets):
    """The cranium-mandible pairs that read as an open mandible, or [].

    ``targets``: skin target (mm) by marker label. Each pair distance is divided by its reference and by
    the median ratio of the case, as in check_landmark_consistency. The catalog vertices are always the
    reference, whatever vertex the case maps a marker to, so the verdict needs no GNM head.
    """
    points = {canonical_label(label): xyz for label, xyz in targets.items()}
    ratio = {(a, b): math.dist(points[a], points[b]) / REFERENCE_DISTANCES_MM[a, b]
             for a, b in CONSISTENCY_PAIRS if a in points and b in points}
    if sum(pair not in JAW_PAIRS for pair in ratio) < _JAW_MINIMUM_REFERENCE:
        return []
    limit = (1. + _JAW_TOLERANCE) * median(ratio.values())
    long = [pair for pair in JAW_PAIRS if ratio.get(pair, 0.) > limit]
    return long if len(long) >= _JAW_MINIMUM_PAIRS else []


def pairs_text(pairs):
    """'Prosthion–Pogonion · Prosthion–Infradentale'"""
    return ' · '.join(f'{a}–{b}' for a, b in pairs)


def check_side_swap(targets, rot, trans, scale):
    """Detecteaza markeri Right/Left inversati.

    Dupa aliniere, in spatiul modelului GNM (+X = stanga subiectului),
    un marker '_Right' trebuie sa aiba x < 0 si unul '_Left' x > 0.
    """
    swapped = []
    for label, _, xyz, _ in targets:
        side = side_of(label)
        if side == 0:
            continue
        p_model = (xyz - trans) @ (scale * rot) / (scale ** 2)
        if side == -1 and p_model[0] > 5.0:
            swapped.append(label)
        elif side == 1 and p_model[0] < -5.0:
            swapped.append(label)
    return swapped


def check_landmark_consistency(targets, mu, label_to_vertex, tol=0.20):
    """Detecteaza markerii plasati gresit din geometria landmarkurilor insesi.

    Pentru fiecare pereche din CONSISTENCY_PAIRS se compara distanta din CSV
    cu cea din template-ul GNM. Scara CSV/template se estimeaza robust ca
    MEDIANA rapoartelor (markerii corecti domina), apoi perechile al caror
    raport normalizat deviaza cu mai mult de ``tol`` sunt suspecte. Metoda
    e independenta de aliniere/rotatie si prinde erorile tipice de plasare
    (ex. Dacryon la centrul orbitei -> distanta Right-Left de 2x prea mare).

    Returneaza (rows, suspect) unde rows = lista de (a, b, d_csv,
    d_gnm_scalat, deviatie, este_suspect) pentru raport, iar suspect =
    multimea etichetelor implicate in cel putin o pereche suspecta.
    """
    pos = {label: xyz for label, _, xyz, _ in targets}
    pairs = [(a, b) for a, b in CONSISTENCY_PAIRS if a in pos and b in pos]
    if len(pairs) < 4:
        return [], set()
    d_csv = np.array([np.linalg.norm(pos[a] - pos[b]) for a, b in pairs])
    d_gnm = np.array([np.linalg.norm(mu[label_to_vertex[a]]
                                     - mu[label_to_vertex[b]])
                      for a, b in pairs])
    ratios = d_csv / np.maximum(d_gnm, 1e-9)
    scale_est = float(np.median(ratios))
    rows, suspect = [], set()
    for (a, b), dc, dg in zip(pairs, d_csv, d_gnm * scale_est):
        dev = dc / max(dg, 1e-9) - 1.0
        flag = abs(dev) > tol
        if flag:
            suspect.add(a)
            suspect.add(b)
        rows.append((a, b, float(dc), float(dg), float(dev), flag))
    return rows, suspect


def placement_warnings(rows, suspect, jaw_pairs):
    """The report warnings of check_landmark_consistency, given the verdict of open_jaw_pairs.

    An open mandible is named once. It explains a marker only when every suspect pair of that marker is a
    cranium-mandible pair that is too long; all other suspects keep the placement warning.
    """
    warnings = [f'{JAW_OPEN} {pairs_text(jaw_pairs)}'] if jaw_pairs else []
    elsewhere = {label for a, b, _, _, deviation, flag in rows
                 if flag and not (jaw_pairs and (a, b) in JAW_PAIRS and deviation > 0) for label in (a, b)}
    for label in sorted(set(suspect) & elsewhere):
        hint = PLACEMENT_HINTS.get(label)
        warnings.append(f'Marker suspected of misplacement: {label}' + (f'. Correct position: {hint}' if hint else '')
                        + ' (check in Blender; you can use --exclude or --exclude-outliers)')
    return warnings
