# Pasul M, musculatura: etape vizuale și verificarea zonală (faza 2)

**Data:** 29.11.2026 · **Stare:** aprobat de autor (29.11.2026), cu propunerile din §8 · **Bază:** `main` @ `9a9d92c`, cu „pielea urmărește craniul” unit. **Surse:**
- discuția din 29.11.2026: faza 2 după skull-follow, mușchii generici acceptați ca practică;
- `MuscleFit/`: `CERINTE_INSERARE_MUSCHI.md`, `fit_test_skull.py`, `build_muscle_scene.py`, `verify_muscle_scene.py` și rapoartele lor;
- măsurătorile din această sesiune pe cazul manual (`Manual-Test/`).

## 1. Intenție

Autorul măsoară craniul, plasează markerii și introduce grosimile din tabele. Unele zone rămân totuși fără o reprezentare logică. Exemplele sunt tâmplele, fosa temporală, regiunea maseterului și obrazul profund. Acolo nu există marker, iar fața statistică trage spre medie.

Autorul vrea să adauge musculatura capului pentru două lucruri [autor]:

1. **Confirmarea distanței zonale.** Distanța dintre mesh-ul feței și craniu trebuie să poată fi confirmată sau contrazisă zonă cu zonă: are pielea loc deasupra mușchilor, și încap mușchii în grosimile introduse?
2. **Reprezentări vizuale.** Imagini doar cu musculatura, ca etape ale reconstrucției faciale: craniu, apoi straturile musculare, apoi pielea, ca în practica metodei anatomice.

Mușchii sunt generici: un atlas transferat pe craniul cazului. Autorul acceptă asta ca practică curentă [autor].

## 2. Ce există azi (`MuscleFit/`, constatări)

- **Datele.** 47 de mușchi BodyParts3D 3.0, cu identificatori FMA, în patru straturi: 01 Masticație (12), 02 Mimică profundă (6), 03 Mimică superficială (25), 04 Scalp (4).
- **Transferul** (`fit_test_skull.py`):
  - ICP afin cu tăiere, pe 20 de oase de atlas: scară de aproximativ 0,91, determinant 0,76;
  - apoi o deformare thin-plate (SciPy `RBFInterpolator`, netezire 40, 40 de vecini). Controalele se aleg pe o grilă de 9 mm și se leagă de cel mai apropiat **vârf** al craniului, la ≤ 12 mm, iar deplasarea e plafonată la 12 mm.
  - Distanța mediană os–os scade de la 1,87 la 1,07 mm (p95 4,79 mm).
- **Ce lipsește din transfer:**
  - reperele cazului nu sunt folosite la aliniere;
  - mandibula nu are transformare proprie;
  - corespondența e doar geometrică.
  Raportul o spune singur: „surface proximity is not anatomical correspondence validation”.
- **Corecția de contact** (`build_muscle_scene.py`) împinge în Blender mușchii afară din os, cu până la 10,3 mm. Rezultatul e un shape key, iar varianta corectată se exportă cu `verify_muscle_scene.py` în `meshes_contact_corrected/`. **Folderul `MuscleFit/meshes/` conține versiunea dinaintea corecției.** De aceea 30–80 % din vârfurile unor mușchi par în os (depressor labii inferioris, mentalis, occipitalis, maseterul superficial drept).
- **Mesh-urile** nu sunt închise: 15–1526 de componente pe mușchi, deci fără interior definit.
- **Licența** este CC BY-SA 2.1 Japan, declarată în `verify_muscle_scene.py`. Proiectul e Apache-2.0, deci mușchii nu intră în repo și nici în ZIP-ul add-on-ului.
- **Măsurătoarea pe raze (sesiunea curentă).** Am intersectat raza fiecărui marker, de la punctul osos pe direcția markerului, cu triunghiurile mușchilor:
  - **Acoperire:** 26 din 59 de markeri trec prin mușchi.
  - **Mușchi mai gros decât adâncimea introdusă: 5 markeri**, față de 8 cu metoda cilindrului din raportul existent.
  - **FrontomalareOrbitale R/L** (19,6 și 9,9 mm față de 5,7) trece prin orbicularul ochiului dincolo de piele. De aici nevoia unei reguli „primul strat continuu de la os” (5.4).
