# Solverul statistic unic — plan de implementare

> **Pentru agenți:** SUB-SKILL OBLIGATORIU: folosește superpowers:subagent-driven-development (recomandat) sau superpowers:executing-plans ca să implementezi planul task cu task. Pașii folosesc căsuțe (`- [ ]`) pentru urmărire.

**Scop:** un singur solver statistic GNM (Gauss–Newton comun pe R, t, β; s ≡ 1; λ = 1; ponderi din σ declarate) folosit de CLI, de previzualizarea și finalizarea din Blender, de fluxul ghidat și de instrumentele de analiză.

**Arhitectură:**
- `cranio/solver.py` (nou) rezolvă problema.
- `cranio/acceptance.py` (nou) calculează criteriile C1 și C3–C6.
- `cranio/observations.py` (nou) transformă rândurile CSV sau starea Blender în observații cu σ.
- Apelanții existenți trec pe aceste trei module, apoi codul vechi (`fit_identity`, λ adaptiv/LOO, IRLS, clip, TPS în fit, dense) se șterge.
- Donorul rămâne doar pentru reproducerea cazurilor vechi semnate.

**Tehnologii:** Python 3.12 (`.venv`), NumPy, pytest, Blender 5.0 (verificări headless din `tools/`), git.

**Specificația:** [docs/superpowers/specs/2026-11-24-unified-statistical-solver-design.md](../specs/2026-11-24-unified-statistical-solver-design.md). Sursa ei este auditul [docs/superpowers/audits/2026-11-24-I2-fitting-math.md](../audits/2026-11-24-I2-fitting-math.md). Cine execută citește specificația și planul; auditul doar pentru context.

## Constrângeri globale

- Solverul și criteriile folosesc doar NumPy și biblioteca standard (rulează și în Blender, care nu are SciPy). Nicio dependență nouă.
- Toate fișierele create sau modificate au terminații **CRLF** (`core.autocrlf` e `false`). Verifică cu `file <cale>` înainte de commit.
- Teste: `$env:GNM_MODEL_PATH` = calea absolută la `models\gnm_head.npz`, apoi `.\.venv\Scripts\python.exe -m pytest -q`. Suita e verde la finalul fiecărui task (punct de plecare: 1754 passed, 3 skipped).
- Valori fixe (copiate din specificație):
  - s ≡ 1; multiplicatorul priorului λ = 1 implicit; plafon 50 de iterații; `SOLVER_REVISION = 'gnm-joint-1'`;
  - praguri z: FULL 4,03; NORMAL și MINIMUM 3,29;
  - C1 global ≤ 1; C3 ‖β‖² ≤ χ²_K(0,99) (308,3 la K = 253) și max|β_k| < 3; C4 |ŝ − 1| ≤ 0,07 și fiecare coardă ≤ 2σ_j; C5 A ≤ 0,29 mm; C6 convergent;
  - CLI = Blender: bit cu bit în același runtime, ≤ 0,001 mm între runtime-uri.
