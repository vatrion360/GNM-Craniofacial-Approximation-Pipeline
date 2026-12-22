# Plan de implementare: avertismente la timp și vârsta de la pasul 1

> **Pentru agenții care execută planul:** SUB-SKILL OBLIGATORIU: superpowers:subagent-driven-development sau superpowers:executing-plans, task cu task. Pașii au căsuțe (`- [ ]`) pentru urmărire.

**Scop:** Aplicația semnalează mandibula care pare deschisă înainte de fit, folosește vârsta trecută la pasul 1 în regula ochilor, arată în panou rezultatul fitului offline și scoate capcanele distanțelor craniometrice.

**Arhitectură:** Regulile sunt funcții pure (`checks.py`, `age_context.py`, `craniometry.py`, `report.py`), folosite la fel de CLI și de Blender. `workflow.py` le transformă în probleme ale pașilor (`Issue`), iar `workflow_ui.py` doar le desenează. Solverul, pragurile C1–C6 și catalogul nu se ating.

**Tehnologii:** Python și NumPy (mediul `.venv`), Blender 5.0 (`bpy`), pytest, ruff.

**Spec:** [2026-12-22-timely-warnings-design.md](../specs/2026-12-22-timely-warnings-design.md). Se citesc împreună. Recenzia finală a schimbat câteva decizii de mai jos (distanțele, sfatul despre vârstă, butoanele rezultatului offline); valabile sunt cele marcate **[recenzie]** în spec.

## Constrângeri globale

- Lucrul se face în worktree-ul `.claude/worktrees/timely-warnings`, ramura `feature/timely-warnings` din `main` @ `8462434`. Fără merge sau push fără cererea autorului.
- Din același CSV, fața e identică bit cu bit cu cea din 5.3.1.
- Nicio cheie nouă în `state['case']` sau `state['skull']` și nicio valoare implicită schimbată la proprietățile înregistrate: ar schimba amprenta cazurilor semnate. Singura excepție e `skull['craniometry_problem']` (Task 7), care apare numai în stări ce azi dau eroare.
- Mesajele noi sunt avertismente (`warning=True`), cu excepția rândului de distanță incomplet.
- Textele de interfață se scriu în engleză, cu traducerea în `_ro` (`cranio/workflow_ro.py`). Testul fiecărui mesaj nou verifică și `mesaj in _ro`.
- Pașii se numesc prin cheie sau titlu, niciodată prin număr (`tests/test_workflow_steps.py`).
- Datele cazului real nu intră în repository. Fișierele noi au CRLF; cele existente își păstrează terminațiile.
- Fiecare commit se termină cu linia `Co-Authored-By` din instrucțiunile sesiunii.

**Comenzi**, din rădăcina worktree-ului (`$REF` = un folder din scratchpad):

```bash
export GNM_MODEL_PATH="$(pwd -W)/models/gnm_head.npz" PYTHONIOENCODING=utf8
export GNM_EXTERNAL_PYTHON="$(cd ../../.. && pwd -W)/.venv/Scripts/python.exe"; PY="$GNM_EXTERNAL_PYTHON"
"$PY" -m pytest tests -q -p no:cacheprovider
"$PY" -m ruff check cranio addon_v13.py gnm_reconstruct.py tools tests
"$PY" scripts/run_baseline.py --suite examples/regression/suite.json --model models/gnm_head.npz --compare "$REF"
"$PY" tools/build_addon.py        # înainte de verificările Blender
"/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/blender_workflow_checks.py   # BLENDER_WORKFLOW_PASS
"/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/blender_smoke.py            # BLENDER_SMOKE_PASS
```

Suita completă se rulează într-un singur proces: 146 s, față de 263–301 s împărțită în trei procese. **La finalul fiecărei livrări** (după Task 2, 4, 6 și 8): suita completă, ruff, `--compare` → `Matched 2 case(s)` și ambele verificări Blender. În rest, testele fișierelor atinse.

## Puncte de urmărit la review

1. **Fișier de vârstă ales, dar necitit, cu „30” la pasul 1.** Ochii rămân afară, iar pasul 3 cere diagnosticul; vârsta de la pasul 1 nu intră pe tăcute. `test_eye_age_checks` (Task 3) și verificarea instantaneului (Task 4).
2. **Pachet ghidat rulat cu `--case-metadata` de altă vârstă.** Refuz, cu remediul în mesaj. `test_reviewed_package_refuses_another_age` (Task 3).
3. **`--skull` cu un OBJ cu fețe de patru laturi.** Rularea se termină, iar C2 e „neevaluat”. `test_unreadable_bone_never_stops_the_run` (Task 5).
4. **Rezultat offline proaspăt, cu ochii în fit și fișierul de vârstă necitit la lansare.** Nu apare „date modificate”. Verificarea 6 din Task 6.
5. **Marker folosit, dar fără σ.** Același verdict despre mandibulă la pasul 5 și în CLI. `test_cli_and_step_five_agree` (Task 2).

