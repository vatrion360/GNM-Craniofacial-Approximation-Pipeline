# Catalog unic de markeri — plan de implementare

> **Pentru agenți:** SUB-SKILL OBLIGATORIU: folosește superpowers:subagent-driven-development (recomandat) sau superpowers:executing-plans ca să implementezi planul task cu task. Pașii folosesc căsuțe (`- [ ]`) pentru urmărire.

**Scop:** un singur catalog de date (`cranio/data/landmarks.json`, 80 de markeri + Condylion) cu denumiri științifice `_Left`/`_Right`, fără adâncimi predefinite, din care derivă toate modulele.

**Arhitectură:**
- Un modul nou, `cranio/catalog.py`, încarcă și validează catalogul și rezolvă etichetele vechi prin aliasuri (`canonical_label`).
- Modulele existente (`landmarks.py`, `gnm_backend.py`, `craniometry.py`, `io_csv.py`, `workflow.py`, add-onul) își păstrează numele publice, dar le calculează din catalog.
- Fluxul ghidat tratează catalogul ca meniu: se verifică doar markerii folosiți.
- Scenele vechi se migrează la deschidere, fără pierderi de valori și fără a invalida revizuiri.

**Tehnologii:** Python 3.12, NumPy, pytest, Blender 5.0 (verificări headless), git.

**Specificația:** [docs/superpowers/specs/2026-11-23-unified-landmark-catalog-design.md](../specs/2026-11-23-unified-landmark-catalog-design.md). Anexele ei sunt în același folder: `2026-11-23-author-landmark-table.tsv`, `2026-11-23-select_landmark_candidates.py`, `2026-11-23-landmark-candidates.json`. Cine execută citește și specificația, și planul.

## Constrângeri globale

- Fără dependențe noi la rulare (doar NumPy/SciPy, ca azi).
- ID-uri: PascalCase + `_Right` / `_Left`; punctele mediane fără sufix. Dreapta = x negativ în GNM.
- Formatul CSV v3 rămâne: aceleași coloane, iar cititorul acceptă etichetele vechi prin alias. Exportul scrie doar ID-uri noi.
- CSV v1/v2 (`gnm_landmark_index`) rămân decodabile. `LANDMARKS_V11` / `LANDMARKS_V12` rămân înghețate în `gnm_backend.py`.
- Condylion își păstrează codul de craniometrie `co_R`/`co_L`. Coronale are `abbr = "co"` și **nu** are `craniometry_code` (nu e punct la pasul 2).
- Craniometria (pasul 2) rămâne funcțional identică. `POINTS`/`ALL_POINTS` (nume și indicii) nu se schimbă. Din catalog vin doar `BONE_EQUIVALENTS` și `existing_marker`.
- Nicio adâncime nu apare fără să fi fost introdusă de utilizator. Nicio valoare existentă nu se șterge.
- Redenumirea singură nu invalidează nicio revizuire (corespondență, diagnostic, acceptare, al doilea evaluator).
- `python -m pytest -q` e verde la finalul fiecărui task.
- `scripts/run_baseline.py ... --compare baseline/5.0.0rc10` dă rezultate numerice identice.
- Șirul sursei Table 2, recunoscut ca adâncime veche automată, se îngheață literal:
  `Rangel-de Lazaro et al. 2026, Table 2 p.30; DOI:10.4995/var.2024.24796; normal female; Southwestern Native American; Rhine 1983 via Taylor 2001`
- Decalajele dense se mută **neschimbate**: `brow_median 5.0`, `punte_nazala 3.0`, `zigomatic 8.5`, `infraorbital 7.0`, `barbie 10.0`, `scalp 5.0` (mm).
- Comenzile de mai jos sunt pentru PowerShell, rulate din `v21`. `$py` = `.\.venv\Scripts\python.exe`, iar `$blender` = `"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"`.
- Între Task 2 și Task 8b, add-onul Blender nu e funcțional, pentru că folosește nume eliminate. Verificările Blender se rulează doar din Task 8a încolo.

## Unde se pot strica lucrurile (Review Focus)

Fiecare punct de mai jos are un test în task-ul indicat.

1. **Aceeași poziție de două ori într-un CSV**, sub eticheta veche și sub cea nouă (`Orbita_Dr_Ext` și `Ectoconchion_Right`). Trebuie respinsă ca duplicat, nu combinată în tăcere. → Task 5
2. **Etichete necunoscute catalogului** (markeri proprii cazului, de exemplu `case:custom`). Trec neschimbate prin `canonical_label` și funcționează în CSV. → Task 1 și Task 5
3. **Adâncime introdusă = 0,0 mm.** Contează ca introdusă, adică distinctă de „neintrodusă”. → Task 6
4. **Scenă veche cu `tissue_table` salvat pe o valoare eliminată** (`legacy_hardcoded`, `var2026_table2`). Se deschide cu `NONE`, fără eroare. → Task 8b
5. **Marker vechi cu `tissue_source` gol și fără `wf_depth`.** Este „neintrodus”, nu „vechi automat”, și nu produce eroare la migrare. → Task 8b

---

### Task 0: Mediu de test și punct de revenire

**Fișiere:**
- Modificat: `.gitignore` (adaugă `GNM-main/` și `graphify-out/cache/`)
- Creat: `.venv/` (ignorat de git)

