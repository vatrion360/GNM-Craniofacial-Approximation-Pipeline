# Pielea urmărește craniul: plan de implementare

> **Pentru agenții care execută planul:** SUB-SKILL OBLIGATORIU: superpowers:subagent-driven-development (recomandat) sau superpowers:executing-plans, task cu task. Pașii au căsuțe (`- [ ]`) pentru urmărire.

**Scop:** pielea nu mai intră în os, iar fața urmărește craniul la grosimea dată de markerii cazului. Întâi se potrivește în modelul GNM, apoi urmează o corecție netezită în afara lui și o proiecție anti-penetrare.

**Arhitectură:** un pachet nou, doar NumPy, `cranio/skull_follow/`, cu șase piese:
- mesh-ul osului și căutarea celui mai apropiat punct;
- câmpul de grosime;
- vârfurile eligibile;
- observațiile pasului 1;
- corecția netezită;
- proiecția.

Un orchestrator le leagă pentru CLI, finalizare și fluxul ghidat. Previzualizarea live rulează doar pasul 1. Solverul (`cranio/solver.py`) nu se schimbă.

**Tehnologii:** Python + NumPy; pytest; Blender 5.0 pentru `tools/blender_*_checks.py`.

**Spec:** `docs/superpowers/specs/2026-11-29-skull-following-skin-design.md` (aprobat de autor la 29.11.2026). E autoritatea; citește-l înaintea oricărui task.

## Constrângeri globale

- **Pornire:** dintr-un worktree separat, de pe `main` @ `805f638`, ramura `feature/skull-following-skin`. Nu se schimbă ramura în checkout-ul comun.
- **Doar NumPy în codul partajat.** Nucleul `cranio/skull_follow/` nu folosește SciPy, trimesh sau mathutils, pentru că Blender nu are SciPy, iar C6 cere aceleași numere.
- **Fără valori implicite.** Nicio grosime, σ sau rază implicită: singurul parametru nou al cazului e raza R (mm), introdusă de utilizator. Fără R, funcția nu pornește.
- **Opt-in.** Cu funcția oprită, fața, hash-urile documentelor și CSV-urile rămân identice bit cu bit cu `805f638`.
- **Determinism.** Același runtime dă aceiași biți. Blender și CLI diferă cu cel mult 0,001 mm pe vârfuri.
- **Previzualizarea live** (fit + aplicare) rămâne ≤ 100 ms, cu pasul 1 pornit.
- **C2 dur:** după pasul 3, 0 vârfuri `skin_exterior` sub −0,05 mm față de os, numărate pe vârfurile aflate la ≤ 30 mm de os.
- **Câmpul de grosime** se aplică doar pe zonele GNM ale feței (`*_region`). Sunt excluse grupurile `upper_lip`, `lower_lip`, `eye_sockets`, `ears`, `mouth_sock` și orice vârf al cărui os e la > d(s) + 12 mm. Pielea fără zonă primește doar proiecția, cu δ_min = 0.
- **Line endings:** fișierele noi au CRLF; fișierele existente își păstrează terminațiile. Rulează `graphify update .` o singură dată, la final (commit separat de tip chore).
- **Teste:** `D:/GNM20/GNM-Craniofacial-Approximation-Pipeline-release-t-final-5.1.0rc1/v21/.venv/Scripts/python.exe -m pytest tests -q -p no:cacheprovider`, cu `GNM_MODEL_PATH=D:/GNM20/GNM-Craniofacial-Approximation-Pipeline-release-t-final-5.1.0rc1/v21/models/gnm_head.npz` pentru testele `integration`. ZIP-ul add-on-ului se reconstruiește cu `tools/build_addon.py` înainte de verificările Blender.
- **Co-Authored-By:** linia de co-autor din commit e cea din atribuirea agentului care face commit-ul.

## Puncte de urmărit la review

Cazuri pe care spec-ul le implică, dar nu le acoperă explicit. Fiecare are un test în task-ul indicat.