---

### Task 0: Spațiul de lucru și referința

**Decizii**
- Modelul se leagă hard, nu prin junction: ștergerea worktree-ului nu poate atinge originalul.
- Specul și planul sunt netracked în checkout-ul principal. La un merge viitor, copiile de acolo se compară cu cele din ramură și se mută, altfel git refuză merge-ul.

- [ ] Creează worktree-ul și ramura (superpowers:using-git-worktrees), copiază cele două documente și leagă modelul: `mkdir -p models && ln ../../../models/gnm_head.npz models/gnm_head.npz`.
- [ ] Commit `docs: timely warnings design and plan`.
- [ ] Referința înainte de orice cod: suita completă (în checkout-ul principal: `1934 passed, 3 skipped`), ruff `All checks passed!`, `run_baseline.py … --record "$REF"`. Notează totalurile din worktree.

---

## Livrarea 1: mandibula

### Task 1: Regula mandibulei și mesajul de la pasul 5

**Fișiere:** modifică `cranio/checks.py`, `cranio/workflow.py`, `cranio/workflow_ui.py`, `cranio/workflow_ro.py`, `tools/blender_workflow_checks.py`; creează `tests/test_jaw_check.py`, `tools/blender_layout_stub.py`.

**Interfețe (produce)**

```python
# cranio/checks.py
JAW_PAIRS: tuple[tuple[str, str], ...]                # perechile craniu–mandibulă, în ordinea din CONSISTENCY_PAIRS
REFERENCE_DISTANCES_MM: dict[tuple[str, str], float]  # toate cele 40 de perechi, vârfurile din catalog, mm, 2 zecimale
JAW_OPEN: str
def open_jaw_pairs(targets: Mapping[str, Sequence[float]]) -> list[tuple[str, str]]
def pairs_text(pairs) -> str                          # 'Prosthion–Pogonion · Prosthion–Infradentale'
# cranio/workflow.py
Issue(message, label='', warning=False, step='', detail='')   # step: cheia pasului spre care duce butonul; detail: nume și valori, netraduse
def jaw_checks(state) -> Iterator[Issue]              # apelată din review_checks
# cranio/workflow_ui.py
def issue_text(layout, message: str, issues: Sequence[Issue]) -> None   # apelată din StepPanel.draw
# tools/blender_layout_stub.py
class RecordingLayout(HeadlessLayout)                 # .operators: list[(text, operator)]; panel() -> (self, self)
```

**Decizii**
- Regula, verificată pe prototip (`t` = ținte pe etichete canonice):

```python
ratio = {p: math.dist(t[p[0]], t[p[1]]) / REFERENCE_DISTANCES_MM[p] for p in CONSISTENCY_PAIRS if p[0] in t and p[1] in t}
if sum(p not in JAW_PAIRS for p in ratio) < 4:
    return []
middle = median(ratio.values())
long = [p for p in JAW_PAIRS if ratio.get(p, 0.) > 1.2 * middle]
return long if len(long) >= 2 else []
```

- `jaw_checks` ia țintele din `guided_solver.observations_from_state` (import local, numai rândurile cu `target`). E deja regula CLI-ului pentru σ și normală, deci nu se scrie a treia oară. Un `vertex` lipsă se înlocuiește cu 0: regula nu-l folosește, iar pasul 5 nu are nevoie de modelul GNM. Rulează la fiecare desenare, deci un rând completat pe jumătate se sare, nu ridică eroare. Bifa „Mandible articulated with cranium” nu se citește și nu se schimbă.
- `JAW_OPEN` = `'The mandible seems open: the distances below, between cranium and mandible, are much longer than on the GNM reference. Check the mandible articulation at the Skull step. If the mandible is fused to the cranium in the mesh, separate it first. If the occlusion is correct, check the placement of these markers.'` Varianta română e cea din spec 4.1.
- `issue_text` caută întâi mesajul întreg în traduceri; dacă lipsește, păstrează împărțirea la `', '` de azi. Apoi scrie fiecare `detail` și, pentru `step`, un buton `GO` cu titlul pasului.

- [ ] **Teste** în `tests/test_jaw_check.py`:

```python
OPEN = [('Prosthion', 'Pogonion'), ('Prosthion', 'Infradentale')]
CRANIAL = [p for p in CONSISTENCY_PAIRS if p[0].rsplit('_', 1)[0] == p[1].rsplit('_', 1)[0] and p[0] not in MANDIBULAR_LANDMARKS]

def targets(pr_pog, n_pog, n_me, pr_id, cranial=6):
    """Ținte sintetice cu aceste rapoarte față de referință; perechile craniene stau exact la referință."""
    ref, out = REFERENCE_DISTANCES_MM, {}
    for n, (a, b) in enumerate(CRANIAL[:cranial]):
        out[a], out[b] = [-ref[a, b] / 2, 100. + n, 0.], [ref[a, b] / 2, 100. + n, 0.]
    r1, r2, span = pr_pog * ref['Prosthion', 'Pogonion'], n_pog * ref['Nasion', 'Pogonion'], 70.
    y = (r2**2 - r1**2 + span**2) / (2 * span)      # Pogonion: intersecția cercurilor din Nasion și Prosthion
    out.update(Nasion=[0., 0., 0.], Prosthion=[0., -span, 0.], Pogonion=[0., -y, math.sqrt(r2**2 - y**2)],
               Menton=[0., -n_me * ref['Nasion', 'Menton'], 0.],
               Infradentale=[0., -span - pr_id * ref['Prosthion', 'Infradentale'], 0.])
    return out

@pytest.mark.parametrize('ratios, expected', [
    ((1.47, 1.19, 1.14, 2.69), OPEN), ((1.28, 1.13, 1.10, 2.21), OPEN),   # deschisă; după o închidere de 4°
    ((1.09, 1.06, 1.04, 1.81), []), ((1., 1., 1., 2.), []),               # după 8,2°; o singură pereche lungă
    ((.6, .6, 1., 1.), []), ((1., 1., 1., 1.), [])])                      # perechi scurtate; normală
def test_rule(ratios, expected):
    assert open_jaw_pairs(targets(*ratios)) == expected
```

  - `cranial=2` → `[]`, `cranial=3` → `OPEN` (Nasion–Prosthion e a patra pereche); coordonate ×1,3 → `OPEN`; fără Pogonion, Menton și Infradentale → `[]`.
  - `JAW_PAIRS` are exact cele patru perechi din spec 4.1. Cu `GNM_MODEL_PATH`: fiecare valoare din tabel e distanța din modelul oficial, rotunjită la 2 zecimale, iar fața medie dă `[]`.
  - Stare: `ready_state_data()` plus `target`, `bone`, `normal`, `weight=1.` pe etichetele din `targets(...)`. `review_checks` dă exact un `Issue` cu `JAW_OPEN`: `warning=True`, `step='skull'`, `label=''`, `detail == pairs_text(OPEN)`; `require_ready(state, through='marker_checks')` trece. Același rezultat cu alt vârf la Infradentale; niciun mesaj cu Pogonion exclus sau cu `sigma_n=None`.
  - Fără GNM: toate rândurile cu `vertex=None` și `donor_verified=False` → tot `OPEN`. Rânduri pe jumătate completate (`target=None`, `bone=None`, normală zero, σ 0) → nicio excepție.
- [ ] Rulează → FAIL (`cannot import name 'open_jaw_pairs'`); implementează; → PASS, împreună cu `tests/test_workflow*.py`.
- [ ] **Blender** (`tools/blender_workflow_checks.py`): `issue_text(RecordingLayout(), …)` scrie textul, rândul cu perechi și un buton `GO` cu `step == workflow.number('skull')`; în limba `ro_RO` textul e cel românesc; un mesaj vechi cu virgulă rămâne tradus pe bucăți.
- [ ] Commit `feat(workflow): warn at the marker checks when the mandible seems open`.

### Task 2: Același verdict în CLI și în raport

**Fișiere:** modifică `cranio/checks.py`, `cranio/pipeline.py:512-528`, `cranio/report.py` (raportul JSON), `docs/MANDIBLE_ARTICULATION.md`, `tests/test_jaw_check.py`.

**Interfețe:** consumă `open_jaw_pairs`, `pairs_text`, `JAW_OPEN`. Produce `checks.placement_warnings(rows, suspect, jaw_pairs) -> list[str]` și `report['jaw_open_pairs']: list[[str, str]]` (cheie de nivel întâi, `[]` când regula nu se aplică).

**Decizii**
- Textul per marker rămâne cel de azi, mutat din `pipeline.py`. Când regula se aplică, primul avertisment e `JAW_OPEN` urmat de `pairs_text`; pierd mesajul „suspected of misplacement” numai markerii ale căror perechi suspecte sunt toate în `JAW_PAIRS` cu `dev > 0`.
- Tabelul de perechi și jurnalul rămân neschimbate.
- `docs/MANDIBLE_ARTICULATION.md` spune ce înseamnă avertismentul și că o deschidere mică poate trece neobservată.