- [ ] **Pasul 1: Creează mediul și instalează dependențele**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements-tested-py312.txt
.\.venv\Scripts\python.exe -m pip install "pytest>=8,<10" "build>=1.2,<2" "ruff>=0.9,<1" "rtree>=1,<2" "shapely>=2,<3"
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
```

- [ ] **Pasul 2: Rulează suita de bază**

Rulează: `$py -m pytest -q`
Rezultat așteptat: `1680 passed, 3 skipped` (ca în `v21-tests.log`).

- [ ] **Pasul 3: Rulează regresia de bază**

Rulează: `$py scripts/run_baseline.py --suite examples/regression/suite.json --model models/gnm_head.npz --compare baseline/5.0.0rc10`
Rezultat așteptat: fără diferențe (cod de ieșire 0).

- [ ] **Pasul 4: Inițializează git și salvează starea de pornire**

```powershell
git init
git add -A
git commit -m "chore: baseline v21 before unified landmark catalog"
```

---

### Task 1: Catalogul de date și încărcătorul lui

**Fișiere:**
- Creat: `cranio/catalog.py`
- Creat: `cranio/data/landmarks.json`
- Test: `tests/test_catalog.py`

**Interfețe**

*Folosește:* nimic nou. Catalogul se generează **o singură dată**, dintr-un script temporar, necomis, care citește:
- constantele actuale: `landmarks.LANDMARK_ORDER`, `CONFIDENCE_WEIGHTS`, `PLACEMENT_HINTS`, `MANDIBULAR_LANDMARKS`, `paper_reference.PAPER_DEFINITIONS`, `gnm_backend.LABEL_TO_VERTEX`;
- Anexa A din spec;
- `2026-11-23-author-landmark-table.tsv`;
- `2026-11-23-landmark-candidates.json`.

*Produce:*
- `@dataclass(frozen=True) class Landmark` cu câmpurile:
  - `id: str`, `name: str` (ID-ul fără sufixul de latură, de exemplu `FrontomalareAnterior`, `MidSupraorbital`), `abbr: str`;
  - `side: str` (`"right"` | `"left"` | `"midline"`);
  - `mirror: str | None`;
  - `type: str | None` (`"I"` | `"II"` | `"III"` | `None`);
  - `role: str` (`"marker"` | `"bone_reference"`);
  - `definition: str | None`, `definition_source: str | None`;
  - `gnm_vertex: int | None`;
  - `vertex_status: str` (`"inherited_needs_review"` | `"candidate_needs_review"` | `"not_applicable"`);
  - `vertex_rule: str`;
  - `weight: float | None`;
  - `mandibular: bool`;
  - `placement_hint: str | None`;
  - `aliases: tuple[str, ...]`;
  - `craniometry_code: str | None`;
  - `bone_equivalent: bool`.
- `load_catalog(path: Path = CATALOG_PATH) -> tuple[Landmark, ...]` — ridică `ValueError` la orice încălcare de validare.
- Constante de modul: `REVISION: str` (`"landmark-catalog-v1"`), `CATALOG`, `MARKERS` (doar `role == "marker"`, în ordinea canonică), `BY_ID: dict[str, Landmark]`.
- `canonical_label(name: str) -> str`: întoarce ID-ul pentru un ID sau un alias. Orice altceva întoarce neschimbat.
- `canonicalize_keys(mapping: dict) -> dict`: recodifică cheile cu `canonical_label`. Ridică `ValueError` dacă două chei ajung la același ID.
- `LEGACY_TABLE2_SOURCE: str` (literalul din Constrângeri) și `LEGACY_AUTO_DEPTH_SOURCES: frozenset[str]` = `{"legacy-unvalidated", LEGACY_TABLE2_SOURCE}`.

**Conținutul catalogului**

Format: `{"revision": "landmark-catalog-v1", "landmarks": [ ... ]}`, 81 de rânduri.
- **Ordinea:**
  1. cei 48 existenți, în ordinea actuală din `LANDMARK_ORDER`, redenumiți conform Anexei A;
  2. cei 32 noi, în ordinea Anexei A;
  3. `Condylion_Right` și `Condylion_Left` (rol `bone_reference`, fără vârf, fără pondere).
- **`weight`:** valoarea existentă din `CONFIDENCE_WEIGHTS` pentru cei 48; `0.5` pentru cei 32 noi.
- **`definition`:**
  - pentru cele 38 de tipuri din tabelul autorului: textul din TSV, neschimbat, cu `definition_source = "author landmark table"`;
  - pentru restul: textul din `PAPER_DEFINITIONS`, cu sursa `paper_reference.CITATION`, sau din `PLACEMENT_HINTS`, cu sursa `"inherited placement hint"`;
  - altfel `null`.
- **`type`:** din TSV, numai pentru tipurile din tabel.
- **`vertex_rule`:** pentru cei 32 noi, regula din Anexa B; pentru cei 48, `"inherited gnm-v3-candidates-15"`.
- **`craniometry_code`**, exact aceste 38 de coduri:
  - `n, g, ba, b, l, o, op, ns`;
  - `ec_R/L, d_R/L, eu_R/L, zy_R/L, al_R/L, fmt_R/L, ft_R/L`;
  - `ss, sm, id, me, po_R/L, or_R/L, co_R/L` (Condylion), `zm_R/L`;
  - `pr, pg, go_R/L`.
- **`bone_equivalent = true`**, exact pe aceste 18 coduri: `n, g, ns, d_R, d_L, eu_R, eu_L, zy_R, zy_L, sm, id, me, or_R, or_L, pr, pg, go_R, go_L`.

- [ ] **Pasul 1: Scrie testele care pică**

```python
from cranio import catalog as C

def test_catalog_has_80_markers_and_condylion():
    assert len(C.MARKERS) == 80
    assert C.BY_ID['Condylion_Right'].role == 'bone_reference' and C.BY_ID['Condylion_Right'].gnm_vertex is None

def test_annex_a_vertices():
    v = {lm.id: lm.gnm_vertex for lm in C.MARKERS}
    assert (v['Ectoconchion_Right'], v['Pogonion'], v['Basion'], v['Coronale_Left'],
            v['Frontotemporale_Right'], v['Subspinale'], v['Porion_Left']) == (7426, 12261, 12432, 3677, 8400, 12283, 5026)
    assert len(set(v.values())) == 80

def test_aliases_resolve():
    assert [C.canonical_label(x) for x in ('Orbita_Dr_Ext', 'Suborbitale_St', 'Vertex_VarfCap', 'SupraM2_Dr',
            'Piriform_St', 'Infradentale_BuzaInf', 'Supraorbitale_Dr', 'Nasion', 'case:custom')] == [
            'Ectoconchion_Right', 'Orbitale_Left', 'Vertex', 'Ectomolare_Right', 'PiriformAperture_Left',
            'Infradentale', 'MidSupraorbital_Right', 'Nasion', 'case:custom']

def test_canonicalize_keys_rejects_old_and_new_together():
    with pytest.raises(ValueError):
        C.canonicalize_keys({'Orbita_Dr_Ext': 1, 'Ectoconchion_Right': 2})

def test_mirror_and_sides():
    for lm in C.CATALOG:
        if lm.side == 'midline':
            assert lm.mirror is None
        else:
            other = C.BY_ID[lm.mirror]
            assert other.mirror == lm.id and {lm.side, other.side} == {'right', 'left'}