1. **Craniu cu găuri sau fragmentar** (frecvent la cranii medievale). Când cel mai apropiat punct cade pe o margine deschisă a mesh-ului, semnul e nesigur, iar vârful nu se proiectează și nu primește câmp. Raportul îl numără. Teste: Task 1 `test_boundary_closest_points_are_flagged`, Task 6 `test_open_boundary_vertices_are_not_projected`.
2. **Normalele osului nerevizuite sau întoarse.** Funcția refuză să pornească fără normale revizuite (în CLI, `--skull-normals-reviewed`). Test: Task 8 `test_skull_follow_requires_reviewed_normals`.
3. **R mare, cu markeri din zone îndepărtate.** Filtrul de zone și vecinătăți îi oprește: un marker de pe bărbie nu dă grosime pe frunte, oricât de mare e R. Test: Task 2 `test_zone_filter_blocks_distant_markers`.
4. **Markeri fără adâncime, `MINIMUM` sau excluși din fit.** Nu intră în câmp. Test: Task 2 `test_only_fitted_full_and_normal_markers_feed_the_field`.
5. **δ_min la un marker mai mare decât adâncimea lui.** Vârfurile de marker nu se mută în pasul 3, iar raportul semnalează conflictul. Test: Task 6 `test_marker_vertices_stay_fixed_and_conflicts_are_reported`.

---

### Task 0: Worktree, ramura și documentele

- [ ] **Pasul 1:** `git worktree add .claude/worktrees/skull-following-skin -b feature/skull-following-skin main`, apoi intră în worktree.
- [ ] **Pasul 2:** Copiază spec-ul și acest plan din checkout-ul principal (sunt netracked) și fă commit: `docs: skull-following skin design and plan`.

---

### Task 1: Mesh-ul osului și cel mai apropiat punct (`mesh.py`, `nearest.py`)

**Fișiere:**
- Creezi: `cranio/skull_follow/__init__.py`, `mesh.py`, `nearest.py`
- Test: `tests/test_skull_follow_nearest.py`

**Interfețe**
- `BoneMesh(vertices: np.ndarray (V,3) float64, triangles: np.ndarray (F,3) int64)`, dataclass înghețată; validează valori finite și indici.
- `canonical_bone_mesh(vertices, triangles) -> BoneMesh`: rotunjește coordonatele exact ca `export.export_obj` (`f'{x:.6f}'`, apoi `float(...)`). Mesh-ul folosit în Blender are astfel aceiași biți ca OBJ-ul citit de CLI.
- `read_bone_obj(path) -> BoneMesh`: cititor OBJ doar NumPy (liniile `v` și `f`, fețe triunghiulare, indici de la 1).
- `ClosestPointIndex(mesh: BoneMesh)` cu `.query(points (Q,3)) -> NearestResult(closest (Q,3), signed_mm (Q,), normal (Q,3), on_open_boundary (Q,) bool)`:
  - punctul cel mai apropiat e exact, pe triunghiuri;
  - `signed_mm` = (punct − cel mai apropiat)·normala feței;
  - `on_open_boundary` e adevărat când cel mai apropiat punct cade pe o muchie care aparține unui singur triunghi.

**Decizii**
- **Căutarea:** printr-o grilă uniformă de celule; celula are de 2 ori lungimea medie a muchiilor.
- **Egalitățile:** triunghiul cu indicele cel mai mic câștigă, ca rezultatul să fie determinist.

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_cube_hand_computed`: un cub de 10 mm. Punctul (5, 5, 15) dă `closest` (5, 5, 10) și `signed` +5; punctul (5, 5, 9) dă `signed` −1.
  - `test_matches_brute_force_on_random_mesh`: un mesh aleator mic (seed fix), comparat cu forța brută pe toate triunghiurile, `abs=1e-12`.
  - `test_boundary_closest_points_are_flagged`: un singur triunghi; un punct lângă muchia lui are `on_open_boundary` adevărat.
  - `test_canonical_mesh_round_trips_obj`: `export_obj` urmat de `read_bone_obj` dă exact (`np.array_equal`) `canonical_bone_mesh`.
  - `test_query_is_bitwise_deterministic`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL (import).
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): bone mesh and exact closest point in NumPy`.

---

### Task 2: Câmpul de grosime (`depth_field.py`)