- Nicio valoare σ implicită. Un marker fără σ e sărit cu motivul `sigma not entered`. Ponderile din catalog (`CONFIDENCE_WEIGHTS`) nu ajung niciodată în fit.
- Niciun marker nu e exclus automat, cu excepția opțiunii CLI explicite `--exclude-outliers`.
- Ordinea markerilor nu schimbă rezultatul: solverul sortează observațiile după vârf.
- Versiuni finale: `cranio.__version__ = "5.3.0a1"`, add-on `(22, 0, 0)`.
- Mesajele de commit se termină cu `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Din PowerShell, scrie mesajul într-un fișier și folosește `git commit -F <fișier>`.
- Graful: după fiecare task care modifică cod, `C:\Users\Admin\AppData\Roaming\uv\tools\graphifyy\Scripts\graphify.exe update .` (graful se comite doar în Task 10).

## Review Focus

1. **CSV v3 vechi din fluxul ghidat, cu unii markeri fără σ în `meta.workflow`:** markerii aceia sunt săriți cu motiv, restul se potrivesc; nu se blochează tot fișierul. Test în Task 3.
2. **Prea puțini markeri FULL (de exemplu, toți NORMAL/MINIMUM în afară de doi):** eroare clară „Pose needs three non-collinear FULL markers”, nu `LinAlgError`. Test în Task 1.
3. **Eroare de unități (ținte în cm sau o scară greșită cu ~15%):** C4 semnalează ŝ, fața nu trece tăcut. Test în Task 2.
4. **Coardă cu capete care coincid în model (lungime ≈ 0):** `ValueError` care numește coarda, nu împărțire la zero. Test în Task 1.
5. **Caz ghidat vechi, semnat, deschis după actualizare:** neschimbat, exportul reproduce exact fața donor; după editarea unui marker, trece pe solver și raportează schimbarea. Test în Task 7.

---

### Task 0: Mediu și punct de referință

**Files:** niciunul în repo.

- [ ] **Pas 1:** Creează ramura `feat/unified-solver` din `main` @ `cc45cd4` (worktree, conform superpowers:using-git-worktrees).
- [ ] **Pas 2:** Rulează suita cu modelul. Așteptat: `1754 passed, 3 skipped`.
- [ ] **Pas 3:** Înregistrează rezultatele vechi ale regresiei, pentru comparația din Task 10:
  `.\.venv\Scripts\python.exe scripts\run_baseline.py --suite examples\regression\suite.json --model models\gnm_head.npz --record <spațiul de lucru SDD>\regression-before`
  Așteptat: directorul conține `snapshot.json`. Nu se comite.

---

### Task 1: Solverul (`cranio/solver.py`)

**Files:**
- Create: `cranio/solver.py`
- Test: `tests/test_solver.py` (model sintetic mic, fără GNM), `tests/test_solver_gnm.py` (cu `GNM_MODEL_PATH`, altfel skip)

**Interfaces:**
- Consumes: obiect `model` cu `mu` (V, 3) și `basis` (K, V, 3), în mm (float32 sau float64).
- Produces:
  ```python
  SOLVER_REVISION = 'gnm-joint-1'
  CONSTRAINTS = ('FULL', 'NORMAL', 'MINIMUM')
  Z_LIMIT = {'FULL': 4.03, 'NORMAL': 3.29, 'MINIMUM': 3.29}
  MAX_ITERATIONS = 50

  @dataclass(frozen=True)
  class Observation:
      label: str; vertex: int; target: tuple[float, float, float]
      sigma_n: float; sigma_t: float | None          # None = tangentă liberă (doar NORMAL/MINIMUM)
      constraint: str = 'FULL'
      normal: tuple[float, float, float] | None = None
      weight: float = 1.0                             # multiplicator explicit, (0, 1]

  @dataclass(frozen=True)
  class Chord:
      name: str; vertices: tuple[int, int]; target_mm: float; sigma_mm: float; influence: float = 1.0

  @dataclass(frozen=True)
  class Prior:
      mean: np.ndarray | None = None; scale: np.ndarray | None = None
      strength: float = 1.0; active: np.ndarray | None = None   # indici de componente; None = toate

  @dataclass(frozen=True)
  class MarkerResult:
      label: str; vertex: int; constraint: str; residual_mm: float; normal_mm: float
      tangent_mm: float; z: float; dof: int; limit: float; flagged: bool

  @dataclass(frozen=True)
  class ChordResult:
      name: str; vertices: tuple[int, int]; target_mm: float; fitted_mm: float; residual_mm: float; sigma_mm: float

  @dataclass(frozen=True)
  class Solution:
      vertices: np.ndarray; coefficients: np.ndarray; rotation: np.ndarray; translation: np.ndarray
      converged: bool; iterations: int; markers: tuple[MarkerResult, ...]
      chords: tuple[ChordResult, ...]; minimum_active: tuple[str, ...]; prior_strength: float
      @property
      def flagged(self) -> tuple[str, ...]: ...
      def to_dict(self) -> dict: ...                  # JSON-safe, fără `vertices`

  def validate_observations(observations) -> tuple[Observation, ...]
  def solve(model, observations, chords=(), prior=Prior()) -> Solution
  def posed_mean(model, solution) -> np.ndarray       # R·μ + t, (V, 3)
  ```

- [ ] **Pas 1: Scrie testele care pică** în `tests/test_solver.py`. Folosesc un model sintetic cu seed fix: V = 40 de vârfuri, K = 5 componente, cu baza scalată în σ. Testele:
  - `test_recovers_identity_and_pose_without_noise`: β adevărat, R (10°) și t (20 mm) cunoscute, 25 de observații FULL cu σ = 0,01 mm. `np.allclose(sol.vertices, adevăr, atol=1e-3)`, iar `sol.converged`.
  - `test_converges_in_few_iterations`: zgomot σₙ = 2, σₜ = 1 → `sol.converged and sol.iterations <= 10`.
  - `test_matches_closed_form_ridge_at_final_pose`: la (R, t) finale, β din forma închisă (rânduri ponderate plus prior) e egal cu `sol.coefficients` (`atol=1e-8`).
  - `test_normal_constraint_ignores_tangent_offset`: mutarea țintei unui marker NORMAL cu 5 mm pe tangentă nu schimbă soluția (`atol=1e-9`).
  - `test_minimum_inactive_outside_and_active_inside`: o țintă MINIMUM la 3 mm sub piele → markerul e în `minimum_active` și reziduul lui pe normală e mai mic decât fără el. La 3 mm deasupra → nu e activ, iar soluția e identică cu cea fără marker.
  - `test_chord_moves_length_toward_target`: o coardă cu ținta +4 mm față de lungimea fără coardă → lungimea potrivită crește, iar `chords[0].residual_mm` e mai mic, în modul.
  - `test_collapsed_chord_is_named`: coardă cu capete identice în model → `ValueError` care conține numele coardei.
  - `test_order_invariance_is_bitwise`: observații permutate → `np.array_equal(a.vertices, b.vertices)`.
  - `test_inactive_components_are_exactly_zero`: `Prior(active=np.array([0, 2]))` → `coefficients[[1, 3, 4]] == 0` exact.
  - `test_prior_mean_shifts_solution`: `Prior(mean=m, scale=ones)` cu puține observații → coeficienții se apropie de `m` față de priorul nul.
  - `test_needs_three_noncollinear_full_markers`: 2 FULL + 5 NORMAL → `ValueError("Pose needs three non-collinear FULL markers")`.
  - `test_outlier_is_flagged_not_dropped`: 30 de markeri, unul deplasat cu 15 mm pe normală (σₙ = 2, σₜ = 1) → `sol.flagged == (label,)`, iar markerul rămâne în `sol.markers`.
  - `test_validation_errors`: σ ≤ 0, σₜ lipsă la FULL, tip necunoscut, normală lipsă la NORMAL sau la σₙ ≠ σₜ, vârf duplicat, `weight` în afara (0, 1] → `ValueError` care numește eticheta.
- [ ] **Pas 2:** Rulează `.\.venv\Scripts\python.exe -m pytest tests/test_solver.py -q`. Așteptat: FAIL (modul inexistent).
- [ ] **Pas 3: Implementează `cranio/solver.py`.** Algoritmul, pe care semnăturile nu îl determină:
  - **Validare și ordine:** observațiile se sortează după `vertex`, corzile după `vertices` sortate. Normala se normalizează (eroare dacă ‖n‖ < 0,5). Reperul (n, t₁, t₂) se construiește determinist: t₁ = normalizat(n × e_k), unde e_k e axa canonică cu |n·e_k| minim; t₂ = n × t₁.
  - **Rânduri:**
    - marker: e = R x + t − p, cu x = μ_v + B_v β;
      - FULL: rândurile (e·n)/σₙ, (e·t₁)/σₜ, (e·t₂)/σₜ;
      - NORMAL: doar (e·n)/σₙ;
      - MINIMUM: (e·n)/σₙ, numai dacă (e·n) < 0 la iterația curentă;
      - toate rândurile se înmulțesc cu √w.
    - prior: √λ · (β − β_p)/σ_p (implicit β_p = 0, σ_p = 1);
    - coardă: √κ · (‖x_a − x_b‖ − L*)/σ.
  - **Jacobian:** actualizarea rotației e la stânga, R ← exp([δω]×) R, deci ∂(Rx)/∂δω = −[Rx]×. ∂e/∂t = I. ∂e/∂β = R B_v. Pentru coardă: ∂L/∂β = uᵀ(B_a − B_b), cu u = (x_a − x_b)/L.
  - **Pas:** `np.linalg.lstsq` pe sistemul stivuit, în float64. Coloanele componentelor inactive lipsesc din sistem, iar componentele inactive rămân 0.
  - **Inițializare:** β = 0; poza din Kabsch ponderat cu s = 1 (fără reflexie) pe markerii FULL, cu ponderi w/σ̄², σ̄² = (σₙ² + 2σₜ²)/3. Dacă matricea de covarianță a punctelor FULL are rangul < 2 sau sunt mai puțin de 3 → eroarea din test.
  - **Oprire:** ‖δβ‖ ≤ 1e-9·(1 + ‖β‖), ‖δω‖ ≤ 1e-10 rad, ‖δt‖ ≤ 1e-8 mm și setul MINIMUM activ neschimbat față de iterația precedentă. Dacă se ajunge la `MAX_ITERATIONS`, `converged=False`.
  - **z la soluție:**
    - FULL: z = √(w·((e·n)²/σₙ² + ((e·t₁)² + (e·t₂)²)/σₜ²)), cu dof = 3;
    - NORMAL: z = √w·|e·n|/σₙ, cu dof = 1;
    - MINIMUM: z = √w·max(0, −e·n)/σₙ, cu dof = 1;
    - `flagged` = z > `Z_LIMIT[constraint]`.
  - **Ieșire:** `vertices` = R(μ + Bβ) + t pentru toate vârfurile, în float64 (`np.tensordot`).
- [ ] **Pas 4:** Rulează testele din Pasul 2. Așteptat: PASS.
- [ ] **Pas 5: Benchmark pe GNM** în `tests/test_solver_gnm.py` (skip fără `GNM_MODEL_PATH`): `test_synthetic_faces_n48`.
  - 6 cazuri cu seed fix: β ~ N(0, I₂₅₃), rotație uniformă în ±10° pe fiecare axă, translație în ±20 mm.
  - Markerii sunt vârfurile primilor 48 de markeri din catalog (ordinea din `cranio/data/landmarks.json`). Zgomotul: σₙ = 2 mm pe normala șablonului la vârf, σₜ = 1 mm pe fiecare axă tangențială. Observațiile declară aceleași σ.
  - Aserțiuni:
    - RMS-ul mediu pe `skin_exterior ∩ hockey_mask` ≤ 1,5 mm;
    - toate cazurile converg în ≤ 10 iterații;
    - nicio semnalare C1 (`sol.flagged == ()`).
- [ ] **Pas 6:** Rulează `.\.venv\Scripts\python.exe -m pytest tests/test_solver.py tests/test_solver_gnm.py -q`, apoi suita completă. Așteptat: verde.
- [ ] **Pas 7:** Commit: `feat(solver): joint Gauss-Newton solver with s = 1 and per-marker sigma`.

---

### Task 2: Criteriile de acceptare (`cranio/acceptance.py`)

**Files:**
- Create: `cranio/acceptance.py`
- Test: `tests/test_acceptance.py`

**Interfaces:**
- Consumes: `Solution`, `Observation`, `Z_LIMIT` din Task 1; `cranio.optimize.weighted_umeyama(src, dst, w) -> (s, R, t)` (rămâne în cod).
- Produces:
  ```python
  C1_GLOBAL_LIMIT = 1.0; C3_PROBABILITY = 0.99; C3_COMPONENT_LIMIT = 3.0
  C4_SCALE_LIMIT = 0.07; C4_CHORD_SIGMAS = 2.0; C5_ASYMMETRY_LIMIT_MM = 0.29
  def chi2_quantile(p: float, dof: int) -> float
  def asymmetry_mm(model, coefficients) -> float | None
  def evaluate(model, solution, observations) -> dict
  ```
  `evaluate` întoarce `{'c1': {...}, 'c3': {...}, 'c4': {...}, 'c5': {...}, 'c6': {...}, 'flags': [str, ...], 'blocking_markers': [label, ...]}`. Fiecare `cN` are `status` ∈ {`pass`, `flag`, `not_assessed`}, valorile măsurate și pragul folosit.

- [ ] **Pas 1: Scrie testele care pică:**
  - `test_chi2_quantile_known_values`:
    - `chi2_quantile(0.99, 253)` ≈ 308,3 (abs 0,1);
    - `(0.999, 3)` ≈ 16,266 (abs 0,01);
    - `(0.999, 1)` ≈ 10,828 (abs 0,01);
    - `√chi2_quantile(0.999, 3)` rotunjit la 2 zecimale = 4,03; `√(0.999, 1)` → 3,29.
  - `test_c1_global_flags_underdeclared_sigma`: aceleași date, cu σ declarate de 4× mai mici decât zgomotul real → `c1.status == 'flag'`; cu σ corecte → `pass`.
  - `test_blocking_markers_are_c1_flagged_labels`: egal cu `solution.flagged`.
  - `test_c3_flags_large_coefficients`: un β construit cu o componentă 3,5 → `flag`.
  - `test_c4_flags_scale_error`: ținte scalate cu 1,15 în jurul centroidului → `c4.status == 'flag'` și `abs(c4['scale'] - 1) > 0.07`; fără scalare → `pass`.
  - `test_c4_flags_chord_over_two_sigma`.
  - `test_c5_not_assessed_without_mirror_or_groups`: model `SimpleNamespace` fără `mirror_indices` → `not_assessed`.
  - `test_c6_flags_nonconverged`.
  - În `tests/test_solver_gnm.py`: `test_template_asymmetry_is_small`: `asymmetry_mm(model, zeros) < 0.29` (auditul: 0,055).
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3: Implementează.**
  - **`chi2_quantile`:** bisecție pe funcția gamma incompletă inferioară regularizată P(dof/2, x/2). Pentru x < a + 1 folosește seria, altfel fracția continuă, cu `math.lgamma`. Toleranță 1e-10.
  - **C1:** valoarea globală e √(Σ z_i² / Σ dof_i) pe toți markerii.
  - **C3:** ‖β‖² se compară cu χ²_K(0,99), unde K = numărul de componente active, iar max|β_k| cu 3.
  - **C4:**
    - ŝ = scara din `weighted_umeyama(M(β)_v, p, w/σ̄²)` pe markerii FULL (M(β) în cadrul modelului, fără poză);
    - corzile: |reziduu| ≤ 2σ_j;
    - `not_assessed` pentru partea de scară dacă sunt < 3 FULL.
  - **C5:** în cadrul modelului, Y = μ + Bβ; Y_m = Y[mirror_indices] · (−1, 1, 1). Se aliniază rigid (Kabsch, s = 1) Y_m la Y pe masca `skin_exterior ∩ hockey_mask`, apoi A = √(mean(¼‖Y − Y_m,aliniat‖²)) pe mască. `None` / `not_assessed` dacă modelul nu are `mirror_indices` sau `group_mask`.
  - **C6:** `solution.converged`.
  - **`flags`:** câte un mesaj scurt pe criteriu semnalat, în engleză, ca restul mesajelor din cod.
- [ ] **Pas 4:** Rulează testele. Așteptat: PASS. Rulează suita completă.
- [ ] **Pas 5:** Commit: `feat(acceptance): C1 and C3-C6 checks for the unified solver`.

---

### Task 3: CSV v4 și construcția observațiilor

**Files:**
- Modify: `cranio/io_csv.py` (V4: magic, câmpuri, cititor, scriitor)
- Create: `cranio/observations.py`
- Test: `tests/test_csv_v4.py`, `tests/test_observations.py`

**Interfaces:**
- Consumes: `Observation`, `CONSTRAINTS` din Task 1.
- Produces:
  ```python
  # io_csv.py
  V4_MAGIC = "# gnm-marker-csv v4"
  V4_FIELDS = V3_FIELDS + ["sigma_n_mm", "sigma_t_mm", "constraint", "normal_x", "normal_y", "normal_z"]
  def write_marker_csv_v4(csv_path, rows, metadata=None) -> dict
  # read_marker_csv acceptă v4; marker_records[label] primește:
  #   sigma_n_mm: float | None, sigma_t_mm: float | None, constraint: str, normal: list[float] | None

  # observations.py
  SIGMA_SKIP_REASON = 'sigma not entered'
  NORMAL_SKIP_REASON = 'surface normal missing'
  def from_csv(targets, metadata, *, sigma_n_mm=None, sigma_t_mm=None) -> tuple[list[Observation], list[tuple[str, str]], dict]
  ```
  Al treilea element e `provenance`: `{'sigma_source': 'per_marker_csv' | 'workflow_metadata' | 'case_declaration', 'declared': {'sigma_n_mm': x, 'sigma_t_mm': y} | None, 'weight_source': 'explicit_column' | 'origin_factor_only', 'ignored_csv_weights': bool}`.

- [ ] **Pas 1: Scrie testele care pică:**
  - `test_v4_round_trip`: scrie cu `write_marker_csv_v4` (σ, tip, normală) → citește → `marker_records` conține valorile.
  - `test_v4_empty_sigma_is_not_entered`: `sigma_n_mm` gol → `from_csv` sare markerul cu `SIGMA_SKIP_REASON`. Pentru NORMAL și MINIMUM, `sigma_t_mm` gol e acceptat.
  - `test_v4_rejects_bad_values`: tip necunoscut, σ ≤ 0 sau infinit, normală cu ‖n‖ < 0,5 → `ValueError` cu numărul rândului.
  - `test_normal_derived_from_bone_to_target`: v4 cu normală goală, os și adâncime > 0 → normala = (țintă − os)/‖·‖. Fără os, la un marker NORMAL → sărit cu `NORMAL_SKIP_REASON`.
  - `test_v3_requires_case_declaration`: v3 obișnuit fără declarație → `ValueError` al cărui mesaj conține `--sigma-n-mm` și „v4”. Cu declarația → toți markerii FULL, iar `provenance['sigma_source'] == 'case_declaration'`.
  - `test_v3_workflow_metadata_supplies_sigma`: v3 cu `meta['workflow']['markers'][label]` (`sigma_n`, `sigma_t`, `constraint`, `normal`) → `sigma_source == 'workflow_metadata'`. Un marker cu `sigma_n` None e sărit cu motiv, restul se potrivesc (Review Focus 1). Declarația pe același fișier → `ValueError`.
  - `test_declaration_refused_on_v4`.
  - `test_catalog_weights_never_reach_observations`: v3 cu `weight=0.5` pe toate rândurile → toate `Observation.weight == 1.0` și `ignored_csv_weights` adevărat. Cu factor de origine în `marker_records` (`origin_weight_factor = 0.6`) → `weight == 0.6`. În v4, `weight` din coloană se folosește ca atare.
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3: Implementează.**
  - `read_marker_csv` recunoaște `V4_MAGIC` (versiunea 4). V4 are aceleași reguli ca v3 (inclusiv `units`/`coordinate_space`), plus coloanele noi.
  - În v1–v3, `weight` se citește ca azi (compatibilitate pentru factorii de origine). `from_csv` decide ce se folosește.
  - `write_marker_csv_v4` urmează `write_marker_csv_v3`: validare prin recitire și scriere atomică.
  - `workflow.validate_exchange` acceptă `meta['version'] in (3, 4)`. Restul validării ei se schimbă în Task 7.
- [ ] **Pas 4:** Rulează testele, apoi suita completă. Așteptat: verde.
- [ ] **Pas 5:** Commit: `feat(csv): v4 sigma, constraint and normal columns; observations from CSV`.

---

### Task 4: Corzile din documentul de craniometrie

**Files:**
- Modify: `cranio/craniometry.py`
- Test: `tests/test_chords.py`

**Interfaces:**
- Consumes: `Chord` din Task 1; `craniometry.resolve_controls(document, labels, vertices, skin_targets, records, bone_positions, model_sha256)` (existent).
- Produces:
  ```python
  LEGACY_CHORD_SIGMA_MM = 2.0
  CHORD_SIGMA_SKIP = 'chord sigma not entered'
  CHORD_SIGMA_UNCONFIRMED = 'chord sigma not confirmed (legacy 2 mm default)'
  def resolve_chords(document, labels, vertices, skin_targets, records, bone_positions, model_sha256) -> tuple[list[Chord], list[tuple[str, str]]]
  ```

- [ ] **Pas 1: Scrie testele care pică:**
  - `test_enabled_donor_distance_becomes_chord`: `document['donor_distances']` cu un rând (`vertices`, `bone_mm`, `offset_mm`, `sigma_mm` = 1,5) → `Chord(target_mm=bone_mm+offset_mm, sigma_mm=1.5)`.
  - `test_statistical_flag_is_ignored`: un rând doar în `statistical_distances` nu produce coardă.
  - `test_binding_skin_markers_mode_is_refused`: legătură activă cu `target_mode == 'skin_markers'` → `ValueError` care spune că ținta depinde de markeri.
  - `test_reviewed_binding_becomes_chord`: legătură activă cu ținta revizuită → coardă cu `influence` din document.
  - `test_missing_sigma_is_skipped`: `sigma_mm` 0 sau lipsă → sărită cu `CHORD_SIGMA_SKIP`.
  - `test_legacy_two_mm_needs_confirmation`: `sigma_mm == 2.0` fără `sigma_confirmed: true` → sărită cu `CHORD_SIGMA_UNCONFIRMED`. Cu `sigma_confirmed: true` → coardă.
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3: Implementează `resolve_chords`.**
  - Legăturile se obțin prin `resolve_controls`; modul `skin_markers` se refuză înainte.
  - Distanțele donor active vin din `document['donor_distances']` (rândurile cu `issue` sunt sărite cu motivul lor).
  - `validate_document` acceptă câmpul opțional boolean `sigma_confirmed` pe legături și pe distanțe.
  - `statistical_distances` nu mai e citit de fit. Validatorul îl tolerează în documentele vechi.
- [ ] **Pas 4:** Rulează testele, apoi suita completă. Așteptat: verde.
- [ ] **Pas 5:** Commit: `feat(craniometry): one authoritative chord set with explicit sigma`.

---

### Task 5: CLI-ul pe solver

**Files:**
- Modify: `gnm_reconstruct.py`, `cranio/config.py`, `cranio/pipeline.py`, `cranio/checks.py`, `cranio/report.py`
- Test: `tests/test_pipeline_solver.py`; adaptează `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `solve`, `Prior`, `SOLVER_REVISION` (Task 1); `acceptance.evaluate` (Task 2); `observations.from_csv` (Task 3); `craniometry.resolve_chords` (Task 4); `profile.refine(...)` (existent); `checks.check_side_swap(targets, rot, trans, scale)` (existent).
- Produces:
  - `PipelineConfig` cu câmpurile noi `sigma_n_mm: float | None = None`, `sigma_t_mm: float | None = None`, `prior_strength: float = 1.0`.
  - Câmpurile scoase: `regularization`, `lambda_base`, `lambda_min`, `lambda_max`, `skip_tps`, `max_correction_mm`, `face_cap_mm`, `protect_damping`, `scalp_offset_mm`, `dense_weight`, `dense_samples`, `tps_scalp_centres`, `tps_face_centres`, `no_face_dense`, `no_dense_fit`, `no_dense_tps`, `symmetry_weight`, `distance_weight`, `measurement_weight`, `prior_soft_sigma`, `prior_soft_weight`, `max_iter`, `tolerance`, `clip_sigma`, `dense_max_rows`, `dense_nose_weight`, `depth_weighting`.
  - `cranio.pipeline.RETIRED_OPTIONS: dict[str, str]` (opțiune → explicație). `gnm_reconstruct.py` refuză fiecare opțiune retrasă cu `parser.error` și trimite la CHANGELOG 5.3.0a1.
  - Raportul JSON conține:
    - `solver = solution.to_dict() | {'revision': SOLVER_REVISION}`;
    - `acceptance = evaluate(...)`;
    - `sigma_provenance`, `chords_skipped`, `excluded_markers` (doar cu `--exclude-outliers`).