def test_craniometry_codes_and_equivalents():
    codes = {lm.craniometry_code for lm in C.CATALOG if lm.craniometry_code}
    assert len(codes) == 38 and 'co_R' in codes and C.BY_ID['Coronale_Right'].craniometry_code is None
    assert {lm.craniometry_code for lm in C.CATALOG if lm.bone_equivalent} == {
        'n','g','ns','d_R','d_L','eu_R','eu_L','zy_R','zy_L','sm','id','me','or_R','or_L','pr','pg','go_R','go_L'}

def test_author_table_definitions_verbatim():  # citește TSV-ul din docs/superpowers/specs
    ...  # pentru fiecare rând TSV: definiția rândului de catalog cu același `name` == textul TSV.
         # Potrivirea numelui: fără spații și cratime, plus corecturile Lamda→Lambda și Ophistion→Opisthion.

def test_load_rejects_duplicate_id_and_asymmetric_mirror(tmp_path): ...

@pytest.mark.skipif(not MODEL.exists(), reason='GNM model not available')
def test_model_mirror_pairs():  # mirror_indices[dreapta] == stânga; mediani: mirror_indices[v] == v
    ...
```

- [ ] **Pasul 2:** `$py -m pytest tests/test_catalog.py -q` → PICĂ (`ModuleNotFoundError: cranio.catalog`)
- [ ] **Pasul 3:** generează `landmarks.json` cu scriptul temporar și implementează `cranio/catalog.py` (încărcare unică la import, validarea de mai sus).
- [ ] **Pasul 4:** `$py -m pytest tests/test_catalog.py -q` → TRECE; apoi `$py -m pytest -q` → verde
- [ ] **Pasul 5:** `git add cranio/catalog.py cranio/data/landmarks.json tests/test_catalog.py; git commit -m "feat: unified landmark catalog (80 markers) with alias resolution"`

---

### Task 2: `landmarks.py` și `paper_reference.py` derivate din catalog

**Fișiere:**
- Modificat: `cranio/landmarks.py`, `cranio/paper_reference.py`
- Creat: `cranio/data/dense_regions.json`
- Modificați consumatorii non-Blender găsiți cu `grep LANDMARK_INFO|PAPER_|TISSUE_SOURCE|marker_labels|initial_tissue_source|default_tissue_records|LEGACY_LANDMARK_ORDER|ADDED_LANDMARKS` în `cranio/` (fără `blender_*`), `gnm_reconstruct.py` și `tests/`.
- Test: `tests/test_landmarks_catalog.py`

**Interfețe**

*Folosește:* `catalog.MARKERS`, `catalog.BY_ID`, `catalog.canonical_label` (Task 1).

*Produce, în `landmarks.py` (același nume public, valori derivate):*
- `LANDMARK_ORDER: list[str]` (80 de ID-uri);
- `side_of(label) -> int`: −1 pentru `_Right`, +1 pentru `_Left`, 0 altfel, după `canonical_label`;
- `pair_label(label) -> str | None` din `mirror`;
- `bilateral_pairs() -> list[tuple[str, str]]`;
- `CONFIDENCE_WEIGHTS`, `DEFAULT_CONFIDENCE = 0.7`;
- `PLACEMENT_HINTS` (din `placement_hint`);
- `MANDIBULAR_LANDMARKS`;
- `CONSISTENCY_PAIRS`;
- `REGION_OFFSETS_MM`, `SCALP_OFFSET_MM` (din `dense_regions.json`);
- `BONE_REFERENCE_EXTENSIONS`, `FEATURE_REFERENCE_EXTENSIONS`, `REFERENCE_EXTENSIONS`, cu aceeași formă de dicționar ca azi, dar:
  - `existing_marker` = ID-ul rândului de catalog cu același `craniometry_code` și `bone_equivalent`, altfel `None`;
  - `definition_text` vine din catalog.
- `PROTECTED_GROUPS` și `NOSE_BRIDGE_*` rămân neschimbate.

*Produce, în `paper_reference.py`:*
- `DOI`, `CITATION`, `REFERENCE_ID` (literali);
- `LEGACY_TABLE2_SOURCE = catalog.LEGACY_TABLE2_SOURCE` (definit o singură dată, în Task 1);
- `CAVEATS` cu cheile redenumite;
- `reference_metadata()` neschimbat.

*Eliminate:* `LANDMARK_INFO`, `LEGACY_LANDMARK_ORDER`, `ADDED_LANDMARKS`, `marker_labels`, `initial_tissue_source`, `default_tissue_records`, `_LEGACY_TABLE`, `PAPER_LABELS`, `PAPER_DEPTHS`, `PAPER_DEFINITIONS`, `PAPER_ROWS`, `TABLE2`, `TISSUE_SOURCE`, `_PAPER_TABLE`.

**`CONSISTENCY_PAIRS`:**
- toate perechile `bilateral_pairs()`;
- apoi, în această ordine: `('Nasion','Rhinion')`, `('Rhinion','Nasospinale')`, `('Nasospinale','Prosthion')`, `('Prosthion','Pogonion')`, `('Pogonion','Gnathion')`, `('Nasion','Pogonion')`, `('Dacryon_Right','Infraorbitale_Right')`, `('Dacryon_Left','Infraorbitale_Left')`, `('Nasion','Menton')`, `('Pogonion','Menton')`, `('Prosthion','Infradentale')`.

**Consumatori:**
- un test de membru (`x in LANDMARK_INFO`) devine `x in LANDMARK_ORDER`;
- citirea laturii devine `side_of`;
- orice adâncime implicită dispare (valoarea devine `None` sau absentă);
- referințele scrise de mână la etichete vechi în cod (de exemplu `Piriform_Dr` în `pipeline.py`, perechile din `checks.py`) trec pe ID-uri noi.

- [ ] **Pasul 1: Scrie testele care pică**

```python
from cranio import landmarks as L

def test_order_and_sides():
    assert len(L.LANDMARK_ORDER) == 80 and L.LANDMARK_ORDER[:5] == ['Nasion', 'Rhinion', 'Glabella', 'Pogonion', 'Gnathion']
    assert (L.side_of('Gonion_Right'), L.side_of('Gonion_Left'), L.side_of('Orbita_Dr_Ext'), L.side_of('Basion')) == (-1, 1, -1, 0)
    assert L.pair_label('Zygoorbitale_Right') == 'Zygoorbitale_Left'

