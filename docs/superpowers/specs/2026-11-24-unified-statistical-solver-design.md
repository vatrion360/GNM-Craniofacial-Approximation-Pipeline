# Solverul statistic unic: o singură cale de la markeri la fața GNM

**Data:** 24.11.2026 · **Stare:** versiune după evaluarea independentă, așteaptă aprobarea autorului · **Bază:** `main` @ `89e06ad` (pachet `cranio` 5.2.0a12, add-on 21.1.0) · **Sursă:** auditul I.2, `docs/superpowers/audits/2026-11-24-I2-fitting-math.md` (citat mai jos ca „auditul”, cu numerele lui de constatare F1–F14 și criteriile C1–C6).

## 1. Intenție

Proiectul are un singur scop: o față GNM plauzibilă și proporțională, obținută din craniu și din markerii cu adâncimi de țesut. Auditul I.2 a găsit trei căi de deformare care se contrazic:

- fitul statistic comun (`fit_identity`), cu 30 de iterații care nu converg;
- corecția TPS interpolantă, care strică rezultatul la zgomot realist;
- donorul manual (fața medie + RBF gaussian, β = 0), care calculează exportul fluxului ghidat.

Consecința cea mai gravă (F1): fața predată de fluxul ghidat nu folosește modelul statistic GNM.

Runda aceasta implementează pașii 1, 2, 3 și 6 din planul de simplificare al auditului (secțiunea 7). La final există **un singur solver**, folosit de toate căile, care minimizează:

```
min_{R,t,β}  Σ_i w_i ‖Π_i (R(μ + Bβ)_{v(i)} + t − p_i)‖²_{Σ_i^-1}  +  λ ‖(β − β_p)/σ_p‖²  +  Σ_j κ_j (L_j(β) − L_j*)² / σ_j²
s ≡ 1,  λ = 1 (multiplicator documentat),  β_p = 0 și σ_p = 1 fără prior demografic
```

## 2. Obiective, non-obiective, anti-obiective

**Obiective**
- Un modul nou, `cranio/solver.py`, rezolvă problema de mai sus prin Gauss–Newton comun pe (R, t, β), cu s ≡ 1, până la convergență.
- Toate căile îl folosesc: CLI-ul (`gnm_reconstruct.py` / `pipeline.py`), previzualizarea live din add-on, finalizarea din Blender, fluxul ghidat (previzualizare, diagnostic, export), evaluarea și incertitudinea Monte Carlo.
- Ponderea fiecărui marker vine din σ declarate de utilizator (σₙ pe normală, σₜ pe tangentă), citite din coloane noi în CSV.
- Markerii aberanți sunt **semnalați**, nu excluși automat.
- Criteriile C1 și C3–C6 din audit devin verificări raportate la fiecare rulare.
- Aceleași intrări dau aceeași față, bit cu bit, în CLI și în Blender (C6).

**Non-obiective (runda 2 sau mai târziu)**
- Pasul 4 al auditului: osul ca inegalitate (pielea nu intră în os), cu δ_min din adâncimile declarate.
- Pasul 5: o corecție netezită a reziduurilor și proiecția anti-penetrare.
- Validarea pe perechi craniu–față reale din CT și calibrarea multiplicatorului λ prin GCV.
- Schimbări în catalogul de markeri (I.1) sau o reproiectare a interfeței Blender dincolo de ce cere solverul nou.

**Anti-obiective** (rezultatul ar fi un eșec chiar dacă funcționează tehnic)
- O valoare σ care apare pe un marker fără ca utilizatorul să o fi introdus sau declarat.
- Un marker scos din calcul fără știrea și acordul utilizatorului.
- CLI-ul și Blender dau fețe diferite pentru aceleași intrări.
- Un caz vechi, semnat, care nu mai reproduce fața semnată.
- Fanionul de convergență fals cu setările implicite pe cazuri obișnuite.

## 3. Constrângeri

