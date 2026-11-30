# Audit I.2 — Matematica alinierii și a fitului

**Data:** 2026-11-24 · **Cod auditat:** `main` @ `e791749` (pachet 5.2.0a12 / add-on 21.1.0) · **Tip:** audit numai-citire, fără modificări de cod · **Continuă:** punctul I.1 (catalogul unic de 80 de markeri, fără adâncimi implicite).

Etichete folosite pentru fiecare afirmație:

- **[VERIFICAT]** — citit în cod (cu `fișier:linie`) sau măsurat cu o comandă ori un script reproductibil (Anexa B).
- **[DEDUS]** — consecință matematică sau logică din cod ori din măsurători, nevalidată direct.
- **[DE CONFIRMAT]** — cere date sau surse pe care auditul nu le are (perechi reale craniu–față din CT, documentația oficială GNM).

---

## 0. Rezumat executiv

1. Există **trei** căi de deformare, nu două: fitul statistic comun (`fit_identity`), corecția „TPS” și donorul manual (RBF gaussian pe fața **medie**, cu β = 0). Exportul final al fluxului ghidat în 8 pași folosește **numai donorul**, deci nu folosește modelul statistic GNM. [VERIFICAT]
2. Donorul implicit („Fit skin to marker tips” = exact) e instabil numeric: cond(K) ajunge la ~5·10⁶ la 48 de markeri, iar 1–2 mm de zgomot dau RMS 47 mm și peste 4000 de triunghiuri pliate. [VERIFICAT, sintetic]
3. Formularea de referință e **acceptată cu ajustări**: s ≡ 1 (scena e metrică), w_i = 1/σ_i² din σ declarate, λ = 1 fix, Gauss–Newton comun în loc de 2–3 alternanțe (converge în 5–6 iterații și ~16 ms).
4. Solverul actual nu converge cu setările implicite: are nevoie de 550–860 de iterații, dar limita e 30. Preview-ul diferă de soluția convergentă cu 0,1–1,6 mm, iar QC marchează rularea „needs_review”. [VERIFICAT, sintetic]
5. TPS-ul interpolant (netezire 0) anulează regularizarea: la σₙ = 2 mm crește eroarea pe vârfurile neconstrânse cu 13–31%. Nucleul −r nu e local. [VERIFICAT, sintetic]
6. Scara s e liberă, deși componenta 0 a bazei e ~80% scalare uniformă: s preia mărimea capului (s = 1,066 pentru un cap mai mare cu ~7%). IRLS-Huber (k = 10 mm) e practic inactiv. Constrângerile dense folosesc adâncimi implicite fără sursă, contrar I.1. [VERIFICAT]
7. Propun criteriile C1–C6, cu praguri derivate din σ declarate și din model, și un plan de simplificare în 6 pași (secțiunile 5 și 7).

---

## 1. Metodă

- **Cod citit integral:** `cranio/optimize.py`, `pipeline.py`, `regularization.py`, `tps.py`, `local_correction.py`, `measurement_fit.py`, `fit_contract.py`, `geometry.py` (constrângerile dense), `preview.py`, `finalize.py`, `donor_fit.py`, `donor_distances.py`, `donor_pose.py`. Am citit și secțiunile relevante din `addon_v13.py` (fitul live) și `cranio/blender_workflow.py` (setările donor, exportul, verificarea distanței față de os). Navigarea a pornit de la `graphify query`.
- **Rulări reale:** suita de regresie `examples/regression/suite.json` cu `gnm_reconstruct.py` și `models/gnm_head.npz`. Suita de teste: `pytest -q` cu `GNM_MODEL_PATH` setat → **1754 passed, 3 skipped** (92,6 s). [VERIFICAT]
- **Experimente sintetice controlate (E1–E10):** fețe „adevărate” eșantionate din model, β ~ N(0, I₂₅₃), cu poză aleatoare (rotație ±10°, translație ±20 mm, s = 1). Markerii sunt pe vârfurile catalogului (80 distincte), cu zgomot σₙ = 2 mm pe normală și σₜ = 1 mm pe fiecare axă tangențială, dacă nu se spune altfel. Eroarea se măsoară pe fața exterioară (`skin_exterior ∩ hockey_mask`). Scripturile sunt în afara repo-ului (Anexa B).
- **Limita principală a măsurătorilor:** adevărul sintetic e **în interiorul modelului**. Asta favorizează calea statistică și face ca λ = σ² să fie optim prin construcție (argument circular). Experimentele măsoară deci comportamentul matematic al implementării (stabilitate, convergență, interacțiuni între pași), **nu** acuratețea pe cazuri reale. Acuratețea reală e [DE CONFIRMAT] pe perechi craniu–față din CT.
- **Cazurile de regresie existente** sunt sintetice și aproape de medie: `mean_model` are 48 de markeri exact pe medie, iar `sparse_offset` are 8 markeri cu +3 mm la Rhinion. Sunt utile doar ca teste de fum.

---

## 2. Pipeline-ul curent, scris ca ecuații

### Notații

| Simbol | Sens | Sursă |
|---|---|---|
| μ ∈ ℝ^{V×3}, V = 17 821 | șablonul GNM (mm) | `backend/gnm_backend.py:157` (baza × 1000 → mm) |
| B ∈ ℝ^{K×V×3}, K = 253 | baza de identitate | idem |
| c ≡ β ∈ ℝ^K | coeficienți de identitate | — |
| M(c) = μ + Σₖ cₖ Bₖ | fața în cadrul modelului | `optimize.py:367` |
| (s, R, t) | similaritate model → lume (mm) | `optimize.py:58-91` |
| p_i | ținta de piele a markerului i (= os + d_i · direcție, calculată în Blender) | `blender_workflow.py:288-289` (consistență 0,05 mm) |
| v(i) | vârful GNM al markerului i | catalogul I.1 |
| w_i ∈ (0, 1] | „încredere” per marker | `pipeline.py:303-304` |

**Baza este scalată în unități σ** [DEDUS]. Normele rândurilor scad monoton (553 → 3 mm), iar rândurile sunt aproape ortogonale (|cos| mediu 0,006, maxim 0,61). Codul presupune implicit că β ~ N(0, I): folosește ridge λ‖c‖² și clip ±3σ. Documentația GNM nu e în repo, deci această presupunere e [DE CONFIRMAT]. [VERIFICAT pentru măsurătorile de normă și ortogonalitate]