def test_no_default_depths():
    assert not hasattr(L, 'LANDMARK_INFO') and not hasattr(L, 'marker_labels')

def test_weights():
    assert L.CONFIDENCE_WEIGHTS['MidSupraorbital_Right'] == 0.5 and L.CONFIDENCE_WEIGHTS['Nasion'] == 1.0
    assert L.CONFIDENCE_WEIGHTS['Asterion_Left'] == 0.5

def test_dense_offsets_unchanged():
    assert L.REGION_OFFSETS_MM == {'brow_median': 5.0, 'punte_nazala': 3.0, 'zigomatic': 8.5, 'infraorbital': 7.0, 'barbie': 10.0}
    assert L.SCALP_OFFSET_MM == 5.0

def test_extension_existing_markers_renamed():
    assert L.REFERENCE_EXTENSIONS['or_R']['existing_marker'] == 'Orbitale_Right'
    assert L.REFERENCE_EXTENSIONS['ss']['existing_marker'] is None and L.REFERENCE_EXTENSIONS['co_R']['name'] == 'Condylion right'

def test_legacy_table2_source_literal():
    from cranio import paper_reference as P
    assert P.LEGACY_TABLE2_SOURCE.startswith('Rangel-de Lazaro et al. 2026, Table 2 p.30; DOI:10.4995/var.2024.24796; normal female')
```

- [ ] **Pasul 2:** `$py -m pytest tests/test_landmarks_catalog.py -q` → PICĂ
- [ ] **Pasul 3:** implementează derivările, creează `dense_regions.json` și actualizează consumatorii și testele existente care folosesc numele eliminate sau etichete vechi: `test_check_policy`, `test_extended_references`, `test_guided_scenarios`, `test_landmark_atlas`, `test_manual_workflow`, `test_official_model`, `test_paper_protocol`, `test_provenance`, `test_review_export`.
- [ ] **Pasul 4:** `$py -m pytest -q` → verde
- [ ] **Pasul 5:** `git commit -am "refactor: derive landmark registry from catalog; remove default depths"` (cu `git add` pentru fișierele noi)

---

### Task 3: Corespondența GNM din catalog

**Fișiere:**
- Modificat: `cranio/backend/gnm_backend.py`
- Test: `tests/test_backend_catalog.py`

**Interfețe**

*Folosește:* `catalog.MARKERS`, `catalog.canonical_label`.

*Produce:*
- `LABEL_TO_VERTEX: dict[str, int]` = `{lm.id: lm.gnm_vertex for lm in MARKERS}`;
- `INDEX_TO_LABEL` construit din V11/V12 (codurile neschimbate), cu valorile trecute prin `canonical_label`;
- `MAPPING_REVISION = "gnm-v3-catalog-1"`.

*Eliminate:* `ADDED_VERTEX_CANDIDATES` și suprascrierea `LABEL_TO_VERTEX['Pogonion'] = 12261`.

- [ ] **Pasul 1: Testele**

```python
from cranio.backend import gnm_backend as B

def test_label_to_vertex_is_catalog():
    assert len(B.LABEL_TO_VERTEX) == 80 and B.LABEL_TO_VERTEX['Pogonion'] == 12261 and B.LABEL_TO_VERTEX['Bregma'] == 12395

def test_legacy_indices_decode_to_new_ids():
    e = B.encode_index
    assert B.INDEX_TO_LABEL[e(12296, True)] == 'Rhinion'
    assert B.INDEX_TO_LABEL[e(7426, True)] == 'Ectoconchion_Right'
    assert B.INDEX_TO_LABEL[e(10215, True)] == 'PiriformAperture_Right'
    assert B.INDEX_TO_LABEL[e(33, False)] == 'Nasospinale'
```

- [ ] **Pasul 2:** rulează → PICĂ
- [ ] **Pasul 3:** implementează și actualizează testele care fixau valorile vechi (`test_official_model.py`)
- [ ] **Pasul 4:** `$py -m pytest -q` → verde
- [ ] **Pasul 5:** commit `"refactor: GNM correspondences from catalog"`

---

### Task 4: Echivalențele de craniometrie din catalog

**Fișiere:**
- Modificat: `cranio/craniometry.py`, `cranio/blender_craniometry.py` (doar numele de markeri)
- Test: `tests/test_craniometry.py` (adaugă un test, actualizează etichetele)

**Interfețe**

*Folosește:* `catalog.CATALOG`.

*Produce:* `BONE_EQUIVALENTS: dict[str, str]` = `{lm.craniometry_code: lm.id for lm in CATALOG if lm.bone_equivalent}`. `POINTS`, `ALL_POINTS`, `PROTOCOL`, `REFERENCE` rămân neschimbate.

- [ ] **Pasul 1: Testul**

```python
def test_bone_equivalents_are_todays_set_renamed():
    from cranio.craniometry import BONE_EQUIVALENTS
    assert BONE_EQUIVALENTS == {'n': 'Nasion', 'g': 'Glabella', 'ns': 'Nasospinale',
        'd_R': 'Dacryon_Right', 'd_L': 'Dacryon_Left', 'eu_R': 'Eurion_Right', 'eu_L': 'Eurion_Left',
        'zy_R': 'Zygion_Right', 'zy_L': 'Zygion_Left', 'sm': 'Supramentale', 'id': 'Infradentale', 'me': 'Menton',
        'or_R': 'Orbitale_Right', 'or_L': 'Orbitale_Left', 'pr': 'Prosthion', 'pg': 'Pogonion',
        'go_R': 'Gonion_Right', 'go_L': 'Gonion_Left'}