- Python + NumPy, fără dependențe noi (fără SciPy). Blender 5.0. Modelul GNM v3 oficial (SHA-256 `e3710378…`).
- Fișierele din repo au terminații CRLF; `core.autocrlf` e `false`.
- Principiul I.1 rămâne: nicio valoare tisulară sau de incertitudine implicită. Regula A1 („doar markerii folosiți contează”) și B1 (adâncimile vechi necesită confirmare) rămân.
- Previzualizarea live: ≤ 100 ms pentru ≤ 80 de markeri, fără constrângeri dense (C6). Auditul a măsurat ~16 ms pentru Gauss–Newton.
- Determinism: aceleași intrări → aceiași biți în același runtime, independent de ordinea markerilor în UI sau în CSV (sortare după ID-ul din catalog). Între runtime-uri diferite (NumPy-ul din Blender față de cel din mediul CLI, 2.3.5) ultimele cifre pot diferi; acolo cerința e o diferență maximă pe vârfuri ≤ 0,001 mm [propunere, după evaluare].

## 4. Abordări

| | Abordare | Ce câștigă | Ce costă |
|---|---|---|---|
| **A (aleasă de autor)** | Modul nou `cranio/solver.py` cu interfață curată; toți apelanții trec pe el în aceeași rundă; codul vechi se șterge. | Un singur solver, cum cere auditul. Interfața primește direct σₙ, σₜ, tipul de constrângere și corzile. | Diff mare: ~10 locuri de apel, ~16 fișiere de test. |
| B | Rescrierea corpului lui `fit_identity`, cu semnătura păstrată. | Pare mai ieftin. | Semnătura nu poate primi σₙ, σₜ și tipul de constrângere, deci apelanții se ating oricum. Ar rămâne parametri fără sens (moduri λ, Huber, clip, `max_iter`). |
| C | Solver nou în paralel, cu comutator. | Revenire ușoară. | Readuce două căi, exact ce auditul elimină. Revenirea o asigură git-ul. Exclusă. |

## 5. Decizii

Etichetele arată cine a decis: **[autor]** = decizia autorului în discuție; **[audit]** = recomandarea auditului, acceptată prin alegerea variantei A; **[propunere]** = decizia mea de construcție, pe care autorul o poate corecta.

### 5.1 Scopul rundei [autor: varianta A]

Pașii 1 (solver unic), 2 (o singură regulă pentru markerii aberanți), 3 (σ ca sursă unică de pondere) și 6 (fluxul ghidat exportă prin solverul unic). Rezolvă F1–F4, F7–F9, F11 și, parțial, F13.

Până în runda 2 se opresc [autor, ca parte din A]:
- corecția TPS din finalizare și opțiunea CLI `--local-correction`;
- constrângerile dense pe craniu, care folosesc grosimi implicite fără sursă (`data/dense_regions.json`, F6).

Craniul rămâne folosit pentru punctele osoase ale markerilor, pentru corzile osoase și pentru verificarea distanței piele–os (detecție, ca azi).

### 5.2 Solverul [audit + propunere]

- **Parametri:** rotația R (actualizare multiplicativă prin vector axă-unghi), translația t, coeficienții β. Scara s ≡ 1 [audit, F4].
- **Rânduri pentru markeri.** Pentru fiecare marker se construiește deterministic un reper ortonormat (n, t₁, t₂) din normala lui. Rândurile, înmulțite cu √w_i:
  - FULL: 3 rânduri, (e·n)/σₙ, (e·t₁)/σₜ, (e·t₂)/σₜ;
  - NORMAL („doar pe normală”): 1 rând, (e·n)/σₙ; tangenta e liberă (σₜ = ∞);
  - MINIMUM: 1 rând, (e·n)/σₙ, activ numai când pielea e sub țintă, adică (x − p)·n < 0. Setul activ se reevaluează la fiecare iterație. Convergența cere un set activ stabil.
  
  Unde e = R(μ + Bβ)_{v(i)} + t − p_i. Auditul propunea un σ izotrop per marker; tipurile NORMAL și MINIMUM din fluxul ghidat cer însă σ separat pe normală și pe tangentă. Costul e același [propunere].
