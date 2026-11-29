# Catalog unic de markeri: 80 de poziții, denumiri științifice, fără adâncimi predefinite

**Data:** 23.11.2026 · **Stare:** versiune finală după evaluarea independentă, așteaptă aprobarea autorului · **Bază:** v21 (pachet `cranio` 5.2.0a11, add-on 21.0.10)

## 1. Intenție

Proiectul are un singur scop: o față GNM plauzibilă și proporțională, obținută din craniu și din markerii cu adâncimi de țesut. Auditul I.1 a găsit că datele unui marker sunt împărțite în 4–5 tabele paralele, cu trei seturi de markeri, etichete amestecate română/engleză și adâncimi implicite fără sursă verificată.

Autorul a decis:

1. Rămâne un singur set de markeri. Seturile Paper 32 și Legacy 27 dispar.
2. Setul se completează cu toate reperele din tabelul de repere craniometrice furnizat de autor (38 de tipuri, 58 de poziții), toate ca **markeri compleți** (punct osos + adâncime + vârf GNM al pielii).
3. Toate denumirile devin științifice, cu latura `_Left` / `_Right`.
4. Nu mai există adâncimi predefinite. Valoarea fiecărui marker o introduce utilizatorul.
5. Coloana R din tabelul autorului nu se folosește.
6. Vârfurile GNM pentru reperele noi le stabilește analiza modelului (secțiunea 5.5), nu utilizatorul la fiecare caz.

## 2. Obiective, non-obiective, anti-obiective

**Obiective**
- Un singur fișier de date, `cranio/data/landmarks.json`, este sursa unică pentru: identitatea markerului, denumire, abreviere, tip, latură, pereche oglindă, definiție, vârf GNM și aliasuri vechi.
- 80 de poziții: cele 48 existente + 32 noi.
- Scenele `.blend` și CSV-urile existente se deschid fără pierderi de valori.

**Non-obiective**
- Schimbarea matematicii fitului (este punctul I.2 al auditului, separat).
- Contopirea fluxului de craniometrie (pasul 2) cu fluxul de markeri (pasul 4). Aici se unifică doar datele lor de referință.
- Compatibilitatea înainte: un add-on vechi nu trebuie să citească CSV-urile noi.

**Anti-obiective** (rezultatul ar fi un eșec chiar dacă funcționează tehnic)
- O adâncime care apare pe un marker fără ca utilizatorul să o fi introdus.
- Un vârf GNM sau o definiție prezentate drept validate când sunt doar candidați.
- O scenă veche care, după deschidere, își pierde valorile introduse sau cere reconfirmări din cauza simplei redenumiri.

## 3. Constrângeri

- Python + NumPy, fără dependențe noi. Modelul GNM v3 oficial (SHA-256 `e3710378…c43de`, identic în `models/` și în `GNM-main/`).
- Formatul CSV v3 rămâne. Se schimbă doar valorile din coloana `label`.
- CSV-urile v1/v2 (cu `gnm_landmark_index` codificat) rămân decodabile.
- Identificatorii operatorilor și proprietăților Blender rămân neschimbați, cu excepția celor eliminate explicit (secțiunea 5.3).
- `python -m pytest -q` și `scripts/run_baseline.py --compare baseline/5.0.0rc10` rămân verzi. Rezultatele numerice ale cazurilor de regresie trebuie să fie identice, pentru că markerii lor își păstrează vârfurile.

## 4. Abordări

| | Abordare | Ce câștigă | Ce costă | Decizie |
|---|---|---|---|---|
| A | Redenumire și extindere pe loc, în fiecare tabel existent, plus un tabel de aliasuri | Diferențe mici | Rămân 4–5 surse paralele; fiecare marker se editează în mai multe locuri | respinsă |
| **B** | **Catalog unic de date, din care derivă toate modulele** | O singură sursă de adevăr; adăugarea unui marker = un rând | Atinge ~10 module și testele lor | **aleasă de autor** |
| C | Schimbarea doar a numelor afișate în UI | Risc minim | Autorul a cerut denumiri aliniate peste tot (CSV, cod) | respinsă |

## 5. Decizii

Marcaj: **[autor]** = decis de autor în discuție; **[propunere]** = alegerea mea, de verificat la citire.

### 5.1 Conținutul catalogului [autor]

80 de poziții (51 de tipuri). Lista completă este în Anexa A.