```

- [ ] **Pasul 2:** → PICĂ
- [ ] **Pasul 3:** implementează și actualizează `test_craniometry.py` / `test_extended_references.py` pe ID-urile noi
- [ ] **Pasul 4:** `$py -m pytest -q` → verde
- [ ] **Pasul 5:** commit `"refactor: craniometry equivalences from catalog (behaviour unchanged)"`

---

### Task 5: Aliasuri la fiecare citire de fișier sau metadate

**Fișiere:**
- Modificat: `cranio/io_csv.py`, plus orice cititor de fișiere sau metadate care compară etichete cu catalogul. Minimum: `cranio/tissue.py` (cheile `landmarks` ale unui tabel al utilizatorului), `cranio/tissue_directions.py` (manifestul de direcții), `cranio/scenarios.py`.
- Test: `tests/test_label_aliases.py`

**Interfețe**

*Folosește:* `catalog.canonical_label`, `catalog.canonicalize_keys`.

*Produce:* niciun nume nou. Regula: o etichetă citită dintr-un fișier sau din metadatele cazului trece prin `canonical_label` înainte de a fi comparată cu catalogul.

**Ordinea în `read_marker_csv`:**
1. `validate_exchange(metadata, parsed, records)` rulează pe metadatele și rândurile **originale**, ca rezumatele (digest-urile) stocate să se potrivească.
2. Apoi `targets`, `records`, `bone_positions_mm`, `face_origins` și `face_origin_base_weights` se recodifică pe ID-uri noi.
3. Duplicatele se detectează **după** canonicalizare.

- [ ] **Pasul 1: Testele**

```python
def test_v3_old_labels_read_as_new_ids():
    targets, _, meta = read_marker_csv('examples/synthetic_markers.csv', INDEX_TO_LABEL, LABEL_TO_VERTEX)
    assert all(t.label in LANDMARK_ORDER for t in targets) and set(meta['marker_records']) <= set(LANDMARK_ORDER)

def test_same_marker_under_old_and_new_label_rejected(tmp_path):  # Review Focus 1
    # CSV v3 cu rândurile Orbita_Dr_Ext și Ectoconchion_Right, ambele placed=1
    with pytest.raises(ValueError, match='duplicate label'):
        read_marker_csv(path, {}, {})

def test_unknown_label_passes_through(tmp_path):  # Review Focus 2
    # rând v3 cu label 'case:custom', vertex 5000, placed=1
    targets, _, _ = read_marker_csv(path, {}, {})
    assert [t.label for t in targets] == ['case:custom']

def test_workflow_metadata_with_old_labels_still_validates(tmp_path):
    # starea „gata” din helperii lui tests/test_manual_workflow.py, cu etichetele redenumite la aliasuri vechi,
    # scrisă cu write_marker_csv_v3 și recitită: fără eroare; records cu chei pe ID-uri noi

def test_user_tissue_table_and_direction_manifest_with_old_keys(tmp_path): ...
```

- [ ] **Pasul 2:** → PICĂ
- [ ] **Pasul 3:** implementează
- [ ] **Pasul 4:** `$py -m pytest -q` → verde. Regresia (`run_baseline ... --compare`) → identică.
- [ ] **Pasul 5:** commit `"feat: resolve legacy marker labels at every read boundary"`

---

### Task 6: Fluxul ghidat — catalogul e un meniu (A1)

**Fișiere:**
- Modificat: `cranio/workflow.py`
- Test: `tests/test_workflow_menu.py`, plus actualizarea lui `tests/test_manual_workflow.py`

**Interfețe**

*Produce, în `workflow.py`:*
- `depth_entered(row) -> bool` (`row.get('depth') is not None`);
- `is_used(row) -> bool` (`row.get('included', True) and row.get('placed') and depth_entered(row)`);
- un status nou întors de `marker_status`: `'Depth not entered'`.

*Eliminat:* importul `LANDMARK_ORDER` din `workflow.py`.

**Reguli** (tabelul din spec, secțiunea 5.4b):
- `donor_checks`, `marker_checks` și verificările de valori, cu excepția adâncimii, se aplică doar rândurilor folosite (`is_used`).
- Un rând plasat, inclus, dar fără adâncime produce o singură problemă: `Issue('Enter depth to use this marker', label, warning=True)` în `value_checks`.
- `review_checks` cere motivul excluderii doar pentru rândurile plasate, cu adâncime și excluse.
- Pragurile „≥4 plasate / ≥3 FULL” numără doar rândurile folosite.
- Mesajul `'Add the marker definitions'` dispare.
- `validate_exchange` compară plasarea cu CSV-ul după regula „un rând CSV cu `placed=1` există dacă și numai dacă markerul e plasat **și** are adâncime introdusă”. Asta înlocuiește condiția `row['placed'] != (record is not None)`. Un marker plasat fără adâncime apare în CSV cu `placed=0` (spec 5.4).

- [ ] **Pasul 1: Testele**

```python
def test_unplaced_catalog_rows_require_nothing(ready_state):   # ready_state: fixture din helperii existenți
    for label in LANDMARK_ORDER:
        ready_state['markers'].setdefault(label, unplaced_row())
    workflow.require_ready(ready_state)          # nu ridică

def test_placed_without_depth_is_warning_only(ready_state):
    ready_state['markers']['Bregma'] = placed_row(depth=None)
    issues = [i for g in workflow.evaluate(ready_state) for i in g if i.label == 'Bregma']
    assert issues and all(i.warning for i in issues)
    assert workflow.marker_status(ready_state['markers']['Bregma']) == 'Depth not entered'

def test_depth_zero_counts_as_entered(ready_state):   # Review Focus 3
    row = placed_row(depth=0.0)
    assert workflow.depth_entered(row) and workflow.is_used(row)

def test_excluded_with_depth_needs_reason(ready_state):
    ready_state['markers']['Inion'] = placed_row(depth=6.0, included=False, exclusion='')
    with pytest.raises(ValueError, match='Document exclusion'):
        workflow.require_ready(ready_state)

def test_minimum_counts_only_used_markers(ready_state): ...   # 4 folosite + 10 plasate fără adâncime: pragul vede 4
def test_exchange_accepts_placed_without_depth_as_unplaced_row(ready_state): ...
    # starea are 'Bregma' plasat cu depth=None; CSV-ul are rândul Bregma cu placed=0 → validate_exchange nu ridică
