# Construcțiile pentru nas și ochi: nasul construit vizibil, ochii așezați în fit

**Data:** 27.11.2026 · **Stare:** aprobat de autor (27.11.2026) · **Bază:** se construiește după ce ramura `feature/unified-statistical-solver` intră în `main`. **Surse:**
- analiza folderului `Forensic-Craniofacial-Approximation-Validation-Tool-basics/` (netracked; nu se comite);
- verificarea pe articol a metodei Guyomarc'h et al. 2012 (J Forensic Sci 57(5):1271–1275, doi:10.1111/j.1556-4029.2012.02075.x), pe PDF-ul furnizat de autor.

Notele de analiză se află în folderul comun al sesiunilor (`nose-eyes-validation-tool/inventar.md` și `guyomarch-2012-verificare.md`). Esențialul lor e reluat mai jos.

## 1. Intenție

Folderul este un set de ghiduri 3D Slicer (E. M. Somjai, Dundee, licență MIT). Ghidurile reproduc 11 metode publicate pentru nas și 4 pentru ochi. Codul lor e scris pentru consola Slicer, deci nu se poate importa; formulele sunt interpretarea autoarei. Autorul proiectului vrea două lucruri:

- **Nasul [autor]:** „să vedem cum se construiește nasul”, cu axele specifice fiecărei metode trasate, pentru verificare vizuală. Nasul feței GNM se compară cu construcția, iar construcția nu trage fața.
- **Ochii [autor]:** ochii se așază în fit, după metoda Guyomarc'h 2012 [autor].

Modelul GNM permite așezarea ochilor fără nicio schimbare în solver. Globii oculari (componentele `left_eye`/`right_eye`) se mișcă rigid prin componentele de identitate ale capului: până la ~2 mm pe unitate de coeficient, cu dispersie zero în interiorul globului. Componentele proprii ale ochilor (170–172) schimbă doar forma. În modul `head` sunt fixate la zero. În modul implicit `all` sunt active, dar mută vârful corneei cu doar ~0,26 mm pe unitate (cel mult ~0,4 mm), față de ~2 mm pentru componentele capului, la același cost în prior; practic, observația mută fața, nu forma ochiului [propunere: se acceptă, iar C3 le verifică oricum]. O observație care trage vârful corneei spre punctul prezis mută deci fața întreagă coerent, cu pleoapele. Solverul primește deja observații de forma „vertex + țintă + σ”.

## 2. Obiective, non-obiective, anti-obiective

**Obiective**
- Un pachet nou, `cranio/constructions/`, cu geometrie pură NumPy. Pentru fiecare metodă, o funcție întoarce punctul prezis și elementele construcției, numite: puncte, segmente, plane. Totul e în mm, în spațiul lumii (al markerilor), fără Blender, fără fișiere, fără SciPy.
- **Nasul, prima rundă:** Gerasimov în interpretarea Ullrich & Stephan (există deja; i se expun tangentele), Rynn 2010 (PA/PV → pronasale) și Tedeschi-Oliveira 2016. Toate trei sunt doar diagnostic.
- **Ochii:** Guyomarc'h 2012, varianta proporțională. Câte o observație pe ochi intră în solver, cu σ declarat de utilizator.
- `cranio/rules/nose.py` și `eyes.py` devin reguli reale, care întorc `RuleResult`. Registrul primește o intrare pe metodă. Execuția trece printr-o poartă de verificare (5.3).
- **În Blender:** un strat de construcții, cu câte o colecție pe metodă, pornită sau oprită separat. Fantoma cyan Gerasimov intră în acest strat.
- **În raport (CLI și Blender):** punctul prezis, abaterea feței fitate față de el, descompusă pe axele anatomice ale metodei, și eticheta stării sursei.