- **Mușchii ca verificare independentă** au semnalat deja:
  - **Tâmplele:** temporalul iese prin piele la 10–15 % din vârfuri, cu până la 3 mm, pe fața simplă și după skull-follow.
  - **Un pliu de skull-follow** lângă Ectomolare_Left: bucinatorul iese prin piele cu până la 25 mm. Repararea pliului nu face parte din spec-ul acesta (§3).

## 3. Obiective, non-obiective, anti-obiective

**Obiective (faza 2: M0–M2)**
- **M0. Setul muscular al cazului.** Mușchii transferați devin o intrare a cazului: un manifest cu hash-uri, strat, FMA, sursă, licență și statut „generic, estimat”. Sunt legați de geometria osoasă curentă, ca sursele osoase. CLI-ul și Blender citesc același set.
- **M1. Etape vizuale.** În Blender, straturile 01–04 apar ca colecții comutabile. Capturile standardizate (frontal, trei sferturi drept, profil drept, în cadrul Frankfort revizuit) se pot face pe etape: craniu, plus fiecare strat muscular, apoi pielea.
- **M2. Verificarea zonală.** Pe fața finală (după skull-follow, dacă e pornit):
  - pe marker: grosimea primului strat muscular, comparată cu adâncimea introdusă și cu pielea;
  - pe zonă și pe mușchi: cât din mușchi iese prin piele;
  - pe mușchi: cât intră în os;
  - o hartă PLY a spațiului dintre piele și mușchi.
  Totul e diagnostic, raportat la fel în CLI și Blender.

**Non-obiective (faza 2)**
- **M3.** Transferul atlasului în pipeline: reperele, mandibula separat, NumPy. Rămâne în instrumentul autorului; se decide după M2.
- **M4.** Mușchii ca restricție în fit („pielea nu intră în mușchi”). Rămâne pentru după M2.
- Grăsimea (corpul adipos al obrazului), parotida, direcțiile fibrelor, expresiile, aponevroza epicraniană.
- Validarea anatomică a inserțiilor.
- Repararea pliului de la Ectomolare din skull-follow (task separat).

**Anti-obiective** (rezultatul ar fi un eșec chiar dacă funcționează tehnic)
- Musculatura schimbă fața, finalizarea sau fitul în faza 2.
- O grosime de mușchi din atlas devine o valoare tisulară a cazului (principiul I.1).
- O imagine sau un raport cu mușchi care nu spune „atlas generic, transfer estimat”.
- Mușchi arătați sau măsurați pe un craniu diferit de cel pe care au fost transferați, fără refuz sau avertisment.
- CLI-ul și Blender dau alte numere pentru aceleași intrări (C6).
- Mesh-uri BodyParts3D intrate în repo sau în ZIP-ul add-on-ului.

## 4. Constrângeri

- **Nucleu NumPy partajat.** Verificarea zonală rulează în CLI și în Blender, fără SciPy, trimesh sau mathutils. Refolosește `cranio/skull_follow/nearest.py` (cel mai apropiat punct exact, pseudo-normale, plafon de distanță).
- **Determinism și C6:** aceiași biți în același runtime; cel mult 0,001 mm (și același statut pe marker) între runtime-uri.
- **Opt-in.** Fără set muscular, nimic nu se schimbă: fața, hash-urile documentelor, CSV-urile și cheile raportului (nicio cheie nouă).
- **Previzualizarea live** nu atinge mușchii. Verificarea e o acțiune explicită (buton) sau o parte a rulării CLI cu `--muscles`.
- **Nicio valoare implicită anatomică.** Constantele geometrice (toleranța de contiguitate de la 5.4, toleranța C2 de 0,05 mm, plafonul de 30 mm) sunt alegeri de inginerie, numite și raportate.

## 5. Decizii

Etichete: **[autor]** = decizia autorului; **[propunere]** = decizia mea, pe care autorul o poate corecta.

### 5.1 Setul muscular și manifestul (M0) [propunere]