### 2.1 (a) Fitul statistic — un solver comun pentru CLI, preview-ul Blender și „finalize”

**Pasul 0 — intrări.** Țintele p_i și ponderile w_i se citesc din CSV (`pipeline.py:146-303`). Opțiunea `--depth-weighting sd` face w_i ← w_i / SD_i² (`pipeline.py:305-309`, `depth_weighting.py:10-37`). [VERIFICAT]

**Pasul 1 — aliniere „robustă” (doar pentru raport):** Umeyama ponderat + Huber, k = 10 mm (`optimize.py:102-114`, apelat la `pipeline.py:416`). Rezultatul se folosește numai la verificarea inversării stânga/dreapta (`pipeline.py:423`) și în raport. [VERIFICAT]

**Pasul 2 — `fit_identity`** (`optimize.py:249-501`), descent pe blocuri pornind de la c⁰ = 0:

```
(P) poza:   (s, R, t) = argmin Σ_i w̃_i ‖ s R M(c)_{v(i)} + t − p_i ‖²          Umeyama, optimize.py:331-335
            [opțional] s ← scara comună markeri + perechi de distanță la R fix   optimize.py:336-346, measurement_fit.py:58-74
(S) forma:  r_i = Rᵀ(p_i − t)/s − μ_{v(i)}                                       optimize.py:369
            c ← clip_{±3}( argmin_c  Σ_i w̃_i ‖B_{v(i)} c − r_i‖²                   optimize.py:371-373
                                   + Σ_j ω_j ‖B_{u(j)} c − r_j^dens‖²           (dense)          380-397
                                   + Σ_k m̃_k (J_k c − b_k)²                     (distanțe piele) 375-378
                                   + λ_dist Σ (distanțe șablon) + λ_sym ‖S c‖²  (opționale, 0)   399-411
                                   + λ ‖c‖²   sau  λ·w_p ‖(c − c_p)/σ_p‖²         (prior)          413-430 )
            rezolvat cu lstsq pe sistemul augmentat, apoi clip dur                optimize.py:436, 443
(W) IRLS:   w̃_i = w_i · min(1, 10 mm / ρ_i),  ρ_i = reziduul în lume             optimize.py:94-99, 131-138, 467
```

- **Oprire:** Δc ≤ 10⁻⁵(1 + ‖c‖), Δθ ≤ 10⁻⁴°, Δt ≤ 10⁻⁴ mm, Δs ≤ 10⁻⁷s, Δw ≤ 10⁻⁵ (`optimize.py:477-478`). Implicit `max_iter = 30` (`fit_contract.py:7`, `config.py:83`). La final, poza se mai estimează o dată (`optimize.py:481-482`). [VERIFICAT]
- **λ are trei moduri:**
  - `auto`: 8 iterații de încălzire cu λ₀ = 30, apoi validare încrucișată leave-one-out (LOO) la poză înghețată, pe grila {0,3 … 1000}. LOO se calculează doar pe rândurile markerilor (`optimize.py:141-173, 282, 454-460`). E implicit în CLI (`config.py:42`, `gnm_reconstruct.py:39`).
  - `adaptive`: λ = clamp(1 · 48 / N, 0,3, 1000) (`regularization.py:7-24`). E implicit în preview-ul Blender (`addon_v13.py:2399-2403`; `loo_auto` = False la `addon_v13.py:3337`) și în „finalize” (`finalize.py:35-36`).
  - valoare fixă.
- **Constrângeri dense** (cu `--skull` sau „Dense” în Blender):
  - ținta e r_j^dens = b_nn(j) + o_regiune(j) · n_os, unde o_regiune vine din `data/dense_regions.json` (scalp 5, sprânceană 5, punte nazală 3, zigomatic 8,5, infraorbital 7, bărbie 10 mm), prin `landmarks.py:70-73` și `geometry.py:160`;
  - corespondențele se resping la distanță > o + 12 mm sau la n·n_os ≤ 0,2 (`pipeline.py:396-397`, `geometry.py:147-152`);
  - masa totală e ω = 0,5 · Σ w_i, împărțită pe cel mult 1500 de rânduri (`fit_contract.py:14-27, 46-59`);
  - rândurile dense intră doar în (S), **nu** și în poză (`optimize.py:331-335`). [VERIFICAT]
- **Distanțe de piele (craniometrie):**
  - masa e m_k = tărie · Σw / N_perechi · influență / σ_k² (`measurement_fit.py:29`), cu Huber la 2,5σ (`measurement_fit.py:44-46`);
  - ținta b_k e una din trei: ‖p_a − p_b‖ în modul `skin_markers` (`craniometry.py:305-306`), o valoare revizuită, sau coarda osoasă + un offset declarat (`craniometry.py:332`). [VERIFICAT]

**Pasul 2′ — opțional `--exclude-outliers`:** elimină markerii cu ρ_i > max(15 mm, med + 3·MAD) și reface fitul (`pipeline.py:476-526`). Separat, `flag_outliers` doar avertizează la ρ_i > max(20 mm, 2,5·med) (`checks.py:32-36`). [VERIFICAT]

**Pasul 2″ — opțional:** rafinare de profil cu o singură rezolvare ridge la poză fixă (`pipeline.py:456-465`, `profile.py:127+`). [VERIFICAT]

**Pasul 3 — corecția „locală”.** În CLI rulează numai cu `--local-correction` (`gnm_reconstruct.py:178`; `skip_tps = True` la `config.py:51`). În Blender „finalize” rulează **mereu** (`finalize.py:41-47`).

```
centre:   x_i (markeri) ∪ ≤500 rânduri dense de scalp ∪ ≤200 de față, alese aleator (seed 42),
          fără rândurile dense aflate la ≤ 3 mm de un marker                     local_correction.py:17, 126-139
vectori:  δ_i = (p_i − x_i) · w_i  (încrederea e multiplicator de deplasare!) ;  δ_j = r_j^dens − x_j    local_correction.py:142-143
câmp:     f(x) = Σ_c a_c · (−‖x − x_c‖) + A x + b,  interpolare exactă (netezire 0)   optimize.py:549-560, tps.py:15-61
limitare: f ← cap(v) · tanh(|f| / cap(v)) · f/|f|,  cap = 8 mm față / 15 mm scalp      optimize.py:563-566, config.py:52-53
          ×0,25 în ochi, buze, gură                                              optimize.py:568-569, config.py:54
```