def test_old_48_label_state_still_ready(): ...                # starea „gata” cu etichete vechi: require_ready nu ridică
```

- [ ] **Pasul 2:** → PICĂ
- [ ] **Pasul 3:** implementează. Factorizează `ready_state`, `placed_row` și `unplaced_row` într-un `tests/conftest.py` comun, folosit și de `test_manual_workflow.py`.
- [ ] **Pasul 4:** `$py -m pytest -q` → verde
- [ ] **Pasul 5:** commit `"feat: guided workflow checks only used markers"`

---

### Task 7: Fără tabele tisulare livrate cu add-onul

**Fișiere:**
- Șterse: `cranio/data/tissue/legacy_hardcoded.json`, `cranio/data/tissue/var2026_table2.json`, `tools/verify_tissue_migration.py`, `tests/test_tissue_migration.py`
- Modificate: `cranio/tissue.py`, `cranio/pipeline.py`, `cranio/config.py`, `cranio/tissue_application.py`, `gnm_reconstruct.py` (textul de ajutor pentru `--tissue-table`)
- Teste: `tests/conftest.py`, cu fixture-ul nou `user_tissue_table(tmp_path) -> Path` (scrie un tabel JSON valid după `schema.json`, cu chei pe ID-uri noi); testele care foloseau ID-urile livrate trec pe acest fixture: `test_age_context`, `test_check_policy`, `test_consistency`, `test_depth_weighting`, `test_extended_references`, `test_landmark_atlas`, `test_local_correction`, `test_paper_protocol`, `test_provenance`, `test_tissue_selection`.

**Interfețe**

*Produce:* `tissue.table_path(source)`. Un ID simplu (fără separator de cale și fără `.json`) ridică:
`ValueError("Bundled tissue tables were removed; pass the path of your own table JSON")`.

Restul API-ului `tissue` rămâne neschimbat. Șirurile `provenance='legacy_hardcoded'` din `check_policy.py`, `consistency.py` și `local_correction.py` sunt etichete de proveniență, nu tabele: rămân.

- [ ] **Pasul 1: Testul**

```python
def test_bundled_table_ids_rejected():
    for name in ('legacy_hardcoded', 'var2026_table2'):
        with pytest.raises(ValueError, match='Bundled tissue tables were removed'):
            tissue.table_path(name)