- [ ] **Pas 1: Scrie testele care pică:**
  - `test_cli_fits_v4_and_reports_solver`: CSV v4 sintetic, generat dintr-un model fixture (`model_file` din `conftest.py`) → cod de ieșire 0. JSON-ul are `solver.revision == 'gnm-joint-1'`, `solver.converged`, iar `acceptance.c1.status` există. `face.obj` și `face_statistical.obj` sunt identice.
  - `test_cli_refuses_retired_options`: `--max-iter 10`, `--regularization auto`, `--local-correction`, `--depth-weighting sd`, `--measurement-weight 1` → fiecare dă exit 2, iar mesajul conține „5.3.0a1”.
  - `test_cli_v3_needs_declaration`: CSV v3 fără `--sigma-n-mm` → exit 2, cu mesaj. Cu `--sigma-n-mm 2 --sigma-t-mm 1` → 0, iar raportul are `sigma_provenance.sigma_source == 'case_declaration'`.
  - `test_cli_flags_outlier_without_dropping`: un marker deplasat cu 15 mm → status QC `needs_review`, iar raportul numește markerul, care rămâne în fit.
  - `test_cli_exclude_outliers_is_sequential_and_reported`: cu `--exclude-outliers` → markerul e scos, `excluded_markers` îl listează cu z-ul lui, iar fitul se reface.
  - `test_cli_warns_when_settings_differ_from_metadata`: metadate v4 cu `fit_settings.prior_strength = 2` și CLI implicit (1) → avertisment în raport.
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3: Implementează în `pipeline.py`:**
  - După încărcarea CSV-ului și aplicarea porților existente (B1, A1, `exclude`), construiește observațiile cu `from_csv(..., sigma_n_mm=cfg.sigma_n_mm, sigma_t_mm=cfg.sigma_t_mm)`. Markerii săriți ajung în lista existentă de săriți.
  - Corzile se construiesc din `document` (deja rezolvat din metadate sau din `--craniometry`) cu `resolve_chords`.
  - Priorul: `Prior(mean, scale)` din `--prior`, cu `strength = cfg.prior_strength * cfg.prior_weight`; `active` din `active_components`.
  - Se șterg etapele:
    - „[1] robust alignment”: `check_side_swap` primește poza finală cu scara 1;
    - constrângerile dense: `--skull` rămâne pentru verificarea mediană marker–craniu, QC-ul piele–os și punctele osoase;
    - LOO/adaptive, `stability_warnings`, vechiul `--exclude-outliers`, `flag_outliers`;
    - etapa TPS.
  - `v_final = v_world = solution.vertices`.
  - `--exclude-outliers` repetă: scoate markerul semnalat cu z maxim, apoi `solve` din nou, până nu mai e niciunul semnalat sau rămân < 4 markeri (atunci exit 2).
  - Statusul QC devine `needs_review` dacă `acceptance['flags']` e nevid.
  - `--profile-constraint` primește `solution.coefficients`, `scale=1.0`, `rotation`, `translation`, iar ca ponderi multiplicatorii w.
  - În `report.py`, `REFERENCE_MARKERS` se mută local, cu valoarea 48 (dacă mai e folosit), și nu se mai importă din `regularization`.
  - Metadatele v4 pot avea `fit_settings` (`prior_strength`, `identity_subspace`, `prior_sha256`, `craniometry_sha256`); dacă diferă de setările CLI → avertisment.