- [ ] **Teste**
  - `test_placement_warnings`: rânduri suspecte Pr–Pog +45%, Pr–Id +130%, Zygion–Zygion +25%, Nasion–Menton −26%. Cu `OPEN`: un `JAW_OPEN`, apoi numai Menton, Nasion, Zygion_Left, Zygion_Right. Cu `[]`: exact textele de azi, pentru toți.
  - `test_cli_and_step_five_agree` (integrare, modelul oficial): markerii catalogului pe fața medie, cei mandibulari rotiți cu 8° în jurul axei Porion–Porion; CSV v4 din `exported_rows(state)`, fără `meta['workflow']`, cu σ lipsă scris ca celulă goală. Cazuri: neschimbat → `OPEN`; alt vârf la Infradentale → `OPEN`; Pogonion fără σ → `[]`. De fiecare dată `report['jaw_open_pairs']` corespunde cu `detail`-ul din `jaw_checks(state)`.
  - În cazul neschimbat, niciun „Marker suspected of misplacement” pentru Prosthion, Pogonion, Infradentale, Nasion, Menton; cu Zygion_Right mutat 40 mm lateral (osul și pielea), mesajul lui apare.
- [ ] FAIL → implementează → PASS → verificările de final de livrare.
- [ ] Commit `feat(pipeline): name the open mandible instead of suspecting its markers`.

---

## Livrarea 2: vârsta de la pasul 1

### Task 3: Vârsta, partea pură și CLI-ul

**Fișiere:** modifică `cranio/age_context.py`, `cranio/tissue_context.py`, `cranio/pipeline.py`, `cranio/workflow.py`, `cranio/workflow_ro.py`, `tests/test_age_context.py`, `tests/test_guided_solver.py`, `tests/test_pipeline_constructions.py`; creează `tests/test_eye_age_checks.py`.

**Interfețe (produce)**

```python
# cranio/age_context.py
STEP_METHOD = 'Operator-declared interval, Case step'
def parse_years(text: str) -> list[int] | None
def step_estimate(text: str) -> dict | None            # schema închisă: range_years, method=STEP_METHOD, source=textul, reviewed=False
def is_step_estimate(estimate: dict | None) -> bool
def years_text(bounds) -> str                          # '30' sau '30–35'
# cranio/workflow.py
def eye_age_checks(state) -> Iterator[Issue]           # apelată din craniometry_checks
```

**Decizii**
- Formatul citit, fullmatch, fără deosebire de majuscule: `\s*(\d{1,3})(?:\s*[-–—]\s*(\d{1,3}))?\s*(?:years?|yrs?|ani)?\s*`, cu limite crescătoare de cel mult 120.
- `resolve()`: când exact una dintre cele două declarații vine de la pasul 1, câștigă cealaltă dacă are `range_years`; altfel rămâne pasul 1. Două declarații documentate diferite dau eroarea de azi.
- `describe_age` adaugă un avertisment când intervalul înlocuit diferă: `Case step age 30 replaced by the documented case age 30–35`.
- `with_case_metadata` urmează aceeași regulă. Dacă vârsta din CSV e de la pasul 1, `metadata['workflow']['skull']` conține `eye_age_range_years`, iar fișierul dă alt interval, ridică `ValueError` cu remediul: `Run without --case-metadata, or choose the file as Age assessment JSON in Blender, run diagnostics again and export`. Restul CSV-urilor se comportă ca azi.
- În `pipeline.py`, când motivul unui ochi rămas afară e `age not declared`, avertismentul `EYES_LEFT_OUT` se termină cu `. Enter the age in years at the Case step before the export, or pass --case-metadata`.
- `eye_age_checks` citește numai `case['age_range']` și `skull['eye_age_range_years']`; fără a doua cheie nu dă nimic:

| `eye_age_range_years` | Textul de la pasul 1 | `Issue(warning=True)` |
|---|---|---|
| `None` | necitit | `Eyes in the fit: no age in years. Enter it at the Case step (30 or 30-35). If an age file is chosen, run diagnostics to read it`, `step='case'` |
| `None` | citit | `Eyes in the fit: the chosen age file is not read or has no range. Run diagnostics to read it, or clear the file to use the Case step age` |
| prezent | citit, fără niciun an comun | `The Case step and the age file name different ages. The eyes use the file`, `step='case'`, `detail='30 · 50–60'` |
| orice altă combinație | | nimic |

- [ ] **Teste**