**Fișiere:**
- Creezi: `cranio/skull_follow/depth_field.py`
- Test: `tests/test_skull_follow_field.py`

**Interfețe**
- `FieldMarker(label: str, vertex: int, bone_xyz: tuple, depth_mm: float, sigma_n_mm: float, constraint: str)`.
- `face_zones(model: FaceModelData) -> dict[str, np.ndarray[bool]]`: grupurile `*_region`, cu prag 0,5.
- `zone_neighbours(model, zones) -> dict[str, frozenset[str]]`: o zonă e vecină cu alta când un triunghi are vârfuri în ambele. Zona e propria ei vecină.
- `field_markers(observations, records, bone_positions) -> list[FieldMarker]`: intră doar markerii incluși în fit, cu adâncime și σₙ introduse, constrângere `FULL` sau `NORMAL` și os observat.
- `DepthField(markers, zones, neighbours, radius_mm)` cu `.evaluate(vertex_ids, bone_points) -> FieldValue(depth_mm, sigma_mm, valid, contributors)`:
  - **Ponderea** markerului i: w_i = (1 − (r_i/R)²)² pentru r_i = ‖s − b_i‖ < R, altfel 0. Singura scară e R.
  - **Markerii admiși:** doar cei al căror vârf e într-o zonă vecină cu o zonă a vârfului de piele.
  - **Grosimea:** d = Σwᵢdᵢ/Σwᵢ.
  - **Incertitudinea:** σ² = Σwᵢσₙ,ᵢ²/Σwᵢ + Σwᵢ(dᵢ − d)²/Σwᵢ.
  - **Fără marker admis:** `valid=False`.

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_hand_computed_two_markers`: markeri la (0,0,0) cu d=4, σ=1 și la (10,0,0) cu d=6, σ=1; R=20.
    - s=(5,0,0) dă d=5 și σ=√2;
    - s=(25,0,0) dă d=6 și σ=1, pentru că doar al doilea marker e în rază;
    - s=(40,0,0) dă `valid=False`.
  - `test_zone_filter_blocks_distant_markers`: un marker din `chin_region` nu contribuie pentru un vârf din `forehead_region`, nici cu R = 500. Folosește un `FaceModelData` sintetic cu două zone ne-vecine.
  - `test_only_fitted_full_and_normal_markers_feed_the_field`: sunt excluși `MINIMUM`, adâncimea neintrodusă, `use_for_fit` fals și osul `reconstructed`.
  - `test_unzoned_marker_does_not_contribute`: un marker cu vârf fără zonă (ca Eurion) nu contribuie.
  - `test_radius_is_required`: R ≤ 0 sau lipsă dă `ValueError`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): depth field from the case markers`.

---

### Task 3: Vârfurile eligibile și eșantionul (`eligible.py`)

**Fișiere:**
- Creezi: `cranio/skull_follow/eligible.py`
- Test: `tests/test_skull_follow_eligible.py`

**Interfețe**
- `EXCLUDED_GROUPS = ('upper_lip', 'lower_lip', 'eye_sockets', 'ears', 'mouth_sock')`.
- `COVERAGE_MARGIN_MM = 12.0` (regula de acoperire C2 din audit).
- `eligible_field_vertices(model, vertices, index: ClosestPointIndex, field: DepthField, taken_vertices: set[int]) -> Eligible(vertex_ids, bone, field_value)`. Un vârf e eligibil dacă:
  - e în `skin_exterior`;
  - e într-o zonă `*_region`;
  - nu e în `EXCLUDED_GROUPS`;
  - nu e în `taken_vertices` (vârfuri de marker și de ochi);
  - nu are cel mai apropiat punct pe o margine deschisă;
  - câmpul e valid acolo;
  - distanța la os e ≤ d(s) + 12.
- `sample_vertices(vertex_ids, count: int) -> np.ndarray`: eșantion determinist, cu pas egal pe lista sortată.
- Constante de inginerie, numite și documentate:
  - `FIELD_SAMPLE = 2000` pentru finalizare și CLI;
  - `LIVE_FIELD_SAMPLE = 200` pentru previzualizare. Se ajustează în Task 10 dacă bugetul de 100 ms o cere; valoarea finală se raportează.