Un folder al cazului cu fișierul `muscle_set.json` și mesh-urile OBJ.

**Ce conține manifestul:**
- `schema_version`, `case_id`, `units: "mm"`, `coordinate_space: "world"`;
- **`atlas`:** numele și versiunea (BodyParts3D 3.0), citarea, licența (`CC BY-SA 2.1 JP`), URL-ul sursei;
- **`transfer`:** instrumentul, versiunea, SHA-256 al scriptului, metoda (text liber), raportul (`fit_report.json`, cu SHA-256) și dacă s-a aplicat corecția de contact (`contact_corrected: bool`);
- **`target_bone`:** amprenta craniului pe care s-a făcut transferul: SHA-256 al tablourilor osului canonic (vârfuri rotunjite ca `export_obj` + triunghiuri, `canonical_bone_mesh`), calculat de același cod NumPy în CLI, în Blender și în unealta de manifest. Astfel, `skull.ply`, `observed_bones.obj` și sursele din scenă dau aceeași amprentă când au aceeași geometrie. *Corectură la implementare (29.11.2026):* măsurat pe cazul manual, același craniu diferă cu până la 3,8e-6 mm între PLY-ul float32 și scena Blender, deci biții diferă. Potrivirea se face pe o semnătură geometrică: numărul de vârfuri și de triunghiuri, hash-ul topologiei, cutia, media și 1024 de vârfuri-eșantion, la 0,01 mm; amprenta SHA rămâne doar informativă;
- **`muscles[]`:**
  - **identitate:** `fma`, `name`, `side` (`left`/`right`/`midline`), `layer` (`01_Masticatie` … `04_Scalp`);
  - **fișier:** `file`, cu `sha256`;
  - **statut:** `status`, întotdeauna `estimated_generic` în faza 2;
  - **revizuire:** `review` = {`reviewed`: bool, `note`: text}.

**Reguli de validare:**
- Un hash diferit de fișier blochează setul.
- Un `target_bone` diferit de geometria osoasă curentă dă un set **neactual**. Nu e folosit la verificare, iar raportul spune de ce (aceeași politică ca la sursele osoase și la ochi).
- `contact_corrected: false` e admis, dar raportul avertizează, iar fracția în os (5.4 c) se interpretează în consecință.

**Unelte:**
- `tools/muscle_set_from_transfer.py <folder-transfer> <skull> --output <folder>` scrie manifestul din rezultatul instrumentului autorului: `fit_report.json`, `meshes_contact_corrected/` sau `meshes/`.
- **CLI:** `--muscles <muscle_set.json>` cere `--skull` cu normale revizuite.
- **Blender:** **Register Muscle Set** importă setul ca obiecte marcate `gnm_muscle`, cu FMA, strat și statut. Ele nu pot fi înregistrate ca os observat, la fel ca suprafețele generate de azi. Exportul pachetului copiază setul lângă `markers.csv`, ca CLI-ul să primească aceleași fișiere (C6). Exportul spune că setul poartă licența atlasului.

### 5.2 Etapele vizuale (M1) [autor: „reprezentări doar cu musculatura”; propunere pentru formă]

**În Blender (live):** un panou **Musculature**, cu:
- starea setului (actual, neactual sau blocat, și motivul);
- un comutator pe strat;
- o etichetă fixă: „Generic atlas (BodyParts3D 3.0), estimated transfer”.

Fiecare strat are colecția și materialul lui (culorile din `build_muscle_scene.py`). Comutatoarele nu ascultă de **Show GNM Ghosts**.

**Capturi pe etape:** o opțiune nouă a capturii standardizate (A7.3.2), din pachetul salvat, nu din scena live, ca azi.
- **Etapele [propunere]:**
  - `00_craniu`;
  - `01` (craniu + masticație), `02` (+ mimică profundă), `03` (+ mimică superficială), `04` (+ scalp);
  - `05_piele_transparenta` (straturile 01–04 + pielea finală la 50 % opacitate);
  - `06_piele`.