**Pasul 4 — QC.** Distanța față de os se evaluează numai cu `--geometry-qc full` și craniu (`quality.py:113-177`). Implicit QC e `basic` (`gnm_reconstruct.py:123`), deci verificarea „not_assessed”. **Nu există nicio proiecție anti-penetrare**, doar detecție. [VERIFICAT]

### 2.2 (b) Donorul manual din Blender (`donor_fit.deform`)

Acesta e solverul exportului fluxului ghidat (`blender_workflow.py:898`). Pipeline-ul CLI refuză aceste CSV-uri (`pipeline.py:148-149`). [VERIFICAT]

```
intrări per marker: p_i, normala n_i, σ_n,i, σ_t,i, w_i, tip FULL | MINIMUM                     donor_fit.py:23-53
poza:     doar ancorele FULL (≥ 3);  rev 1: Umeyama cu w/σ_n²;  rev ≥ 2: Gauss–Newton anizotrop
          pe 7 parametri, cu precizii √w/σ pe (n, t1, t2)                     donor_fit.py:54-59, donor_pose.py:14-68
neutru:   x⁰ = s R μ + t           ← β = 0: modelul statistic NU se folosește     donor_fit.py:60
câmp:     f(x) = env(x) · Σ_i φ(‖x − x_i‖) Σ_a α_{ia} e_{ia},  φ(r) = exp(−r² / 2ρ²),  ρ = 35 mm   donor_fit.py:62-67, 120-128
sistem:   (G + diag(σ²/(w σ_f²))) α = (p − x⁰)·e,  σ_f = 10 mm                    donor_fit.py:68-86
exact (implicit): penalizare 0 pentru markerii neprotejați, pinv(rcond 1e-12)        donor_fit.py:83-84, 94-96
MINIMUM:  constrângere unilaterală prin set activ                                    donor_fit.py:87-109
[opțional] corzi osoase: câmp suplimentar care păstrează soluția la markeri          donor_distances.py:22-74
```

Valorile implicite: rază 35 mm, σ_f = 10 mm, k = 3σ, `exact_tips` = True, protecție = True (`blender_workflow.py:246-251`). Exactitatea alege revizia 4 (`blender_workflow.py:343-347`). Diagnosticele raportează reziduuri în σ, triunghiuri pliate, distanța față de spațiul de identitate și distanța față de os (`donor_fit.py:189-230`, `blender_workflow.py:726-785`). Constatările marcate „blocking” (vârfuri protejate care nu ating ținta) nu pot fi acceptate. Celelalte, inclusiv pliurile, blochează până când operatorul le acceptă cu o justificare (`donor_fit.py:173-176`, `workflow.py:186-194`). [VERIFICAT]

### 2.3 Ce e fix și ce variază la fiecare pas

| Pas | Variabile | Fixate | Ponderi |
|---|---|---|---|
| (P) poză | s, R, t | c, w̃ | w̃_i (încredere × Huber) |
| (S) formă | c | s, R, t, w̃ și corespondențele dense ale iterației | w̃_i; ω_j = 0,5·Σw/N_d; m̃_k; λ |
| (W) IRLS | w̃ | c, s, R, t | k = 10 mm (cod fix) |
| LOO | λ | poza după încălzirea cu λ₀ = 30; rândurile dense ignorate | w̃ din încălzire |
| TPS | câmpul f | c, s, R, t (mesh înghețat) | w_i ca **multiplicator de deplasare** |
| Donor | s, R, t → apoi α | β ≡ 0 | w/σ² (poză și câmp) |

**Valorile implicite diferă între căi:** CLI = LOO, fără TPS · preview Blender = λ adaptiv, dense oprit (`addon_v13.py:3376-3378`) · finalize = adaptiv + TPS · donor = RBF exact. Același caz dă deci rezultate diferite în CLI și în Blender. [VERIFICAT]

---

## 3. Confruntarea cu formularea de referință

Formularea de referință:

```
min_{s,R,t,β}  Σ_i w_i ‖ s R (μ + Bβ)_{v(i)} + t − (p_i + d_i n_i) ‖²  +  λ ‖Σ^{-1/2} β‖²  +  Σ_j ω_j (L_j(β) − L_j*)²
apoi O singură corecție netedă a reziduurilor, apoi proiecție anti-penetrare.
```