- **26 de poziții din tabelul autorului existau deja** printre cei 48. Unele aveau alt nume: `Orbita_*_Int` → Dacryon, `Orbita_*_Ext` → Ectoconchion, `SupraM2` → Ectomolare, `Supraorbitale` → Mid-supraorbital, `Suborbitale` → Orbitale.
- **32 de poziții sunt noi** (20 de tipuri): Asterion, Auriculare, Basion, Bregma, Coronale, Frontomalare anterior / orbitale / temporale, Frontotemporale, Incision, Inion, Lambda, Mastoidale, Maxillofrontale, Opisthion, Opisthocranion, Porion, Subspinale, Zygomaxillare, Zygoorbitale.
- **22 de poziții din cei 48 nu sunt în tabel și rămân:** Eurion, Infraorbitale (foramenul), Nasospinale, Acanthion, PiriformAperture, Supraglabella, Midphiltrum, FrontalEminence, InferiorMalar, LateralOrbit, Supraglenoid, Midmasseter, SubM2.
- **Corecturi de ortografie față de tabel:** „Ophistion” → Opisthion, „Lamda” → Lambda.
- **Tabelul autorului** (fără coloana R) e păstrat, cu textul neschimbat, în [2026-11-23-author-landmark-table.tsv](2026-11-23-author-landmark-table.tsv). De aici vin `definition` și `type` pentru cele 38 de tipuri din tabel. Câmpul `definition_source` este „author landmark table”. Pozițiile din afara tabelului își păstrează definițiile actuale (`PAPER_DEFINITIONS` sau `PLACEMENT_HINTS`), cu sursa actuală. Nu se inventează nicio definiție.

### 5.2 Denumiri [autor + propunere]

- **[autor]** Nume științific + latură `_Left` / `_Right`. Punctele mediane nu au sufix.
- **[propunere]** Forma ID-ului este PascalCase fără spații sau cratime: `FrontomalareAnterior_Right`, `MidSupraorbital_Left`. Același șir e folosit ca ID intern, în CSV și ca nume afișat, ca azi (`item.name = item.label`).
- **[propunere]** Pentru pozițiile care nu sunt în tabel, păstrez denumirile din literatura de grosimi tisulare (Rhine/Stephan/VAR 2026 Table 2): Supraglabella, Midphiltrum, FrontalEminence, InferiorMalar, LateralOrbit, Supraglenoid, Midmasseter, SubM2. Fac doar două schimbări: `Piriform` → `PiriformAperture`, iar sufixele în română (`_BazaNas`, `_BuzaSup`, `_BuzaInf`, `_VarfCap`) dispar.
- **[propunere]** Convenția de latură rămâne cea existentă: dreapta = x negativ în GNM (`_Dr` devine `_Right`). Funcțiile `side_of` / `pair_label` lucrează pe noile sufixe.
- **[propunere]** Abrevierile sunt cele din tabelul autorului. Pentru pozițiile din afara tabelului: `io` (Infraorbitale), `eu`, `ns`, `ans` (Acanthion), `pa` (PiriformAperture), `sg`, `mp`, `fe`, `im`, `lo`, `sgl`, `mm`, `ecm2_inf` (SubM2, ca în VAR 2026). Codurile de craniometrie rămân `abreviere` + `_R` / `_L` (ca azi, de exemplu `ec_R`).
- **[propunere, revizuită după evaluare]** **Coliziune:** `co_R`/`co_L` înseamnă azi Condylion în configurațiile de trăsături (unghiul gonial co–go–me, înălțimea ramului), în configurațiile de sensibilitate, în `features.MANDIBULAR` și în rândurile de craniometrie salvate în scene. Aceste locuri nu au revizie, iar pragurile revizuite fixează `definition_sha256`. Din acest motiv, Condylion **își păstrează** codul `co`. Coronale păstrează abrevierea `co` din tabelul autorului în câmpul `abbr` (pentru afișare). Nu are cod de craniometrie, pentru că nu e punct la pasul 2 (5.6b). Dacă va deveni punct de craniometrie, va primi `cor_R`/`cor_L`. Nu se redenumește nimic existent. Condylion rămâne în catalog ca singurul rând cu rol „referință osoasă”, fără vârf GNM și fără adâncime: nu e marker și nu e în tabelul autorului.

### 5.3 Ce se elimină

- **[autor]** Setul unic înlocuiește setul la alegere. Dispar:
  - `marker_labels(marker_set)`, cu `PAPER_32` și `LEGACY_27`;
  - proprietatea `gnm_settings.marker_set` și selectorul ei din [workflow_ui.py](../../../cranio/workflow_ui.py);
  - ramura `PAPER_32` din `GNM_OT_init_markers`.
- **[autor]** Adâncimile predefinite. Dispar:
  - adâncimile din `LANDMARK_INFO` (`central_mm`);
  - `PAPER_DEPTHS` / `TISSUE_SOURCE`, ca valori aplicabile, și `initial_tissue_source`;
  - operatorul `GNM_OT_apply_paper_tissues` (**Apply Table 2 Tissue Depths**);
  - tabelele livrate `cranio/data/tissue/legacy_hardcoded.json` și `var2026_table2.json`, ca surse de adâncimi.