- [ ] **Pas 4:** Adaptează `tests/test_pipeline.py`: scoate opțiunile retrase din argumentele testelor și adaugă declarația σ unde intrarea e v3. Testele care verificau doar TPS, dense sau LOO se șterg în Task 9, nu aici. Dacă blochează suita acum, marchează-le `pytest.mark.skip(reason='removed in Task 9')`.
- [ ] **Pas 5:** Rulează testele noi, apoi suita completă. Așteptat: verde.
- [ ] **Pas 6:** Commit: `feat(cli): run the unified solver; retire lambda, IRLS, TPS and dense options`.

---

### Task 6a: Previzualizarea și finalizarea (module NumPy)

**Files:**
- Modify: `cranio/preview.py`, `cranio/finalize.py`
- Test: `tests/test_preview_solver.py`; adaptează `tests/test_finalize.py`

**Interfaces:**
- Consumes: Tasks 1, 2, 4.
- Produces:
  ```python
  # preview.py
  def observations_from_snapshot(snapshot) -> tuple[list[Observation], list[tuple[str, str]]]
  def fit_preview(model, snapshot, settings, prior=None) -> tuple[Solution, list[tuple[str, str]]]
  # finalize.py
  def finalize_snapshot(model, snap, settings, *, prior=None) -> tuple[np.ndarray, dict]
  ```
  `snapshot` (construit de add-on) primește, pe lângă `labels`, `verts`, `targets`, `weights`: `sigma_n`, `sigma_t` (listă; None = neintrodus), `constraints` și `normals` (listă de 3-tuple), plus `chords` (listă de `Chord`), care înlocuiește `measurement_controls`/`measurement_weight`. `settings` conține `identity_subspace`, `prior_strength`, `prior_weight`.