| Componentă | Verdict | Argument și dovezi |
|---|---|---|
| Termenul de date cu p_i + d_i n_i | **Accept** | Codul folosește deja această țintă: Blender o calculează și verifică consistența la 0,05 mm (`blender_workflow.py:288-289`). [VERIFICAT] |
| s liber | **Ajustez: s ≡ 1** | Scena e metrică (verificarea lungimii cunoscute la `workflow.py:46-48`), iar GNM e în mm. Componenta 0 e ~80% scalare uniformă (cos = −0,797; +1σ ≈ −3,45% mărime). Cu s liber, mărimea trece din β (penalizat) în s (nepenalizat). Cu s fixat se recuperează β₀ ≈ −1,89 față de −2 real și alternanța converge de ~6× mai repede (mediane: 440 față de 69 de pași, E6). [VERIFICAT, sintetic] |
| w_i = 1/σ_i² | **Ajustez: σ_i declarate** | Fluxul donor colectează deja σₙ și σₜ per marker (`donor_fit.py:46-48`), dar fitul statistic nu le folosește. Varianta izotropă cu σ² = (σₙ² + 2σₜ²)/3 e la fel de bună ca W_i anizotrop (diferențe ≤ 3% în E1). KISS: izotrop per marker. [VERIFICAT, sintetic] |
| λ‖Σ^{-1/2}β‖² | **Accept, cu λ = 1** | Cu baza scalată în σ, Σ = I și MAP înseamnă λ = 1 în unități albite. Echivalent: λ = σ² cu w = 1. A ieșit cea mai bună variantă (sau la egalitate cu cea mai bună) pentru toate N între 8 și 80 (E1). Optimalitatea e circulară în test (adevăr din N(0, I)); scalarea bazei e [DE CONFIRMAT]. |
| Σ_j ω_j (L_j(β) − L_j*)² | **Ajustez** | Se acceptă numai măsurători **independente**: coarda osoasă + offset declarat ± σ_j. Se interzic țintele `skin_markers`, calculate din aceleași p_i (dublă numărare, `craniometry.py:305-306`). L_j e neliniar în β, deci se liniarizează în Gauss–Newton, ca acum (`measurement_fit.py:49-55`). Termenul nu are voie să modifice s. [VERIFICAT] |
| β în formă închisă la poză fixă | **Accept** | Un pas al `fit_identity` coincide cu forma închisă când IRLS și clipul sunt inactive: diferența maximă e 5·10⁻¹² mm după 1, 2 și 3 pași (E2b). Durată: 7–8 ms față de 110–300 ms (E2, E7). [VERIFICAT] |
| 2–3 alternanțe poză ↔ formă | **Ajustez: Gauss–Newton comun** | După 3 alternanțe, distanța față de soluția convergentă e 0,7–3,3 mm cu s liber și 0,15–2,3 mm cu s fixat. Gauss–Newton comun pe (R, t, β) cu s = 1 converge în **5–6 iterații** (~16 ms), identic cu alternanța convergentă (diferență 0,0 mm, E9). [VERIFICAT, sintetic] |
| O singură corecție netedă a reziduurilor | **Accept, condiționat** | Trebuie să fie netezită, cu netezirea legată de σ, nu interpolantă. Pe un adevăr în afara modelului, interpolantul ajută cu 5–12% fără zgomot, dar strică cu 9–22% la σₙ = 2 mm. Netezirea limitează paguba fără să câștige ceva la acest zgomot (E8). Se aplică doar când reziduurile depășesc nivelul de zgomot (de exemplu RMS(z) > 1). [VERIFICAT, sintetic] |
| Proiecția anti-penetrare | **Ajustez** | Lipsește azi; există doar detecție. Se adoptă ca plasă de siguranță finală, cu: δ_min derivat din adâncimile declarate (fără valori implicite, conform I.1); vârfurile markerilor exceptate sau re-verificate cu C1; netezire locală cu rază declarată. Varianta preferată e evitarea: rânduri unilaterale în rezolvarea formei, ca MINIMUM din donor (`donor_fit.py:87-109`). Nemăsurat pe os real: [DE CONFIRMAT]. |

---

## 4. Răspunsuri explicite

### (a) Cine fixează scara — dimensiunile craniului sau markerii? Există dublă numărare?

- **Azi, scara o fixează markerii:** Umeyama pe rândurile markerilor la fiecare iterație (`optimize.py:331-335`). În plus, perechile de distanță de piele o pot modifica (`measurement_fit.py:58-74`). Craniul (dense) intră doar în β, nu în s. [VERIFICAT]
- **Există trei dubluri** [VERIFICAT]:
  1. s și β₀ codifică amândouă mărimea. Măsurat: pentru un cap mai mare cu ~7% (β₀ = −2), fitul dă s = 1,066 ± 0,013 și β₀ = −0,71 (E6).
  2. Distanțele în modul `skin_markers` reiau exact informația din p_a și p_b (`craniometry.py:305-306`). Codul o recunoaște: „marker-derived targets are dependent data” (`optimize.py:499`).
  3. Blender verifică scala metrică prin lungimea cunoscută, apoi solverul o re-estimează oricum.
- **Recomandare:** s ≡ 1 (lume metrică → model metric). Mărimea vine din β, constrâns de markeri, craniu și corzi osoase independente. ŝ liber se păstrează doar ca **diagnostic**: |ŝ − 1| > 7% (2σ ale modului de mărime) indică o eroare de unități sau de înregistrare. [DEDUS]

### (b) E nevoie de IRLS sau ajung w_i = 1/σ_i² plus excluderea explicită?

**Ajung.** Huber cu k = 10 mm (`optimize.py:94-99`, `fit_contract.py:9`) nu se activează la erori de adâncime de 8 mm (ponderea rămâne 1,0) și abia o atinge la 15 mm (pondere 0,92). Ajută doar la 30 mm (RMS 1,98 față de 2,73).

O excludere explicită la 3σ (6 mm) duce eroarea înapoi la nivelul fără outlier (1,586 față de 1,548) încă de la 15 mm. Aplicată simultan pe toți markerii, la un outlier de 30 mm elimină în medie și 0,83 markeri buni, pentru că outlierul trage fitul. De aceea excluderea trebuie să fie **secvențială**: câte un marker, cel cu cel mai mare reziduu studentizat, apoi refit. [VERIFICAT, sintetic E3]

În plus, azi există trei praguri de outlier care nu se leagă de σ: 10 mm (Huber), max(15, med + 3·MAD) și max(20, 2,5·med). [VERIFICAT]

### (c) Poate λ adaptiv să fie înlocuit cu un λ fix?

**Da.** În Bayes, termenul de date crește deja cu N, deci împărțirea suplimentară a lui λ la N penalizează de două ori. Față de λ = σ² (măsurat, E1):

- la N = 8, regula 48/N dă λ = 6 și RMS +3%;
- la N = 80 dă λ = 0,6 și RMS +8%.

LOO e instabil la N = 8: λ ales între 0,3 și 1000 de la o rulare la alta. E și de 4,5–6× mai lent la N ≥ 48 (1,0–1,4 s față de 0,2–0,3 s; Blender: 1,46 s față de 0,69 s, `docs/PERFORMANCE.md:49-50`). În plus, ignoră rândurile dense. [VERIFICAT]

Recomandare: λ = 1 în unități albite (w_i = 1/σ_i²), plus un singur multiplicator documentat de „tărie a priorului”. L-curve sau GCV nu e necesar pe fiecare caz. GCV merită rulat **o singură dată**, pe un set de validare cu perechi reale CT, ca să calibreze acel multiplicator. [DE CONFIRMAT]

### (d) Sunt necesare ambele căi de deformare?

**Nu. Rămâne calea statistică.** Donorul pornește de la fața medie (β = 0, `donor_fit.py:60`), deci nu face inferență statistică departe de markeri. Măsurat:

- varianta netezită (rev 2) e mai slabă decât fitul statistic în toate scenariile: 2,70 față de 1,42 mm la N = 48, σ = 2;
- varianta exactă, care e cea implicită, e instabilă (cond(K) = 5·10⁶; RMS 47 mm; 4097 de pliuri);
- chiar fără zgomot, donorul exact la N = 48 (RMS 3,69 mm) e mai slab decât fața medie singură (3,57 mm). [VERIFICAT, sintetic E4–E5]