- **Prior:** √λ · (β − β_p)/σ_p. Fără prior demografic: β_p = 0, σ_p = 1, λ = 1 [audit, F7]. Priorul demografic existent (`--prior`, medie și scară per componentă) se păstrează în această formă [propunere]. Subspațiul activ de identitate (`active_components`) se păstrează: componentele inactive rămân exact 0 [propunere].
- **Corzi independente L_j:** rânduri √κ_j · (‖x_a − x_b‖ − L_j*)/σ_j, liniarizate la fiecare iterație. Se acceptă numai ținte independente de markeri: valoarea revizuită de operator și coarda osoasă + offsetul declarat (inclusiv corzile din fluxul ghidat). Modul `skin_markers` (ținta calculată din aceiași p_i, dublă numărare) se respinge cu eroare explicită [audit, F4]. κ_j este `influence` din documentul de craniometrie, un multiplicator documentat (implicit 1, neutru); „tăria” globală `--measurement-weight` și setarea Blender `gnm_craniometry.weight` dispar [propunere]. Corzile nu modifică scara (s ≡ 1). Huber pe corzi dispare.
  - **Un singur set de corzi** [propunere, după evaluare]. Azi există trei seturi cu comutatoare diferite: distanțele donor din fluxul ghidat (`enabled`), aceleași distanțe în documentul de craniometrie cu `statistical` (implicit fals) și legăturile `reviewed_prediction` activate. Documentul de craniometrie devine sursa unică. O coardă intră în fit dacă și numai dacă e activată (`enabled`), în toate căile; `statistical` dispare. Blender pune documentul în pachetul exportat, iar CLI-ul îl citește cu `--craniometry`. Așa C6 ține și pentru cazurile cu corzi.
  - **σ_j fără valoare implicită** [propunere, după evaluare]. Corzile noi pornesc cu σ gol; o coardă fără σ e sărită, cu motiv. Valoarea implicită veche (2 mm) nu se poate deosebi de una introdusă, deci o coardă veche cu exact 2 mm e tratată ca „σ neconfirmat” până când utilizatorul o confirmă sau o schimbă, ca regula B1 pentru adâncimi.
- **Inițializare:** β = 0; poza din Kabsch ponderat (s = 1) pe markerii FULL. Sunt necesari cel puțin 3 markeri FULL necoliniari, ca la donor [propunere].
- **Oprire:** pas de actualizare sub toleranțe stricte (β, unghi, t) și set activ MINIMUM neschimbat; plafon intern de 50 de iterații. Dacă plafonul e atins, fanionul de convergență e fals și C6 semnalează [propunere]. Auditul a măsurat 5–6 iterații.
- **Se șterg** [audit, pasul 1]: `fit_identity` și `LossConfig`, λ adaptiv (`regularization.adaptive_lambda`), LOO cu încălzire (`loo_select_lambda`), IRLS-Huber (`huber_downweight`, `_irls_weights`, `huber_rows`), alinierea „robustă” folosită doar pentru raport (`robust_alignment`; verificarea stânga/dreapta și raportul folosesc poza finală, F13), clipul ±3σ și priorul moale, termenii de simetrie și de distanțe de șablon, actualizarea scării din corzi (`measurement_fit.update_scale`).
- **Se păstrează** [propunere]: `weighted_umeyama` (folosit de donor și de `landmark_proposals.py`), `tps.py` (folosit de `landmark_proposals.py`), rafinarea de profil opt-in (`--profile-constraint`), care primește rezultatul solverului nou și λ = multiplicatorul priorului. Transformarea profilului în rânduri L_j rămâne pentru runda 2.

### 5.3 σ per marker: coloane noi în CSV [autor]