```python
@pytest.mark.parametrize('text, years', [('30', [30, 30]), (' 30-35 ', [30, 35]), ('30–35 ani', [30, 35]), ('30 — 35', [30, 35]),
                                         ('30 years', [30, 30]), ('18-95 Yrs', [18, 95]), ('120', [120, 120])])
def test_step_text_is_read(text, years):
    assert parse_years(text) == years and validate_estimate(step_estimate(text))['range_years'] == years

@pytest.mark.parametrize('text', ['', 'undeclared', 'adult', '>50', '50+', '35-30', '30 35', '3035', '121', '30-', '30.5', 'circa 30'])
def test_step_text_is_never_guessed(text):
    assert parse_years(text) is None and step_estimate(text) is None
```

  - `test_documented_age_replaces_the_step_age`: estimarea rezolvată e cea documentată (30–35), iar avertismentul numește `30` și `30–35`. `test_case_file_without_range_keeps_the_step_age`. `test_reviewed_package_refuses_another_age`: `match='run diagnostics again'`; cu același interval trece. Testele de conflict existente rămân neschimbate.
  - `test_eye_age_checks`: rândurile tabelului, plus `('30-55', [50, 60])`, `('declared', [30, 50])` și cheia absentă → nimic; `require_ready` trece în toate cazurile.
  - `test_pipeline_constructions.py`: `_run(age=step_estimate('30'))` și `_run(age=dict(AGE, range_years=[30, 30]))` dau vârfuri identice și ambii ochi `in_fit`; cu `age=None`, avertismentul ochilor se termină cu remediul.
  - `test_guided_eyes_equal_cli_on_exported_csv`: parametrizat și cu `step_estimate('30')`, `age=(30, 30)`, `eye_age_reviewed=False`; fața rămâne bit cu bit aceeași.
- [ ] FAIL → implementează → PASS.
- [ ] Commit `feat(age): the Case step age can open the eye rule`.

### Task 4: Vârsta în Blender

**Fișiere:** modifică `cranio/blender_tissue.py`, `cranio/blender_workflow.py`, `cranio/blender_craniometry.py` (`GNM_PT_eyes`), `addon_v13.py` (`_export_markers`), `cranio/workflow_ro.py`, `tools/blender_constructions_checks.py`, `docs/AGE_CONTEXT.md`, `docs/NOSE_EYE_CONSTRUCTIONS.md`, `docs/GHID_RO.md`.

**Interfețe:** consumă `step_estimate`, `KEY`, `years_text`. Produce `blender_tissue.export_age_metadata(scene) -> dict`.

**Decizii**
- `_declared_estimate(scene)`: fără fișier ales → `step_estimate(scene.workflow.age_range)` (o scenă fără `workflow` → `None`); cu fișier ales → ca azi, nimic până nu e citit. Live, previzualizarea manuală, diagnosticul și Finalize citesc deja prin ea.
- `export_age_metadata` = `scene_age_metadata(scene)`, iar fără fișier și cu ochii în fit `{KEY: estimarea}`. O folosește `_export_markers`; Apply din tabelele de țesut păstrează `scene_age_metadata`.
- `GNMWorkflow.age_range` primește `description` cu formatul citit și `update=age_changed`, care cere refit pentru scena proprietății (`self.id_data`) numai cu ochii în fit.
- Panoul ochilor scrie vârsta și originea: `Age for the eyes: 30 years (Case step)`, `… (age file)`, `Age for the eyes: age file not read; run diagnostics`, `Age for the eyes: enter the years at the Case step (30 or 30-35)`.
- Documentele: excepția de la „conflict” din `AGE_CONTEXT.md:45-52`; vârsta de la pasul 1 în `NOSE_EYE_CONSTRUCTIONS.md:66-72, 82-88, 122` și în `GHID_RO.md:45-46`; peste tot, că vârsta nu îmbătrânește fața.

- [ ] **Verificări Blender** în `tools/blender_constructions_checks.py`, pe rând FAIL → PASS:
  1. `check_snapshot_eye_observations`: fără fișier și cu `'30'` → `declared_age_range == (30, 30)`, `declared_age_reviewed is False`, două observații; `'12-15'` → motivul „declared age below 18 years”; cu fișierul ales și necitit și `'30'` scris → rămâne `age not declared`.
  2. Editarea câmpului cheamă `_request_refit` o dată cu ochii în fit și niciodată fără ei.
  3. `check_guided_eyes`: starea are `eye_age_range_years == [30, 30]` și aceleași observații ca live.
  4. `check_c6_eyes` rulează și cu vârsta de la pasul 1: CSV-ul poartă `step_estimate('30')`, iar CLI-ul pe pachet dă aceeași față bit cu bit.
  5. Export fără ochi în fit: metadatele CSV nu conțin `age_at_death_estimate`.
- [ ] Verificările de final de livrare. Commit `feat(addon): the eye rule reads the Case step age`.

---

## Livrarea 3: rezultatul offline

### Task 5: C2 în raportul offline