Testul favorizează calea statistică (adevăr în model). Pe fețe reale, partea din afara modelului o acoperă corecția netezită a reziduurilor, controlat [DEDUS].

**Ce se păstrează din donor:** fluxul ghidat, σₙ și σₜ, normalele, tipurile FULL/MINIMUM (MINIMUM devine constrângere unilaterală sau anti-penetrare), corzile osoase, proveniența și diagnosticele generale (pliuri, auto-contact, distanța față de os). **Ce se retrage:** solverul RBF gaussian (`donor_fit.py:62-146`, `donor_distances.condition`).

### (e) Ce pași se contrazic și cum se vede în date?

| Conflict | Unde | Cum se vede |
|---|---|---|
| TPS interpolant anulează regularizarea | `optimize.py:557-558` (`smoothing=0.0`) | Eroarea pe vârfurile neconstrânse crește cu 13–31% la σₙ = 2 mm și cu 20–44% la 4 mm. 48–69% din câmp e în afara spațiului de identitate (E4). În cazul `sparse_offset` (8 markeri, unul deplasat cu 3 mm), corecția mută mediana tuturor celor 17 821 de vârfuri, inclusiv occiputul, cu 0,30 mm: nucleul −r nu e local. [VERIFICAT] |
| s liber față de modul de mărime | `optimize.py:331-335` | s = 1,066 sau 0,945 când capul real e cu ~7% mai mare sau mai mic; alternanța are nevoie de 300–520 de pași față de 45–87 (E6). [VERIFICAT] |
| `max_iter = 30` față de toleranțele de convergență | `fit_contract.py:7`, `optimize.py:477-478`, `pipeline.py:634-637` | 8 din 8 cazuri neconvergente la 30 de iterații, cu 0,11–1,61 mm față de soluția convergentă. Suita de regresie ocolește problema cu `--max-iter 150` (135 de iterații necesare). `PERFORMANCE.md:56`: „Both used the iteration budget”. [VERIFICAT] |
| Huber, excludere și avertisment: trei praguri | `optimize.py:94`, `pipeline.py:480`, `checks.py:32` | Un marker greșit cu 15 mm: Huber îi dă pondere 0,92, regula de excludere îl prinde în 8% din cazuri, avertismentul (20 mm) deloc (E3). [VERIFICAT] |
| Offseturi dense implicite față de adâncimile declarate | `dense_regions.json`, `pipeline.py:363-367` | Aceeași regiune primește două adâncimi: cea declarată la marker și cea „moștenită” fără sursă. Fitul face un compromis. Nemăsurat (fără craniu real). [DEDUS] |
| Donor exact față de netezime | `donor_fit.py:83-84, 94-96` | Cu 1 mm zgomot tangențial: RMS 22 mm, 2688 de pliuri (N = 48, ρ = 35 mm, E5). [VERIFICAT] |
| Anti-penetrare față de ținta markerului (viitor) | — | Conflict dacă δ_min > d_i, sau dacă proiecția mută vârful markerului. Soluția: δ_min ≤ d_i − 2σₙ,i local, apoi re-verificare C1. [DEDUS] |
| Clip ±3σ ca proiecție în afara obiectivului | `optimize.py:440-443` | Strică echivalența cu MAP (declarat la `optimize.py:500`). N-a fost activ în rulările auditului: `clipped_active_count = 0`. [VERIFICAT pentru rulări; efectul de platou e DEDUS] |

---

## 5. Criterii de acceptare C1–C6

σₙ,i și σₜ,i sunt cele **declarate de utilizator**. Niciun criteriu nu introduce valori tisulare implicite.

| # | Criteriu | Mărime | Prag | Justificare | Tag |
|---|---|---|---|---|---|
| **C1** | Eroarea de adâncime la markeri | z_i = √((e_n,i/σₙ,i)² + (e_t,i/σₜ,i)²), cu e_n,i = (x_v(i) − b_i)·n_i − d_i | **Dur:** max z_i ≤ 3 (ca `k_sigma` = 3, `blender_workflow.py:251`). **Global:** RMS(z) ≤ 1. Evaluat pe etapa statistică **și** ca eroare LOO (z_LOO ≤ 3), ca o corecție interpolantă să nu poată masca. | Dacă σ e declarat corect, un fit regularizat lasă reziduuri sub zgomot. Măsurat: reziduu mediu 1,6–1,8 mm la σ = (2, 1, 1), adică sub √6 = 2,45. TPS-ul aduce reziduurile la ~0 și ar trece fals (E4), de aici condiția LOO. | VERIFICAT (măsurare); praguri DEDUS |
| **C2** | Fără piele în os | Distanța semnată față de os s(v) pe `skin_exterior`, cu normalele osului revizuite | **Dur:** 0 vârfuri cu s(v) < −0,05 mm (toleranța din `blender_workflow.py:751`). **Moale:** s(v) ≥ δ_min,regiune = max(0, min_{i∈regiune}(d_i − 2σₙ,i)). **Acoperire:** status „assessed”, nu „partial”, pentru toate vârfurile cu os observat la ≤ d_max + 12 mm (regula `pipeline.py:396`). | Imposibilitate fizică; δ_min vine doar din declarațiile utilizatorului. Proxy sintetic (eroare spre interior > 3 mm): statistic 0–7%, donor exact 9–40% din față (E1, E4). | DEDUS; os real DE CONFIRMAT |
| **C3** | Plauzibilitate Mahalanobis | ‖β‖², max \|β_k\|, componenta deplasării finale din afara spațiului de identitate | ‖β‖² ≤ χ²₂₅₃(0,99) = **308,3** (‖β‖ ≤ 17,56). **max \|β_k\| < 3:** sub prior, o față reală are în medie 0,68 componente peste 3, iar estimatorul MAP e micșorat, deci se așteaptă 0. **În afara spațiului:** RMS ≤ σ̄ₙ, max ≤ 3σ̄ₙ. | χ² calculat; ‖β‖ MAP măsurat 1,7–9,7 (λ adaptiv, E1). Corecția trebuie să rămână „mică”: TPS-ul actual are 48–69% din câmp în afara spațiului (E4). | VERIFICAT (valori); scalarea bazei DE CONFIRMAT |
| **C4** | Proporții craniometrice | Corzi independente j (os + offset declarat ± σ_j); ŝ diagnostic | \|L_j(final) − L_j*\| ≤ 2σ_j, niciuna > 3σ_j. Corzile `skin_markers` nu contează (dependente). **Scara:** \|ŝ − 1\| ≤ 0,07. | 0,07 ≈ 2σ ale modului de mărime (1σ = 3,45%). Peste prag: eroare de unități sau de înregistrare. | VERIFICAT (3,45%); prag DEDUS |
| **C5** | Simetrie | A = RMS(½·‖x − oglindă(x)‖) pe față, după alinierea rigidă cu oglinda (metoda E10) | **Etapa statistică:** A ≤ **0,29 mm** (p99 în populația modelului; p50 = 0,17, p95 = 0,25). **Final:** orice asimetrie peste A_stat trebuie explicată de markerii osoși bilaterali: pentru fiecare pereche, \|asim_piele − asim_os\| ≤ 2√2·σ. | Modelul aproape nu are asimetrie (șablon 0,055 mm). Asimetria finală poate veni doar din date sau din corecție, iar corecția nu are voie să o inventeze. | VERIFICAT (p99); prag final DEDUS |
| **C6** | Determinism și buget | Biți identici; convergență; timp | Ieșire identică bit cu bit pentru aceleași intrări, independent de ordinea din UI (sortare după ID de catalog). Fanionul de convergență adevărat la setările implicite. **Preview ≤ 100 ms** pentru ≤ 80 de markeri, fără dense. CLI și Blender identice pentru aceleași intrări. | Determinismul e respectat azi (3 rulări identice; RNG cu seed, `local_correction.py:129`). Azi preview-ul durează 110–300 ms (Windows, NumPy) și 0,69 s în Blender (`PERFORMANCE.md:49`), fără să conveargă. Forma închisă durează 7–8 ms, Gauss–Newton ~16 ms. 100 ms e convenția uzuală de răspuns interactiv, nemăsurată pe stația autorului. | VERIFICAT (timpi); prag DEDUS |