- **CSV v4** = v3 + coloanele `sigma_n_mm`, `sigma_t_mm`, `constraint` (`FULL` | `NORMAL` | `MINIMUM`), `normal_x`, `normal_y`, `normal_z`.
- **Exportul din Blender** (`_export_markers`, inclusiv exportul fluxului ghidat) scrie v4 din valorile fluxului: `wf_sigma_n`, `wf_sigma_t`, `wf_constraint` și normala rândului.
- **Un marker fără σ introdus** (gol sau 0) e sărit, cu motivul „σ neintrodus”, la fel ca un marker fără adâncime (regula A1). Pentru NORMAL și MINIMUM, `sigma_t_mm` poate lipsi.
- **Normala** e obligatorie când σₙ ≠ σₜ sau tipul nu e FULL. Dacă lipsește, se calculează din direcția os → țintă când ambele puncte există și adâncimea e > 0. Altfel markerul e sărit cu motiv explicit [propunere].
- **CSV-urile v3 din fluxul ghidat** au deja σₙ, σₜ, normala și tipul de constrângere per marker, în metadatele `meta.workflow`. CLI-ul le citește de acolo și rulează solverul (azi `pipeline.py` refuză aceste fișiere). Declarația pentru tot cazul e refuzată pe ele, ca să nu suprascrie σ introduse per marker [propunere, după evaluare].
- **Celelalte CSV-uri vechi (v1–v3)** se citesc în continuare. Fiindcă nu au σ, fitul cere o declarație pentru tot cazul: `--sigma-n-mm X --sigma-t-mm Y`. Raportul și metadatele notează sursa: „declarat de utilizator pentru tot cazul”. Fără declarație, fitul e refuzat cu un mesaj care arată cele două căi (declarația sau reexportul v4). Pe un CSV v4, cele două opțiuni sunt refuzate, ca să nu existe două surse [propunere].
- **Ponderea: σ e singura sursă** [propunere, după evaluare; înlocuiește ce am spus în discuție despre coloana `weight`].
  - Ponderile de încredere din catalog (`CONFIDENCE_WEIGHTS`) nu mai intră în fit. 58 din cei 80 de markeri au 0,5, ceea ce ar transforma σ-ul declarat într-un σ efectiv de √2·σ, o valoare pe care nu a introdus-o nimeni.
  - Rămâne doar un multiplicator **explicit** w, implicit 1: ponderea pusă de utilizator pe marker (`fit_weight` > 0) sau factorul de origine a feței din I.1. Precizia e w/σ², deci σ efectiv = σ/√w, folosit și pentru z (5.4).
  - În v4, coloana `weight` conține acest multiplicator explicit (1 dacă nu e setat). Din CSV-urile v1–v3 se păstrează doar factorul de origine, când metadatele îl conțin. Restul valorilor `weight` erau în majoritate cele din catalog și nu se folosesc; raportul spune asta.
  - Sensul de multiplicator de deplasare din TPS dispare odată cu TPS-ul (F11).
- **`--depth-weighting sd`** se retrage: σ declarat îl înlocuiește. `tissue_compare` își poate păstra propriile calcule SD [propunere].
- **Blender, în afara fluxului ghidat:** previzualizarea live și finalizarea citesc aceleași câmpuri `wf_sigma_*` ale markerilor. Un marker fără σ e sărit și interfața spune de ce.
- **Declarația pentru tot cazul, și în Blender** [propunere, după evaluare]. O acțiune „Declară σ pentru markerii fără σ” completează câmpurile goale ale markerilor incluși cu perechea declarată. Sursa se înregistrează ca „declarat pentru tot cazul” și ajunge în metadatele CSV-ului v4. Așa o scenă veche sau una din afara fluxului ghidat nu cere introducerea σ marker cu marker.
- **Validarea fluxului ghidat** (`workflow.value_errors`) nu mai cere σₜ la markerii NORMAL și MINIMUM.

### 5.4 Markerii aberanți: doar semnalare [autor]