- **[propunere]** `landmark_vertex_map.json` și generatorul său `build_landmark_map.py`. Catalogul conține toate vârfurile, iar rolul de „rezervă” al JSON-ului din add-on dispare. Consumatorii de actualizat sunt: `addon_v13.py`, `tools/audit_landmarks.py`, `tools/blender_smoke.py`, `tools/build_addon.py` și `make_demo.py`, dacă îl citește.
- **[propunere]** Constantele derivate din `landmarks.py` (`LANDMARK_ORDER`, `CONFIDENCE_WEIGHTS`, `PLACEMENT_HINTS`, `MANDIBULAR_LANDMARKS`, `CONSISTENCY_PAIRS`) rămân ca nume publice, ca să nu se rupă importurile. Se calculează însă din catalog, nu se mai scriu de mână.

### 5.4 Fără adâncimi predefinite: ce rămâne și cum se comportă [autor + propunere]

- **[autor]** Un marker nou din pasul 4 pornește **fără adâncime**.
- **[propunere]** „Fără adâncime” trebuie să se distingă de orice valoare numerică. Trebuie să supraviețuiască salvării și redeschiderii scenei și să se exporte în CSV ca celulă goală. Mecanismul concret (de exemplu un `BoolProperty` „valoare introdusă” sau o sentinelă) îl alege implementatorul.
- **[propunere]** În CSV v3, un marker plasat pe os, dar fără adâncime, se exportă cu `placed=0`. Nu are țintă pe piele, deci nici x/y/z. Coordonatele lui osoase rămân în metadatele `bones`, unde le citește deja `read_marker_csv`. Cititorul CSV nu se schimbă. Dacă scriitorul nu emite azi `bones` pentru rândurile neplasate, se extinde metadatele, nu coloanele. Cerința: punctul osos supraviețuiește exportului și reimportului.
- **[propunere]** Un marker fără adâncime nu intră în fit. În listele de la pașii 4 și 5 apare „de completat”, prin mecanismul existent de predicate și culori din [workflow.py](../../../cranio/workflow.py). Pragurile minime ale fitului manual (≥4 constrângeri plasate, ≥3 ținte complete necoliniare) numără doar markerii cu adâncime.
- **[propunere]** Ce rămâne neschimbat:
  - valorile deja introduse în scene și CSV-uri;
  - importul și exportul de tabele tisulare din fișiere ale utilizatorului (`cranio.tissue`, cale explicită), pentru că sunt valori introduse de utilizator;
  - definițiile siturilor din VAR 2026 Table 2, ca text de ajutor la plasare.
- **[propunere]** Decalajele regiunilor dense și ale scalpului (`REGION_OFFSETS_MM`, `SCALP_OFFSET_MM`) nu sunt valori ale markerilor, dar azi se citesc din `legacy_hardcoded.json`. Se mută neschimbate într-un fișier separat, `cranio/data/dense_regions.json`, ca rezultatul fitului dens să rămână identic.
- **[propunere]** Ponderile relative din fit (`weight` în CSV v3) nu sunt dimensiuni de marker. Cele 48 își păstrează ponderile. Cele 32 noi primesc 0,5, ca pozițiile adăugate în v15. Utilizatorul le poate schimba la pasul 5.
- **[propunere]** Tipul (I/II/III) din tabel se păstrează în catalog și pre-completează tipul markerului în pasul 4, dacă proprietatea există. Pentru pozițiile din afara tabelului, tipul rămâne necompletat și îl alege utilizatorul.

### 5.4b Ce trebuie să acopere un caz [autor: „doar cei folosiți”]

Catalogul de 80 este un meniu, nu o listă obligatorie. Azi, `workflow.py` (`donor_checks`, `marker_checks`, `review_checks`) parcurge fiecare etichetă din `LANDMARK_ORDER`. După schimbare, parcurge doar markerii cazului, după starea fiecăruia:

| Starea markerului în caz | În fit? | Ce cere fluxul ghidat | Blochează exportul? |
|---|---|---|---|
| Neplasat (sau absent din scenă) | nu | nimic | nu |
| Plasat pe os, fără adâncime | nu | apare „de completat”, informativ | nu |
| Plasat, cu adâncime, inclus (= **folosit**) | da | revizuirea corespondenței (pasul 3); valorile σ, direcția și sursa (pasul 5), ca azi | da, dacă lipsește ceva |
| Plasat, cu adâncime, exclus explicit | nu | motivul scris al excluderii (pasul 6), ca azi | da, fără motiv |

- Pragurile minime ale fitului manual (≥4 constrângeri, ≥3 ținte complete necoliniare) numără doar markerii folosiți.
- `require_ready` / `validate_exchange` aplică aceeași regulă. Un CSV vechi cu metadate `workflow` trece dacă markerii lui folosiți sunt în regulă. Nu i se cer cele 32 de poziții noi.
- O scenă ghidată veche nu devine roșie din cauza pozițiilor noi.
- **Add Missing Markers** adaugă rândurile lipsă ca neplasate, deci nu adaugă cerințe.

