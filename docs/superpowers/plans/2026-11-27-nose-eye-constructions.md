# Construcțiile pentru nas și ochi: plan de implementare

> **Pentru agenții care execută planul:** SUB-SKILL OBLIGATORIU: folosește superpowers:subagent-driven-development (recomandat) sau superpowers:executing-plans, task cu task. Pașii folosesc căsuțe (`- [ ]`) pentru urmărire.

**Scop:**
- Nasul: construcțiile Gerasimov, Rynn 2010 și Tedeschi-Oliveira devin vizibile și comparabile cu fața fitată.
- Ochii: se așază în fit după Guyomarc'h 2012, cu σ declarat de utilizator.

**Arhitectură:**
- Geometrie pură NumPy în `cranio/constructions/`.
- Reguli în `cranio/rules/`, cu o poartă de verificare pe registru (`use='diagnostic'` sau `'fit'`).
- Un adaptor transformă predicția Guyomarc'h în `solver.Observation`, fără nicio schimbare în solver.
- CLI-ul și Blender apelează aceeași funcție. Blender desenează construcțiile într-un strat propriu.

**Tehnologii:** Python 3 + NumPy; pytest; Blender 5.0 pentru verificările din `tools/blender_*_checks.py`.

**Spec:** `docs/superpowers/specs/2026-11-27-nose-eye-constructions-design.md` (aprobat de autor la 27.11.2026). Citește-l înaintea oricărui task: planul argumentează din el.

## Constrângeri globale

- **Pornire:** abia după ce `feature/unified-statistical-solver` a intrat în `main`. Ramura nouă, `feature/nose-eye-constructions`, se creează din `main`.
- Python + NumPy, fără dependențe noi (fără SciPy). Blender 5.0. Modelul GNM v3 oficial, SHA-256 `e3710378cbf8c765f79a9cef5732376fc995f52b5541195e8945dacaaa5c43de`, 17821 de vârfuri.
- Fișierele din repo au terminații CRLF (`core.autocrlf` = `false`). Fișierele noi se scriu tot cu CRLF.
- **Nicio valoare tisulară sau σ implicită.** σ-urile pentru ochi vin doar din documentul de craniometrie. SEE-urile publicate (1,4 / 1,3 / 2,3 mm) apar doar ca text de referință.
- **Determinism:** aceleași intrări dau aceleași observații și aceleași vârfuri bit cu bit, în CLI și în Blender, în același runtime. Între runtime-uri, diferența maximă admisă pe vârfuri e ≤ 0,001 mm.
- Previzualizarea live rămâne ≤ 100 ms.
- Folderul `Forensic-Craniofacial-Approximation-Validation-Tool-basics/` nu se importă, nu se copiază și nu se comite.
- **Testele:** `.venv\Scripts\python.exe -m pytest tests -q`. Testele cu modelul oficial au markerul `integration` și cer `GNM_MODEL_PATH`.
- După fiecare task care schimbă cod, rulează `graphify update .`.
- Mesajele de commit se termină cu `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Sursa punctelor pentru nas [decizie de plan]:** pozițiile osoase ale markerilor (`bone_positions_mm`, chei = ID-uri din catalog), ca la Gerasimov azi. Spec-ul nu fixează sursa pentru nas; ochii folosesc numai craniometria (spec 5.5).

## Puncte de urmărit la review

Cazuri pe care spec-ul le implică, dar nu le acoperă explicit. Fiecare are un test în task-ul indicat.

1. **Puncte craniometrice stânga/dreapta inversate**, de exemplu `ec_L` plasat pe orbita dreaptă. Construcția refuză (`ValueError`, mesaj cu „lateral”), iar adaptorul raportează eroarea, fără să oprească rularea. Testele: Task 2 `test_swapped_sides_raise`, Task 7 `test_construction_error_reported_not_raised`.
2. **Orbită în afara eșantionului articolului** (unități greșite sau o orbită atipică). Predicția se calculează, dar notele numesc măsura și intervalul din Tabelul 3. Testul: Task 2 `test_out_of_sample_range_is_noted`.
3. **Doar o orbită completă.** Ochiul ei intră în fit; celălalt e raportat cu punctele lipsă sau refuzate. Testele: Task 2 `test_one_complete_side`, Task 7 `test_refused_point_names_reason`.
4. **Un singur σ introdus din două.** Nu se creează nicio observație pentru ochi, iar motivul este `sigma not entered`. Testul: Task 7 `test_sigma_not_entered`.
5. **`--exclude-outliers` elimină o observație de ochi.** Rândul ochiului devine `excluded`, cu z-ul lui, iar minimul de 4 markeri nu numără ochii. Testele: Task 8 `test_marker_count_ignores_eye_observations` și `test_excluded_eye_is_reported`.

---

### Task 0: Ramura și documentele

**Fișiere:** spec-ul și acest plan, deja scrise în `docs/superpowers/` (netracked).

- [ ] **Pasul 1:** Verifică faptul că `git log main --oneline` conține commit-urile solverului unificat (`feat(addon): live fit, finalize and CSV v4 export on the unified solver`). Dacă nu le conține, oprește-te și anunță.
- [ ] **Pasul 2:** `git switch -c feature/nose-eye-constructions main`
- [ ] **Pasul 3:** Pune în commit cele două documente.

```bash
git add docs/superpowers/specs/2026-11-27-nose-eye-constructions-design.md docs/superpowers/plans/2026-11-27-nose-eye-constructions.md
git commit -m "docs: nose and eye constructions design and plan"
```

---

### Task 1: Tipurile `Construction` și geometria de reper

**Fișiere:**
- Creezi: `cranio/constructions/__init__.py`, `cranio/constructions/frames.py`
- Test: `tests/test_constructions_frames.py`

**Interfețe**
- Folosește: `cranio.restoration.fit_reference_plane(points) -> (centre, normal, rms)`.
- Produce, în `cranio/constructions/__init__.py`:
  - `Primitive(name: str, kind: str, role: str, coordinates: tuple[tuple[float, float, float], ...])`, dataclass înghețată.
    - `kind` ∈ `('point', 'segment', 'plane')`; `role` ∈ `('input', 'axis', 'measure', 'prediction')`.
    - `coordinates`: un punct pentru `point`, două pentru `segment`, `(origin, unit_normal)` pentru `plane`.
  - `Construction(method: str, predicted: dict[str, tuple[float, float, float]], primitives: tuple[Primitive, ...], axes: dict[str, tuple[float, float, float]], measures: dict[str, float], missing: tuple[str, ...], notes: tuple[str, ...])`, dataclass înghețată, cu `as_dict() -> dict` compatibil JSON.
- Produce, în `frames.py`:
  - `EPS = 1e-9`;
  - `unit(v, name: str) -> np.ndarray`: `ValueError(f'{name}: zero-length direction')` dacă norma e < EPS;
  - `mean_plane(points) -> tuple[np.ndarray, np.ndarray, float]`: (centru, normală unitară, rms), prin `fit_reference_plane`;
  - `plane_through(a, b, c) -> tuple[np.ndarray, np.ndarray]`;
  - `project_onto_plane(v, normal) -> np.ndarray`;
  - `solve_planes(normals, offsets) -> np.ndarray`: rezolvă `normals @ x = offsets`; `ValueError('planes do not intersect in one point')` dacă |det| < 1e-9.

- [ ] **Pasul 1: Scrie testele care pică.**

```python
def test_construction_is_frozen_and_serializable():
    c = Construction('m', {'p': (1., 2., 3.)}, (Primitive('p', 'point', 'prediction', ((1., 2., 3.),)),),
                     {'anterior': (0., 1., 0.)}, {'X': 1.5}, (), ('n',))
    with pytest.raises(FrozenInstanceError):
        c.method = 'x'
    assert json.loads(json.dumps(c.as_dict()))['predicted']['p'] == [1., 2., 3.]