**Non-obiective (mai târziu sau niciodată în runda asta)**
- **Stephan 2003 [propunere]:** cere sexul declarat; formula pentru bărbați cere un punct al aperturii care lipsește din catalog; definițiile din folder sunt ambigue (punctul „AA”). Revine după verificarea pe articol.
- **Threefold ANS:** cere VMJ, care lipsește din catalog, iar folderul pune implicit FSTT = 11,5 mm.
- **Prokopec & Ubelaker:** contur trasat de mână.
- **Ridel 2018, Ryu 2020, Thitiorul 2020, Purkait & Singh 2024:** puncte în plus și regresii pe populații restrânse.
- **Macho 1968:** ecuațiile conțin vârsta, deci nu poate prezice.
- Variantele pentru ochi Kazuta 2022, Mautner & Wilkinson 2003 și Ryu 2024, precum și regresiile din Guyomarc'h 2012 (Tabelul 4).
- Orice regulă pentru nas care intră în fit.
- Un tratament special pentru componentele de formă ale ochilor (170–172): rămân cum le stabilește subspațiul de identitate ales.
- Direcția privirii.

**Anti-obiective** (rezultatul ar fi un eșec chiar dacă funcționează tehnic)
- Un σ pentru ochi pe care utilizatorul nu l-a introdus.
- O regulă pentru nas care mută fața.
- Coeficienți neverificați pe sursa primară care intră în fit.
- CLI-ul și Blender produc observații diferite pentru ochi din aceleași intrări (C6).
- Un ochi care lipsește din fit fără ca raportul să spună de ce.
- O construcție care se bazează pe axele modelului sau ale lumii în loc de reperul anatomic al metodei. Excepția declarată este Gerasimov (5.2).

## 3. Constrângeri

- Python + NumPy, fără dependențe noi. Blender 5.0. Modelul GNM v3 oficial (SHA-256 `e3710378…`). Fișierele din repo au terminații CRLF.
- **Principiul I.1:** nicio valoare tisulară sau σ implicit. σ-urile publicate (SEE) apar doar ca referință în interfață și în raport.
- **Determinism:** aceleași intrări dau aceleași observații, bit cu bit, în CLI și în Blender, în același runtime (C6). Între runtime-uri diferite, cerința rămâne cea din designul solverului (≤ 0,001 mm pe vârfuri).
- **Previzualizarea live** rămâne ≤ 100 ms. Construcțiile sunt operații de câțiva vectori.
- **Fișiere blocate:** `solver.py`, `observations.py`, `pipeline.py`, `acceptance.py`, `preview.py`, `finalize.py`, `addon_v13.py` și `blender_*` sunt în lucru pe ramura solverului. Implementarea pornește după ce ramura intră în `main`.
- **Folderul analizat** nu se comite și nu se importă. Formulele se rescriu din definiții, cu teste calculate de mână.

## 4. Abordări

| | Abordare | Ce câștigă | Ce costă |
|---|---|---|---|
| **A (aleasă de autor)** | Geometrie pură în `cranio/constructions/`; regulile din `cranio/rules/` o apelează și trec prin registru și prin poarta de verificare; un adaptor face observațiile pentru ochi. | Verificarea sursei și testele au loc în mecanismul existent. CLI-ul și Blender folosesc aceeași geometrie. | Mai multe piese: un pachet nou, un adaptor, un strat Blender. |
| B | Funcții noi lângă `gerasimov_pronasale` în `geometry.py`, apelate direct din `pipeline` și add-on. | Mai puțin cod. | Ocolește registrul. Ar cere un fanion „verificat” separat, adică a doua cale pentru același lucru. |
| C | Ochii ca termen nou în solver. | — | Inutilă: solverul primește deja observații. Exclusă. |

## 5. Decizii

Etichetele arată cine a decis: **[autor]** = decizia autorului în discuție; **[articol]** = textul Guyomarc'h 2012; **[propunere]** = decizia mea de construcție, pe care autorul o poate corecta.

### 5.1 Geometria (`cranio/constructions/`) [propunere]