---

## 6. Constatări

| # | Severitate | Constatare | Tag | Locație | Recomandare |
|---|---|---|---|---|---|
| F1 | **Critică** | Exportul fluxului ghidat (`face.obj`) e calculat de donor: fața medie + RBF, β = 0. Fața predată nu folosește modelul statistic GNM, contrar scopului proiectului. | VERIFICAT | `blender_workflow.py:898`, `donor_fit.py:60`, `pipeline.py:148-149` | Exportul trece prin solverul statistic unic, cu intrările fluxului ghidat. |
| F2 | **Critică** | Donorul exact (implicit) interpolează țintele inconsistente cu un nucleu gaussian prost condiționat: cond(K) 57 → 5·10⁶ pentru N = 8 → 48. Rezultat: RMS până la 47–87 mm, mii de pliuri. Pliurile pot fi acceptate cu o justificare a operatorului. | VERIFICAT (sintetic) | `donor_fit.py:62, 83-85, 94-96`; valorile implicite la `blender_workflow.py:247-251`; acceptarea la `workflow.py:191-194` | Se retrage solverul (F1). Până atunci: `exact_tips` = False implicit și pliurile > 0 neacceptabile. |
| F3 | Majoră | Solverul nu converge cu `max_iter = 30` (are nevoie de 550–860 de iterații). Preview-ul e la 0,1–1,6 mm de soluție, iar QC marchează rularea „needs_review” (8/8 cazuri sintetice; pe cazuri reale e [DEDUS]). | VERIFICAT | `fit_contract.py:7`, `optimize.py:463-480`, `pipeline.py:634-637`, `suite.json` (`--max-iter 150`) | Gauss–Newton comun cu s = 1 (5–6 iterații). |
| F4 | Majoră | Scara e liberă și dublată de modul de mărime. Distanțele `skin_markers` reiau markerii. Perechile de distanță modifică s. | VERIFICAT | `optimize.py:331-347`, `measurement_fit.py:58-74`, `craniometry.py:305-306` | s ≡ 1; ŝ doar diagnostic (C4); se elimină modul `skin_markers`. |
| F5 | Majoră | Corecția „locală” e interpolantă (netezire 0), are nucleu global (−r) și tratează încrederea ca multiplicator de deplasare. Strică rezultatul la zgomot realist și rulează mereu în „finalize”. | VERIFICAT | `optimize.py:549-569`, `local_correction.py:142`, `finalize.py:41-47` | O singură corecție netezită (netezire ∝ σ², sau GCV), aplicată condiționat (secțiunea 3), verificată cu C1 (LOO) și C3. |
| F6 | Majoră | Constrângerile dense folosesc adâncimi implicite fără sursă (5 / 3 / 8,5 / 7 / 10 / 5 mm), contrar principiului I.1. | VERIFICAT | `data/dense_regions.json`, `landmarks.py:70-73`, `pipeline.py:363-367`, `addon_v13.py:2033-2035` | Fie se elimină, fie se folosesc doar adâncimi regionale declarate de utilizator ± σ, ca **inegalități** (anti-penetrare), nu ca ținte egale. |
| F7 | Medie | Politica λ: 48/N e o euristică fără bază bayesiană; LOO e instabil și scump; implicitele diferă între CLI și Blender. | VERIFICAT | `regularization.py:7-24`, `config.py:42`, `gnm_reconstruct.py:39`, `addon_v13.py:2399-2403, 3337`, `optimize.py:454-460` | λ = 1 cu w = 1/σ² peste tot; un singur multiplicator documentat. |
| F8 | Medie | IRLS-Huber are k = 10 mm fixat în cod și e practic inactiv; trei praguri de outlier care nu țin de σ. | VERIFICAT | `optimize.py:94-99, 131-138, 349-356`, `pipeline.py:476-481`, `checks.py:32-36` | Excludere secvențială la 3σ, raportată utilizatorului; se șterge IRLS. |
| F9 | Medie | Clipul ±3σ e aplicat după lstsq, ca proiecție în afara obiectivului; priorul moale e un al doilea mecanism pentru același lucru. | VERIFICAT | `optimize.py:230-246, 440-443, 500` | Fără clip în solver; C3 devine verificare de acceptare. |
| F10 | Medie | Nu există corecție anti-penetrare în calea statistică. Verificarea distanței față de os e opțională (`basic` implicit). | VERIFICAT | `quality.py:113-177`, `gnm_reconstruct.py:123` | Pas final de proiecție (secțiunea 3) plus QC complet obligatoriu când există os. |
| F11 | Medie | Coloana „weight” are trei sensuri: pondere relativă în fit, multiplicator de deplasare în TPS, 1/SD² în depth-weighting. σₙ și σₜ colectate în fluxul donor nu ajung în fitul statistic. | VERIFICAT | `pipeline.py:303-309`, `local_correction.py:84-86`, `depth_weighting.py:1-11`, `donor_fit.py:46-48` | Un singur concept, σ_i (mm), din care rezultă ponderea. „weight” se elimină sau se derivă. |
| F12 | Minoră | LOO e condiționat de poza din încălzire (λ₀ = 30) și ignoră rândurile dense și de distanță (documentat). | VERIFICAT | `optimize.py:141-173, 454-460` | Dispare odată cu F7. |
| F13 | Minoră | Etape auxiliare care adaugă complexitate fără efect asupra feței: alinierea „robustă” e doar pentru raport, iar rafinarea de profil e o a doua rezolvare ridge la poză fixă. | VERIFICAT | `pipeline.py:413-427, 456-465` | Alinierea de raport se elimină (diagnosticele folosesc poza finală); profilul devine rând L_j în termenul de măsurători. |
| F14 | Pozitivă | Rezultatele sunt deterministe bit cu bit, RNG-ul are seed, suita de teste trece (1754 / 3 skipped). Contractele de intrare (σ, normale, proveniență) sunt deja în fluxul ghidat. | VERIFICAT | `local_correction.py:129`; Anexa A, E7 | Se păstrează; testele de contract se reorientează spre C1–C6. |