def test_mean_plane_of_coplanar_points():
    centre, normal, rms = mean_plane([(-60, 0, 0), (60, 0, 0), (-35, 70, 0), (35, 70, 0)])
    assert rms == pytest.approx(0, abs=1e-12) and abs(normal[2]) == pytest.approx(1)

def test_plane_through_collinear_raises():
    with pytest.raises(ValueError):
        plane_through((0, 0, 0), (1, 0, 0), (2, 0, 0))

def test_solve_planes_axis_aligned():
    assert solve_planes(np.eye(3), [1., 2., 3.]).tolist() == [1., 2., 3.]

def test_solve_planes_parallel_raises():
    with pytest.raises(ValueError, match='one point'):
        solve_planes([[0, 0, 1], [0, 0, 1], [1, 0, 0]], [0, 1, 2])
```

- [ ] **Pasul 2:** `.venv\Scripts\python.exe -m pytest tests/test_constructions_frames.py -q`. Rezultat așteptat: FAIL (`ModuleNotFoundError: cranio.constructions`).
- [ ] **Pasul 3:** Implementează tipurile și funcțiile cu semnăturile de mai sus.
- [ ] **Pasul 4:** Rulează din nou testul. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(constructions): construction types and frame geometry`.

---

### Task 2: Guyomarc'h 2012 (construcția pentru ochi)

**Fișiere:**
- Creezi: `cranio/constructions/eyes.py`
- Test: `tests/test_constructions_eyes.py`

**Interfețe**
- Folosește Task 1.
- Produce:
  - `GUYOMARCH_CODES = ('po_R', 'po_L', 'or_R', 'or_L', 'd_R', 'd_L', 'ec_R', 'ec_L', 'sk_R', 'sk_L', 'dlom_R', 'dlom_L')` și `FH_CODES = ('po_R', 'po_L', 'or_R', 'or_L')`;
  - `SI_FRACTION = 0.441`, `ML_FRACTION = 0.576`, `AP_FRACTION = 0.513`;
  - `SAMPLE_RANGE_MM = {'OBH_R': (29.0, 44.1), 'OBH_L': (28.4, 45.6), 'OBB_R': (33.0, 45.3), 'OBB_L': (33.2, 45.6)}`;
  - `PUBLISHED_SEE_MM = {'superoinferior': 1.4, 'mediolateral': 1.3, 'anteroposterior': 2.3}`;
  - `guyomarch_2012(points: Mapping[str, Sequence[float]]) -> Construction`, cu:
    - `method='eyes_guyomarch_2012'`;
    - `predicted` cu cheile `'oa_L'` și/sau `'oa_R'`;
    - `axes`: `'superior'`, `'left'`, `'anterior'`;
    - `measures`: `'OBH_L'`, `'OBB_L'`, `'OBH_R'`, `'OBB_R'`, `'FH_rms_mm'` (doar ce s-a putut calcula).

**Algoritmul** (spec 5.2; punctele lipsă și cheile necunoscute se ignoră, doar codurile din `GUYOMARCH_CODES` contează):
1. Dacă lipsește un cod din `FH_CODES`, rezultatul are `predicted={}` și `missing` = codurile lipsă din `GUYOMARCH_CODES`, sortate.
2. FH = `mean_plane` prin cele patru puncte.
   - `left = unit(project_onto_plane(po_L - po_R, n_FH))`.
   - `superior` = ±n_FH, cu semnul ales astfel încât `superior·(media sk prezenți − media or) > 0`.
   - `anterior = ±unit(cross(superior, left))`, cu semnul ales astfel încât `anterior·(media d prezenți − (po_R + po_L)/2) > 0`.
3. **Pe fiecare parte s ∈ {L, R}**, dacă `d_s`, `ec_s`, `sk_s` și `dlom_s` sunt prezente:
   - `lat = left` pentru L și `-left` pentru R.
   - Dacă `(ec_s - d_s)·lat <= 0`, ridică `ValueError(f'ec_{s} is not lateral to d_{s}: left/right swapped or misplaced')`.
   - `OBH = (sk_s - or_s)·superior`; `OBB = ‖ec_s − d_s‖`.
   - `oa_s = solve_planes([superior, lat, anterior], [superior·sk_s − 0.441·OBH, lat·d_s + 0.576·OBB, anterior·dlom_s + 0.513·OBH])`.
