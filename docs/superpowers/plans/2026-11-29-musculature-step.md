# Pasul M, musculatura: plan de implementare

**Spec:** `docs/superpowers/specs/2026-11-29-musculature-step-design.md` (aprobat de autor la 29.11.2026, cu propunerile din §8). E autoritatea pentru orice decizie.

**Ramura:** `feature/musculature-step`, din `main` @ `9a9d92c`, în worktree-ul `.claude/worktrees/musculature-step`.

## Constrângeri globale

- **Doar NumPy în nucleu.** `cranio/musculature/` nu folosește SciPy, trimesh sau mathutils. Refolosește `cranio/skull_follow/nearest.py` și `mesh.py`.
- **Opt-in.** Fără set muscular, ieșirile, raportul și cheile lui rămân identice.
- **Fără valori anatomice implicite.** Constantele geometrice sunt numite în cod și raportate:
  - `G_MM = 3.0`, cu sensibilitatea pe `(2.0, 5.0)`;
  - `OUTSIDE_TOLERANCE_MM = 0.05`;
  - `IN_BONE_MM = 0.5`;
  - `GAP_MAP_DISTANCE_MM = 30.0`;
  - `WARN_OUTSIDE_FRACTION = 0.10`.
- **Fișierele noi** au terminații CRLF; cele existente își păstrează terminațiile. `graphify update .` se rulează o singură dată, la final, într-un commit separat.
- **Teste:** `.venv/Scripts/python.exe -m pytest tests -q -p no:cacheprovider`, cu `GNM_MODEL_PATH` setat. Smoke-ul Blender rulează cu `GNM_MODEL_PATH` și `GNM_EXTERNAL_PYTHON`, după reconstruirea ZIP-ului.
- **Licență.** Mesh-urile BodyParts3D nu intră în repo. Testele folosesc geometrie sintetică.

## Task 1: Manifestul setului muscular (`cranio/musculature/manifest.py`)

- **Constante:** `LAYERS = ('01_Masticatie', '02_Mimica_profunda', '03_Mimica_superficiala', '04_Scalp')` și `STATUS = 'estimated_generic'`.
- **`bone_fingerprint(mesh: BoneMesh) -> str`:** SHA-256 al `vertices.tobytes()` și `triangles.tobytes()` ale osului canonic (little-endian float64/int64), cu un prefix de schemă.
- **`load_muscle_set(path) -> MuscleSet(manifest, muscles[(record, BoneMesh)], base_dir)`:**
  - validează schema, unitățile, spațiul, stratul și `side`;
  - verifică SHA-256 al fiecărui OBJ; un hash diferit dă `ValueError`;
  - citește mesh-urile cu `read_bone_obj`;
  - refuză setul gol și duplicatele FMA+nume.
- **`set_status(muscle_set, bone_fingerprint) -> dict(state, reasons, warnings)`:**
  - `state` = `current` sau `stale`; `stale` când `target_bone.fingerprint` nu se potrivește;
  - avertisment când `contact_corrected` e fals.
- **`write_manifest(...)`**, pentru unealtă.
- **Teste:** hash schimbat, strat necunoscut, amprentă diferită → `stale`, avertisment pentru `contact_corrected`, un set încărcat la fel de două ori.

## Task 2: Unealta `tools/muscle_set_from_transfer.py`

`<folder-transfer> <skull> --output <folder> [--meshes meshes_contact_corrected|meshes]`:
- citește `fit_report.json` (nume, fișier, strat, sursa atlasului);
- copiază OBJ-urile în `<output>/meshes`, cu SHA-256;
- deduce `side` din nume și FMA din numele fișierului;
- calculează amprenta craniului din fișierul dat (OBJ prin `read_bone_obj`; PLY/STL prin trimesh, apoi `canonical_bone_mesh`);
- `contact_corrected` e adevărat dacă folderul ales e `meshes_contact_corrected`; altfel fals.

Test: un folder de transfer sintetic dă un set care se încarcă și are statutul `current`.

## Task 3: Razele și primul strat (`cranio/musculature/rays.py`)

- **`ray_hits(origin, direction, triangles, owners, max_t) -> (t sortat, owner)`:** Möller–Trumbore vectorizat. Pentru memorie, triunghiurile se filtrează mai întâi după distanța de la rază la cutia lor încadratoare.
- **`first_layer(t, owners, gap_mm) -> (thickness, muscles)`:** lanțul începe la ≤ G de os și continuă cât timp golurile sunt ≤ G.
- **Teste, pe plăci sintetice:** grosime calculată de mână; un mușchi dincolo de un gol de 4 mm nu intră în lanț; nicio intersecție dă grosime 0 și `no_muscle`.