**Fișiere:** modifică `cranio/pipeline.py`, `cranio/report.py`, `tools/blender_smoke.py:282`, `tests/test_pipeline_skull_follow.py`, `tests/test_quality.py`.

**Interfețe:** produce `report['skin_in_bone'] = {'count': int | None, 'reason': str | None, 'tolerance_mm': 0.05, 'within_mm': 30.0}` (cheie de nivel întâi, mereu prezentă).

**Decizii**
- Fără `cfg.skull` → `count=None` și motivul. Cu „pielea urmărește craniul” → `step3['c2_after']`, fără recalcul. Altfel `c2_count(model, v_final, index_for(_skull_follow_bone(cfg)))`. Blocul acesta, și numai el, prinde orice `Exception` → `count=None`, cu tipul și mesajul ei ca motiv: numărul e informativ și nu are voie să oprească o rulare.
- Raportul TXT primește o linie numai cu `--skull` și fără secțiunea „pielea urmărește craniul”, care are deja C2: `Skin in bone: 1 skin_exterior vertices more than 0.05 mm inside the bone, within 30 mm` sau `Skin in bone: not assessed (<motivul>)`.
- `offline_qc_summary`: cu cheia nouă scrie `skin in bone: 1` sau `skin in bone: not assessed` în locul lui `bone clearance not assessed`; `bone clearance sample count: N` rămâne când există. Rapoartele vechi, fără cheie, păstrează textul de azi.

- [ ] **Teste** pe `sphere_case`: `count == _inside(index, out) > 0`; cu `--skull-follow`, `count == c2_after`, cu `c2_count` înlocuit de o funcție care ridică eroare; `test_unreadable_bone_never_stops_the_run`, parametrizat cu un cub OBJ cu fețe de patru laturi (`ValueError`), un model fără `skin_exterior` (`KeyError`) și un `c2_count` care ridică `RuntimeError` → cod 0, `count is None`, `reason` nevid. `test_quality.py`: cele trei forme ale rezumatului.
- [ ] FAIL → implementează → PASS; `blender_smoke.py:282` așteaptă `skin in bone: not assessed`.
- [ ] Commit `feat(report): count skin vertices inside the supplied bone`.

### Task 6: Rezultatul offline în panou

**Fișiere:** modifică `cranio/report.py`, `addon_v13.py` (`GNMSettings`, `_offline_poll`, `GNM_OT_run_offline`), `cranio/blender_workflow.py`, `cranio/workflow_ui.py`, `cranio/workflow_ro.py`, `tools/blender_smoke.py`; creează `tests/test_offline_summary.py`, `tools/blender_offline_result_checks.py`.

**Interfețe**

```python
# cranio/report.py; consumă jaw_open_pairs (Task 2) și skin_in_bone (Task 5)
def offline_summary(report: dict) -> dict
# {'schema': 1, 'jaw_open': [[a, b], …], 'acceptance': {'c1': {'status': …}, …, 'c6': …, 'flags': […]} | None,
#  'blocking_markers': […], 'skin_in_bone': int | None, 'warnings': […]}
# cranio/blender_workflow.py
def offline_inputs(scene, state) -> str
# cranio/workflow_ui.py
def offline_result(layout, context, state) -> None     # după liniile cu offline_status
# tools/blender_offline_result_checks.py
def run_offline_result_checks(addon, scene, folder)    # din blender_smoke.py, după rularea externă
```

**Decizii**
- `warnings` nu conține mesajele `Acceptance …` și nici pe cel despre mandibulă. Un raport 5.3.1, fără cheile noi, dă `jaw_open=[]` și `skin_in_bone=None`.
- `offline_inputs` = `workflow.digest` peste `case`, `skull`, `markers`, `settings` din stare și peste `gnm_live` (`identity_subspace`, `prior_strength`, `prior_sex`, `prior_ethnicity`, `prior_weight`, `prior_dir`), `gnm_settings` (`offline_dense`, `profile_enabled`, `profile_path`), `gnm_skull_follow` (`enabled`, `radius_mm`, `background_path`). Nu citește fișiere, fiindcă rulează la fiecare desenare.
- Se calculează după `_export_markers` și înainte de `start_pipeline`, pe `snapshot(scene, verify_placements=True)`, și se ține în `_OFFLINE['inputs']`. Dacă nu se poate calcula, rularea pornește oricum, amprenta rămâne goală și panoul nu spune nimic despre actualitate: lansarea nu primește o condiție nouă.
- `GNMSettings.offline_summary` (StringProperty ascuns) primește la import rezumatul, numele folderului și amprenta. Se golește când pornește un proces, inclusiv comparația de prior, care nu scrie rezumat; o lansare refuzată nu-l atinge.
- Panoul, cu textele `Offline fit <folder>`, `The mandible seems open`, `Skin vertices in bone: 1` (sau `not assessed`) și `Other warnings (6)`: folderul, mandibula cu buton spre `skull`, `acceptance()`, câte un buton pentru fiecare marker din `blocking_markers` („Reposition or exclude” → `marker_checks`; etichetele din `EYE_LABELS` → `craniometry`), numărul C2, secțiunea închisă cu celelalte avertismente. „Previous result · inputs changed” apare numai dacă niciun marker nu are `placement_issue == 'Checking placement source'`. Un rezumat gol sau JSON stricat nu desenează nimic.

