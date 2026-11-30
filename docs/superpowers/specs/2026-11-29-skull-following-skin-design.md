# Pielea urmărește craniul: runda 2 a solverului (pașii 4 și 5 din auditul I.2)

**Data:** 29.11.2026 · **Stare:** aprobat de autor (29.11.2026) · **Bază:** `main` @ `805f638`. **Surse:** auditul I.2 (`docs/superpowers/audits/2026-11-24-I2-fitting-math.md`, §3, §5 C2, §7 pașii 4–5, E4, E8); designul solverului unificat (`2026-11-24-unified-statistical-solver-design.md`); testul manual al autorului din 29.11.2026 (`Manual-Test/`, craniu medieval).

## 1. Intenție

Autorul are două probleme cu fețele de acum.

1. **Pielea intră în os [autor].** În testul manual, fața fitată (`face.obj`) intră în craniu (`skull.ply`) în 169 de vârfuri de piele (>0,05 mm), din cele 8825 aflate la ≤ 30 mm de os: 75 sub 1 mm, 23 sub 2 mm, 1 sub 5 mm. Vârfurile sunt pe bărbie, obraji, orbite, sprâncene, frunte și nas. Azi există doar detecție, și doar cu `--geometry-qc full`.
2. **Modelul trage spre media lui [autor].** GNM e construit din fețe moderne și trage mereu spre medie, iar craniul din test e medieval. „Logic ar fi ca pielea să urmărească craniul, la distanțe zonale date de markerii din regiune.”

Autorul a ales varianta **B**: întâi potrivirea în interiorul modelului, apoi o corecție netezită în afara lui, limitată de σ și raportată. Ca construcție a ales **abordarea 1** (§4).

## 2. Obiective, non-obiective, anti-obiective

**Obiective**
- **Câmpul de grosime.** Grosimea țesutului deasupra osului, pe zone, se calculează doar din markerii cazului: adâncimile și σ introduse de utilizator. Unde nu există marker în rază, câmpul nu are valoare și nu se aplică nimic.
- **Pasul 1, în model.** Vârfurile de piele eligibile primesc observații pentru solverul existent:
  - „os + grosimea locală”, pe direcția normalei osului, cu σ-ul câmpului;
  - „cel puțin δ_min deasupra osului”, constrângere `MINIMUM`.
  Solverul nu se schimbă.
- **Pasul 2, în afara modelului.** O corecție netezită, cu netezirea legată de σ, mută pielea spre ținta câmpului. Se aplică doar unde reziduurile depășesc nivelul de zgomot.
- **Pasul 3, proiecția anti-penetrare.** O plasă de siguranță finală: după ea nu rămâne niciun vârf de piele eligibil în os (C2 dur).
- **Raport.** Include:
  - C2 evaluat înainte și după;
  - deplasarea din afara modelului (mărime, procent de vârfuri, hartă PLY);
  - statistici pe zone;
  - reverificarea C1 la markeri.
- **Aceleași căi.** CLI-ul, finalizarea din Blender și fluxul ghidat dau aceeași față (C6). Previzualizarea live rulează doar pasul 1, pe un eșantion.
- **Opt-in pe caz.** Fără activare, totul rămâne identic bit cu bit cu azi.