### 5.4c Adâncimile vechi completate automat [autor: B1, „le confirm eu”]

Versiunile vechi puneau adâncimi automat. `GNM_OT_init_markers` folosea sursa `legacy-unvalidated` sau sursa Table 2. Butonul „Apply Table 2” scria aceeași sursă Table 2. Prin urmare, o valoare automată nu se poate deosebi de una aplicată intenționat. Regula:

- **Neconfirmată** este o adâncime existentă a cărei sursă este `legacy-unvalidated` sau șirul sursei Table 2 (`paper_reference.TISSUE_SOURCE` de azi). Într-o scenă ghidată v21 contează în plus o condiție: valoarea introdusă de utilizator (`wf_depth`) nu e setată. Orice altă adâncime, inclusiv una cu altă sursă sau cu `wf_depth` setat, este considerată introdusă de utilizator.
- O adâncime neconfirmată **rămâne vizibilă**, cu numărul ei, marcată „veche, neconfirmată”. **Nu intră în fit** și nu poziționează ținta din previzualizare. Markerul se comportă ca „plasat, fără adâncime” (5.4b).
- La pasul 5 există două acțiuni:
  - **Confirmă** pentru markerul selectat;
  - **Confirmă toate valorile vechi**, cu numărul lor afișat înainte de confirmare.
  
  Confirmarea păstrează valoarea și sursa și înregistrează că utilizatorul a acceptat-o. Modificarea manuală a valorii o confirmă implicit.
- Aceeași regulă se aplică la fiecare graniță de citire: scena deschisă (handlerul `load_post`), CSV v3 importat și metadatele cazului. Nu se șterge nicio valoare.
- Șirul sursei Table 2 trebuie păstrat ca o constantă de recunoaștere, chiar după ce `paper_reference` nu mai oferă adâncimi.

### 5.5 Vârfurile GNM pentru pozițiile noi [autor: „stabilește tu punctele”]

- **Cele 48 de poziții existente își păstrează vârfurile actuale.** Excepția Pogonion = 12261 devine valoarea din catalog, nu o suprascriere ulterioară.
- **Cele 32 de poziții noi** au candidați aleși prin reguli geometrice pe șablonul GNM neutru (mm). Regulile lucrează într-un sistem Frankfurt construit din porion-ul de țesut moale (vârful concavității conchale) și orbitale (Anexa B). Toate au starea `candidate_needs_review`.
- **Verificări făcute pe model:**
  - toate cele 80 de vârfuri sunt distincte;
  - fiecare pereche dreapta/stânga e pereche exactă în `mirror_indices`;
  - fiecare punct median e propriul său mirror.
  
  Corzi pe piele, pentru plauzibilitate: n–b 117,2 mm; b–l 116,2; g–op 194,0 (lungimea capului); ft–ft 101,3; fmt–fmt 115,1; eu–eu 155,6; zy–zy 135,4.
- Scriptul care a produs vârfurile a fost mutat, curățat, în [tools/select_landmark_candidates.py](../../../tools/select_landmark_candidates.py) (se rulează din rădăcina `v21`, cu calea de ieșire ca parametru). Rezultatul explorator rămâne ca artefact istoric în [2026-11-23-landmark-candidates.json](2026-11-23-landmark-candidates.json).
- **Autoritatea:** vârfurile din Anexa A sunt cele care intră în catalog. Scriptul se mută, curățat, în `tools/select_landmark_candidates.py`. Testul lui (care sare peste caz dacă modelul lipsește) verifică că reproduce exact Anexa A. Dacă refactorizarea schimbă un vârf, câștigă Anexa A și se corectează scriptul. Rezultatele trebuie să fie reproductibile, nu ca selecția v13.6, al cărei script „was not committed”.
- **Semnalări pentru revizuirea anatomică:**
  1. **Basion și Opisthion** n-au un punct natural pe piele. Candidații sunt pe ceafă, pe raza orizontală posterioară, la 7,6 mm unul de altul (vezi Întrebarea 1).
  2. **Auriculare:** pielea direct deasupra meatului e acoperită de pavilionul urechii. Candidatul este pe linia de atașare pretragală, la ~16 mm anterior.
  3. **Porion** e pe suprafața conchei (urechea GNM).
  4. **Puncte apropiate:**
     - Frontomalare orbitale și Frontomalare anterior: ~3,5 mm;
     - Zygoorbitale – Orbitale: 2,9 mm;
     - Subspinale – Midphiltrum: 2,0 mm;
     - Incision (stomion) – Infradentale: 6,4 mm.
  5. **Ectoconchion și Dacryon existente** stau pe colțurile ochiului (exocanthion/endocanthion, reperele oficiale GNM 36/39), nu deasupra marginii osoase.
  6. **Prosthion (12276) și Infradentale (12284)** sunt în grupurile `upper_lip` / `lower_lip`, declarate protejate în `landmarks.py`.
  7. **Șablonul GNM e înclinat cu −8,2°** față de orizontala Frankfurt. Regulile țin cont de asta.