4. Pentru fiecare măsură în afara `SAMPLE_RANGE_MM`, adaugă nota `f'{name} = {value:.1f} mm outside the article sample range [{lo}, {hi}]'`.
5. **Notă permanentă:** `'sagittal orientation: porion-porion direction projected on FH (interpretation; the article does not specify it)'`.
6. **Primitivele:**
   - `FH` (plane);
   - pe fiecare parte calculată:
     - linii marginale: `SOM_s` (prin sk, direcția lat), `IOM_s` (prin or, direcția lat), `MOM_s` (prin d, direcția superior), `LOM_s` (prin ec, direcția superior), `DLOM_s` (prin dlom, direcția superior), fiecare segment de ±20 mm;
     - măsuri: `OBH_s` (sk → proiecția verticală pe nivelul lui or) și `OBB_s` (d → ec);
     - predicția `oa_s`.

**Fixtura testelor** (FH = planul z = 0; x = stânga, y = anterior, z = sus):

```python
P = {'po_R': (-60, 0, 0), 'po_L': (60, 0, 0), 'or_R': (-35, 70, 0), 'or_L': (35, 70, 0),
     'd_L': (12, 78, 20), 'ec_L': (52, 69, 20), 'sk_L': (32, 76, 36), 'dlom_L': (48, 62, 18),
     'd_R': (-12, 78, 20), 'ec_R': (-52, 69, 20), 'sk_R': (-32, 76, 36), 'dlom_R': (-48, 62, 18)}
# Calculat de mână: OBH = 36, OBB = sqrt(40² + 9²) = 41
# oa_L = (12 + 0.576·41, 62 + 0.513·36, 36 − 0.441·36) = (35.616, 80.468, 20.124)
```

- [ ] **Pasul 1: Scrie testele care pică.** În `tests/test_constructions_eyes.py`:
  - `test_hand_computed_case`:
    - `oa_L == approx((35.616, 80.468, 20.124), abs=1e-9)` și `oa_R == approx((-35.616, 80.468, 20.124), abs=1e-9)`;
    - `measures['OBH_L'] == approx(36)` și `measures['OBB_L'] == approx(41)`;
    - `axes['anterior'] == approx((0, 1, 0))`.
  - `test_rigid_motion_moves_prediction`: rotația de 37° în jurul axei [1, 2, −1] și translația (10, −20, 5) aplicate intrărilor mută ieșirile la fel (abs=1e-9).
  - `test_world_axes_do_not_matter`: rotația de 90° în jurul lui x (sus devine y în lume); `oa_L` urmează rotația (abs=1e-9).
  - `test_order_does_not_matter`: dicționarul cu cheile inversate dă exact aceiași biți (`np.array_equal`).
  - `test_missing_fh_point_predicts_nothing`: fără `po_L`, rezultatul are `predicted == {}` și `'po_L' in missing`.
  - `test_one_complete_side`: fără `dlom_R`, `set(predicted) == {'oa_L'}` și `missing == ('dlom_R',)`.
  - `test_coincident_porions_raise`: `po_L = po_R` ridică `ValueError`.
  - `test_swapped_sides_raise`: cu `ec_L` și `ec_R` inversate, `pytest.raises(ValueError, match='lateral')`.
  - `test_out_of_sample_range_is_noted`: `sk_L = (32, 76, 50)` (OBH_L = 50) produce o notă care conține `'OBH_L'` și `'[28.4, 45.6]'`, iar `'oa_L' in predicted`.
  - `test_primitive_names`: printre nume se găsesc `{'FH', 'SOM_L', 'IOM_L', 'MOM_L', 'LOM_L', 'DLOM_L', 'OBH_L', 'OBB_L', 'oa_L'}`.
- [ ] **Pasul 2:** `.venv\Scripts\python.exe -m pytest tests/test_constructions_eyes.py -q`. Rezultat așteptat: FAIL (import).
- [ ] **Pasul 3:** Implementează `guyomarch_2012` după algoritmul de mai sus.
- [ ] **Pasul 4:** Rulează din nou testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(constructions): Guyomarc'h 2012 proportional eyeball placement`.

---

### Task 3: Rynn 2010 și Tedeschi-Oliveira 2016 (construcțiile pentru nas)

**Fișiere:**
- Creezi: `cranio/constructions/nose.py`
- Test: `tests/test_constructions_nose.py`

**Interfețe**
- Folosește Task 1.
- Produce `RYNN_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'Subspinale', 'Prosthion', 'Inion', 'Bregma')` și `rynn_2010(points) -> Construction`:
  - `method='nose_rynn_2010'`, `predicted={'pronasale': ...}`;
  - `axes`: `'anterior'` (u₁), `'inferior'` (u₂), `'lateral'` (normala INB);
  - `measures`: `'X'`, `'Y'`, `'PA'`, `'PV'`.
- Produce `TEDESCHI_REQUIRED = ('Nasion', 'Rhinion', 'Prosthion')`, `MIDLINE_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'Subspinale', 'Prosthion')` și `tedeschi_oliveira_2016(points) -> Construction`:
  - `method='nose_tedeschi_oliveira_2016'`, `predicted={'pronasale': ...}`;
  - `axes`: `'anterior'`, `'superior'`, `'lateral'`.

**Rynn** (spec 5.2):
- INB = `plane_through(Inion, Nasion, Bregma)`.
- NPP conține Nasion și Prosthion și e perpendicular pe INB.
- `u1 = ±unit(normala NPP)`, cu semnul ales astfel încât `u1·(Nasion − Inion) > 0`.
- `u2 = ±unit(cross(n_INB, u1))`, cu semnul ales astfel încât `u2·(Prosthion − Nasion) > 0`.
- `X = ‖Nasion − Acanthion‖`, `Y = ‖Rhinion − Subspinale‖`, `PA = 0.83·Y − 3.5`, `PV = 0.9·X − 2`, `pronasale = Nasion + PA·u1 + PV·u2`.
- **Primitivele:** `INB`, `NPP` (plane), `line1`, `line2` (axe), `PA`, `PV` (măsuri), `pronasale`.

**Tedeschi**:
- MSP = `mean_plane` prin punctele prezente din `MIDLINE_CODES` (cel puțin 3).
- `m = (Rhinion + Prosthion)/2`, `r = ‖Prosthion − Rhinion‖/2`, `p = unit(cross(n_MSP, Prosthion − Rhinion))`.
- Dintre cele două puncte `m ± r·p` se alege cel aflat de partea opusă lui Nasion față de dreapta Rhinion–Prosthion.
- **Nota obligatorie:** `'isosceles apex: choice of the source folder; the method requires only a right angle at pronasale'`.