- **Vederi:** aceleași trei, cu aceeași scară, aceeași bară și același cadru Frankfort.
- **Manifestul capturii** înregistrează SHA-256 al setului muscular și eticheta „generic, estimat” pe fiecare imagine.
- **Fără cadru Frankfort revizuit**, capturile pe etape se refuză, ca azi.

### 5.3 Verificarea zonală: ce se raportează (M2) [autor: „confirmarea distanței zonale”; propunere]

Trei măsurători, toate pe fața exportată (`face.obj`):

**a) Pe marker** (markeri în fit, cu os observat și adâncime introdusă):
- grosimea primului strat muscular `t_m` pe rază (5.4);
- adâncimea introdusă `d` și pielea pe rază `s`;
- mușchii traversați și straturile lor.

| Statut | Când |
|---|---|
| `no_muscle` | Raza nu trece prin niciun mușchi |
| `consistent` | t_m ≤ d și t_m ≤ s |
| `muscle_exceeds_depth` | t_m > d: grosimea introdusă nu încape în mușchiul generic |
| `muscle_outside_skin` | t_m > s: fața nu acoperă mușchiul |

**b) Pe mușchi și pe zonă:**
- fracția de vârfuri musculare aflate în afara pielii (`skin_exterior`) cu mai mult de 0,05 mm;
- protruzia maximă și p95;
- totul grupat pe mușchi și pe zona GNM a punctului de piele cel mai apropiat. Pielea fără zonă se grupează după mușchiul de sub ea, de exemplu tâmpla sub temporal.

**c) Pe mușchi:** fracția de vârfuri aflate în os mai adânc de 0,5 mm, ca indicator al calității transferului. Pragul de 0,5 mm e cel din `collision_diagnostics.json`.

**Harta:** `face_muscle_gap.ply` dă, pentru fiecare vârf de piele cu un mușchi la ≤ 30 mm sub el, distanța semnată piele–mușchi. Negativ înseamnă mușchi în afara pielii.

**Raportul:**
- **JSON:** cheia `musculature` (absentă fără set): manifestul pe scurt, statutul setului, a), b), c), constantele folosite.
- **Text:** o secțiune nouă.
- **Blender:** panoul arată sumarul ultimei verificări.
- **Avertismente:** markerii `muscle_exceeds_depth` și `muscle_outside_skin`, și mușchii cu peste 10 % din vârfuri în afara pielii. Pragul de 10 % e doar pentru avertisment; numărul complet stă în raport.

Nimic nu blochează fitul sau finalizarea.

### 5.4 Geometria măsurătorilor [propunere]

- **Raza markerului:** pornește din punctul osos b, pe direcția u = (țintă − b)/d. Pentru markerii `NORMAL`/`MINIMUM` fără țintă, u e normala markerului. Intersecțiile cu triunghiurile tuturor mușchilor se calculează exact (Möller–Trumbore, NumPy), pe distanța [0, d + 15 mm].
- **Primul strat continuu:** se iau intersecțiile în ordine. Lanțul începe cu prima intersecție aflată la ≤ G de os și continuă cât timp golul dintre intersecții consecutive e ≤ G. `t_m` este distanța ultimei intersecții din lanț. **G = 3 mm** e o constantă geometrică, nu anatomică: separă un mușchi de altul aflat dincolo de piele, ca orbicularul ochiului la FrontomalareOrbitale. Raportul dă și `t_m` pentru G = 2 și 5 mm, ca sensibilitate.
- **Pielea pe rază:** prima intersecție cu triunghiurile `skin_exterior` ale feței finale.
- **„În afara pielii” și „în os”:** distanța semnată la cel mai apropiat punct exact, cu pseudo-normale (`nearest.py`), pe triunghiurile `skin_exterior`, respectiv pe osul canonic. Vârfurile al căror cel mai apropiat punct cade pe o margine deschisă se numără separat și nu intră în fracții.
- **Performanță:** 47 de mușchi înseamnă aproximativ 720 000 de triunghiuri. Indexarea durează câteva secunde, apoi interogările merg pe toate vârfurile musculare, cu plafonul de 30 mm. Acceptabil în CLI și pe buton în Blender; constructorul măsoară și raportează timpii.

### 5.5 Raportul cu skull-follow [propunere]