### 5.6 Compatibilitate și migrare [propunere]

- **Aliasuri.** Fiecare rând din catalog are lista etichetelor vechi (`Orbita_Dr_Ext`, `Suborbitale_Dr`, `Prosthion_BuzaSup` etc.). O singură funcție, `canonical_label(name)`, rezolvă aliasul la fiecare graniță de citire:
  - CSV v3;
  - decodarea indecșilor v1/v2 (`INDEX_TO_LABEL` dă etichete vechi, care trec prin alias);
  - metadatele JSON ale cazului (origini de față, direcții, revizuiri, propuneri);
  - documentele de craniometrie.
- **Scene Blender.** La deschidere, un handler `load_post` redenumește etichetele markerilor și toate cheile din scenă care referă o etichetă. Implementatorul le inventariază: revizuirea corespondenței legată de etichetă, ancorele de craniometrie (`existing_marker`), originile fețelor etc. Valorile rămân neatinse. Redenumirea singură nu are voie să invalideze o revizuire.
- **Export.** Exportul scrie doar denumiri noi.
- **Tabele de decodare.** `LANDMARKS_V11` / `LANDMARKS_V12` rămân, înghețate, doar pentru decodarea CSV-urilor v1/v2.

### 5.6b Legătura cu craniometria (pasul 2) [propunere, după evaluare]

Craniometria rămâne funcțional neschimbată. Doar numele și definițiile vin din catalog.
- **`craniometry_code`** apare doar pe rândurile care sunt azi puncte de craniometrie: cele 22 din `POINTS` și extensiile din `REFERENCE_EXTENSIONS` (plus Condylion). Lista de la pasul 2 rămâne de 22/38 de rânduri, nu crește la ~80.
- **`bone_equivalent`** (bool) reproduce **exact** `BONE_EQUIVALENTS` de azi:
  - `true`: n, g, ns, d, eu, zy, plus sm, id, me, or, pr, pg, go (prin `existing_marker`);
  - `false`: `ec` și `al`, intenționat, pentru că au protocoale de localizare diferite.
  
  Rândurile noi care sunt deja puncte la pasul 2 (ba, b, l, o, op, fmt, ft, po, ss, zm) primesc `bone_equivalent = false`. Astfel, „Add missing counterpart markers”, `copy_bone_marker` și `fill_endpoint` se comportă ca azi.
- **Porion** își păstrează rolul „doar sistem de referință” în craniometrie. Separat, este și marker în pasul 4.
- **Actualizare 2026-11-29 [autor]:** testul manual a arătat că markerii acestor 10 coduri rămân neplasați la pasul 4 după plasarea punctului la pasul 2. Ele primesc acum `bone_equivalent = true`, deci punctul de la pasul 2 se copiază în markerul lor. `ec` și `al` rămân separate, intenționat.

### 5.7 Forma catalogului [propunere; detaliile le stabilește implementatorul]

`cranio/data/landmarks.json`, versionat (câmp `revision`), validat la încărcare. Un rând per poziție conține:

```json
{"id": "Ectoconchion_Right", "name": "Ectoconchion", "abbr": "ec", "side": "right",
 "mirror": "Ectoconchion_Left", "type": "II", "role": "marker",
 "definition": "Lateral point on the orbit at a line that bisects the orbit transversely",
 "definition_source": "author landmark table",
 "gnm_vertex": 7426, "vertex_status": "inherited_needs_review", "vertex_rule": "iBUG 36 (exocanthion)",
 "weight": 1.0, "mandibular": false, "placement_hint": "…",
 "aliases": ["Orbita_Dr_Ext"], "craniometry_code": "ec_R", "bone_equivalent": false}
```

Ordinea rândurilor este ordinea canonică din pasul 4: cele 48 existente în ordinea de azi, apoi cele 32 noi. Validarea la încărcare verifică:
- ID-urile și aliasurile sunt unice și nu se suprapun;
- `mirror` e simetric;
- fiecare `abbr` + latură produce un cod de craniometrie unic;
- vârfurile sunt unice.

Verificarea cu `mirror_indices` a modelului se face într-un test care sare peste caz dacă modelul lipsește.

## 6. Module atinse (din inventarul codului)