**Fixturile testelor** (INB = MSP = planul x = 0):

```python
RYNN = {'Nasion': (0, 90, 30), 'Inion': (0, -90, 20), 'Bregma': (0, 0, 110), 'Prosthion': (0, 90, -40),
        'Acanthion': (0, 102, -5), 'Rhinion': (0, 105, 0), 'Subspinale': (0, 96, -40)}
# X = |(0,-12,35)| = 37, Y = |(0,9,40)| = 41, PA = 30.53, PV = 31.3 → pronasale = (0, 120.53, -1.3)
TEDESCHI = {'Nasion': (0, 90, 30), 'Rhinion': (0, 100, 0), 'Prosthion': (0, 100, -40),
            'Acanthion': (0, 104, -22), 'Subspinale': (0, 98, -30)}
# m = (0,100,-20), r = 20 → pronasale = (0, 120, -20)
```

- [ ] **Pasul 1: Scrie testele care pică.**
  - `test_rynn_hand_computed`: `pronasale == approx((0, 120.53, -1.3), abs=1e-9)`; X = 37, Y = 41, PA = 30.53, PV = 31.3.
  - `test_tedeschi_hand_computed`: `pronasale == approx((0, 120, -20), abs=1e-9)`, iar nota „isosceles” este prezentă.
  - `test_rigid_motion` (parametrizat pe ambele metode): aceeași mișcare rigidă ca în Task 2.
  - `test_missing_inputs`: fără `Inion` (Rynn) sau fără `Prosthion` (Tedeschi), rezultatul are `predicted == {}`, iar codul apare în `missing`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează cele două funcții.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(constructions): Rynn 2010 and Tedeschi-Oliveira 2016 pronasale`.

---

### Task 4: Gerasimov în lume, fără schimbare numerică

**Fișiere:**
- Modifici: `cranio/constructions/nose.py`
- Test: `tests/test_constructions_nose.py`

**Interfețe**
- Folosește `cranio.geometry.gerasimov_pronasale(nasion, rhinion, acanthion, pir_right, pir_left, profile_pts=None, ...) -> dict`, neschimbată.
- Produce `GERASIMOV_CODES = ('Nasion', 'Rhinion', 'Acanthion', 'PiriformAperture_Right', 'PiriformAperture_Left')` și `gerasimov(points_aligned, skull_points_aligned, rotation, translation) -> Construction`:
  - `method='nose_gerasimov_ullrich_stephan_2011'`;
  - lumea = `aligned @ rotation.T + translation`, adică inversa lui `(x − t) @ R` din `pipeline`;
  - `predicted={'pronasale': world}` când rezultatul e `ok`; altfel `{}`, cu `reason` în note;
  - `measures`: `'angle_deg'`, `'dist_rhinion_mm'`;
  - **segmentele `upper_tangent` și `lower_tangent`** se construiesc din `upper['point']` și `lower['point']` (coordonate (y, z) cu x = x_med) până la pronasale, apoi se trec în lume;
  - `axes`: `'superior'` = `rotation @ (0, 1, 0)`, `'anterior'` = `rotation @ (0, 0, 1)`;
  - **nota:** `'computed after the fit in the fitted pose frame; depends on the pose'`.

- [ ] **Pasul 1: Scrie testele care pică.**
  - `test_gerasimov_identity_pose_is_bitwise`: cu `rotation = np.eye(3)` și `translation = np.zeros(3)`, are loc `np.array_equal(c.predicted['pronasale'], gerasimov_pronasale(...)['pronasale_xyz'])`.
  - `test_gerasimov_world_conversion`: cu o rotație R și o translație t oarecare, `predicted == approx(aligned @ R.T + t, abs=1e-9)`.
  - `test_gerasimov_unavailable_reason`: tangente paralele dau `predicted == {}`, iar nota conține `'near-parallel tangents'`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează `gerasimov`.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(constructions): Gerasimov construction in world coordinates`.

---

### Task 5: Craniometria (sk, dlom, `accepted_points`, `feature_rules`)

**Fișiere:**
- Modifici: `cranio/landmarks.py` (după `FEATURE_REFERENCE_EXTENSIONS`), `cranio/craniometry.py`, `cranio/reference_frame.py` (`_inputs`)
- Teste: `tests/test_craniometry.py`, `tests/test_extended_references.py`; `tests/test_reference_frame.py` trebuie să treacă neschimbat.

**Interfețe**
- Produce în `landmarks.py` `ORBIT_REFERENCE_EXTENSIONS`, cu aceleași câmpuri ca `FEATURE_REFERENCE_EXTENSIONS`:
  - `existing_marker=None`, `skin_correspondent=False`, `fit_target=False`, `definition_status='needs_expert_review'`, `revision='orbit-bone-references-v1'`;
  - `REFERENCE_EXTENSIONS` include `ORBIT_REFERENCE_EXTENSIONS`.

| cod | name | definition_text | definition_source |
|---|---|---|---|
| `sk_R` / `sk_L` | `Supraconchion right` / `left` | `The highest point on the orbital rim` | `Guyomarc'h et al. 2012, J Forensic Sci 57(5):1271-1275, Table 1 (after Bräuer 1988)` |
| `dlom_R` / `dlom_L` | `Deepest lateral orbital margin right` / `left` | `The deepest point on the lateral orbital rim` | `Guyomarc'h et al. 2012, J Forensic Sci 57(5):1271-1275, Table 1 (after Stephan & Davidson 2008)` |

- Produce în `craniometry.py`:
  - `FEATURE_RULES = {'eyes_guyomarch_2012': ('in_fit', 'sigma_ap_mm', 'sigma_frontal_mm')}`.
  - `validate_document` acceptă cheia opțională `feature_rules`, cu reguli:
    - fiecare cheie trebuie să fie din `FEATURE_RULES`;
    - câmpurile sunt exact cele listate;
    - `in_fit` e bool;
    - un σ e `None`, `0` (neintrodus) sau un număr finit > 0, după aceeași semantică ca `_sigma_entered`.
  - `accepted_points(document, codes) -> tuple[dict[str, np.ndarray], dict[str, str]]` întoarce punctele acceptate și pe cele refuzate, cu motive exacte:
    - `'missing'`;
    - `f'status {status} is not observed bone'`;
    - `'definition not reviewed'`;
    - `'missing or stale bone source'`.