**Pași**
- [ ] **Pasul 1: Teste care pică**, pe `FaceModelData` sintetic cu grupuri:
  - `test_excluded_groups_and_unzoned_skin_are_not_eligible`;
  - `test_coverage_rule_drops_far_vertices` (vârful aflat la d+12,5 mm iese, cel la d+11,5 intră);
  - `test_marker_and_eye_vertices_are_not_eligible`;
  - `test_sample_is_deterministic_and_sorted`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): eligible skin vertices and deterministic sample`.

---

### Task 4: Pasul 1 (observații în solver, cu treceri de corespondență)

**Fișiere:**
- Creezi: `cranio/skull_follow/observations.py`
- Test: `tests/test_skull_follow_step1.py`

**Interfețe**
- `FIELD_LABEL = 'SkullFollow_{vertex}'`.
- `CORRESPONDENCE_PASSES = 3`.
- `step1_observations(eligible: Eligible, sample_ids, field_markers) -> list[Observation]`:
  - **Vârfurile din eșantion** primesc o observație `NORMAL`, cu ținta s + d·n, normala n și σₙ = σ.
  - **Celelalte vârfuri eligibile** primesc o observație `MINIMUM`, cu ținta s + max(0, d − 2σ)·n și σₙ = σ.
  - **Ponderea:** fie k markerul cu cea mai mare pondere în câmpul observației j, iar S_k mulțimea observațiilor de câmp al căror marker dominant e k. Atunci `weight_j = min(1, 1/|S_k|)`, deci informația de câmp din jurul unui marker nu depășește o observație.
- `fit_step1(model, marker_observations, chords, prior, index, field, taken_vertices, sample_size) -> Step1Result(solution, field_observations, passes)`:
  - fiecare trecere recalculează corespondența piele–os pe fața curentă;
  - observațiile de câmp sunt adăugate la cele de marker, iar `solve` se reapelează;
  - sunt exact `CORRESPONDENCE_PASSES` treceri.

**Pași**
- [ ] **Pasul 1: Teste care pică**, cu modelul sintetic din `tests/test_solver.py` (elipsoid) și un os sferic concentric (`BoneMesh` dintr-o icosferă):
  - `test_field_weight_never_exceeds_one_observation_per_marker`: Σ ponderi pe fiecare marker dominant ≤ 1.
  - `test_step1_moves_skin_toward_field_targets`: distanța medie la ținte scade față de fitul doar pe markeri.
  - `test_minimum_rows_pull_skin_out_of_bone`: un os umflat, astfel încât fața medie intră în el; după pasul 1, numărul de vârfuri în os scade.
  - `test_step1_is_bitwise_deterministic`.
  - `test_field_rows_never_reuse_marker_vertices`: `validate_observations` acceptă lista combinată.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): step 1 field and anti-penetration observations`.

---

### Task 5: Pasul 2 (corecția netezită în afara modelului)

**Fișiere:**
- Creezi: `cranio/skull_follow/correction.py`
- Test: `tests/test_skull_follow_correction.py`

**Interfețe**
- `SmoothedSpline(centers (M,3), values (M,3), sigma (M,), scale: float)`:
  - nucleul este −r, plus un polinom afin, ca în `tps.py`;
  - sistemul este (K + scale·diag(σ²)) α + P β = values, cu Pᵀα = 0.
  - Implementarea e doar NumPy (`np.linalg.solve`). Dacă matricea e singulară, ridică `ValueError` — fără fallback.
- `GCV_SCALES = tuple(10.0 ** (k/4) for k in range(-12, 13))`: grilă fixă. Se alege scara cu scorul GCV minim; la egalitate câștigă scara cea mai mare.
- `step2_correction(model, vertices, field_points: (ids, targets, normals, sigma), marker_points: (ids, targets, sigma), eligible_ids) -> Step2Result(displacement (N,3), applied: bool, reason, scale, rms_z)`:
  - **Când se aplică:** doar dacă RMS(z) pe câmp și markeri e > 1. Altfel deplasarea e zero, iar `reason='residuals within noise'`.
  - **Reziduul de câmp:** componenta pe normală, (țintă − x)·n.
  - **Reziduul de marker:** vectorul (țintă − x).
  - **Unde se aplică:** pe vârfurile eligibile și pe vârfurile de marker, cu pondere 1. Ponderea scade liniar la 0 pe `TRANSITION_RINGS = 3` inele de vecini în mesh; în rest e 0.