| Zonă | Fișiere | Schimbare |
|---|---|---|
| Registru | [landmarks.py](../../../cranio/landmarks.py), [paper_reference.py](../../../cranio/paper_reference.py), noul `cranio/data/landmarks.json`, `cranio/data/dense_regions.json` | Derivă totul din catalog; adâncimile dispar |
| Model | [gnm_backend.py](../../../cranio/backend/gnm_backend.py) | `LABEL_TO_VERTEX` din catalog; V11/V12 rămân pentru decodare |
| Craniometrie | [craniometry.py](../../../cranio/craniometry.py), `blender_craniometry.py` | `POINTS`, `BONE_EQUIVALENTS`, `REFERENCE_EXTENSIONS` derivate din catalog, cu comportament identic (5.6b); `co` rămâne Condylion |
| I/O și verificări | `io_csv.py`, `checks.py`, `marker_audit.py`, `scenarios.py`, `landmark_atlas.py`, `mapping.py`, `pipeline.py`, `tissue_application.py` | Etichete noi, `canonical_label` la citire |
| Blender | `addon_v13.py`, `workflow.py`, `workflow_ui.py`, `workflow_ro.py`, `blender_workflow.py`, `blender_atlas.py` | Fără selector de set, fără „Apply Table 2”, adâncime necompletată la inițializare, migrare la încărcare |
| Unelte | `tools/audit_landmarks.py`, `tools/blender_*_checks.py`, `tools/blender_smoke.py`, `tools/build_addon.py`, `tools/verify_tissue_migration.py` | Etichete noi; fără tabelele livrate |
| De șters | `landmark_vertex_map.json`, `build_landmark_map.py`, `cranio/data/tissue/legacy_hardcoded.json`, `cranio/data/tissue/var2026_table2.json` | — |
| Teste și date | 9 fișiere de test cu etichete vechi; `examples/synthetic_markers.csv`, `examples/regression/sparse_offset.csv` | Testele trec pe noile denumiri. **Fixture-urile din `examples/` rămân cu etichetele vechi**, ca test de compatibilitate prin alias |
| Documentație | `docs/MARKERS.md`, `docs/PDF_PROTOCOL.md`, `docs/GHID_RO.md`, `docs/FLUX_V21_RO.md`, README, CHANGELOG | Fără seturi, fără adâncimi implicite, denumiri noi |

Nu se ating: `cranio/geometry.py` și `pipeline.py` pentru vârful pronasale 12296 (nu e marker), matematica fitului, regulile anatomice (`cranio/rules/*`, care nu referă etichete).

## 7. Cum se verifică

1. **Testele existente:** `python -m pytest -q` e verde.
2. **Regresia:** `python scripts/run_baseline.py --suite examples/regression/suite.json --model models/gnm_head.npz --compare baseline/5.0.0rc10` dă rezultate identice în toleranță. Cazurile folosesc etichete vechi, deci trec și prin aliasuri.
3. **Teste noi:**
   - integritatea catalogului (80 de rânduri, unicitate, oglindă, coduri unice);
   - cu model: perechile corespund `mirror_indices`, iar punctele mediane sunt self-mirror;
   - aliasurile: CSV v3 vechi și CSV v1/v2; documentele de craniometrie și configurațiile de trăsături vechi se citesc neschimbat (Condylion rămâne `co`);
   - `BONE_EQUIVALENTS` derivat e identic cu cel de azi;
   - un marker fără adâncime face dus-întors prin CSV cu punctul osos păstrat;
   - inițializarea nu dă nicio adâncime;
   - o adâncime cu sursa `legacy-unvalidated` sau Table 2, venită dintr-o scenă sau dintr-un CSV vechi, rămâne vizibilă, e exclusă din fit până la confirmare și intră în fit după confirmare;
   - un marker fără adâncime e exclus din fit și semnalat „de completat”;
   - `select_landmark_candidates.py` reproduce exact vârfurile din catalog.
4. **Blender (headless):** `tools/blender_smoke.py` și verificările din `tools/`:
   - o scenă veche (vezi `v21-legacy-scenes.log`) se deschide, se migrează și nu primește semnalări noi de revizuire neactuală;
   - **Add Missing Markers** creează 80 de markeri fără adâncimi;
   - selectorul de set și butonul „Apply Table 2” lipsesc.
5. **Pachetul:** `python tools/build_addon.py` include `landmarks.json` și `dense_regions.json` și nu mai include `landmark_vertex_map.json`.

## 8. Întrebări deschise

Ridicate de evaluarea independentă, în așteptarea răspunsului autorului:

A. ~~Ce markeri trebuie să acopere un caz ghidat?~~ **Rezolvat [autor]: doar cei folosiți.** Vezi 5.4b.

B. ~~Adâncimile din scenele vechi neintroduse de utilizator~~ **Rezolvat [autor]: B1, le confirmă utilizatorul.** Vezi 5.4c.

1. **Basion și Opisthion: direcția de măsurare.** Autorul n-a indicat altă direcție, deci se aplică varianta implicită anunțată: candidații rămân pe ceafă, pe raza orizontală posterioară (7,6 mm unul de altul), cu `vertex_status = candidate_needs_review`. Dacă literatura autorului măsoară altfel, se schimbă doar regula din Anexa B și cele două vârfuri.