- [ ] **Pas 1: Scrie testele care pică:**
  - `test_preview_skips_markers_without_sigma`: 6 markeri, 2 cu `sigma_n=None` → `skipped` îi conține pe cei 2 cu `SIGMA_SKIP_REASON`, iar soluția folosește 4.
  - `test_preview_needs_three_full_markers`: eroarea din Task 1.
  - `test_preview_equals_cli_solver_for_same_inputs`: aceleași observații prin `fit_preview` și prin `solve` direct → `np.array_equal`.
  - `test_finalize_returns_solver_face_without_correction`: vârfurile stocate = `solution.vertices` în float32. `diagnostics['method'] == 'gnm-joint-1'`, iar `diagnostics` conține `acceptance`.
  - `test_finalize_blocks_flagged_markers`: un marker semnalat C1 → `ValueError` care îl numește și spune „reposition or exclude with a reason”.
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3: Implementează.**
  - `fit_preview` nu mai are regimul fără markeri (dense), λ, `max_iter` sau `clip_sigma`.
  - `finalize_snapshot` cere ≥ 4 markeri incluși și păstrează verificarea de rotunjire float32 (0,01 mm) și `geometry_quality(reference, world, stored, triangles)`, cu `reference = posed_mean`.
  - Statusul `needs_review` vine din `acceptance['flags']`.
  - Parametrul `dense` dispare.