- [ ] **Teste pure**: `offline_summary` pe un raport complet, pe unul fără cheile noi și pe unul fără `acceptance`; rezultatul e serializabil cu `allow_nan=False`.
- [ ] **Verificări Blender**
  1. După rularea externă: folderul și criteriile sunt desenate, fără „inputs changed”.
  2. `prior_strength` schimbat → apare; readus → dispare.
  3. Rezumat injectat cu C1 `flag`, `blocking_markers=['Nasion', <ochiul stâng>]`, C2 = 1 și perechile mandibulei → textele și cele trei destinații ale butoanelor.
  4. Un marker cu „Checking placement source” → nicio afirmație despre actualitate.
  5. Rezumat `''` și `'{'` → nimic desenat, nicio eroare.
  6. Ochii în fit, σ puse, fișier de vârstă ales și necitit, a doua rulare → fără „inputs changed” imediat după import. Verificarea cere întâi ca `eye_age_range_years` să existe și să fie `None` înainte de lansare, apoi completat; altfel ar trece fără să testeze nimic (e nevoie de `case_id`).
  7. O lansare refuzată păstrează rezumatul; una pornită îl golește, iar anularea nu-l readuce. Aceeași lansare rulează cu `offline_inputs` înlocuit de o funcție care ridică `ValueError` și pornește totuși.
- [ ] FAIL → implementează → PASS → verificările de final de livrare. Commit `feat(addon): show the offline result in the panel`.

---

## Livrarea 4: distanțele și documentația

### Task 7: Distanțele craniometrice

**Fișiere:** modifică `cranio/craniometry.py`, `cranio/workflow.py`, `cranio/blender_workflow.py`, `cranio/blender_craniometry.py`, `cranio/workflow_ui.py`, `cranio/pipeline.py`, `cranio/workflow_ro.py`, `tools/blender_craniometry_checks.py`, `tests/test_guided_solver.py`; creează `tests/test_bone_length_targets.py`.

**Interfețe (produce)**

```python
# cranio/craniometry.py
BONE_LENGTH_TOLERANCE_MM = .5
BONE_LENGTH_TARGET: str; ZERO_BONE_OFFSET: str
def bone_length_targets(document: dict) -> list[tuple[str, str]]      # [(mesajul, 'zy-zy · 120.00 mm')]
# cranio/workflow.py
CRANIOMETRY_INCOMPLETE: str
# cranio/blender_workflow.py
def snapshot(scene, *, verify_placements=False, verify_donor=False, method=None, draft=False)
```

**Decizii**
- **Rând incomplet.** Cu `draft=True`, folosit numai de cele două `draw` din `workflow_ui.py`, un `ValueError` din `_craniometry_document` devine `skull['craniometry_problem']`, iar `craniometry_checks` îl dă ca `Issue(CRANIOMETRY_INCOMPLETE, detail=motivul)`, blocant. Fără `draft`, `snapshot` ridică eroarea ca azi, deci previzualizarea, diagnosticul, Next step și exportul refuză. Cheia stă în `skull` ca un diagnostic vechi să nu pară actual.
- **Modul.** `GNMCranialBinding.enabled` primește `update=binding_enabled`: la bifare, dacă `not self.is_property_set('target_mode')`, pune `reviewed_prediction`, apoi face ce face azi `changed`. Valoarea implicită rămâne `skin_markers`; eticheta ei primește „(refused by the fit)”, iar un rând activ cu acest mod are sub câmp un text `ERROR`.
- **Ținta egală cu osul.** `bone_length_targets` ia legăturile active `reviewed_prediction` cu os măsurat și |țintă − os| ≤ 0,5 mm și rândurile `donor_distances` fără `issue`, cu `bone_mm` și |corecție| ≤ 0,5 mm. În ambele cazuri, numai perechile dreapta–stânga (același cod, cu `_R` și `_L`): acolo țesutul se adaugă la ambele capete. La `n-ns` el stă perpendicular pe distanță, deci egalitatea poate fi corectă. Un document invalid dă `[]`: eroarea lui o spune fitul. Pasul 3 dă câte un `Issue(warning=True)`, iar CLI-ul câte un avertisment `f'{mesaj}: {detaliu}'`.
- Textele, în ordinea constantelor `BONE_LENGTH_TARGET`, `ZERO_BONE_OFFSET`, `CRANIOMETRY_INCOMPLETE`: `The predicted skin distance equals the bone length, so the skin would be pulled to the bone width without tissue thickness. Enter the skin prediction or turn the distance off`; `The bone-to-skin adjustment is 0, so the skin would be pulled to the bone length without tissue thickness. Enter the adjustment or turn the distance off`; `A craniometry entry is incomplete or invalid. The preview, diagnostics and export wait for it`.