Lăsate implementatorului: mecanismul concret „fără adâncime” (5.4), inventarul exact al cheilor de scenă care referă etichete (5.6), forma exactă a funcțiilor derivate din catalog și împărțirea pe commit-uri.

## Anexa A. Catalogul (80 de poziții)

„Existent” = unul dintre cei 48, cu vârful păstrat. „Nou” = candidat ales prin regulile din Anexa B. Tipul T e din tabelul autorului; „—” înseamnă că poziția nu e în tabel.

| ID (dreapta / stânga) | Abr. | T | Vârf GNM | Etichetă veche (alias) | Stare |
|---|---|---|---|---|---|
| Nasion | n | I | 12319 | — | existent |
| Rhinion | rhi | I | 12310 | — | existent |
| Glabella | g | II | 12337 | — | existent |
| Pogonion | pg | III | 12261 | — | existent |
| Gnathion | gn | III | 12258 | — | existent |
| Gonion_Right / Gonion_Left | go | II | 8737 / 2609 | Gonion_Dr / Gonion_St | existent |
| Ectoconchion_Right / Ectoconchion_Left | ec | II | 7426 / 1298 | Orbita_Dr_Ext / Orbita_St_Ext | existent |
| Dacryon_Right / Dacryon_Left | d | I | 11027 / 4899 | Orbita_Dr_Int / Orbita_St_Int | existent |
| MidSupraorbital_Right / MidSupraorbital_Left | mso | II | 7566 / 1438 | Supraorbitale_Dr / Supraorbitale_St | existent |
| Infraorbitale_Right / Infraorbitale_Left | io | — | 9903 / 3775 | Infraorbitale_Dr / Infraorbitale_St | existent |
| Zygion_Right / Zygion_Left | zy | III | 10002 / 3874 | Zygion_Dr / Zygion_St | existent |
| Alare_Right / Alare_Left | al | III | 10105 / 3977 | Alare_Dr / Alare_St | existent |
| Eurion_Right / Eurion_Left | eu | — | 7765 / 1637 | Eurion_Dr / Eurion_St | existent |
| Vertex | v | III | 12398 | Vertex_VarfCap | existent |
| Nasospinale | ns | — | 12298 | Nasospinale_BazaNas | existent |
| Prosthion | pr | II | 12276 | Prosthion_BuzaSup | existent |
| Acanthion | ans | — | 12297 | — | existent |
| PiriformAperture_Right / PiriformAperture_Left | pa | — | 10215 / 4087 | Piriform_Dr / Piriform_St | existent |
| Supraglabella | sg | — | 12335 | — | existent |
| Midphiltrum | mp | — | 12274 | — | existent |
| Infradentale | id | II | 12284 | Infradentale_BuzaInf | existent |
| Supramentale | sm | II | 12266 | — | existent |
| Menton | me | III | 12346 | — | existent |
| FrontalEminence_Right / FrontalEminence_Left | fe | — | 7073 / 945 | FrontalEminence_Dr / FrontalEminence_St | existent |
| Orbitale_Right / Orbitale_Left | or | II | 10880 / 4752 | Suborbitale_Dr / Suborbitale_St | existent |
| InferiorMalar_Right / InferiorMalar_Left | im | — | 7529 / 1401 | InferiorMalar_Dr / InferiorMalar_St | existent |
| LateralOrbit_Right / LateralOrbit_Left | lo | — | 7600 / 1472 | LateralOrbit_Dr / LateralOrbit_St | existent |
| Supraglenoid_Right / Supraglenoid_Left | sgl | — | 11114 / 4986 | Supraglenoid_Dr / Supraglenoid_St | existent |
| Ectomolare_Right / Ectomolare_Left | ecm | III | 7491 / 1363 | SupraM2_Dr / SupraM2_St | existent |
| Midmasseter_Right / Midmasseter_Left | mm | — | 11258 / 5130 | Midmasseter_Dr / Midmasseter_St | existent |
| SubM2_Right / SubM2_Left | ecm2_inf | — | 10025 / 3897 | SubM2_Dr / SubM2_St | existent |
| Asterion_Right / Asterion_Left | ast | I | 8469 / 2341 | — | nou |
| Auriculare_Right / Auriculare_Left | au | II | 11007 / 4879 | — | nou |
| Basion | ba | II | 12432 | — | nou |
| Bregma | b | I | 12395 | — | nou |
| Coronale_Right / Coronale_Left | co | III | 9805 / 3677 | — | nou |
| FrontomalareAnterior_Right / FrontomalareAnterior_Left | fma | III | 7638 / 1510 | — | nou |
| FrontomalareOrbitale_Right / FrontomalareOrbitale_Left | fmo | II | 10838 / 4710 | — | nou |
| FrontomalareTemporale_Right / FrontomalareTemporale_Left | fmt | III | 7462 / 1334 | — | nou |
| Frontotemporale_Right / Frontotemporale_Left | ft | II | 8400 / 2272 | — | nou |
| Incision | inc | II | 12282 | — | nou |
| Inion | i | II | 12436 | — | nou |
| Lambda | l | I | 12444 | — | nou |
| Mastoidale_Right / Mastoidale_Left | ms | II | 8980 / 2852 | — | nou |
| Maxillofrontale_Right / Maxillofrontale_Left | mf | I | 6646 / 518 | — | nou |
| Opisthion | o | II | 12441 | — | nou |
| Opisthocranion | op | III | 12460 | — | nou |
| Porion_Right / Porion_Left | po | II | 11154 / 5026 | — | nou |
| Subspinale | ss | II | 12283 | — | nou |
| Zygomaxillare_Right / Zygomaxillare_Left | zm | III | 7540 / 1412 | — | nou |
| Zygoorbitale_Right / Zygoorbitale_Left | zo | II | 10878 / 4750 | — | nou |