- Pentru fiecare marker, z_i = √(Σ_d (e_d·√w_i/σ_d)²) pe direcțiile constrânse (3 la FULL, 1 la NORMAL; la MINIMUM, doar dacă pielea e sub țintă). Cu w = 1, implicit, z folosește exact σ declarat.
- **Pragul** depinde de numărul de direcții, ca un marker corect să-l depășească ~1 dată la 1000 [propunere, comunicată autorului]: z > 4,03 la FULL (χ²₃ la 0,999) și z > 3,29 la NORMAL și MINIMUM (χ²₁ la 0,999).
- **Blender:** un marker peste prag blochează exporturile care produc o față (pachetul fluxului ghidat și finalizarea) până când operatorul îl repoziționează sau îl exclude cu un motiv scris (câmpul existent „Exclusion reason”). Această semnalare nu se poate accepta doar cu o justificare. Exportul CSV pentru CLI nu se blochează, fiindcă CLI-ul semnalează același marker [propunere, după evaluare].
- Setarea editabilă „Residual limit (σ)” (`k_sigma`, implicit 3) dispare; pragurile fixe de mai jos o înlocuiesc [propunere, după evaluare].
- **CLI:** statusul QC devine `needs_review`, iar raportul numește markerii. Opțiunea `--exclude-outliers` păstrează excluderea automată, la cerere: se scoate markerul cu cel mai mare z peste prag, se recalculează fața și se repetă. Fiecare excludere e raportată.
- **Se șterg** pragurile vechi care nu țin de σ: Huber k = 10 mm, regula max(15 mm, med + 3·MAD) și avertismentul `flag_outliers` de la max(20 mm, 2,5·med) [audit, F8].

### 5.5 Criteriile raportate în runda 1 [audit + propunere]

| Criteriu | Ce se calculează | Prag | Efect |
|---|---|---|---|
| C1 | z_i per marker (5.4); global √(Σz_i² / Σdirecții) | prag per marker din 5.4; global ≤ 1 | per marker: ca în 5.4. Global: semnalare „σ declarate par prea mici sau modelul nu se potrivește”. |
| C3 | ‖β‖² și max\|β_k\| pe componentele active | ‖β‖² ≤ χ²_K(0,99) (308,3 pentru K = 253); max\|β_k\| < 3 | semnalare |
| C4 | ŝ: scara liberă (Umeyama) între fața finală și ținte, doar diagnostic; reziduurile corzilor | \|ŝ − 1\| ≤ 0,07; fiecare coardă ≤ 2σ_j, niciuna > 3σ_j | semnalare (ŝ mare indică de obicei o eroare de unități) |
| C5 | asimetria A a feței finale după alinierea rigidă cu oglinda (metoda E10) | A ≤ 0,29 mm | semnalare |
| C6 | fanionul de convergență; numărul de iterații | convergent | semnalare |

- C2 (pielea în os) rămâne cum e azi: detecție prin verificarea distanței piele–os. Pragurile și proiecția vin în runda 2.
- **Semnalare** înseamnă: în CLI statusul `needs_review` și un rând în raport; în Blender o constatare care se poate accepta cu justificare și cu al doilea evaluator, prin mecanismul existent. Excepția e C1 per marker (5.4).
- Cuantila χ²_K pentru un subspațiu activ cu K ≠ 253 se calculează fără SciPy (aproximarea Wilson–Hilferty e suficientă la K mare; pentru K mic, constructorul alege o metodă exactă) [propunere].
- Pe fețe reale, pragurile C3 și C5 sunt [DE CONFIRMAT]. Auditul le-a derivat din populația modelului.

### 5.6 Fluxul ghidat și donorul [audit + propunere]