- `Construction` este un rezultat imutabil și contine:
  - `method`;
  - `predicted`: dicționar nume → punct (3,);
  - `primitives`: tuplu de elemente cu `name`, `kind` (`point` | `segment` | `plane`), coordonate și rol (`input`, `axis`, `measure`, `prediction`);
  - `axes`: reperul anatomic al metodei, folosit pentru descompunerea abaterilor;
  - `measures`: dicționar nume → mm sau grade;
  - `missing`: punctele lipsă.
- Funcțiile primesc un dicționar cu punctele osoase în lumea markerilor și nu citesc nimic altceva.
- **Puncte lipsă:** `predicted` e gol, iar `missing` numește punctele.
- **Geometrie degenerată** (porioni care coincid, plane paralele): `ValueError` cu motivul.
- **Planurile mediane:**
  - INB = planul prin Inion, Nasion și Bregma (Rynn 2010).
  - MSP = planul cel mai apropiat (SVD) de punctele mediane disponibile: Nasion, Rhinion, Acanthion, Subspinale, Prosthion.

### 5.2 Metodele

**Ochi: Guyomarc'h 2012, varianta proporțională [autor + articol]**
- **Intrări [autor: din craniometrie]:** punctele osoase din documentul de craniometrie al cazului, toate pe ambele părți:
  - existente: `po_*`, `or_*`, `d_*`, `ec_*`;
  - noi (5.5): `sk_*` și `dlom_*`.
  Markerii nu se folosesc, iar `MidSupraorbital_*` nu mai ține locul lui *sk*.
- **Reperul [articol, cu interpretare]:**
  - FH = planul mediu (SVD) prin po_R, po_L, or_R, or_L. E planul cu patru puncte din articol, diferit de Frankfortul cu trei puncte din `cranio/reference_frame.py`. Se refolosește potrivirea de plan existentă (`restoration.fit_reference_plane`) [propunere].
  - *sus* = normala la FH, cu semnul ales astfel încât (sk − or)·sus > 0 pe ambele orbite.
  - *lateral-stânga* = (po_L − po_R) proiectat pe FH și normalizat. Articolul nu precizează orientarea planului sagital în FH; aceasta e interpretarea mea, marcată în raport.
  - *anterior* = sus × lateral-stânga, cu semnul ales astfel încât (d_medie − po_mijloc)·anterior > 0.
- **Măsuri [articol, Tabelul 2]:**
  - OBH = (sk − or)·sus, distanța verticală proiectată.
  - OBB = ‖ek − d‖, distanța directă.
  - Folderul calcula OBH ca distanța dintre liniile SOM și IOM; aici se folosește definiția din articol.
- **Predicția [articol, Tabelul 4]:** oa este soluția sistemului 3×3:
  - sus·x = sus·sk − 0,441·OBH;
  - lat·x = lat·d + 0,576·OBB, unde *lat* e direcția laterală a orbitei respective;
  - anterior·x = anterior·dlom + 0,513·OBH.
- **Referința de eroare [articol]:** SEE = 1,4 mm sus–jos, 1,3 mm medial–lateral, 2,3 mm antero-posterior. Eșantionul: 375 de adulți vii, din CT clinic francez. Metoda e unisex și se aplică pe ambele orbite.
- **Elementele desenate:** FH; liniile SOM, IOM, MOM, LOM și DLOM; segmentele OBH și OBB; cele trei plane de poziție; oa.

**Nas: Gerasimov, interpretarea Ullrich & Stephan 2011 [există]**
- `geometry.gerasimov_pronasale` rămâne neschimbată numeric.
- Funcția nouă întoarce și tangentele superioară și inferioară ca segmente în lume. Le convertește din reperul aliniat la poză, în care calculează azi.
- Rezultatul pronasale e identic bit cu bit cu cel actual.
- **Excepție declarată [propunere]:** Gerasimov rămâne calculat după fit, în reperul pozei fitate, cu probele de craniu, ca azi. Nu respectă regula „doar puncte osoase” și nu are test de invarianță la rotație, ci doar testul de identitate bit cu bit. Estimarea lui depinde deci de poză. Observațiile pentru ochi schimbă puțin poza, iar raportul o arată așa cum iese. Mutarea lui într-un reper anatomic ar pierde identitatea cu rezultatele de azi și rămâne pentru mai târziu.