- [ ] **Pas 4:** Adaptează `tests/test_finalize.py` la noua semnătură. Rulează suita completă. Așteptat: verde.
- [ ] **Pas 5:** Commit: `feat(preview): live preview and finalize through the unified solver`.

---

### Task 6b: Add-onul — previzualizare live, finalizare, σ, corzi, export v4

**Files:**
- Modify: `addon_v13.py`, `cranio/blender_finalize.py`, `cranio/blender_craniometry.py`
- Modify: `tools/blender_finalize_checks.py`, `tools/blender_benchmark.py`, `tools/blender_profile_checks.py`
- Create: `tools/blender_solver_checks.py` (verificări headless în Blender 5.0; în pytest nu există teste care importă add-onul, în afară de `test_packaging.py`)

**Interfaces:**
- Consumes: Task 6a (`fit_preview`, `finalize_snapshot`), Task 3 (`write_marker_csv_v4`), Task 4 (`resolve_chords`).
- Produces:
  - `_build_snapshot(scene)` cu câmpurile din Task 6a.
  - `_weight_of(label, item)` întoarce `item.fit_weight` dacă > 0, altfel `1.0` (catalogul nu mai contează).
  - Operatorul nou `GNM_OT_declare_sigma` (`bl_idname = 'gnm.declare_sigma'`), cu `sigma_n_mm` și `sigma_t_mm` > 0. Completează `wf_sigma_n`/`wf_sigma_t` doar unde sunt 0, la markerii plasați și incluși, și scrie `scene['gnm_sigma_declaration'] = {'sigma_n_mm', 'sigma_t_mm', 'labels': [...]}`.
  - `_export_markers` scrie CSV v4 (σ, `constraint` din `wf_constraint`, `normal` din `surface_axis`). Metadatele conțin `sigma_declaration` (dacă există), `fit_settings` (vezi Task 5) și documentul de craniometrie, ca azi.
  - `GNMDonorDistance` și legăturile de craniometrie primesc `sigma_confirmed: BoolProperty`, setat de callback-ul de modificare a lui `sigma_mm`. `sigma_mm` are implicit 0 și `min=0`. Proprietatea `statistical` dispare din UI și din document.
  - `blender_craniometry.snapshot_controls` devine `snapshot_chords(scene, labels, vertices, targets) -> tuple[list[Chord], list[tuple[str, str]]]`. Apelează `craniometry.resolve_chords` cu aceleași intrări pe care `snapshot_controls` le pregătea azi și nu mai depinde de `gnm_craniometry.weight`.

- [ ] **Pas 1:** Scrie `tools/blender_solver_checks.py`, după modelul `tools/blender_finalize_checks.py`. Fiecare verificare e o funcție numită, iar scriptul iese cu cod ≠ 0 la prima eroare:
  - `check_weight_of_defaults_to_one`;
  - `check_declare_sigma_fills_only_empty_fields`;
  - `check_export_markers_writes_v4_sigma_constraint_normal` (recitește CSV-ul cu `read_marker_csv`);
  - `check_live_result_reports_sigma_skips` (rezultatul live conține `skipped` cu motivul);
  - `check_legacy_chord_sigma_is_unconfirmed` (o scenă cu `sigma_mm = 2` vechi → coarda e sărită până la confirmare).
- [ ] **Pas 2:** Rulează scriptul în Blender (comanda din Pasul 4). Așteptat: FAIL.
- [ ] **Pas 3: Implementează:**
  - `_compute_fit` apelează `fit_preview`. Rezultatul live înlocuiește `lam`, `lam_src` și `n_clip` cu `converged`, `iterations`, `flagged` și `skipped`; panoul arată aceste câmpuri.
  - Setările `loo_auto`, `lambda_base`, `lambda_min`, `lambda_max`, `clip_sigma`, `dense_strength`, `dense_nose_weight`, `dense_max_rows`, `dense_enabled`, `dense_scalp_only` dispar din UI și din `_LIVE.cfg`. Proprietățile înregistrate rămân (scenele vechi se deschid), dar nu mai sunt citite.
  - Se adaugă proprietatea `prior_strength` (implicit 1).
  - Lansatorul CLI offline (în jurul `addon_v13.py:3700`) nu mai trimite opțiunile retrase. Trimite `--prior-strength`; nu trimite `--skull` cu opțiuni dense.
  - `blender_finalize` construiește `settings = {identity_subspace, prior_strength, prior_weight}` și nu mai pregătește dense.
- [ ] **Pas 4:** Actualizează `tools/blender_finalize_checks.py`, `tools/blender_benchmark.py` și `tools/blender_profile_checks.py` la noile câmpuri. Rulează-le în Blender, împreună cu `tools/blender_solver_checks.py`:
  `& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b --factory-startup --python tools\blender_solver_checks.py`
  (la fel pentru celelalte trei). Așteptat: ieșire 0.
- [ ] **Pas 5:** Rulează suita completă. Așteptat: verde.
- [ ] **Pas 6:** Commit: `feat(addon): live fit, finalize and CSV v4 export on the unified solver`.

---

### Task 7: Fluxul ghidat pe solver, cu replay pentru cazurile semnate

**Files:**
- Create: `cranio/guided_solver.py`
- Modify: `cranio/workflow.py`, `cranio/blender_workflow.py`, `cranio/workflow_ui.py`
- Modify: `cranio/donor_fit.py`, doar în `main()`: punctul de intrare replay. `deform()` rămâne neschimbat.
- Modify: `tools/blender_workflow_checks.py`
- Test: `tests/test_guided_solver.py`; adaptează `tests/test_manual_workflow.py`

