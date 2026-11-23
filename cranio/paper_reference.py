"""Citation and caveats for Table 2, Rangel-de Lazaro et al. (2026), pp. 29-31.

Site definitions now live in the unified catalog (cranio/catalog.py). The paper's
tissue depths are no longer bundled defaults: they appear only when entered by the user.
They are the paper's normal-female Southwestern Native American reference,
attributed there to unpublished Rhine (1983) data via Taylor (2001), not universal
defaults, a Caribbean dataset, or GNM vertex correspondences.
"""

from .catalog import LEGACY_TABLE2_SOURCE

DOI = '10.4995/var.2024.24796'
REFERENCE_ID = 'var2026_table2'
CITATION = 'Rangel-de Lazaro et al. 2026, Table 2 p.30; DOI:10.4995/var.2024.24796'
APPLICABILITY = "Case-study reference: review population, individual variation and measurement direction."

CAVEATS = {
    "Midphiltrum": "Table 2 defines a soft-tissue site. Its projection onto bone and the target direction require operator review; do not click soft tissue and add depth again.",
    "Menton": "An inferior point/direction, not a forward chin target. Do not substitute the legacy Gnathion marker.",
    "Orbitale_Right": "The paper's orbital-rim site differs from the inherited Infraorbitale foramen marker.",
    "Orbitale_Left": "The paper's orbital-rim site differs from the inherited Infraorbitale foramen marker.",
}


def reference_metadata():
    return {"id": REFERENCE_ID, "doi": DOI, "table": 2, "printed_page": 30,
            "pdf_page": 5, "types": 21, "positions": 32,
            "population": "Southwestern Native American reference used in a Cuban case study",
            "sex_category": "female", "body_build_category": "normal",
            "original_data": "Rhine 1983, unpublished; cited via Taylor 2001",
            "applicability": APPLICABILITY, "gnm_correspondences_in_paper": False}