## Task 4: Verificarea (`cranio/musculature/check.py`)

**`muscle_check(model, face_vertices, bone: BoneMesh, muscle_set, records, bone_positions, observations) -> report dict`**, cu:
- **a)** markerii: `t_m` pentru G și pentru sensibilitate, `d`, `s`, statutul, mușchii și straturile;
- **b)** pe mușchi: fracția de vârfuri în afara pielii (`skin_exterior`, pseudo-normală, fără margini deschise), max, p95, plus grupare pe zona GNM a punctului de piele, cu tâmpla fără zonă atribuită mușchiului de sub ea;
- **c)** fracția de vârfuri în os, pe mușchi;
- **harta:** pentru fiecare vârf, distanța semnată piele–mușchi (NaN unde nu e mușchi la ≤ 30 mm);
- **avertismentele.**

`json_safe` refolosit. Teste: fața sintetică sferică și un mușchi-calotă parțial ieșit; determinism.

## Task 5: CLI (`--muscles`), raport și hartă

- **`config.py` și `gnm_reconstruct.py`:** `--muscles`, care cere `--skull` cu normale revizuite.
- **`pipeline.py`:**
  - după export, încarcă setul și îi verifică statutul față de amprenta osului canonic;
  - un set `stale` nu se măsoară, iar raportul spune de ce;
  - rulează `muscle_check` pe `face.obj` (fața finală) și scrie `face_muscle_gap.ply`;
  - raportul JSON primește cheia `musculature`; avertismentele și secțiunea text vin din `report.py`.
- **Opt-in:** fără flag, nimic nou, iar `config` pierde cheia `muscles`, ca la skull-follow.
- **Teste de integrare** pe fața sintetică, plus un test pentru `stale`.

## Task 6: Blender (`cranio/blender_musculature.py`)

- **Panoul Musculature** (sub Craniometry):
  - calea setului și **Register Muscle Set**;
  - starea setului (actual, neactual, blocat), cu eticheta „Generic atlas (BodyParts3D 3.0), estimated transfer”;
  - un comutator pe strat, prin colecții `GNM_MUSCLE_<strat>_<caz>`;
  - **Check Musculature**, care arată sumarul.
- **Obiectele** poartă `gnm_muscle`, cu FMA, strat și hash. Ele nu pot fi înregistrate ca os: `_register_bone_source` le refuză.
- **Osul pentru verificare:** sursele osoase activate (la fel ca skull-follow), cu amprenta calculată prin aceeași funcție.
- **Exportul offline:** când un set e înregistrat și actual, copiază setul (manifest și mesh-uri) în pachet și trimite `--muscles`. Osul (`observed_bones.obj`) se scrie atunci din sursele activate.

## Task 7: Capturile pe etape

- **`capture_plan` și `capture_render`:** opțiunea `stages` pentru etapele `00_craniu`, `01`…`04`, `05_piele_transparenta` (opacitate 0,5) și `06_piele`, în aceleași vederi și scară.
- **Intrări:** craniul și mușchii vin din setul salvat lângă pachet, cu hash-urile verificate.
- **Manifestul capturii** înregistrează hash-ul setului și eticheta pe fiecare imagine.
- **Refuzuri:** fără cadru revizuit, ca azi; fără set muscular în pachet.

Teste NumPy pentru planul de etape, plus o verificare Blender.

## Task 8: Verificări Blender, cazul manual, documentație

- **`tools/blender_musculature_checks.py`:**
  - înregistrarea setului, colecțiile și comutatoarele;
  - un `stale` după mutarea osului;
  - aceleași numere ca CLI-ul pe pachet (C6);
  - capturile pe etape.
- **Cazul manual:** construiesc setul din `MuscleFit/` (varianta necorectată, cu avertisment) și rulez CLI-ul cu skull-follow oprit și pornit. Raportez numerele din spec §7.5.
- **Documentația:** `docs/MUSCULATURE.md`, o secțiune în `GHID_RO.md`, o linie în `README.md`.
- **La final:** suita completă, smoke-ul Blender, apoi `graphify update .` și commit-ul de tip chore.