- [ ] **Teste pure** pe `reviewed_case()` și `donor_row()` din `tests/test_chords.py` (osul are 120 mm): ținta 120 și 120,5 → un mesaj; 120,6 și 123 → niciunul; rând dezactivat → niciunul. Distanță liberă între `eu_R` și `eu_L`: corecție 0 → un mesaj; +3 → niciunul; corecție 0 între `n` și `ns` sau fără `endpoints` → niciunul. Legătura `n-ns` cu ținta egală cu osul → niciunul. În `craniometry_checks` sunt avertismente. `craniometry_problem` dă un `Issue` blocant și schimbă `input_digest`. În CLI, pe `chord_case` din `tests/test_guided_solver.py` cu ținta `eu-eu` egală cu osul, avertismentul apare o dată, iar coarda rămâne în fit.
- [ ] **Verificări Blender** (`tools/blender_craniometry_checks.py`)
  1. Rând nou bifat → `reviewed_prediction`, `target_mm == 0`; rând cu `skin_markers` ales explicit → rămâne; rândurile neatinse → `input_digest` neschimbat.
  2. Rând bifat și incomplet → panoul principal și pasul 3 se desenează, cu motivul exact; `diagnose(scene)` ridică `ValueError`; după completare, problema dispare.
- [ ] FAIL → implementează → PASS. Commit `fix(craniometry): an unfinished distance is an issue, not a blank panel` și `feat(craniometry): warn when a skin distance equals the bone`.

### Task 8: Documentația, versiunea, verificarea finală

- [ ] Corectează documentele:

| Fișier | Corecție |
|---|---|
| `README.md:6` | greutățile GNM la pasul 6; craniometria și distanțele la pasul 3; sistemul de referință și articulația la pasul 2 |
| `docs/CRANIOMETRY.md:7-17` | craniometria la pasul 3, donorul și previzualizarea la pasul 6; fără comutatorul retras „Use in statistical fit”; ținta nu e lungimea osului |
| `docs/MARKERS.md:125` | confirmarea adâncimilor vechi la pasul 4 |
| `docs/EXTENDED_BONE_REFERENCES.md:28,33` | punctele craniometrice la pasul 3 |
| `docs/FLUX_V21_RO.md:25` | orice distanță activă intră în fit cu σ ei |
| `docs/GHID_RO.md`, `CHANGELOG.md` | cele patru livrări, pe înțelesul utilizatorului; ce scene cer un diagnostic nou (spec 4.5) |

- [ ] Commit `docs: step numbers, distances and the offline result`.
- [ ] Versiunea 5.4.0 / add-on 23.1.0 în `CHANGELOG.md`, `CITATION.cff`, `README.md`, `addon_v13.py`, `cranio/__init__.py`, `docs/GHID_RO.md`, `docs/INSTALL.md`. Commit `release: 5.4.0 / add-on 23.1.0`.
- [ ] Verificările de final de livrare, pe ZIP-ul nou.
- [ ] **Cazul real, local, pe copii în scratchpad.** Scena cazului nu se deschide și nu se scrie direct.
  1. Același `markers.csv` și aceleași fișiere, în checkout-ul principal și în worktree → `face.obj` identic octet cu octet. Raportul nou: perechile Prosthion–Pogonion și Prosthion–Infradentale, niciun „suspected of misplacement” pentru Prosthion, Pogonion, Infradentale sau Nasion, `skin_in_bone.count == 1`.
  2. Starea scenei în cele două versiuni diferă numai prin `skull.eye_age_range_years` (`[30, 30]` în loc de `None`) și `skull.eye_age_reviewed`. Cu ochii scoși din fit, `input_digest` e identic.
  3. Pasul 5 arată avertismentul despre mandibulă.
- [ ] `graphify update .`, commit separat `chore(graphify): refresh code graph`.
- [ ] Raportează autorului ce s-a verificat și ce nu: panourile de la pașii 1, 3, 5 și 6 sunt verificate în fundal, nu interactiv.