Plus un rând cu rol „referință osoasă”: Condylion (`co_R` / `co_L`, cod neschimbat), fără vârf GNM. Coronale are abrevierea afișată `co` (din tabel), dar nu are cod de craniometrie (5.2, 5.6b).

## Anexa B. Regulile de alegere a vârfurilor noi

Implementarea de referință este [tools/select_landmark_candidates.py](../../../tools/select_landmark_candidates.py). Termenii din tabel înseamnă exact ce face scriptul:
- **conchă** = vârfurile din grupul `ears` de pe partea dreaptă, cu y ∈ (260, 300) și z > 10 mm;
- **clusterul cel mai medial** = vârfurile din conchă aflate la cel mult 1,5 mm de cel mai medial x;
- **centrul meatului** = media acestui cluster;
- **linia de atașare a urechii** = vârfurile `skin_exterior` din afara `ears` care au un triunghi comun cu un vârf din `ears`;
- **pielea capului** = `skin_exterior` fără grupurile `ears`, `eyes`, `eye_sockets`, `eye_interiors`, `eye_exteriors`, `mouth_sock`, `teeth`, `gums`, `tongue`.

Toate decalajele în mm sunt în sistemul Frankfurt. Distanțele „cel mai apropiat” folosesc ponderile pe axe din script.

Toate regulile lucrează pe șablonul neutru (mm, dreapta = x negativ), în sistemul Frankfurt (lat, sus, înainte). Sistemul are originea la mijlocul porionilor de țesut moale și planul prin porioni și Orbitale stânga. Candidații exclud vârfurile deja folosite de alți markeri. Pentru pozițiile bilaterale se alege partea dreaptă, iar stânga = `mirror_indices`. Valorile anatomice sunt aproximări orientative, iar fiecare candidat se revizuiește.

| Reper | Regulă |
|---|---|
| Porion | Vârful superior al clusterului cel mai medial din conchă (intrarea meatului) |
| Auriculare | Pe linia de atașare a urechii, cel mai aproape de punctul situat la 10 mm deasupra centrului meatului |
| Asterion | Piele a capului (fără ureche), cea mai apropiată de centrul meatului + 12 mm sus, −42 mm posterior |
| Mastoidale | Centrul meatului − 25 mm sus, − 12 mm posterior |
| Frontomalare orbitale / anterior / temporale | Exocanthion (iBUG 36) + 10 mm sus, cu decalaj lateral 3 / 6 / 10 mm (temporale și 8 mm posterior) |
| Frontotemporale | La 18 mm deasupra fmt, la jumătatea lățimii frontale minime pe piele (~103 mm); rază înainte până la suprafață |
| Maxillofrontale | La 30% din drumul de la Dacryon (piele) spre Nasion |
| Zygoorbitale | Pe marginea orbitară inferioară, 4 mm medial de Orbitale |
| Zygomaxillare | Orbitale − 25 mm sus, 10 mm lateral |
| Bregma / Lambda | Pe arcul median nasion → opisthion, la 34% / 68% din lungime (proporțiile arcurilor frontal : parietal : occipital ≈ 34 : 34 : 32) |
| Opisthocranion | Punctul median de pe craniu (deasupra FH) cu distanța maximă de la Glabella |
| Inion | Punctul median posterior la înălțimea Asterionului |
| Basion / Opisthion | Rază posterioară orizontală, de la 15 mm sub FH / (+5 mm sus, −35 mm posterior față de Basion) până la pielea cefei |
| Incision | Vârful median cel mai apropiat de stomion (mijlocul reperelor oficiale GNM 62/66) |
| Subspinale | Cel mai adânc punct median (în profil) între Nasospinale și Prosthion |