**Nas: Rynn 2010, pronasale [propunere, sursă neverificată]**
- **Intrări:** Nasion, Rhinion, Acanthion, Subspinale, Prosthion, Inion, Bregma.
- **Planuri:** INB, apoi NPP = planul prin Prosthion și Nasion, perpendicular pe INB.
- **Axe:** u₁ = în INB, perpendicular pe NPP, spre anterior; u₂ = în INB, de-a lungul NPP, spre inferior.
- **Variabile:** X = ‖n − ans‖, Y = ‖rhi − ss‖.
- **Formule (Rynn):** PA = 0,83·Y − 3,5; PV = 0,9·X − 2; prn = n + PA·u₁ + PV·u₂.
- Recalibrările Sarilita și Bulut, precum și subnasale (pFHP, ND), rămân pentru mai târziu.

**Nas: Tedeschi-Oliveira 2016 [propunere, sursă neverificată]**
- prn este vârful anterior al triunghiului dreptunghic isoscel construit pe segmentul Rhinion–Prosthion, în MSP.
- Varianta isoscelă este alegerea autoarei folderului. Sursa cere doar unghiul drept, iar raportul o spune explicit.

### 5.3 Regulile și poarta de verificare [propunere]

- **Intrările noi în registru:**
  - `nose_gerasimov_ullrich_stephan_2011`;
  - `nose_rynn_2010`;
  - `nose_tedeschi_oliveira_2016`;
  - `eyes_guyomarch_2012`.
- `nose_projection_guidelines` rămâne așa cum e.
- **`eyes_guyomarch_2012`:**
  - **Sursa [propunere]** e marcată `verified`, cu:
    - `reviewer` = autorul proiectului;
    - `evidence` = „Guyomarc'h et al. 2012, Tabelele 1, 2 și 4; PDF furnizat de autor la 27.11.2026”;
    - `scope` = „plasarea proporțională a oculus anterius, adulți, ambele orbite”.
    Aprobarea acestui document de către autor ține loc de semnătură.
  - **Implementarea [propunere]** o marchează constructorul `tested`, cu `evidence` = numele testelor din 7.1–7.3, după ce acestea trec.
  - Dacă autorul nu semnează sursa, poarta rămâne închisă la livrare, iar verificările 7.5–7.6 rulează pe un registru de test.
  - `validate_registry` refuză tot registrul când lipsesc aceste câmpuri, deci se completează în același commit cu starea.
- **Dispecerul `engine.py`** primește un parametru `use`:
  - `use='diagnostic'` execută orice regulă rutată. Dacă sursa nu e verificată, rezultatul poartă nota „source not verified”.
  - `use='fit'` execută doar regulile cu sursa `verified` și implementarea `tested`. Altfel refuză, cu motivul.
  - Regulile pentru nas nu se cer niciodată cu `use='fit'`.
- `RuleResult.prediction` are pentru ochi punctul oa în lume. `sd` rămâne `None`: SEE e definit pe axele anatomice, nu pe axele lumii, deci apare în note.

### 5.4 Ochii în fit [autor + propunere]

- **Adaptorul** (`cranio/eye_observations.py`) construiește câte o `solver.Observation` pe ochi, cu:
  - etichetă `Guyomarch2012_OculusAnterius_Left` sau `_Right`;
  - vertexul vârfului corneei: 17303 pentru stânga, 17689 pentru dreapta;
  - țintă = oa;
  - constrângere `FULL`;
  - normală = axa *anterior* a reperului Guyomarc'h;
  - σₙ = σ antero-posterior și σₜ = σ în planul frontal, introduse de utilizator.