**Pași**
- [ ] **Pasul 1: Teste care pică.** Scenariul E8 din audit pe modelul sintetic: adevărul = fața modelului + o cucuie netedă de 4 mm, cu raza de 20 mm, în afara bazei. Țintele de câmp și de marker vin din adevăr.
  - `test_correction_reduces_error_without_noise`: eroarea RMS pe vârfurile neconstrânse scade față de pasul 1.
  - `test_correction_does_not_increase_error_at_sigma_two`: cu zgomot σₙ = 2 mm (seed fix), eroarea nu crește.
  - `test_no_correction_when_residuals_within_noise`: RMS(z) ≤ 1 dă deplasare zero și motivul exact.
  - `test_correction_is_zero_outside_eligible_and_transition`.
  - `test_spline_reproduces_affine_field_exactly`: un câmp afin e reprodus la `1e-9`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): sigma-smoothed out-of-model correction with GCV`.

---

### Task 6: Pasul 3 (proiecția anti-penetrare)

**Fișiere:**
- Creezi: `cranio/skull_follow/projection.py`
- Test: `tests/test_skull_follow_projection.py`

**Interfețe**
- `C2_TOLERANCE_MM = 0.05`.
- `C2_SET_DISTANCE_MM = 30.0`.
- `SMOOTHING_RINGS = 2`.
- `step3_projection(model, vertices, index, field, marker_vertices) -> Step3Result(vertices, moved_count, conflicts, open_boundary_skipped, c2_before, c2_after)`:
  - **Ce vârfuri se mută:** vârfurile `skin_exterior` cu `signed < δ_min` se mută pe normală până la δ_min. δ_min = max(0, d − 2σ) unde câmpul e valid, altfel 0.
  - **Netezirea:** deplasarea se netezește pe `SMOOTHING_RINGS` inele.
  - **Trecerea finală, fără netezire:** reproiectează fiecare vârf rămas sub −`C2_TOLERANCE_MM`.
  - **Ce nu se mută:** vârfurile de marker. Un marker care ar încălca δ_min intră în `conflicts`. Vârfurile al căror cel mai apropiat punct e pe o margine deschisă se numără în `open_boundary_skipped`.
  - **C2:** se numără pe vârfurile aflate la ≤ 30 mm de os.

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_no_skin_left_inside_bone`: os sferic umflat, deci `c2_after == 0`.
  - `test_marker_vertices_stay_fixed_and_conflicts_are_reported`.
  - `test_open_boundary_vertices_are_not_projected`.
  - `test_unzoned_skin_projects_to_zero_clearance_only`: pe pielea fără câmp, vârful ajunge pe os, nu la o grosime.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): final anti-penetration projection`.

---

### Task 7: Orchestratorul (`run.py`)

**Fișiere:**
- Creezi: `cranio/skull_follow/run.py`
- Test: `tests/test_skull_follow_run.py`

**Interfețe**
- `SkullFollowSettings(radius_mm: float, field_sample: int, live: bool)`.
- `skull_follow_fit(model, marker_observations, chords, prior, bone: BoneMesh, records, bone_positions, settings, taken_vertices) -> SkullFollowResult(statistical: Solution, final_vertices, report: dict)`:
  - **Cu `live=True`:** rulează doar pasul 1, cu eșantionul mic; `final_vertices` = fața pasului 1.
  - **Altfel:** rulează pașii 1, 2 și 3.
- **Cheile din `report`:** `radius_mm`, `field_marker_count`, `eligible_count`, `field_sample`, `passes`, `step2`, `step3`, `c1_after` și `out_of_model`.
  - `step2`: {applied, reason, scale, rms_z}.
  - `step3`: {moved_count, conflicts, open_boundary_skipped, c2_before, c2_after}.
  - `c1_after`: z-ul markerilor pe fața finală, cu aceeași formulă ca solverul.
  - `out_of_model`: {max_mm, mean_mm, percent_vertices_over_sigma}.

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_run_end_to_end_synthetic`: `c2_after == 0`, iar cheile raportului sunt complete.
  - `test_live_runs_step1_only`.
  - `test_run_is_bitwise_deterministic`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): orchestrate steps 1-3`.

---

### Task 8: Setările cazului (craniometrie, CSV v4, flaguri CLI)

**Fișiere:**
- Modifici: `cranio/craniometry.py`, `cranio/pipeline.py` (doar setările), `gnm_reconstruct.py`, `cranio/config.py`
- Teste: `tests/test_craniometry.py`, `tests/test_skull_follow_settings.py`

**Interfețe**
- **Blocul nou în documentul de craniometrie:** `skull_follow = {'enabled': bool, 'radius_mm': float > 0}`.
  - Se validează în `validate_document`.
  - Se scrie doar când e pornit, deci hash-ul documentelor vechi nu se schimbă.
- **Flaguri CLI:** `--skull-follow` și `--depth-radius-mm R`. Ambele cer `--skull` și `--skull-normals-reviewed`.
- **Cine decide:**
  - blocul din document e autoritar;
  - flagurile se folosesc doar fără bloc;
  - un conflict între ele dă `ValueError`.
- `fit_settings` din CSV v4 înregistrează `skull_follow`.

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_block_validation`.
  - `test_document_hash_unchanged_when_off`.
  - `test_skull_follow_requires_reviewed_normals`.
  - `test_cli_flags_conflict_with_document_block`.
  - `test_radius_required`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(skull-follow): case settings, CLI flags and fit settings`.

---

### Task 9: CLI-ul (`pipeline.py`, raportul)

**Fișiere:**
- Modifici: `cranio/pipeline.py`, `cranio/report.py`
- Test: `tests/test_pipeline_skull_follow.py` (`integration`, pe modelul oficial)

**Comportamentul**
- **Când e pornit:**
  - osul se citește cu `read_bone_obj`, sau cu cititorul existent pentru PLY/STL, convertit apoi la `canonical_bone_mesh`;
  - `skull_follow_fit` înlocuiește apelul `solve`;
  - `face_statistical.obj` = fața pasului 1;
  - `face.obj` = fața finală;
  - se scrie `face_skull_follow_correction.ply`, harta deplasării (pașii 2 și 3);
  - raportul JSON primește cheia `skull_follow`;
  - raportul text primește o secțiune cu C2 înainte și după, deplasarea din afara modelului, scara GCV, conflictele și marginile deschise.
- **Când e oprit:** totul rămâne identic bit cu bit.

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_off_is_bitwise_identical`: comparație cu ieșirea dinainte, pe un caz sintetic.
  - `test_on_removes_skin_in_bone`: pe modelul oficial, cu un caz sintetic al cărui os e fața medie umflată, `c2_after == 0`.
  - `test_report_sections`.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele, plus `tests/test_pipeline*.py`. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(cli): skull-following skin in the fit and the report`.

---

### Task 10: Previzualizarea, finalizarea și fluxul ghidat (NumPy)

**Fișiere:**
- Modifici: `cranio/preview.py`, `cranio/finalize.py`, `cranio/guided_solver.py`, `cranio/workflow.py`
- Teste: `tests/test_preview_solver.py`, `tests/test_finalize.py`, `tests/test_guided_solver.py`

**Interfețe**
- **Cheia nouă din snapshot:** `skull_follow = {'bone': BoneMesh, 'settings': SkullFollowSettings, 'records': ..., 'bone_positions': ...}`.
- `fit_preview` rulează `skull_follow_fit` cu `live=True`.
- `finalize_snapshot` și `guided_solver.deform` rulează cu `live=False`.
- `workflow.validate_exchange` refuză exportul când setările diferă de fitul revizuit (ca la ochi).

**Pași**
- [ ] **Pasul 1: Teste care pică.**
  - `test_preview_step1_only`.
  - `test_finalize_runs_all_steps`.
  - `test_guided_face_equals_cli_face_bitwise`, `integration`.
  - `test_export_refuses_changed_skull_follow_settings`.
  - `test_finalize_blocks_marker_flagged_after_correction`: un marker care depășește limita C1 după corecție (`report['c1_after']`) blochează finalizarea cu mesajul existent, ca azi (spec 5.5).
  - Cronometrare: previzualizarea sintetică cu `LIVE_FIELD_SAMPLE` rămâne sub 100 ms. Dacă nu, ajustează `LIVE_FIELD_SAMPLE` și raportează.
- [ ] **Pasul 2:** Rulează testele. Rezultat așteptat: FAIL.
- [ ] **Pasul 3:** Implementează.
- [ ] **Pasul 4:** Rulează testele. Rezultat așteptat: PASS.
- [ ] **Pasul 5:** Commit: `feat(preview): skull-following skin in preview, finalize and guided fit`.

---

### Task 11: Add-on-ul Blender

**Fișiere:**
- Modifici: `addon_v13.py`, `cranio/blender_craniometry.py`, `cranio/blender_finalize.py`, `cranio/blender_workflow.py`, `tools/blender_smoke.py`
- Creezi: `tools/blender_skull_follow_checks.py`

**Comportamentul**
- **Panoul:** comutator „Skin follows skull” și câmpul R (mm, 0 = neintrodus), cu raportul ultimului fit (C2, deplasarea din afara modelului).
- **Mesh-ul osului** se construiește din sursele osoase înregistrate, la manifestul curent, prin `canonical_bone_mesh`. Exportul pachetului scrie întotdeauna `observed_bones.obj` când funcția e pornită.
- **Previzualizarea live** rulează pasul 1. Finalizarea rulează pașii 1–3.

**Pași**
- [ ] **Pasul 1:** Scrie verificările Blender:
  - `check_default_document_unchanged`;
  - `check_live_step1_budget` (≤ 100 ms);
  - `check_finalize_removes_skin_in_bone`;
  - `check_c6_skull_follow`: exportul din Blender și CLI-ul pe pachet dau aceleași vârfuri bit cu bit în același runtime, iar între runtime-uri ≤ 0,001 mm.
  Rulează smoke-ul (cu ZIP-ul reconstruit). Rezultat așteptat: FAIL.
- [ ] **Pasul 2:** Implementează.
- [ ] **Pasul 3:** Rulează smoke-ul. Rezultat așteptat: `BLENDER_SMOKE_PASS`. Rulează și `pytest` complet.
- [ ] **Pasul 4:** Commit: `feat(addon): skin follows skull: panel, live step 1, finalize and C6`.

---

### Task 12: Verificarea pe cazul manual și documentația

**Fișiere:**
- Creezi: `tools/skull_follow_manual_check.py`, `docs/SKULL_FOLLOWING_SKIN.md`
- Modifici: `docs/GHID_RO.md` (secțiune scurtă), `README.md` (o linie)

**Pași**
- [ ] **Pasul 1:** Scrie `tools/skull_follow_manual_check.py <run-folder> <npz> --radius-mm R`. Scriptul rulează CLI-ul pe `markers.csv`, cu osul dat, cu funcția pornită și oprită, apoi raportează:
  - C2 înainte și după, cu punctul cel mai apropiat exact pe triunghiuri;
  - deplasarea din afara modelului;
  - C1 la markeri.
  Datele utilizatorului (`Manual-Test/`) nu intră în repo.
- [ ] **Pasul 2:** Rulează-l pe `Manual-Test/20261129T081853_865df776` cu `skull.ply` și R = 20 mm. Rezultat așteptat: C2 oprit = 169 (linia de bază), C2 pornit = 0. Pune numerele în raportul task-ului.
- [ ] **Pasul 3:** Scrie documentația pentru utilizator. Ea explică:
  - ce face funcția, pornire, R și zonele;
  - ce nu face: calota primește doar interdicția de a intra în os;
  - raportul;
  - limitele: neverificat pe perechi CT, și craniile cu găuri.
- [ ] **Pasul 4:** Rulează `pytest` complet și smoke-ul. Apoi `graphify update .` și două commit-uri: `docs: skin follows skull` și `chore(graphify): refresh code graph`.