- `reference_frame._inputs` folosește `accepted_points` și păstrează mesajele de eroare actuale.

- [ ] **Pasul 1: Scrie testele care pică.**
  - `test_orbit_references_registered`: cele patru coduri sunt în `craniometry.ALL_POINTS`, iar `REFERENCE_EXTENSIONS['dlom_L']['definition_text'] == 'The deepest point on the lateral orbital rim'`.
  - `test_feature_rules_validation`: blocul valid trece; o regulă necunoscută, `in_fit='yes'` și `sigma_ap_mm=-1` ridică fiecare `ValueError`.
  - `test_feature_rules_change_document_hash`: `document_sha256` diferă când se schimbă `sigma_ap_mm`.
  - `test_accepted_points_reasons`: un document cu un punct `observed`, revizuit și curent, unul `reconstructed`, unul nerevizuit, unul cu hash învechit și unul absent dă motivele exacte de mai sus. Fixtura de sursă osoasă se reia din `tests/test_reference_frame.py`.
- [ ] **Pasul 2:** Rulează `tests/test_craniometry.py tests/test_extended_references.py`. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează schimbările.
- [ ] **Pasul 4:** Rulează aceleași fișiere plus `tests/test_reference_frame.py`. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(craniometry): supraconchion and dlom references, feature_rules, accepted_points`.

---

### Task 6: Regulile, registrul și poarta de verificare

**Fișiere:**
- Modifici: `cranio/rules/contracts.py`, `engine.py`, `nose.py`, `eyes.py`, `registry.json`
- Test: `tests/test_rule_gate.py`; `tests/test_rule_registry.py`, `test_rule_contracts.py` și `test_rule_comparison.py` trebuie să treacă.

**Interfețe**
- Folosește Task 2, Task 3 și Task 4.
- Produce:
  - `contracts.NotAuthorized(RuntimeError)`, cu atributele `rule_id` și `reasons: tuple[str, ...]`.
  - `engine.predict(rule_id, observations=None, *, registry=None, use='diagnostic') -> RuleResult`, cu `use` ∈ `('diagnostic', 'fit')`.
  - `engine.FIT_FORBIDDEN = frozenset({'nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010', 'nose_tedeschi_oliveira_2016'})`.
- **Cu `use='fit'`**, regula trebuie să aibă `verification.source.status == 'verified'`, `verification.implementation.status == 'tested'` și să nu fie în `FIT_FORBIDDEN`. Altfel ridică `NotAuthorized`, cu motivele, în ordine: `'source not verified'`, `'implementation not tested'`, `'nose rules are diagnostic only'`.
- **Cu `use='diagnostic'`**, dacă sursa nu e verificată, se adaugă nota `'source not verified'` la `RuleResult.notes`.
- **Rutele noi:**
  - `nose.predict_rynn_2010(observations, *, rule_id)` și `nose.predict_tedeschi_oliveira_2016(...)`: `observations = {'points': {...}}`;
  - `nose.predict_gerasimov(observations, *, rule_id)`: `observations = {'points_aligned', 'skull_points_aligned', 'rotation', 'translation'}`;
  - `eyes.predict_guyomarch_2012(observations, *, rule_id)`: `observations = {'points': {...}, 'side': 'L' | 'R', 'age_range_years': (lo, hi) | None}`.
- **Fără intrări** (`observations=None`), fiecare rută nouă întoarce `RuleResult(None, None, None, ('no case inputs',))`. `readiness` raportează atunci `execution_status='available'` pentru rutele din `engine.IMPLEMENTED` (cele patru ID-uri noi). Stub-urile vechi (`eyes_stephan_*`, `mouth_*`, `nose_projection_guidelines`, `ears_*`) rămân neschimbate.
- **Aplicabilitatea pentru ochi** (spec 5.4):
  - vârsta `None` → `RuleResult(None, None, None, ('age not declared', ...))`;
  - `lo < 18` → `RuleResult(None, None, False, ('declared age below 18 years', ...))`;
  - puncte lipsă pentru partea respectivă → `RuleResult(None, None, None, (f"missing: {', '.join(missing)}",))`;
  - altfel `Prediction(oa, 'mm', 'world')`, cu `applicable=True`, `sd=None` și notele construcției, la care se adaugă `'published SEE (reference only): SI 1.4, ML 1.3, AP 2.3 mm'`.
- **Intrările din `registry.json`:**
  - `eyes_guyomarch_2012`:
    - `status='needs_verification'` (`validated` ar cere și review extern);
    - `reference.citation`: `"Guyomarc'h P, Dutailly B, Couture C, Coqueugniot H (2012). Anatomical Placement of the Human Eyeball in the Orbit—Validation Using CT Scans of Living Adults and Prediction for Facial Approximation. J Forensic Sci 57(5):1271-1275."`; `doi='10.1111/j.1556-4029.2012.02075.x'`;
    - `applicability`:
      - `sex`: `'both; sex-specific regressions did not improve prediction'`;
      - `ancestry`: `'French clinical sample; ethnicity not recorded'`;
      - `dentition`: `'not applicable'`;
      - `notes`: `'adults 18-95 years, both orbits'`;
    - `verification.source`:
      - `status`: `'verified'`;
      - `reviewer`: `'project author (design approval, 27.11.2026)'`;
      - `evidence`: `"Guyomarc'h et al. 2012, Tables 1, 2 and 4; PDF supplied by the author on 27.11.2026"`;
      - `scope`: `'proportional placement of oculus anterius; adults; both orbits'`;
    - `implementation_id='cranio.rules.eyes.predict_guyomarch_2012'`.
  - `nose_rynn_2010` (doi `10.1007/s12024-009-9124-6`), `nose_tedeschi_oliveira_2016` (citarea Forensic Sci Int 266:123-129, `doi=null`) și `nose_gerasimov_ullrich_stephan_2011` (citarea J Forensic Sci 56(2):470-474, `doi=null`): `needs_verification`, `not_verified`, `not_tested`.

- [ ] **Pasul 1: Scrie testele care pică.** În `tests/test_rule_gate.py`:
  - `test_fit_use_refuses_unverified_source`: o copie de registru cu sursa Guyomarc'h `not_verified` → `NotAuthorized`, iar `'source not verified' in exc.reasons`.
  - `test_fit_use_refuses_nose_rules` → `'nose rules are diagnostic only' in exc.reasons`.
  - `test_diagnostic_use_labels_unverified_source`: Rynn pe fixtura din Task 3 dă `prediction.value == approx((0, 120.53, -1.3))`, iar `'source not verified' in notes`.
  - `test_guyomarch_age_gate`:
    - `None` → `applicable is None`;
    - `(16, 20)` → `applicable is False`;
    - `(25, 40)` → prediction egală cu `oa_L` din Task 2 (`np.array_equal`).
  - `test_old_stub_ids_still_not_configured`: `eyes_stephan_davidson_2008` ridică `NotConfigured`.
  - `test_readiness_reports_available_for_new_rules`.
  - `test_bundled_registry_authorizes_guyomarch_for_fit`: `engine.predict('eyes_guyomarch_2012', inputs, use='fit')` nu ridică excepție.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează contractul, poarta, rutele și intrările din registru. Pentru Guyomarc'h, `verification.implementation` rămâne deocamdată `not_tested`.
- [ ] **Pasul 4:** Rulează `tests/test_rule_gate.py tests/test_rule_registry.py tests/test_rule_contracts.py tests/test_rule_comparison.py tests/test_constructions_eyes.py`. Rezultat așteptat: PASS. Excepția e `test_bundled_registry_authorizes_guyomarch_for_fit`, care pică cu `'implementation not tested'`.
- [ ] **Pasul 5:** Abia acum completează `verification.implementation` pentru Guyomarc'h:
  - `status`: `'tested'`;
  - `reviewer`: `'implementer'`;
  - `evidence`: `'tests/test_constructions_eyes.py and tests/test_rule_gate.py (hand-computed reference cases)'`;
  - `scope`: `'proportional placement of oculus anterius; adults; both orbits'`.
  Rulează din nou toate testele de la Pasul 4. Rezultat așteptat: PASS.
- [ ] **Pasul 6:** Commit: `feat(rules): executable nose and eye rules behind a verification gate`.

---

### Task 7: Adaptorul pentru observațiile de ochi

**Fișiere:**
- Creezi: `cranio/eye_observations.py`
- Test: `tests/test_eye_observations.py`

**Interfețe**
- Folosește:
  - `craniometry.accepted_points`, `craniometry.FEATURE_RULES`;
  - `engine.predict(..., use='fit')`, `contracts.NotAuthorized`;
  - `constructions.eyes.guyomarch_2012`, `GUYOMARCH_CODES`, `FH_CODES`;
  - `observations.SIGMA_SKIP_REASON`, `solver.Observation`.
- Produce:
  - `RULE_ID = 'eyes_guyomarch_2012'`;
  - `CORNEA_VERTEX = {'L': 17303, 'R': 17689}`;
  - `EYE_LABEL = {'L': 'Guyomarch2012_OculusAnterius_Left', 'R': 'Guyomarch2012_OculusAnterius_Right'}`;
  - `EYE_LABELS = frozenset(EYE_LABEL.values())`;
  - `eye_observations(document: dict | None, age_range_years: tuple[float, float] | None, *, vertex_count: int, registry=None) -> tuple[list[Observation], list[dict]]`.
- **Rândurile de raport** vin în ordinea L, R. Cheile sunt `side`, `label`, `status` (`'in_fit'` | `'not_in_fit'`), `reason` (`str | None`), `predicted_mm` (`list | None`), `measures` (dict), `notes` (list) și `axes` (dict, cu `'lateral'` deja orientat spre partea respectivă).

**Ordinea verificărilor.** Primul motiv găsit e cel raportat, iar rândul primește `status='not_in_fit'`.
1. `vertex_count != 17821` → `ValueError("Guyomarc'h cornea vertices belong to the official GNM v3 topology")`.
2. Blocul `feature_rules[RULE_ID]` lipsește sau `in_fit` e fals → `'eyes not enabled for the fit'`.
3. Unul dintre cele două σ nu e introdus → `SIGMA_SKIP_REASON`.
4. Puncte refuzate de `accepted_points` (pentru FH sau pentru partea respectivă) → `'bone point refused: ' + ', '.join(f'{code} ({reason})')`.
5. `ValueError` din construcție → `f'construction failed: {exc}'`. Excepția nu se propagă.
6. `NotAuthorized` → `'rule not authorized for the fit: ' + '; '.join(exc.reasons)`.
7. `RuleResult.prediction is None` → prima notă a rezultatului.
8. Altfel se creează `Observation(label=EYE_LABEL[s], vertex=CORNEA_VERTEX[s], target=prediction, sigma_n=sigma_ap_mm, sigma_t=sigma_frontal_mm, constraint='FULL', normal=axes['anterior'], weight=1.0)`, iar rândul primește `status='in_fit'`.

Fixtura testelor reia punctele P din Task 2, într-un document de craniometrie cu toate cele 12 puncte `observed`, revizuite și cu sursă curentă.

- [ ] **Pasul 1: Scrie testele care pică.**
  - `test_not_enabled`.
  - `test_sigma_not_entered`: `sigma_frontal_mm=None` → nicio observație; ambele rânduri au `reason == 'sigma not entered'`.
  - `test_complete_case_builds_two_observations`: σ = (2.3, 1.4), vârsta (30, 50) →
    - două observații;
    - ținte egale cu valorile oa din Task 2;
    - `normal == approx((0, 1, 0))`, `sigma_n == 2.3`, `sigma_t == 1.4`;
    - vârfurile 17303 și 17689;
    - `solver.validate_observations(obs)` nu ridică excepție.
  - `test_refused_point_names_reason`: `dlom_R` cu status `reconstructed` → doar L e în fit, iar motivul lui R conține `'dlom_R (status reconstructed is not observed bone)'`.
  - `test_age_not_declared`.
  - `test_unauthorized_registry` → motivul începe cu `'rule not authorized for the fit'`.
  - `test_wrong_topology_raises` (`vertex_count=1000`).
  - `test_construction_error_reported_not_raised`: cu `ec_L` și `ec_R` inversate, motivul începe cu `'construction failed'`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează `eye_observations`.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(eyes): Guyomarc'h observations for the unified solver`.