**Non-obiective**
- Validarea pe perechi CT reale și calibrarea pragurilor C2/C3 pe fețe reale. Rămân la autor.
- Câmpul de grosime pe pielea fără zonă GNM (calota, fosa temporală, ceafa, gâtul) [autor]. Acolo se aplică doar interdicția de a intra în os.
- Zonele moi care nu urmăresc osul: vârful nasului (cartilaj), roșul buzelor, pleoapele, urechile. Au regulile lor (construcțiile pentru nas, Guyomarc'h pentru ochi) sau nu se ating; interdicția de a intra în os rămâne și acolo.
- Alternanța solver ↔ corecție până la stabilizare (abordarea 3).
- Modificări în nucleul solverului (`solver.py`) sau în catalogul de markeri.
- Grosimi din tabele, regiuni implicite sau reveniri ale `dense_regions.json`.

**Anti-obiective** (rezultatul ar fi un eșec chiar dacă funcționează tehnic)
- O grosime, un σ sau o rază de influență pe care utilizatorul nu le-a introdus.
- Câmpul de grosime cântărește în fit mai mult decât markerii din care provine.
- Corecția mută un marker peste limita C1 fără să fie raportat.
- Un caz vechi, semnat, nu mai reproduce fața semnată.
- CLI-ul și Blender dau fețe diferite din aceleași intrări.
- Piele în os după finalizare, fără ca raportul să o spună.

## 3. Constrângeri

- **Nucleu partajat doar NumPy.** Codul comun pentru Blender și CLI nu are SciPy, trimesh sau mathutils, pentru că Blender nu are SciPy, iar C6 cere aceleași numere. Căutarea celui mai apropiat punct de os se face deci în NumPy, determinist (de exemplu cu o grilă spațială).
- **Craniul.** Vine din `--skull` în CLI (eșantioanele există deja: `load_skull_samples`, 200.000 de puncte cu normale) sau din sursele osoase înregistrate în Blender, la sursa curentă (politica manifestului). Normalele osului trebuie să fie revizuite. CLI-ul are deja `--skull-normals-reviewed` și `--skull-flip-normals`.
- **Principiul I.1.** Nicio valoare tisulară sau σ implicit; orice parametru anatomic e introdus de utilizator.
- **Determinism.** Aceleași intrări dau aceiași biți în același runtime. Între runtime-uri, diferența maximă e ≤ 0,001 mm pe vârfuri.
- **Previzualizarea live** rămâne ≤ 100 ms (fit + aplicare, definiția din `docs/PERFORMANCE.md`). Finalizarea și CLI-ul pot dura mai mult. Constructorul măsoară timpii și îi raportează.
- **Cazurile vechi.** Cu funcția oprită, fața, hash-urile documentelor și CSV-urile rămân exact ca azi.

## 4. Abordări

| | Abordare | Ce câștigă | Ce costă |
|---|---|---|---|
| **1 (aleasă de autor)** | Pasul 1 cu observații de câmp și `MINIMUM` în solver, apoi corecția netezită, apoi proiecția anti-penetrare. | Poza și forma statistică folosesc craniul; corecția face doar ce modelul nu poate. Pași testabili separat, determinism, C6. | Mai multe piese; fit mai lent la finalizare și în CLI. |
| 2 | Solver doar pe markeri; o singură deformare a suprafeței după fit. | Mai simplă. | Poza și forma ignoră craniul; corecția pleacă de la medie, deci deformări mari și mai puțin plauzibile. |
| 3 | Ca 1, cu alternanță solver ↔ corecție până la stabilizare. | Teoretic, potrivirea cea mai bună. | Convergența și determinismul se verifică greu; câștigul nemăsurat. Exclusă. |

## 5. Decizii

Etichete: **[autor]** = decizia autorului; **[audit]** = recomandarea auditului I.2; **[propunere]** = decizia mea, pe care autorul o poate corecta.

### 5.1 Activarea pe caz [propunere]

- **Ce ține de caz:** un comutator „pielea urmărește craniul” și raza de influență a markerilor **R** (mm), introdusă de utilizator. R nu are valoare implicită; fără R, funcția nu se poate porni.
- **Unde se stochează:** în documentul de craniometrie al cazului (bloc nou, scris doar când funcția e pornită, ca hash-ul cazurilor vechi să nu se schimbe) și în setările de fit din metadatele CSV v4.
- **CLI:** `--skull-follow` și `--depth-radius-mm R`. Ambele cer `--skull` cu normale revizuite.
- **Funcția oprită:** nicio observație nouă, nicio corecție, nicio proiecție. Fața e identică bit cu bit cu azi.

### 5.2 Câmpul de grosime [autor: „distanțe zonale date de markerii din regiune”; propunere pentru formă]

- **Markerii contribuitori.** Sunt markerii incluși în fit, cu adâncime d_i și σₙ,i introduse, cu punct osos b_i observat, curent și normală n_i. Intră doar markerii `FULL` și `NORMAL`. Un marker `MINIMUM` dă doar o limită inferioară, deci nu intră în media grosimii [propunere, după verificarea constructorului].
- **Zona fiecărui marker.** E zona GNM a vârfului lui (grupurile `*_region` din model). Un marker al cărui vârf nu are zonă (de exemplu Eurion, Opisthion) nu contribuie la câmp, pentru că pe pielea fără zonă câmpul nu se aplică [autor]. Un vârf din două zone (de exemplu Nasion, în `middle_brow_region` și `nose_region`) aparține ambelor.
- **Ce markeri intră pentru un punct osos s** (folosit de un vârf de piele din zona Z): markerii din Z și din zonele vecine lui Z (vecinătatea se ia din adiacența grupurilor pe mesh), aflați la ≤ R de s.
- **Grosimea:** d(s) = media ponderată a d_i, cu ponderi descrescătoare cu distanța ‖s − b_i‖ pe os. Forma exactă a ponderării o alege constructorul și o documentează. Nu introduce nicio scară anatomică în afară de R.
- **σ al câmpului:** σ(s)² = media ponderată a σₙ,i² + varianța ponderată a d_i contribuitori. Dispersia dintre markeri apropiați intră deci în incertitudine. Nu se adaugă nicio creștere inventată cu distanța: în afara razei R, câmpul nu există.
- **Fără marker în rază, nimic din câmp.** Câmpul nu are valoare, iar vârful nu primește observații în pasul 1. Interdicția de a intra în os rămâne totuși valabilă (5.6), cu δ_min = 0, care nu e o valoare tisulară.

### 5.3 Vârfurile eligibile [autor]

- **Sunt eligibile pentru câmp** vârfurile din `skin_exterior`:
  - care aparțin cel puțin unei zone GNM a feței (`*_region`) [autor: câmpul se aplică doar pe față];
  - care nu sunt vârf de marker și nici vârf de observație pentru ochi;
  - care nu sunt în grupurile fine excluse: `upper_lip` și `lower_lip` (roșul buzelor), `eye_sockets`, `ears`, `mouth_sock` [autor: zonele GNM întregi sunt prea mari; zona nasului conține dosul osos, iar zona buzei inferioare conține bărbia moale];
  - al căror cel mai apropiat punct osos e la ≤ d(s) + 12 mm (regula de acoperire a auditului, C2). Regula scoate singură vârful nasului și pleoapele de deasupra globului.
- **Pielea fără zonă GNM** (calota, fosa temporală, ceafa, gâtul: 60 % din `skin_exterior`) nu primește câmp. Acolo lucrează doar interdicția de a intra în os, din pasul 3, cu δ_min = 0 [autor; motivul: în fosa temporală mușchiul temporal face țesutul mult mai gros decât la Eurion, iar câmpul ar scobi tâmplele].
- **Eșantionul.** Constructorul alege un eșantion determinist al vârfurilor eligibile, mai mare la finalizare și în CLI, mai mic la previzualizare, pentru bugetul de 100 ms. Mărimile sunt alegeri de inginerie, nu valori anatomice, și se raportează.

### 5.4 Pasul 1: observații în solver [audit + propunere]

- **Ce observații primește fiecare vârf.** Solverul permite o singură observație pe vârf, iar observațiile există doar unde câmpul are valoare (σ vine din câmp, niciodată inventat):
  - vârfurile din eșantionul de câmp primesc o observație `NORMAL` cu ținta s + d(s)·n(s), normala n(s) și σₙ = σ(s);
  - celelalte vârfuri eligibile cu câmp primesc o observație `MINIMUM` cu ținta s + δ_min(s)·n(s), unde δ_min(s) = max(0, d(s) − 2σ(s)) (regula C2 din audit), și σₙ = σ(s).
  - Vârfurile fără câmp nu primesc observații. De ele se ocupă doar proiecția din pasul 3.
- **Câmpul nu cântărește mai mult decât markerii lui.** Observațiile de câmp provin din câțiva markeri, deci nu sunt independente. Ponderea lor (`weight`, în (0, 1]) se alege astfel încât informația totală a câmpului din jurul unui marker să nu depășească pe cea a markerului. Constructorul fixează regula exactă (de exemplu, 1 / numărul de observații de câmp care împart aceiași markeri contribuitori) și o testează.
- **Corespondența piele–os** (cel mai apropiat punct osos) se recalculează după fiecare rezolvare, pentru un număr mic și fix de treceri. Numărul îl alege constructorul; contează determinismul.
- **Criteriul C1** se raportează separat pentru markeri și pentru observațiile de câmp. Observațiile de câmp nu blochează finalizarea; markerii o blochează ca azi.

### 5.5 Pasul 2: corecția netezită în afara modelului [autor (B) + audit]

- **Reziduurile.** Pentru vârfurile cu observații de câmp, reziduul e r = (țintă − x)·n, pe normala osului. Markerii intră în spline ca puncte de date, cu reziduul de după solver și σ-ul lor. Vârfurile de marker se mișcă deci odată cu corecția, ca să nu apară gropi locale [propunere]. După corecție se reverifică C1: un marker semnalat blochează finalizarea, ca azi, și apare în raport. *Corectură aprobată de autor (29.11.2026):* markerii intră doar cu componenta normală a reziduului, cu σₙ, ca rândurile de câmp; vectorul întreg îl trăgea pe Zygion_R 22,4 mm lateral. Nepotrivirea tangențială rămâne în C1. Tot atunci: un marker a cărui adâncime diferă de distanța țintei până la cel mai apropiat os cu peste 2σₙ nu intră nici în câmp, nici în corecție.
- **Corecția** e un spline de deplasare netezit, cu termenul de netezire legat de σ² al fiecărui punct, nu interpolant [audit: interpolantul strică cu 9–22 % la σₙ = 2 mm]. Implementarea e nouă și doar NumPy; `tps.py` (interpolant, folosit la propunerea de landmark-uri) rămâne neatins.
- **Intensitatea netezirii** (constanta c din c·σᵢ²) se alege pe caz prin validare încrucișată generalizată (GCV), deterministă, fără parametru nou de introdus [propunere; auditul admite „σ² sau GCV”]. Valoarea aleasă apare în raport. Testul E8 se reface cu datele de câmp dense, nu doar cu markerii, pentru că auditul a măsurat doar netezirea uniformă pe markeri.
- **Când se aplică:** doar dacă RMS(z) al reziduurilor de câmp și de markeri e > 1 [audit]. Altfel corecția e zero, iar raportul spune de ce.
- **Unde se aplică:** doar pe vârfurile eligibile. Deplasarea scade lin la zero spre zonele excluse și spre restul capului. Lățimea de tranziție o alege constructorul, ca alegere geometrică documentată.
- **Fără plafoane.** Nu există plafoane de tip tanh sau multiplicatori de încredere; deplasarea e limitată doar de σ. Raportul dă deplasarea maximă, medie și pe zone, plus harta PLY.

### 5.6 Pasul 3: proiecția anti-penetrare [audit]

- **Ce face:** după corecție, fiecare vârf de piele (`skin_exterior`) cu distanța semnată față de os < δ_min e mutat pe n(s) până la δ_min. δ_min = δ_min(s) unde câmpul are valoare, altfel 0. Interdicția de a intra în os se aplică peste tot, inclusiv în zonele care nu urmăresc osul. Deplasarea de proiecție se netezește local pe vecinii din mesh, ca să nu apară trepte. Constructorul alege netezirea.
- **Vârfurile de marker nu sunt mutate.** Dacă unul ar încălca C2, se raportează.
- **După proiecție:** se reverifică C1 la markeri și C2. **C2 dur:** 0 vârfuri de piele sub −0,05 mm, numărate pe aceeași mulțime ca linia de bază: vârfurile `skin_exterior` aflate la ≤ 30 mm de os (8825 în cazul manual).

### 5.7 Previzualizare, finalizare, CLI [propunere]

- **Previzualizarea live** rulează pasul 1 pe eșantionul mic și arată fața statistică.
- **Finalizarea din Blender și CLI-ul** rulează pașii 1–3. Fața exportată este cea de după pasul 3, iar `face_statistical.obj` rămâne cea de după pasul 1.
- **Fluxul ghidat** primește aceeași funcție. Exportul refuză un caz la care setările „urmărește craniul” diferă de fitul revizuit, ca la ochi.

## 6. Module atinse

- **Noi** (doar NumPy, partajate):
  - `cranio/skull_follow/depth_field.py` (câmpul d, σ, zonele și vecinătățile);
  - `eligible.py` (vârfurile eligibile și eșantionul);
  - `nearest.py` (cel mai apropiat punct osos, determinist);
  - `observations.py` (observațiile pasului 1);
  - `correction.py` (spline-ul netezit);
  - `projection.py` (pasul 3);
  - teste pentru fiecare.
- **Modificate:**
  - `cranio/pipeline.py`, `report.py`, `quality.py` (C2 evaluat);
  - `preview.py`, `finalize.py`, `guided_solver.py`, `workflow.py`;
  - `craniometry.py` (blocul de setări);
  - add-on-ul și `blender_*` (comutator, R, raport, eventual harta deplasării);
  - `gnm_reconstruct.py` (flagurile).

## 7. Cum se verifică

1. **Câmpul:**
   - teste calculate de mână pe markeri sintetici: medie ponderată, σ cu dispersie, rază și vecinătatea zonelor;
   - fără marker în rază, nimic.
2. **Pasul 1** pe un model sintetic (ca în `tests/test_solver.py`) cu un „craniu” sferic:
   - observațiile de câmp apropie pielea de ținte;
   - ponderea câmpului nu depășește informația markerilor (test explicit);
   - `MINIMUM` scoate vârfurile din os.
3. **Pasul 2:** scenariul E8 din audit (cucuie în afara modelului):
   - fără zgomot, eroarea pe vârfurile neconstrânse scade;
   - la σₙ = 2 mm, nu crește [audit E4/E8];
   - corecția e zero când RMS(z) ≤ 1.
4. **Pasul 3:** pe craniul sintetic, 0 vârfuri eligibile sub −0,05 mm; vârfurile de marker nu se mișcă.
5. **Cazul manual al autorului** (`Manual-Test/`, integrare, cu modelul oficial):
   - C2 înainte și după (169 → 0 vârfuri sub −0,05 mm, pe aceleași 8825 de vârfuri; linia de bază, 169, e reprodusă de constructor cu punctul cel mai apropiat exact pe triunghiuri);
   - deplasarea din afara modelului raportată;
   - C1 la markeri reverificat.
6. **Determinism și C6:**
   - aceleași biți la rulări repetate;
   - Blender (finalizare) = CLI pe pachetul exportat;
   - cu funcția oprită, fața și hash-urile identice cu `main` @ `805f638`.
7. **Performanță:** previzualizarea ≤ 100 ms cu pasul 1 pornit; timpii de finalizare și CLI raportați.

## 8. Ce rămâne constructorului și întrebări deschise

- **Constructorul alege:**
  - forma ponderării în câmp;
  - mărimile eșantioanelor;
  - numărul de treceri piele–os;
  - regula exactă a ponderii câmpului (cu testul ei);
  - lățimea tranziției corecției;
  - netezirea proiecției;
  - structura de căutare a celui mai apropiat punct;
  - numele câmpurilor din raport.
- **Alegeri de proiect, de verificat la citire [propunere]:**
  - raza R ca singur parametru nou al cazului, fără creștere a lui σ cu distanța (5.2);
  - previzualizarea live doar cu pasul 1 (5.7);
  - intensitatea netezirii aleasă automat prin GCV (5.5);
  - markerii se mișcă odată cu corecția, cu C1 reverificat (5.5);
  - fără câmp, fără observații în pasul 1; doar proiecția cu δ_min = 0 (5.4, 5.6).