**Interfaces:**
- Consumes: Tasks 1, 2, 4; `donor_fit.deform(model, state, diagnostic=False)` (înghețat); `quality.donor_surface_contacts(reference, final, triangles, skin_mask)`.
- Produces:
  ```python
  # workflow.py
  SOLVER_METHOD = 'gnm_statistical'
  def solver_settings() -> dict   # {'solver_revision': 'gnm-joint-1', 'diagnostic_revision': 3,
                                  #  'placement_revision': 1, 'correspondence_revision': 1}
  def is_signed_donor_case(state) -> bool
  # guided_solver.py
  def observations_from_state(state) -> tuple[list[Observation], list[tuple[str, str]]]
  def deform(model, state, *, diagnostic=False) -> tuple[np.ndarray, np.ndarray, dict]
  def deform_case(model, state, *, diagnostic=False) -> tuple[np.ndarray, np.ndarray, dict]  # dispatch
  ```
  `deform_case` apelează `donor_fit.deform` dacă `is_signed_donor_case(state)`, altfel `guided_solver.deform`. Raportul solverului păstrează cheile folosite de UI și de `workflow`:
  - `method`, `solver_revision`;
  - `markers` (pe etichetă: `residual_mm`, `sigma_units` = z);
  - `pairs` (aceeași regulă de direcție a perechii ca în donor, pe fața medie așezată);
  - `protected_markers` = `{}`;
  - `findings`;
  - `acceptance`, `chords`.

  Cu `diagnostic=True` se adaugă `reversed_or_collapsed_faces` (față de `posed_mean`) și `self_contacts`.

  **Corzile în fluxul ghidat:**
  - Starea pe solver are `skull['craniometry']` = `blender_craniometry.document(scene, include_frame=False)`. Fiind în `skull`, documentul intră în `input_digest`.
  - `guided_solver` construiește corzile cu `craniometry.resolve_chords` din acest document și din rândurile markerilor din stare.
  - Exportul scrie același document în metadatele CSV (`meta['craniometry']`), iar `validate_exchange` cere egalitatea lor.
  - Starea donor (pentru replay) se construiește exact ca azi, fără această cheie, ca amprenta cazurilor semnate să rămână aceeași.

- [ ] **Pas 1: Scrie testele care pică:**
  - `test_state_markers_become_observations`: rândurile incluse, cu `sigma_n`, `sigma_t`, `constraint`, `normal`, `target`, `weight` → `Observation`. Un rând NORMAL fără `sigma_t` e acceptat.
  - `test_value_errors_do_not_require_sigma_t_for_normal_and_minimum`.
  - `test_flagged_marker_is_blocking_finding`: finding `blocking=True`, cu eticheta și mesajul „reposition or exclude with a reason”. `workflow.require_ready` eșuează la pasul 7 chiar dacă există `acknowledgement`.
  - `test_c3_to_c6_flags_are_acceptable_findings`: findings fără `blocking`, care devin avertismente după acceptare (mecanismul existent).
  - `test_signed_legacy_case_replays_donor_bit_identical` (Review Focus 5): o stare semnată (`donor_revision` 4, `accepted_report == digest(diagnostic)`, `diagnostic['inputs'] == input_digest(state)`) → `deform_case` dă exact vârfurile `donor_fit.deform`.
  - `test_edited_signed_case_moves_to_solver`: aceeași stare cu un marker mutat → `is_signed_donor_case` fals, iar `deform_case` folosește solverul.
  - `test_magnitudes_are_displacement_from_posed_mean`.
  - `test_donor_main_replays_signed_csv`: `python -m cranio.donor_fit` pe un CSV de caz semnat → OBJ identic cu `donor_fit.deform`.
  - `test_guided_export_equals_cli_on_exported_csv` (C6): o stare gata, cu o distanță donor activă și o legătură revizuită → `guided_solver.deform` și pipeline-ul pe CSV-ul v4 scris din aceeași stare dau `np.array_equal` pe vârfuri.
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3: Implementează:**
  - **`blender_workflow.snapshot`:**
    - construiește întâi starea cu setările donor vechi, ca azi;
    - dacă `w.diagnostic` și `w.accepted_report` confirmă un caz semnat pentru exact aceste intrări (`is_signed_donor_case`), o păstrează cu `method='manual_donor'`;
    - altfel înlocuiește `settings` cu `solver_settings()` și pune `method=SOLVER_METHOD`;
    - `k_sigma`, `radius_mm`, `field_sigma_mm`, `protect` rămân în starea donor, nu și în cea a solverului.
  - **Înlocuiri și validare:**
    - `preview_tick`, `diagnose` și `GNM_OT_workflow_export.execute` apelează `deform_case` în loc de `donor_fit.deform`;
    - `workflow.validate_exchange` acceptă `method` ∈ {`manual_donor`, `gnm_statistical`} și versiunile 3 și 4. Pentru v4, validează în plus că `sigma_n_mm`, `sigma_t_mm`, `constraint` și `normal` din rânduri coincid cu starea.
  - **Exportul:** `markers.csv` v4, `face.obj` din `deform_case`, iar `checklist.json` are `solver_revision` (sau `donor_revision` la replay).
  - **Interfața (`workflow_ui.py`):**
    - ascunde setările donor pentru cazurile pe solver;
    - adaugă un rând de notă când un caz vechi trece pe solver: „The fit method changed to the GNM statistical solver; the face will differ from the previous donor result. The signed bundle on disk is unchanged.”;
    - adaugă butonul pentru `gnm.declare_sigma`.
- [ ] **Pas 4:** Actualizează `tools/blender_workflow_checks.py` și rulează-l în Blender 5.0. Așteptat: ieșire 0. Adaugă în el `check_cli_matches_blender_across_runtimes`:
  - exportă pachetul unui caz gata;
  - rulează CLI-ul din `.venv` (subprocess) pe `markers.csv`;
  - compară `face.obj` din cele două căi: diferența maximă pe vârfuri ≤ 0,001 mm (C6 între runtime-uri).

  Rulează și `tools/blender_legacy_scene_checks.py` (scena veche se deschide fără pierderi). Așteptat: ieșire 0.
- [ ] **Pas 5:** Rulează suita completă. Așteptat: verde.
- [ ] **Pas 6:** Commit: `feat(workflow): guided flow exports through the unified solver; signed donor cases replay`.

---

### Task 8: Instrumentele de analiză

**Files:**
- Modify: `cranio/evaluation.py`, `cranio/uncertainty.py`, `cranio/linear_uncertainty.py` (doar dacă mai folosește scara liberă sau λ), `cranio/prior_compare.py`
- Test: adaptează `tests/test_uncertainty.py`, `tests/test_record_uncertainty.py`, `tests/test_prior_compare.py` și testele evaluării