---

### Task 8: CLI-ul (`pipeline.py` și raportul)

**Fișiere:**
- Modifici: `cranio/pipeline.py` (blocul observațiilor, de la `from_csv` până la bucla `--exclude-outliers`; blocul `_nasal_diagnostic_report`), `cranio/report.py` (parametrul `nasal_report` devine `feature_report`)
- Test: `tests/test_pipeline_constructions.py`, nou

**Interfețe**
- Folosește Task 3, Task 4, Task 6 și Task 7.
- Produce în `pipeline.py` `_marker_count(observations) -> int`, care numără doar etichetele din afara `EYE_LABELS`.
- Raportul JSON de reproductibilitate primește cheia `feature_constructions = {'eyes': [rânduri], 'nose': [dict]}`.

**Comportamentul**
- **Pregătirea.** După filtrul `targets = [t for t in targets if t.label in fitted]`:
  - `age = age_context.resolve(_csv_meta)['estimate']`;
  - `age_range = None if age is None or age['range_years'] is None else tuple(age['range_years'])`;
  - `eye_obs, eye_rows = eye_observations(document, age_range, vertex_count=model.vertex_count)`, unde `document` este documentul de craniometrie autoritar, deja rezolvat mai sus (`None` dacă lipsește);
  - `observations = observations + eye_obs`, la ambele apeluri `solve`.