- **Vertexurile corneei** sunt cele mai anterioare puncte ale componentelor de ochi, pe axa articulației ochiului; perechea e oglindită. Sunt [DE CONFIRMAT de autor], ca orice vertex din catalog.
- **Fără σ:** ochiul nu intră în fit, iar raportul spune „σ neintrodus”, ca la markeri.
- **Poarta închisă, sau puncte lipsă ori neacceptate (5.5):** ochiul nu intră în fit, iar raportul spune motivul.
- **Vârsta [propunere; autorul n-a răspuns încă]:**
  - Eșantionul articolului are doar adulți (18–95 de ani). Regula e aplicabilă (`applicable=True`) doar dacă vârsta declarată pe caz (`age_context`, `range_years`) are limita inferioară ≥ 18.
  - Dacă vârsta e nedeclarată, `applicable=None`, iar dacă limita inferioară e sub 18, `applicable=False`. În ambele cazuri, ochii nu intră în fit, iar motivul apare în raport.
  - Populația nu se restricționează: articolul nu are date de etnie. Eșantionul se descrie doar în raport.
  - E o utilizare nouă a declarației de vârstă: nu schimbă ținte, doar decide dacă regula se aplică.
- **Criteriul C1** dă z-ul observației, fără cod nou. Raportul separă observațiile de ochi de markeri și dă abaterea pe sus–jos, medial–lateral și antero-posterior.
- **Locul σ-urilor și al comutatorului „ochi în fit”:** documentul de craniometrie al cazului, într-un bloc nou `feature_rules`. Documentul e deja exportat în pachet, citit de CLI cu `--craniometry` și înregistrat cu hash în metadatele CSV v4, deci C6 se păstrează [propunere].
- **Previzualizarea live** recalculează observațiile din punctele osoase curente, la fiecare refit.

### 5.5 Punctele osoase: totul din craniometrie [autor]

- Toate intrările Guyomarc'h vin din documentul de craniometrie. Catalogul marchează Porion, Ectoconchion și MidSupraorbital ca nefiind echivalente osoase certificate (`bone_equivalent=False`), deci pozițiile osoase ale markerilor nu se folosesc.
- **Puncte noi**, adăugate ca referințe osoase de craniometrie, la fel ca `po_*` și `co_*`. Nu sunt markeri, deci catalogul de 80 rămâne neschimbat. Definițiile vin din Guyomarc'h 2012, Tabelul 1:
  - `sk_R`/`sk_L`: „The highest point on the orbital rim” (supraconchion, după Bräuer 1988);
  - `dlom_R`/`dlom_L`: „The deepest point on the lateral orbital rim” (după Stephan & Davidson 2008).
- **Regula de acceptare** e aceeași ca în `reference_frame._inputs` [propunere]: punctul trebuie să fie `observed`, cu `definition_reviewed`, iar sursa osoasă trebuie să fie curentă (hash-ul geometriei se potrivește). Un punct `reconstructed`, nerevizuit sau cu sursă învechită nu intră, iar raportul îl numește.
- Pe fiecare caz se plasează în panoul de craniometrie 12 puncte. Dintre ele, 4 sunt noi (sk și dlom pe ambele părți).
- Documentul de craniometrie e deja în pachetul exportat și citit de CLI, deci aceleași puncte ajung în ambele căi (C6).

### 5.6 Blender [propunere]

- **Stratul de construcții:** o colecție pe metodă, `GNM_CONSTR_<metodă>`, cu obiecte pentru puncte, segmente și plane. Fiecare metodă are un comutator în panou.
- Construcțiile se redesenează la fiecare rezultat al previzualizării și se curăță la oprire sau descărcare.
- Fantoma și starea Gerasimov se mută în acest strat.
- **Panoul de ochi:** comutatorul „ochi în fit”, cele două câmpuri σ (goale implicit, cu SEE publicat ca text de referință) și starea regulii (verificată, sau motivul refuzului).
- Construcțiile nu intră niciodată în exportul feței.

## 6. Module atinse

**Noi:**
- `cranio/constructions/__init__.py` (tipul `Construction`), `frames.py` (FH, INB, MSP, NPP), `nose.py`, `eyes.py`;
- `cranio/eye_observations.py`;
- `cranio/blender_constructions.py`;
- teste: `tests/test_constructions_eyes.py`, `test_constructions_nose.py`, `test_eye_observations.py`, `test_rule_gate.py`;
- `tools/blender_constructions_checks.py`.