- Previzualizarea, diagnosticul și exportul fluxului ghidat apelează solverul. Intrările lui sunt markerii incluși, cu țintă, normală, σₙ, σₜ, pondere și tip de constrângere, plus corzile osoase din `skull.donor_distances`, ca rânduri L_j.
- Starea fluxului înregistrează `solver_revision` (de exemplu `gnm-joint-1`) în locul lui `donor_revision` pentru cazurile noi.
- **Cazurile vechi semnate** se reproduc prin `donor_fit.deform`, neschimbat. „Semnat” înseamnă: stare cu `donor_revision` 1–4, cu raport acceptat nevid, iar intrările curente coincid cu cele din momentul acceptării (aceeași amprentă a intrărilor) [propunere, după evaluare]. `donor_fit.py`, `donor_pose.py` și `donor_distances.condition` rămân înghețate, accesibile doar pe această cale. `python -m cranio.donor_fit` rămâne punctul de intrare pentru replay în afara Blender.
- **Cazurile vechi nesemnate și cazurile semnate editate după acceptare** trec pe solver la următoarea previzualizare. Editarea anulează oricum acceptarea. Un rând în interfață spune că metoda de calcul s-a schimbat și că fața va fi diferită de cea veche; pachetul semnat anterior rămâne neatins pe disc.
- Setările care țin doar de donor (rază RBF, scara câmpului, „Fit skin to marker tips”, protecția regiunilor) se ascund pentru cazurile pe solver. Ele rămân în stare, pentru replay.
- Diagnosticele generale rămân: triunghiuri pliate, auto-contact, distanța piele–os. „Distanța față de spațiul de identitate” dispare pentru cazurile pe solver, fiindcă e 0 prin construcție.
- **Pachetul exportat:** `face.obj` din solver; `displacement.ply` = deplasarea față de fața medie așezată în aceeași poză; `markers.csv` în format v4; `review.json` și `checklist.json` cu `solver_revision` și rezultatele C1, C3–C6.
- **Previzualizarea live din add-on și finalizarea din Blender** apelează același solver. Finalizarea nu mai aplică TPS și nici constrângeri dense.

### 5.7 CLI și compatibilitate [propunere]

- **Opțiuni retrase:**
  - `--lambda` cu modurile `auto` / `adaptive`, înlocuit de `--prior-strength` (implicit 1);
  - `--max-iter`;
  - `--local-correction`;
  - `--depth-weighting`;
  - opțiunile constrângerilor dense: `--dense-weight`, `--no-dense-fit`, `--dense-max-rows`, `--dense-nose-weight`, `--scalp-offset-mm`;
  - `--measurement-weight`;
  - opțiunile termenilor de loss retrași (simetrie, distanțe de șablon, prior moale, clip).

  Fiecare opțiune retrasă dă o eroare clară, care trimite la CHANGELOG, nu e ignorată în tăcere.
- **Opțiuni noi:** `--sigma-n-mm`, `--sigma-t-mm` (doar pentru CSV-uri fără σ), `--prior-strength`.
- **Opțiuni păstrate:** `--skull` (puncte osoase, corzi, QC piele–os), `--prior` și `--prior-weight` (ca multiplicator al priorului demografic), `--profile-constraint`, `--exclude-outliers` (cu semantica din 5.4), `--accept-legacy-depths`, `--geometry-qc`.
- **Instrumentele de analiză** (`evaluation`, `uncertainty`, `linear_uncertainty`) trec pe solver și primesc aceleași opțiuni σ. Testele care verifică reselectarea lui λ prin LOO devin caduce.
- **Versiuni:** pachetul `cranio` 5.3.0a1, add-on-ul 22.0.0 (schimbare de format CSV și de solver).

## 6. Module atinse (din inventarul codului)