- **Când rulează.** Verificarea se face după skull-follow, dacă e pornit, și altfel pe fața simplă. Nu intră în pașii 1–3.
- **Ce raportează în plus.** Raportul `skull_follow` primește o legătură: zonele cu `muscle_outside_skin` care au fost mutate de corecție. Așa se văd pliurile de felul celui de la Ectomolare.
- **După faza 2.** M4 (restricția) se decide pe baza acestor rezultate.

## 6. Module atinse

- **Noi, NumPy:**
  - `cranio/musculature/manifest.py`: validarea setului și statutul lui;
  - `cranio/musculature/rays.py`: intersecții și primul strat;
  - `cranio/musculature/check.py`: a), b), c), harta;
  - testele lor.
- **Noi, altele:**
  - `tools/muscle_set_from_transfer.py`;
  - `cranio/blender_musculature.py`: panou, înregistrare, colecții, buton de verificare;
  - `tools/blender_musculature_checks.py`.
- **Modificate:**
  - `cranio/config.py`, `gnm_reconstruct.py`: flagul `--muscles`;
  - `cranio/pipeline.py`, `cranio/report.py`;
  - `cranio/capture_plan.py`, `cranio/capture_render.py`: etapele;
  - `addon_v13.py`: înregistrarea, exportul pachetului;
  - `tools/blender_smoke.py`;
  - documentația.

## 7. Cum se verifică

1. **Manifestul:**
   - un hash schimbat blochează setul;
   - un `target_bone` diferit dă un set neactual;
   - un strat necunoscut e refuzat;
   - `contact_corrected: false` produce avertisment.
2. **Razele, pe straturi sintetice** (plăci paralele la distanțe cunoscute):
   - `t_m` calculat de mână;
   - un mușchi aflat dincolo de un gol de 4 mm nu intră în lanț;
   - cazurile `no_muscle`, `muscle_exceeds_depth` și `muscle_outside_skin`.
3. **Fracțiile pe zone**, pe fața sintetică sferică și un mușchi-calotă aflat parțial în afara ei.
4. **Opt-in:** fără `--muscles`, ieșirile și raportul rămân identice bit cu bit.
5. **Cazul manual** (integrare, cu setul corectat de contact al autorului). Se raportează:
   - numărul de markeri cu mușchi;
   - statutul fiecăruia. Se verifică dacă regula primului strat scoate FrontomalareOrbitale din `muscle_exceeds_depth` și dacă Ectomolare L/R rămân acolo;
   - fracția temporalului în afara pielii pe fața simplă și pe cea skull-follow;
   - pliul de la Ectomolare_Left, vizibil în b) și pe hartă.
6. **Blender:**
   - înregistrarea setului, colecțiile, comutatoarele;
   - capturile pe etape: șapte etape × trei vederi, cu manifestul lor;
   - aceleași numere ca CLI-ul pe pachetul exportat (C6), bit cu bit în același runtime, ≤ 0,001 mm între runtime-uri.

## 8. Ce rămâne constructorului și întrebări deschise

- **Constructorul alege:**
  - structura fișierelor;
  - numele cheilor din raport;
  - indexarea mușchilor (un singur index sau unul pe strat);
  - culorile;
  - formatul hărții.
- **De confirmat de autor [propunere]:**
  1. **Setul folosit.** Cer setul corectat de contact (`meshes_contact_corrected/`) și admit varianta necorectată doar cu avertisment?
  2. **G = 3 mm** pentru primul strat continuu, cu sensibilitatea la 2 și 5 mm raportată.
  3. **Lista etapelor de captură** (7) și opacitatea pielii în etapa transparentă (50 %).
  4. **Pragul de avertisment** de 10 % pentru un mușchi în afara pielii.
  5. **Licența.** Exportul pachetului copiază mușchii (necesar pentru C6); pachetele distribuite mai departe poartă atunci CC BY-SA. E acceptabil, sau pachetul trebuie să trimită doar la setul extern, după hash?
- **După M2 se decid** M3 (transferul în pipeline, cu repere și mandibula separat) și M4 (pielea nu intră în mușchi, la temporal și maseter).