---

## 7. Plan de simplificare

Fiecare pas e independent verificabil. Ordinea recomandată: 1 → 2 → 3 → 6, apoi 4 și 5.

1. **Un singur solver** (înlocuiește corpul lui `fit_identity`):

   ```
   min_{R,t,β}  Σ_i ‖R(μ + Bβ)_{v(i)} + t − p_i‖² / σ_i²  +  λ‖β‖²  +  Σ_j (L_j(β) − L_j*)² / σ_j²,   s ≡ 1,  λ = 1
   ```

   rezolvat prin Gauss–Newton comun până la convergență (de obicei 5–6 iterații).
   - **Se șterg:** `regularization.adaptive_lambda`, `loo_select_lambda` și încălzirea `auto`, `huber_downweight` / `_irls_weights` / `robust_alignment` / `huber_rows`, clipul și priorul moale, termenii de simetrie și de distanțe de șablon (sunt opriți implicit și duplică ridge-ul spre medie), modul `skin_markers`.
   - **Verificare:** echivalență cu alternanța convergentă (0,0 mm, E9); fanion de convergență adevărat; C6.
2. **Outlieri:** o singură regulă, excludere secvențială la z > 3, raportată.
   - **Se șterg:** `--exclude-outliers` (15 mm) și pragul de 20 mm din `flag_outliers`.
   - **Verificare:** scenariile E3 (0 eliminări false, RMS la nivelul fără outlier).
3. **Ponderi:** σ_i (mm) declarat per marker devine singura sursă de pondere; coloana „weight” se derivă sau dispare.
   - **Verificare:** C1 calculat în σ.
4. **Constrângeri osoase:** se scot offseturile implicite (`dense_regions.json`). Osul intră doar ca **inegalitate** (anti-penetrare), cu δ_min din adâncimile declarate.
   - **Verificare:** C2 pe cazuri cu craniu real [DE CONFIRMAT].
5. **O corecție a reziduurilor**, netezită (netezire legată de σ² sau GCV), aplicată condiționat; apoi proiecția anti-penetrare cu netezire locală.
   - **Se unesc:** `tps.py`, `local_correction.py` și `bounded_tps_correction`. Dispar cap-urile tanh, eșantionarea aleatoare de centre și multiplicatorul de încredere.
   - **Verificare:** E4 și E8 (fără creștere a erorii pe vârfurile neconstrânse la σₙ = 2 mm), C1 (LOO), C3.
6. **Fluxul ghidat** își exportă fața prin solverul unic. Se retrag `donor_fit.deform` ca deformare, `donor_distances.condition` și `donor_pose` (poza devine parte din Gauss–Newton). Se păstrează UI-ul, σₙ / σₜ, normalele, MINIMUM (ca inegalitate), corzile osoase și diagnosticele.
   - **Compatibilitate:** cazurile vechi semnate rămân reproductibile printr-un „replay” înghețat, ca la revizia 1 (`donor_fit.py:54-56`).
   - **Verificare:** CLI și Blender dau aceeași față pentru același CSV (C6).

**Verificare transversală:** experimentele E1–E10 devin un benchmark sintetic de regresie, cu praguri (de exemplu, față RMS ≤ 1,5 mm la N = 48, σₙ = 2 mm, conform E1), iar C1–C6 devin porți de QC. Singura dovadă reală de acuratețe rămâne validarea pe perechi craniu–față din CT. [DE CONFIRMAT — necesită date]

---

## Anexa A. Măsurători

Valorile sunt medii pe 6–12 cazuri sintetice. Eroarea e RMS pe față (mm), dacă nu se spune altfel.

**E1 — regularizare în funcție de N** (σₙ = 2, σₜ = 1, 12 cazuri)

| N | Doar media | Adaptiv (λ) | λ = 1 | λ = 2 (= σ²) | λ = 10 | λ = 30 | LOO (λ ales) | s ≡ 1, λ = 1, albit |
|---|---|---|---|---|---|---|---|---|
| 8 | 3,98 | 2,97 (6) | 2,92 | **2,88** | 3,09 | 3,42 | 3,21 (0,3–1000) | 2,97 |
| 16 | 3,58 | 2,20 (3) | 2,25 | **2,20** | 2,32 | 2,59 | 2,35 (0,3–30) | 2,20 |
| 32 | 3,47 | 1,61 (1,5) | 1,63 | **1,60** | 1,83 | 2,24 | 1,66 (0,3–3) | 1,62 |
| 48 | 3,57 | 1,48 (1) | 1,48 | 1,43 | 1,63 | 2,03 | 1,44 (1–10) | **1,41** |
| 80 | 3,15 | 1,24 (0,6) | 1,18 | 1,15 | 1,30 | 1,56 | 1,17 (0,3–10) | **1,15** |