| Zonă | Fișiere |
|---|---|
| Solver nou | `cranio/solver.py` (nou), `cranio/fit_contract.py` (contractul rezultatului) |
| Șters / redus | `cranio/optimize.py` (rămân `weighted_umeyama` și ce mai folosește altcineva), `cranio/regularization.py`, `cranio/measurement_fit.py` (`prepare` adaptat, `update_scale` șters), `cranio/local_correction.py` (dacă nu mai are apelanți), `data/dense_regions.json` (offseturile; geometria regiunilor rămâne doar dacă e folosită în raport) |
| CLI | `gnm_reconstruct.py`, `cranio/config.py`, `cranio/pipeline.py`, `cranio/checks.py`, `cranio/quality.py`, `cranio/report.py`, `cranio/craniometry.py` (refuzul `skin_markers`) |
| CSV | `cranio/io_csv.py` (v4, motivul „σ neintrodus”), `addon_v13.py::_export_markers` |
| Blender | `addon_v13.py` (previzualizarea live), `cranio/preview.py`, `cranio/finalize.py`, `cranio/blender_finalize.py`, `cranio/blender_workflow.py` (previzualizare, diagnostic, export, setări), `cranio/workflow.py`, `cranio/workflow_ui.py`, `cranio/donor_fit.py` (doar replay) |
| Analiză | `cranio/evaluation.py`, `cranio/uncertainty.py`, `cranio/linear_uncertainty.py` |
| Teste | ~16 fișiere care folosesc `fit_identity`, `donor_fit`, λ adaptiv/LOO sau TPS |
| Regresie | `examples/regression/suite.json` (fără `--max-iter 150`, cu σ declarate sau CSV v4), baseline-ul refăcut |
| Documentație | `README.md`, `docs/GHID_RO.md`, `docs/MARKERS.md` (coloanele CSV), `docs/PERFORMANCE.md`, `CHANGELOG.md`, plus documentele care descriu λ, LOO, TPS sau donorul |

## 7. Cum se verifică

1. **Benchmark sintetic** (test nou, seed fix, fețe eșantionate din model, β ~ N(0, I), poză aleatoare, zgomot σₙ = 2 mm și σₜ = 1 mm):
   - RMS-ul feței la N = 48 ≤ 1,5 mm (E1 din audit);
   - convergență în ≤ 10 iterații;
   - gradientul obiectivului ≈ 0 la soluție (echivalentul formei închise de la E9).
2. **Unitar, pe tipuri de constrângere:**
   - NORMAL nu trage pe tangentă;
   - MINIMUM e inactiv când pielea e peste țintă și activ când e sub;
   - corzile ating ținta în limita lui σ.
3. **Invarianța la ordine:** markeri permutați → aceeași față, bit cu bit.
4. **C6 CLI = Blender:** exportul fluxului ghidat și CLI-ul pe `markers.csv`-ul exportat (plus documentul de craniometrie din pachet) dau aceleași vârfuri: bit cu bit în același runtime, ≤ 0,001 mm între NumPy-ul din Blender și cel din mediul CLI. Metadatele CSV-ului v4 înregistrează setările care fac parte din „aceleași intrări”: multiplicatorul priorului, subspațiul de identitate, amprenta priorului demografic și a documentului de craniometrie. CLI-ul avertizează când propriile setări diferă de cele din metadate [propunere, după evaluare].
5. **Replay:** o stare semnată cu `donor_revision` 1–4 reproduce exact fața veche.
6. **σ (anti-obiectiv):**
   - un CSV v4 cu σ gol sare markerul cu motiv;
   - un CSV v3 fără declarație e refuzat;
   - un CSV v3 cu declarație notează sursa în raport.
7. **Semnalare (anti-obiectiv):**
   - un outlier de 15 mm e semnalat și nu e exclus;
   - cu `--exclude-outliers`, e exclus și raportat;
   - fără outlier, nicio semnalare la N = 48 pe cazurile sintetice.
8. **Regresie:** suita rulează fără `--max-iter`. Baseline-ul nou se înregistrează, iar CHANGELOG-ul arată diferențele față de cel vechi, pe caz.
9. **Timp:** un script de benchmark (nu un test cu prag) raportează timpul previzualizării la 8, 48 și 80 de markeri.
10. **Suita completă** trece cu `GNM_MODEL_PATH` setat; verificările Blender din `tools/` trec în Blender 5.0.

## 8. Ce rămâne constructorului și întrebări deschise

- **Constructorul alege:**
  - toleranțele exacte de oprire;
  - metoda pentru reperul (n, t₁, t₂);
  - forma clasei rezultatului;
  - numele câmpurilor de raport;
  - textele mesajelor din interfață și din CLI;
  - ordinea în care migrează testele.
- **[DE CONFIRMAT], fără efect asupra construcției:**
  - scalarea bazei GNM în unități σ;
  - pragurile C3 și C5 pe fețe reale;
  - multiplicatorul λ calibrat pe perechi CT.