**Interfaces:**
- Consumes: `solve`, `Prior`, `observations.from_csv`.
- Produces:
  - `landmark_holdout(model, observations, prior=Prior(), identity_subspace='all') -> dict` (fără `fold_lambdas`);
  - `monte_carlo_identity(...)`: același contract de ieșire, fără `clipped_indices`, `clipped_active_count` și re-selecția λ.
  - Opțiunile CLI ale instrumentelor: `--sigma-n-mm`, `--sigma-t-mm`, `--prior-strength`. `--regularization` și `--max-iter` sunt refuzate, ca în Task 5.

- [ ] **Pas 1:** Adaptează sau scrie testele:
  - `test_holdout_refits_with_solver`;
  - `test_monte_carlo_uses_declared_sigma_observations`;
  - `test_tools_refuse_retired_options`.
  
  Șterge `test_auto_lambda_is_refitted_in_every_sample`, devenit caduc.
- [ ] **Pas 2:** Rulează testele. Așteptat: FAIL.
- [ ] **Pas 3:** Implementează trecerea pe solver.
- [ ] **Pas 4:** Rulează suita completă. Așteptat: verde.
- [ ] **Pas 5:** Commit: `feat(analysis): evaluation and uncertainty on the unified solver`.

---

### Task 9: Ștergerea codului vechi

**Files:**
- Modify: `cranio/optimize.py` (rămân doar `weighted_umeyama` și ce mai are apelanți după Tasks 5–8), `cranio/measurement_fit.py` (șters, dacă nu mai are apelanți), `cranio/fit_contract.py`, `cranio/geometry.py` (funcțiile dense fără apelanți), `cranio/landmarks.py` (`REGION_OFFSETS_MM`, `SCALP_OFFSET_MM`)
- Delete: `cranio/regularization.py`, `cranio/local_correction.py`, `cranio/data/dense_regions.json` (doar dacă geometria regiunilor nu mai e folosită în raport; altfel scoate numai offseturile)
- Keep: `cranio/tps.py` (îl folosește `landmark_proposals.py`), `cranio/depth_weighting.py` (îl folosește `tissue_compare.py`), `cranio/donor_fit.py`, `cranio/donor_pose.py`, `cranio/donor_distances.py` (replay)
- Tests: șterge sau rescrie testele care verifică doar comportamentul șters: `test_local_correction.py`, `test_local_spline.py`, `test_fit_contract.py`, `test_depth_weighting.py`, `test_identity_subspace.py` (părțile cu `LossConfig`/clip), `test_geometry_fit.py`, `test_preview_performance.py`, `test_validity_domain.py`, `test_marker_restoration.py` (λ), `test_landmarks_catalog.py` (offseturile dense), plus testele temporar marcate skip în Task 5.

- [ ] **Pas 1:** Pentru fiecare simbol de șters, `graphify query` / `git grep` confirmă zero apelanți în `cranio/`, `addon_v13.py`, `gnm_reconstruct.py`, `tools/`, `scripts/`. Lista ajunge în raportul taskului.
- [ ] **Pas 2:** Șterge codul și testele caduce. Un test care verifică și ceva încă valabil (subspațiul activ, priorul demografic, determinismul) se rescrie pe `solve`, nu se șterge.
- [ ] **Pas 3:** Pachetul (`tests/test_packaging.py` și lista de fișiere a add-onului) nu mai include fișierele șterse.
- [ ] **Pas 4:** Rulează suita completă. Așteptat: verde, fără niciun skip `removed in Task 9`.
- [ ] **Pas 5:** Commit: `refactor: remove the alternating solver, adaptive/LOO lambda, IRLS, TPS correction and dense offsets`.

---

### Task 10: Regresie, benchmark, documentație, versiuni

**Files:**
- Modify: `examples/regression/suite.json`
- Create: `baseline/5.3.0a1/snapshot.json`, `tools/bench_solver.py`
- Modify: `cranio/__init__.py`, `addon_v13.py` (`bl_info['version']`), `README.md`, `docs/GHID_RO.md`, `docs/MARKERS.md`, `docs/PERFORMANCE.md`, `CHANGELOG.md`, plus orice document găsit cu `git grep -l "LOO\|adaptive\|--local-correction\|donor_revision\|--max-iter"` în `docs/`
- Modify: `graphify-out/` (regenerat)

- [ ] **Pas 1:** `suite.json`:
  - `mean_model`: `--input ../synthetic_markers.csv --sigma-n-mm 1 --sigma-t-mm 1`;
  - `sparse_offset`: `--input sparse_offset.csv --sigma-n-mm 2 --sigma-t-mm 1`;
  - fără opțiunile retrase.
- [ ] **Pas 2:** `scripts/run_baseline.py --suite examples\regression\suite.json --model models\gnm_head.npz --record baseline\5.3.0a1`. Așteptat: ambele cazuri converg. Compară cu `regression-before` din Task 0 și notează, pe caz, RMS-ul la markeri, numărul de iterații și diferența maximă pe vârfuri.
- [ ] **Pas 3:** `tools/bench_solver.py` raportează timpul median al `fit_preview` la 8, 48 și 80 de markeri (20 de repetări) pe modelul GNM. Rulează-l și notează timpii în `docs/PERFORMANCE.md`. Ținta C6 e ≤ 100 ms; dacă e depășită, scrie asta explicit, nu ascunde.
- [ ] **Pas 4: Documentație.**
  - README, GHID_RO și MARKERS descriu:
    - solverul unic;
    - coloanele CSV v4;
    - declarația σ (CLI și Blender);
    - semnalarea markerilor;
    - corzile cu σ confirmat;
    - replay-ul donor;
    - opțiunile retrase.
  - CHANGELOG 5.3.0a1 are:
    - lista de opțiuni retrase (mesajul CLI trimite aici);
    - tabelul de regresie înainte și după;
    - nota că ponderile din catalog nu mai intră în fit.
- [ ] **Pas 5:** Versiuni: `5.3.0a1` și `(22, 0, 0)`. Rulează `graphify update .`.
- [ ] **Pas 6: Verificare finală:**
  - suita completă cu modelul;
  - `scripts/run_baseline.py --compare baseline\5.3.0a1` → „Matched 2 case(s)”;
  - verificările Blender atinse de taskuri: `blender_solver_checks`, `blender_finalize_checks`, `blender_workflow_checks`, `blender_legacy_scene_checks`, `blender_profile_checks`, `blender_catalog_checks`, `blender_smoke`, toate cu ieșire 0.
- [ ] **Pas 7:** Commit: `docs: unified solver release notes, regression baseline 5.3.0a1 and version bump`.