```

- [ ] **Pasul 2:** → PICĂ
- [ ] **Pasul 3:** implementează, șterge fișierele și mută testele pe fixture
- [ ] **Pasul 4:** `$py -m pytest -q` → verde. Regresia → identică.
- [ ] **Pasul 5:** commit `"feat: remove bundled tissue tables; user-supplied tables only"`

---

### Task 8a: Add-onul — inițializare fără valori, fit doar cu adâncime introdusă

**Fișiere:**
- `addon_v13.py`, `cranio/blender_workflow.py`, `cranio/workflow_ui.py`, `cranio/workflow_ro.py`, `cranio/blender_tissue.py`, `cranio/blender_marker_depths.py`, `cranio/blender_atlas.py`, `cranio/blender_finalize.py`, `cranio/workflow_expert.py`
- Verificările din `tools/blender_*_checks.py` și `tools/blender_smoke.py` care folosesc etichete vechi sau tabele livrate
- Creat: `tools/blender_catalog_checks.py`

**Interfețe**

*Folosește:* `landmarks.LANDMARK_ORDER`, `side_of`, `catalog.BY_ID` (pentru `type`), `gnm_backend.LABEL_TO_VERTEX`.

*Produce, în `blender_workflow.py`:* `set_entered_depth(item, value: float) -> None`. Setează `wf_depth`, deci valoarea devine „introdusă”, și aplică ținta prin `apply_target`. Este singura cale de scriere a unei adâncimi în afară de editarea directă a `wf_depth`.

**Schimbări:**
1. **Seturile de markeri dispar.**
   - Se elimină `marker_set` (proprietatea, selectorul din `workflow_ui.py:106`, rândul din `workflow_ui.py:362`, ramura `PAPER_32` și câmpul `requested_marker_set` din exportul de metadate).
   - `GNM_OT_init_markers` adaugă toate ID-urile lipsă din `LANDMARK_ORDER`, neplasate, cu:
     - `gnm_index = _encode_index(LABEL_TO_VERTEX[id], True)`;
     - `side = side_of(id)`;
     - `tissue_depth_mm = 0.0`, `tissue_source = ''`, `wf_depth` nesetat;
     - `wf_kind` = tipul din catalog sau `'NONE'`.
2. **„Apply Table 2” dispare:** se elimină `GNM_OT_apply_paper_tissues` și butonul lui.
3. **Valori implicite ale markerului:** `GNMMarkerItem.tissue_depth_mm` are `default=0.0`, iar `tissue_source` are `default=''`.
4. **Fitul folosește doar adâncimi introduse:** `_included_fit_markers` cere în plus `item.is_property_set('wf_depth')`.
5. **O singură cale de scriere:** toate atribuirile `tissue_depth_mm = ...` (găsite cu grep), în afară de `apply_target`, trec prin `set_entered_depth`: ajustarea procentuală, aplicarea unui tabel al utilizatorului, importul CSV de valori.
6. **Selectorul de tabel tisular:** enumul `tissue_table` are numai `('NONE', ..., 0)` și `('FILE', ..., 3)`, cu numere explicite, ca valorile salvate să-și păstreze indicele.
7. **Fără `landmark_vertex_map.json` livrat:**
   - se elimină `ADDON_TO_JSON_KEY`, `_json_confidence` și culorile derivate din ele;
   - `_autodetect_paths` nu mai caută `landmark_vertex_map.json`;
   - mecanismul `json_path` rămâne pentru hărțile revizuite ale utilizatorului: `GNM_OT_export_landmark_json` scrie chei = ID-uri de catalog, iar `mapping.read_reviewed_map` trece cheile prin `canonical_label`.
8. **Etichete vechi scrise de mână** în modulele `blender_*` trec pe ID-uri noi.
9. **Export și reimport pentru markerii fără adâncime:**
   - în `_export_markers`, un marker plasat fără `wf_depth` se scrie cu `placed=0`, iar punctul lui osos merge în metadatele CSV, sub cheia nouă `"unused_bones_mm": {id: [x, y, z]}`;
   - operatorul care importă markeri dintr-un CSV v3 recreează plasarea osoasă din această cheie, fără țintă și fără adâncime.
   
   Cititorul Python nu se schimbă: cheia ajunge în `metadata` ca orice altă cheie.

- [ ] **Pasul 1: Scrie `tools/blender_catalog_checks.py`** (stilul celorlalte `tools/blender_*_checks.py`). Verifică:
  - după `bpy.ops.gnm.init_markers()`: `len(scene.gnm_markers) == 80`; pentru toate, `not item.is_property_set('wf_depth')`, `tissue_depth_mm == 0.0` și `tissue_source == ''`;
  - `not hasattr(scene.gnm_settings, 'marker_set')` și lipsa lui `gnm.apply_paper_tissues` din `bpy.ops.gnm`;
  - un marker plasat, fără adâncime, nu apare în `_included_fit_markers`; după `set_entered_depth(item, 0.0)`, apare (Review Focus 3, în Blender);
  - exportul unui caz cu un marker plasat fără adâncime, urmat de reimport într-o scenă nouă: markerul e plasat la aceleași coordonate osoase (toleranță 1e-6 mm), are `wf_depth` nesetat și nu apare în fit.
- [ ] **Pasul 2:** `& $blender --background --factory-startup --python-exit-code 1 --python tools/blender_catalog_checks.py` → PICĂ
- [ ] **Pasul 3:** implementează schimbările 1–8
- [ ] **Pasul 4:** verificarea nouă → TRECE. `tools/blender_smoke.py` și verificările Blender atinse → TREC. `$py -m pytest -q` → verde.
- [ ] **Pasul 5:** commit `"feat(blender): no default depths, single marker set, fit requires entered depth"`

---

### Task 8b: Add-onul — migrarea scenelor vechi și confirmarea adâncimilor vechi (B1)

**Fișiere:**
- Creat: `cranio/blender_catalog_migration.py`
- Modificate:
  - `addon_v13.py`: handlerul `load_post`, înregistrat și dezînregistrat ca `_gnm_live_on_load_post`;
  - `cranio/blender_workflow.py`;
  - `cranio/workflow_ui.py`: pasul 5 și indiciul de la L169;
  - `cranio/workflow_ro.py`.
- Test: `tools/blender_catalog_checks.py` (extins)

**Interfețe**

*Produce:*
- `migrate_scene(scene) -> dict`, cu cheile `renamed`, `auto_entered`, `legacy_unconfirmed`, `digests_rewritten`, `tissue_table_reset`. Este idempotentă: a doua rulare întoarce doar zerouri.
- `blender_workflow.legacy_depth(item) -> float | None`: întoarce `item.tissue_depth_mm` când markerul e plasat, `wf_depth` e nesetat și `tissue_source ∈ LEGACY_AUTO_DEPTH_SOURCES`; altfel `None`. **Nu** intră în starea fluxului (`snapshot`), ca rezumatul intrărilor să nu-și schimbe forma.
- Operatori:
  - `gnm.confirm_legacy_depth`: markerul selectat primește `set_entered_depth(item, item.tissue_depth_mm)`;
  - `gnm.confirm_all_legacy_depths`: același lucru pentru toți markerii cu valoare veche; eticheta butonului arată numărul lor.
- Statusul afișat `'Unconfirmed legacy depth'` (RO: „Adâncime veche neconfirmată”), cu culoare portocalie. Se calculează în `blender_workflow` peste `workflow.marker_status`.

**Algoritmul `migrate_scene`** (ordinea contează):
1. Dacă scena are flux ghidat, se calculează starea dinainte:
   - `pre = snapshot(scene)` și `diag = json.loads(w.diagnostic)` (dacă există);
   - `current = diag and diag['inputs'] == workflow.input_digest(pre)`;
   - `accepted_ok = w.accepted_report == workflow.digest(diag)`;
   - `reviewer_ok = w.reviewed_inputs == workflow.digest([w.reviewer, diag, w.acknowledgement])`.
2. **Redenumirea markerilor.** Pentru fiecare marker cu `canonical_label(label) != label`:
   - se reține `receipt_ok = item.mapping_receipt == correspondence_key(old, vertex, OFFICIAL_V3_SHA256)`;
   - `item.label = item.name = new`;
   - dacă `receipt_ok`, se recalculează chitanța cu eticheta nouă;
   - obiectele al căror nume conține eticheta veche (`GNM_OS_`, `GNM_PIELE_`, ghost, peg) se redenumesc.
3. **Redenumirea cheilor din scenă** care referă etichete: cel puțin `workflow.verified_vertices` și harta de vârfuri salvată a cazului (`_case_vertices`). Restul îl inventariază implementatorul cu grep, iar lista intră în mesajul de commit.
4. **Rescrierea rezumatelor.** Dacă `current`:
   - etichetele din `diag['findings']` trec prin `canonical_label`;
   - `diag['inputs'] = input_digest(snapshot(scene))`, iar `w.diagnostic` se rescrie;
   - dacă `accepted_ok`, se recalculează `w.accepted_report`;
   - dacă `reviewer_ok`, se recalculează `w.reviewed_inputs`;
   - `w.export_key` urmează aceeași regulă: se rescrie doar dacă era valid înainte.
5. **B1.** Pentru fiecare marker plasat cu `wf_depth` nesetat:
   - dacă `tissue_source.strip()` nu e gol și nu e în `LEGACY_AUTO_DEPTH_SOURCES`, primește `set_entered_depth(item, item.tissue_depth_mm)` (`auto_entered`);
   - dacă sursa e în `LEGACY_AUTO_DEPTH_SOURCES`, rămâne neconfirmat (`legacy_unconfirmed`);
   - sursă goală = neintrodus (Review Focus 5).
   
   Pasul 5 vine **după** rescrierea rezumatelor, ca un rezumat să rămână actual doar dacă singura schimbare a fost redenumirea.
6. **Selectorul de tabel tisular.** O valoare `tissue_table` invalidă (fostele indice 1 și 2) devine `'NONE'` (`tissue_table_reset`, Review Focus 4).

**Pasul 5 din UI:** indiciul „Existing depth: X mm” devine „Valoare veche, neconfirmată: X mm” cu butonul **Confirmă**. Lista arată **Confirmă toate valorile vechi (N)** când N > 0.

- [ ] **Pasul 1: Extinde `tools/blender_catalog_checks.py`** cu o scenă veche simulată, construită în aceeași rulare:
  - **Markeri:**
    - `Orbita_Dr_Ext` plasat, cu chitanța calculată pe eticheta veche, `wf_depth` setat;
    - `Suborbitale_St` plasat, `tissue_source='legacy-unvalidated'`, `tissue_depth_mm=6.2`, `wf_depth` nesetat;
    - `Zygion_Dr` plasat, `tissue_source='CT manual'`, `tissue_depth_mm=4.0`, `wf_depth` nesetat;
    - `Alare_St` plasat, `tissue_source=''`, `wf_depth` nesetat.
  - **Setări:** `tissue_table` forțat la indicele 1; un diagnostic stocat, actual pentru starea veche.
  
  Verifică:
  - **Scena A** (doar redenumire: toți markerii au `wf_depth`): după `migrate_scene`, etichetele sunt noi, `mapping_reviewed` e adevărat, diagnosticul e încă actual (`'Run diagnostics for the current inputs'` lipsește din `evaluate`), iar `accepted_report` e păstrat.
  - **Scena B** (cu cei patru markeri de mai sus):
    - `legacy_depth(Orbitale_Left) == 6.2`, iar markerul nu e în `_included_fit_markers`;
    - `Zygion_Right` are `wf_depth == 4.0` și e inclus;
    - `Alare_Left` nu are valoare veche și nu dă eroare;
    - `tissue_table == 'NONE'`;
    - după `bpy.ops.gnm.confirm_all_legacy_depths()`, `Orbitale_Left` e inclus cu 6.2;
    - a doua rulare a `migrate_scene` → toate zerouri.
- [ ] **Pasul 2:** rulează verificarea → PICĂ
- [ ] **Pasul 3:** implementează
- [ ] **Pasul 4:** verificarea → TRECE; `tools/blender_smoke.py` → TRECE; `$py -m pytest -q` → verde
- [ ] **Pasul 5:** commit `"feat(blender): migrate legacy scenes; confirm legacy depths (B1)"`

---

### Task 9: Unelte, pachet și scriptul de selecție a vârfurilor

**Fișiere:**
- Șterse: `landmark_vertex_map.json`, `build_landmark_map.py`
- Creat: `tools/select_landmark_candidates.py`, mutat din `docs/superpowers/specs/2026-11-23-select_landmark_candidates.py`, curățat:
  - fără codul de depanare (bucla `ft boundary`, corzile de încercare);
  - fără căi fixe în scratchpad;
  - etichetele vechi înlocuite cu ID-uri noi.
- Test: `tests/test_select_landmark_candidates.py`
- Modificate: `tools/build_addon.py` (include `cranio/data/landmarks.json` și `cranio/data/dense_regions.json`, exclude `landmark_vertex_map.json`), `tools/audit_landmarks.py` (citește din catalog), `make_demo.py` (dacă folosește JSON-ul)

**Interfețe**

*Produce:* `select_candidates(model: FaceModelData, sparse68_path: Path, existing: dict[str, int]) -> dict[str, dict]`.
- `existing` = **doar** cei 48 cu `vertex_status == "inherited_needs_review"`. Mulțimea `USED` din script trebuie să fie exact aceasta, altfel rezultatele diferă.
- Rezultatul are forma `{"Asterion": {"right": 8469, "left": 2341}, "Basion": {"midline": 12432}, ...}`.
- CLI: `python tools/select_landmark_candidates.py --model <npz> --sparse68 GNM-main/gnm/shape/data/landmarks/head_sparse_68.txt --out <json>`.

- [ ] **Pasul 1: Testul**

```python
@pytest.mark.skipif(not MODEL.exists() or not SPARSE68.exists(), reason='GNM model or landmarks not available')
def test_reproduces_catalog_candidates():
    existing = {lm.id: lm.gnm_vertex for lm in MARKERS if lm.vertex_status == 'inherited_needs_review'}
    result = select_candidates(GNMBackend(str(MODEL)).load(), SPARSE68, existing)
    for lm in MARKERS:
        if lm.vertex_status == 'candidate_needs_review':
            key = 'midline' if lm.side == 'midline' else lm.side
            assert result[lm.name][key] == lm.gnm_vertex, lm.id