- **Minimul de markeri** (`_MINIMUM_MARKERS`) folosește `_marker_count`.
- **În bucla de excludere,** dacă `worst.label in EYE_LABELS`:
  - rândul ochiului primește `status='excluded'` și `reason=f'excluded by --exclude-outliers (z = {z:.2f})'`;
  - observația se scoate din listă, iar `targets` și `chords` rămân neatinse.
- **După fit,** pentru rândurile `in_fit`:
  - `fitted_mm = solution.vertices[CORNEA_VERTEX[s]]`;
  - `z` vine din `solution.markers`;
  - `residual_axes_mm = {superoinferior, mediolateral, anteroposterior}` = proiecțiile lui `fitted − target` pe `axes['superior']`, `axes['lateral']` și `axes['anterior']` din rândul respectiv.
- **Nasul:** `_nasal_diagnostic_report` se înlocuiește cu trei construcții:
  - `engine.predict('nose_rynn_2010' | 'nose_tedeschi_oliveira_2016', {'points': bone_positions_mm}, use='diagnostic')`, plus construcția corespunzătoare pentru primitive și axe;
  - `constructions.nose.gerasimov(...)`, cu intrările de azi (`bone_aligned`, probele de craniu aliniate, `rot`, `trans`).
  - Pentru fiecare: `deviation_mm` = vârful 12296 al feței finale (în lume) minus predicția, descompus pe axele construcției.
  - Avertismentul existent pentru distanța Gerasimov–Rhinion (10–60 mm) se păstrează.
- **Raportul text** (`report.py`) are o secțiune pe metodă și una pe ochi. Fiecare afișează eticheta sursei (`source verified` / `source not verified`) și motivele pentru ochii care nu sunt în fit.

- [ ] **Pasul 1: Scrie testele care pică.**
  - `test_marker_count_ignores_eye_observations`: 3 markeri + 2 ochi → 3.
  - `test_excluded_eye_is_reported`, `@pytest.mark.integration`: un caz cu țintă de ochi deplasată cu 30 mm și `--exclude-outliers` → rândul ochiului are `status == 'excluded'`, iar rularea nu pică pe minimul de markeri.
  - `test_eyes_enter_fit`, `@pytest.mark.integration`: un caz CLI cu craniometrie completă și σ introdus →
    - statusurile ochilor sunt `in_fit`;
    - distanța cornee–țintă e mai mică decât în aceeași rulare cu `in_fit=False`;
    - `report.txt` conține `Guyomarch2012_OculusAnterius_Left`.
  - `test_nose_constructions_reported`, `@pytest.mark.integration`:
    - `[r['method'] for r in nose] == ['nose_gerasimov_ullrich_stephan_2011', 'nose_rynn_2010', 'nose_tedeschi_oliveira_2016']`;
    - Rynn și Tedeschi au nota `'source not verified'`.
- [ ] **Pasul 2:** Rulează testele (cu `GNM_MODEL_PATH` setat). Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează schimbările din `pipeline.py` și `report.py`.
- [ ] **Pasul 4:** Rulează `tests/test_pipeline_constructions.py tests/test_pipeline.py tests/test_pipeline_solver.py`. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(cli): eyes in the fit and nose constructions in the report`.

---

### Task 9: Previzualizarea și finalizarea (NumPy)

**Fișiere:**
- Modifici: `cranio/preview.py` (`fit_preview`), `cranio/finalize.py` (`finalize_snapshot`)
- Teste: `tests/test_preview_solver.py`, `tests/test_finalize.py`

**Interfețe**
- Snapshot-ul primește cheia opțională `feature_observations`, o listă de `solver.Observation`. Absența ei e echivalentă cu `[]`.
- `fit_preview` rezolvă `observations_from_snapshot(snapshot)[0] + list(snapshot.get('feature_observations', ()))`.
- `finalize_snapshot` păstrează minimul de 4 numărat doar pe markeri și trimite la `evaluate` și observațiile de ochi. O observație de ochi semnalată de C1 blochează finalizarea, cu mesajul existent `'Markers exceed their fit limit: ...'`.

- [ ] **Pasul 1: Scrie testele care pică,** pe modelul sintetic din `tests/test_solver.py`.
  - `test_preview_appends_feature_observations`: eticheta observației suplimentare apare în `solution.markers`.
  - `test_finalize_blocks_flagged_eye_observation`: o țintă la 40 mm → `ValueError`, cu `match='exceed their fit limit'`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează schimbările.
- [ ] **Pasul 4:** Rulează `tests/test_preview_solver.py tests/test_finalize.py tests/test_preview_performance.py`. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(preview): feature observations in preview and finalize`.

---