`fit_identity` cu 30 de iterații durează 122–307 ms; LOO 134–1390 ms. ‖β‖ MAP e între 1,7 și 9,7, față de ~16 pentru adevăr.

**E2 — convergență** (N = 48, λ = 1, 8 cazuri)

- Iterații până la toleranță: 553–862. La 30 de iterații: 0/8 convergente; distanța maximă față de soluția convergentă e 0,11–1,61 mm.
- După 1, 2 și 3 iterații, `fit_identity` coincide cu forma închisă pose → ridge la 5·10⁻¹² mm (E2b, același obiectiv, 8 cazuri).
- Durată: forma închisă cu 3 alternanțe 6–12 ms, `fit_identity` cu 30 de iterații 165–216 ms.

**E3 — outlier pe normală** (N = 32, λ = 2, 12 cazuri)

| Abatere | Huber | Fără robustețe | Regula pipeline-ului | Excludere la 3σ (6 mm) | Ponderea Huber a outlierului |
|---|---|---|---|---|---|
| 0 | 1,548 | 1,548 | 1,548 | 1,548 | 1,00 |
| 8 mm | 1,649 | 1,649 | 1,649 | 1,624 (prins în 25%) | 1,00 |
| 15 mm | 1,868 | 1,902 | 1,884 (8%) | 1,586 (92%, 0 eliminări false) | 0,92 |
| 30 mm | 1,984 | 2,729 | 1,853 (75%) | 1,586 (100%, **0,83 eliminări false**) | 0,47 |

**E4 — TPS și donor** (eroare pe vârfurile neconstrânse, 10 cazuri)

| Scenariu | Statistic | + TPS (încredere 1) | + TPS (0,7) | Donor exact (implicit) | Donor netezit (rev 2) |
|---|---|---|---|---|---|
| Fără zgomot, N = 16 | 1,71 | 1,64 | 1,64 | 3,07 | 3,07 |
| Fără zgomot, N = 48 | 1,01 | 0,87 | 0,89 | 4,31 | 4,30 |
| σₙ = 2, N = 16 | 2,25 | 2,54 | 2,41 | 6,75 | 3,68 |
| σₙ = 2, N = 48 | 1,42 | 1,86 | 1,65 | **47,7** (max 188) | 2,70 |
| σₙ = 4, N = 48 | 2,01 | 2,88 | 2,53 | **86,9** | 3,01 |

48–69% din câmpul TPS e în afara spațiului de identitate.

**E5 — condiționarea donorului exact** (ρ = 35 mm; 6 cazuri)

- cond(K) = 5,7·10¹ / 1,4·10³ / 5,2·10⁶ pentru N = 8 / 16 / 48. Cu ρ = 15 mm: 4,4 / 28 / 1,9·10⁴.
- N = 48, fără zgomot: RMS 3,69 mm, 43 de pliuri. Doar σₜ = 1 mm: 22,2 mm, 2688 de pliuri. σₙ = 2 mm + σₜ = 1 mm: 46,7 mm, câmp maxim 204 mm, 4097 de pliuri, 28 mm în afara spațiului de identitate.

**E6 — scara**

- Componenta 0 are cos = −0,797 cu scalarea uniformă; +1σ ≈ −3,45% mărime; 1% scară ≈ 0,74 mm RMS pe față.
- β₀ real = −2: s liber dă s = 1,066 ± 0,013 și β₀ = −0,71; s ≡ 1 dă β₀ = −1,89. RMS identic (1,70 față de 1,69).
- β₀ real = +2: s = 0,945, β₀ = 0,97; cu s fixat, β₀ = 1,81.
- Alternanțe până la 10⁻⁵: 307–517 cu s liber, 45–87 cu s fixat.

**E7 — determinism și timp**

- 3 rulări identice bit cu bit, la N = 8, 48 și 80.
- `fit_identity` adaptiv: 111 / 174 / 299 ms; forma închisă cu 3 alternanțe: 7 / 8 / 7 ms.
- χ²₂₅₃: la 0,95 → 291,1; la 0,99 → 308,3; la 0,999 → 328,2.

**E8 — adevăr în afara modelului** (2 cucuie netede de 4 mm, rază 20 mm, la Pogonion și Zygion_Right)

| Scenariu | Statistic | Spline cu netezire 0 | 10 | 100 | 1000 |
|---|---|---|---|---|---|
| Fără zgomot, N = 16 / 48 | 1,80 / 1,21 | 1,71 / 1,06 | 1,72 / 1,09 | 1,75 / 1,15 | 1,78 / 1,20 |
| σₙ = 2, N = 16 / 48 | 2,35 / 1,65 | 2,55 / 2,01 | 2,46 / 1,85 | 2,36 / 1,69 | 2,35 / 1,65 |

**E9 — Gauss–Newton comun cu s = 1** (N = 48): 5–6 iterații, ~16 ms, identic cu alternanța convergentă (0,0 mm). După 3 alternanțe cu s fixat, distanța rămâne 0,15–2,26 mm.

**E10 — asimetria populației modelului:** șablon 0,055 mm; populație p50 = 0,17, p95 = 0,25, p99 = 0,29, max = 0,34 mm.

**Regresie (rulare reală)**

- `mean_model`: λ = 20, 1 iterație, RMS 0.
- `sparse_offset`: λ = 6 (adaptiv), 135 de iterații până la convergență (cu `--max-iter 150`), RMS statistic 0,68 mm (max 1,72). Corecția: medie 0,50, mediană 0,30, max 2,02 mm pe **toate** cele 17 821 de vârfuri. Scara 0,9938, față de 1,0019 la aliniere.

## Anexa B. Reproducere

- Scripturile E1–E10 (`common.py`, `exp1_lambda.py` … `exp9_symmetry.py`, plus `exp2b_equivalence.py`) și rezultatele JSON sunt în folderul de note al sesiunilor, `side-session-notes/local_6c557c5f-…/i2-measurements/`, în afara repo-ului. Se rulează cu `.venv\Scripts\python.exe <script>` din acel folder; `common.py` importă `cranio` din repo.
- Regresie: `gnm_reconstruct.py` cu argumentele din `examples/regression/suite.json` și `--output <dir temporar>`.
- Teste: `$env:GNM_MODEL_PATH` = calea absolută la `models\gnm_head.npz`, apoi `.\.venv\Scripts\python.exe -m pytest -q`.