**Modificate:**
- `cranio/rules/nose.py`, `eyes.py`, `engine.py`, `registry.json`;
- `cranio/geometry.py` (tangentele Gerasimov în lume, fără schimbare numerică);
- `cranio/landmarks.py` (referințele `sk_*` și `dlom_*`);
- `cranio/craniometry.py` (validarea blocului `feature_rules`);
- `cranio/pipeline.py` (observațiile pentru ochi și raportul construcțiilor, care înlocuiește blocul Gerasimov);
- `addon_v13.py` și `cranio/blender_craniometry.py` (punctele sk și dlom, σ pentru ochi);
- `cranio/age_context.py`, doar dacă trebuie expusă limita inferioară; altfel se citește prin `resolve`;
- căile de previzualizare și finalizare din Blender (aceleași observații pentru ochi);
- `tests/test_rules*.py`.

## 7. Cum se verifică

1. **Teste calculate de mână** pe repere sintetice, cu răspuns exact:
   - FH = planul z = 0, orbitele aliniate pe axe; oa se calculează pe hârtie din 0,441, 0,576 și 0,513.
   - Același lucru pentru Rynn (INB = planul x = 0) și pentru Tedeschi (segment cunoscut, vârf isoscel).
2. **Invarianțe:**
   - O mișcare rigidă a intrărilor mișcă ieșirile identic (toleranță 1e-9 mm).
   - Intrările oglindite dau ieșiri oglindite.
   - Ordinea punctelor nu contează.
   - Reperul nu depinde de axele lumii (test cu un craniu rotit cu 90°).
   - Toate aceste invarianțe se testează pentru Rynn, Tedeschi și Guyomarc'h, nu pentru Gerasimov (5.2).
3. **Cazurile de eroare:**
   - punctele lipsă sunt numite;
   - porionii care coincid și FH degenerat dau eroare;
   - σ neintrodus înseamnă că nu există observație, iar motivul apare în raport;
   - poarta închisă înseamnă că nu există observație, iar motivul apare în raport;
   - vârsta nedeclarată sau sub 18 ani înseamnă că nu există observație, iar motivul apare în raport;
   - un punct `reconstructed`, nerevizuit sau cu sursă învechită este refuzat și numit;
   - regula pentru nas cerută cu `use='fit'` este refuzată.
4. **Gerasimov:** pronasale este identic bit cu bit cu cel de dinaintea refactorizării, pe cazurile existente.
5. **Solverul:** pe un caz sintetic din model, observațiile pentru ochi apropie vârful corneei fitate de oa. z-ul din C1 se raportează. Rularea e deterministă bit cu bit.
6. **C6:** exportul din Blender (cu sk, dlom și blocul `feature_rules`) și CLI-ul pe pachetul exportat dau aceleași observații pentru ochi și aceleași vârfuri. Verificarea se face într-un `tools/blender_*_checks.py`.
7. **Blender:** colecțiile de construcții se creează, se comută și se curăță; nu apar în exportul feței.

## 8. Ce rămâne constructorului și întrebări deschise

- **Constructorul alege:** forma exactă a tipului `Construction`, numele câmpurilor din raport și ale obiectelor Blender, textele din interfață și ordinea migrării blocului Gerasimov.
- **[DE CONFIRMAT de autor]:**
  - vertexurile corneei 17303 și 17689;
  - semnătura sursei în registru, cu textul propus în 5.3; aprobarea acestui document ține loc de semnătură;
  - interpretarea orientării planului sagital (direcția porion–porion proiectată pe FH);
  - pragul de vârstă (5.4), pe care autorul nu l-a decis încă.
- Nasul: sursele Rynn 2010 și Tedeschi-Oliveira 2016 se verifică ulterior; până atunci rezultatele lor poartă eticheta „sursă neverificată”.