### Task 10: Blender (craniometria, panoul pentru ochi, snapshot-ul)

**Fișiere:**
- Modifici: `cranio/blender_craniometry.py` (lista de puncte extinse, `document()`, panoul), `addon_v13.py` (`_build_snapshot`)
- Creezi: `tools/blender_constructions_checks.py`

**Interfețe**
- Folosește Task 5 și Task 7.
- **Punctele în panou:** setul extins devine `{**POINTS, **BONE_REFERENCE_EXTENSIONS, **ORBIT_REFERENCE_EXTENSIONS}`, deci sk și dlom apar în panou.
- **Proprietățile de scenă `gnm_eyes`:**
  - `in_fit: BoolProperty(default=False)`;
  - `sigma_ap_mm: FloatProperty(default=0.0, min=0.0)`;
  - `sigma_frontal_mm: FloatProperty(default=0.0, min=0.0)`.
  - Valoarea 0 înseamnă „neintrodus” și se scrie ca `null`.
- **`document(scene, ...)`** scrie `feature_rules = {'eyes_guyomarch_2012': {'in_fit', 'sigma_ap_mm', 'sigma_frontal_mm'}}`.
- **Panoul „Eyes (Guyomarc'h 2012)”** are:
  - comutatorul și cele două câmpuri σ;
  - textul fix `Published SEE (reference only): AP 2.3 mm, SI 1.4 mm, ML 1.3 mm`;
  - starea regulii, din `engine.readiness`;
  - starea fiecărui ochi, din ultimul rezultat al previzualizării.
- **`_build_snapshot(scene)`** adaugă `feature_observations` și `feature_rows` din `eye_observations(document(scene, ...), age_range, vertex_count=...)`. `age_range` vine din declarația de vârstă pe care scena o păstrează pentru `blender_tissue`, sau e `None`.

- [ ] **Pasul 1:** Scrie în `tools/blender_constructions_checks.py` verificarea `check_snapshot_eye_observations()`:
  - pune în scenă cele 12 puncte din fixtura Task 2, σ = (2.3, 1.4) și vârsta (30, 50);
  - verifică faptul că `_build_snapshot(scene)['feature_observations']` este egal, câmp cu câmp, cu rezultatul lui `cranio.eye_observations.eye_observations` pe documentul exportat.
- [ ] **Pasul 2:** `blender --background --factory-startup --python tools/blender_constructions_checks.py`. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează schimbările.
- [ ] **Pasul 4:** Rulează verificarea și `tools/blender_craniometry_checks.py`. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(addon): supraconchion and dlom placement, eye sigma and eyes in the live fit`.

---

### Task 11: Stratul de construcții în Blender

**Fișiere:**
- Creezi: `cranio/blender_constructions.py`
- Modifici:
  - `addon_v13.py`: se elimină `GNM_GERASIMOV_*`, `_update_gerasimov_ghost` și crearea fantomei cyan; worker-ul întoarce `Construction.as_dict()`;
  - `cranio/blender_sources.py`: se exclude prefixul `GNM_CONSTR_`;
  - `tools/blender_constructions_checks.py`.

**Interfețe**
- Produce:
  - `draw(scene, constructions: Sequence[dict]) -> None`, rulat doar pe firul principal, cu dicturile din `Construction.as_dict()`;
  - `clear(scene, method: str | None = None) -> None`;
  - PropertyGroup-ul `scene.gnm_constructions`, cu câte un `BoolProperty` pe metodă: `eyes_guyomarch_2012`, `nose_gerasimov_ullrich_stephan_2011`, `nose_rynn_2010`, `nose_tedeschi_oliveira_2016`.
- **Obiectele:** colecția `GNM_CONSTR_<method>` conține obiectele `GNM_CONSTR_<method>_<primitive.name>`:
  - `point` → empty de tip sferă, cu dimensiunea 1 mm;
  - `segment` → mesh cu o muchie;
  - `plane` → mesh pătrat de 60 × 60 mm, centrat în `origin`, perpendicular pe normală.
- `gerasimov_status` rămâne linia de stare, calculată acum din construcție.

- [ ] **Pasul 1:** Adaugă în `tools/blender_constructions_checks.py` verificările:
  - `check_layer_created_toggled_cleared`: o colecție pe metodă; comutatorul ascunde colecția; `clear` le șterge pe toate;
  - `check_constructions_not_exported`: exportul feței nu conține niciun obiect `GNM_CONSTR_`.
- [ ] **Pasul 2:** Rulează verificările. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează stratul și mută Gerasimov în el.
- [ ] **Pasul 4:** Rulează verificările, `tools/blender_smoke.py` și `tools/blender_performance_checks.py`. Rezultat așteptat: PASS, iar previzualizarea rămâne ≤ 100 ms.
- [ ] **Pasul 5:** Commit: `feat(addon): construction layer replaces the Gerasimov ghost`.

---

### Task 12: C6 de la un capăt la altul (Blender = CLI)

**Fișiere:**
- Modifici: `tools/blender_constructions_checks.py`

- [ ] **Pasul 1:** Scrie verificarea `check_c6_eyes`:
  - exportă pachetul din fluxul Blender, cu sk, dlom și `feature_rules`;
  - rulează CLI-ul (`gnm_reconstruct.py`) pe `markers.csv` și pe documentul de craniometrie din pachet.
  - **Ce verifici:**
    - țintele observațiilor de ochi sunt egale bit cu bit (`np.array_equal`);
    - vârfurile feței sunt egale bit cu bit în același runtime;
    - diferența maximă pe vârfuri e ≤ 0,001 mm între runtime-uri (dacă verificarea rulează în două runtime-uri);
    - rândurile `feature_constructions['eyes']` coincid cu `feature_rows` din Blender.
- [ ] **Pasul 2:** Rulează verificarea. Rezultat așteptat: FAIL dacă vreo cale nu transportă blocul `feature_rules`; după corectare, PASS.
- [ ] **Pasul 3:** Rulează toată suita: `.venv\Scripts\python.exe -m pytest tests -q`, plus toate scripturile `tools/blender_*_checks.py`. Rezultat așteptat: PASS.
- [ ] **Pasul 4:** `graphify update .` și commit: `test(c6): eyes in the fit give the same face in Blender and CLI`.