```

- [ ] **Pasul 2:** → PICĂ
- [ ] **Pasul 3:** implementează, șterge fișierele, actualizează uneltele. Dacă refactorizarea schimbă un vârf, corectează scriptul, nu catalogul (Anexa A e autoritatea).
- [ ] **Pasul 4:** `$py -m pytest -q` → verde. `$py tools/build_addon.py` → ZIP-ul conține `cranio/data/landmarks.json` și nu conține `landmark_vertex_map.json` (verifică cu `zipfile`). `$blender ... --python tools/blender_smoke.py` → TRECE.
- [ ] **Pasul 5:** commit `"chore: reproducible candidate selection; drop bundled vertex map"`

---

### Task 10: Documentație, versiune și verificarea finală

**Fișiere:**
- Documentație: `docs/MARKERS.md`, `docs/PDF_PROTOCOL.md`, `docs/GHID_RO.md`, `docs/FLUX_V21_RO.md`, `README.md`, `CHANGELOG.md`
- Versiune: `cranio/__init__.py` (`__version__ = "5.2.0a12"`), `addon_v13.py` (`bl_info["version"] = (21, 1, 0)`, plus antetul)
- Orice test sau document care fixează versiunea

**Conținutul documentației:**
- un singur set de 80 de markeri, cu tabelul din Anexa A;
- denumirile vechi, ca listă de aliasuri;
- „nicio adâncime predefinită; valorile le introduce utilizatorul”;
- cum se confirmă valorile vechi;
- ce înseamnă „marker folosit”;
- Basion/Opisthion și celelalte semnalări din spec (5.5) sunt marcate „necesită revizuire anatomică”.

**Intrarea din CHANGELOG** enumeră explicit ce s-a eliminat: seturile Paper 32 / Legacy 27, „Apply Table 2”, tabelele livrate, `landmark_vertex_map.json`, `build_landmark_map.py`, `tools/verify_tissue_migration.py`.

- [ ] **Pasul 1:** actualizează documentația și versiunile
- [ ] **Pasul 2:** `$py -m pytest -q` → verde (numărul total diferă de 1680, pentru că s-au adăugat și eliminat teste; nu trebuie să existe niciun eșec)
- [ ] **Pasul 3:** `$py scripts/run_baseline.py --suite examples/regression/suite.json --model models/gnm_head.npz --compare baseline/5.0.0rc10` → fără diferențe numerice
- [ ] **Pasul 4:** `& $blender --background --factory-startup --python-exit-code 1 --python tools/blender_smoke.py`, apoi `tools/blender_catalog_checks.py` și fiecare `tools/blender_*_checks.py` atins → TREC
- [ ] **Pasul 5:** `$py tools/build_addon.py` → ZIP construit; instalează-l într-un Blender curat; **Add Missing Markers** dă 80 de markeri fără adâncimi
- [ ] **Pasul 6:** `graphify update .` (actualizează graful de cod)
- [ ] **Pasul 7:** commit `"docs: unified landmark catalog; release 5.2.0a12 / add-on 21.1.0"`
