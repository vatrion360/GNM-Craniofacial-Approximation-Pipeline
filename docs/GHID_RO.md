# Ghid rapid în română: 5.4.0 / addon 23.1.0

Addon-ul oferă **un singur set de 80 de markeri**, pipeline offline și verificarea mediului Python înainte de calcul. Tabelul 2 din PDF are 21 de tipuri anatomice, adică **32 de poziții**: 10 mediane și 11 perechi bilaterale. Reunirea lor cu cei 27 de markeri anteriori a dat 48 de poziții; cu cele 32 de poziții din tabelul autorului, catalogul actual are 80.

Versiunea 18 adaugă separat **22 de repere osoase pentru cele 14 măsurători din Table 3**. Nu le adaugă automat ca ținte cutanate la markerii din catalog.

## Pașii din Blender (fluxul cu 8 pași)

Panoul **GNM Markers** urmează ordinea în care lucrezi pe un caz:

| Pas | Ce faci |
|---|---|
| **1. Caz** | Datele cazului, operatorul, condițiile de achiziție, vârsta și sexul declarate. Scrie vârsta în ani („30” sau „30-35”): cu ochii în fit, ea deschide regula ochilor. |
| **2. Craniu** | Înregistrezi craniul, scara metrică, lungimea cunoscută (capetele A și B se aleg cu pipeta direct pe craniu: punctul ajunge pe cel mai apropiat vârf al triunghiului pe care ai dat clic) și lateralitatea; aici sunt și articulația mandibulei și cadrul anatomic de referință. |
| **3. Craniometrie** | Măsurătorile din Table 3, trăsăturile craniene și ochii. O distanță are nevoie de σ-ul ei. O distanță bifată, dar neterminată, e numită aici, cu ce îi lipsește. |
| **4. Markeri** | **Adaugă markerii lipsă** pune în caz markerii din catalog care lipsesc, neplasați (cei copiați din craniometrie rămân, fără dubluri). Plasezi markerii pe os și introduci valorile: adâncimea, direcția, σ, sursa și nota. Lângă câmpurile σ ai explicația de mai jos. |
| **5. Verificări markeri** | Ținte, lățimi bilaterale, diferențe de adâncime, excluderi cu motiv, dentiția și geometria de poză. Doar verificări pe os. Un avertisment (nu un blocaj) arată doi markeri folosiți aproape suprapuși: puncte osoase la sub 4 mm sau aproape același vârf GNM (de exemplu Acanthion și Nasospinale, Orbitale și Zygoorbitale). Amândoi trag de aceeași zonă în fit. Alt avertisment spune că mandibula pare deschisă. |
| **6. Cap GNM și fit** | Modelul GNM, cardurile atlas și corespondențele, skin follows skull, live-ul, previzualizarea manuală, diagnosticul, fitul offline cu rezultatul lui, diagnoza markerilor și sensibilitatea. |
| **7. Informații anatomice** (opțional) | Construcțiile pentru nas și ochi, regulile anatomice și prezentarea după fit. |
| **8. Export** | Pachetul revizuit, a doua revizuire, raportul și capturile. |

- **Până la pasul 5 nu ai nevoie de modelul GNM.** Culoarea verde a unui marker înseamnă că e gata pe os; corespondența cu vârful GNM o revizuiești la pasul 6.
- **Live-ul și previzualizarea manuală** pot rula și cu corespondențe nerevizuite, ca previzualizare. Diagnosticul, Finalize și exportul le cer pe toate revizuite.
- **Pasul opțional** (7) nu blochează niciodată pasul următor sau exportul.
- **Un caz salvat cu un add-on dinaintea acestui flux e refuzat la deschidere.** Datele din scenă rămân neatinse; butonul **Caz nou** pornește un caz într-o scenă nouă.

**Cum alegi σ (pasul 4).** σ normal este incertitudinea adâncimii de-a lungul normalei osului. Dintr-un tabel de țesut, este abaterea standard (SD) pentru grupul declarat. Dacă tabelul dă doar percentilele 10 și 90, σ normal ≈ (p90 − p10) / 2,56, presupunând o distribuție normală. σ tangențial arată cât de precis poate fi localizat punctul pe os; e mai mare pentru reperele de tip II și III decât pentru tipul I. Markerii `NORMAL` și `MINIMUM` nu au nevoie de el.

## Ce aduce versiunea 5.4.0

- **Mandibula care pare deschisă.** La **Verificări markeri** și în raportul fitului offline apare un avertisment când distanțele dintre markerii craniului și cei ai mandibulei sunt mult mai mari decât la fața medie GNM. Înainte, programul bănuia plasarea unor markeri corecți, ca Prosthion sau Pogonion. Verifică articulația mandibulei la pasul Craniu. Dacă scanarea are craniul și mandibula într-un singur mesh, separ-o întâi. O deschidere mică poate trece neobservată, iar uneori avertismentul apare și cu gura închisă; atunci verifică plasarea markerilor numiți. [Detalii și limite](MANDIBLE_ARTICULATION.md)
- **Vârsta scrisă la pasul Caz intră în regula ochilor.** Se citesc un număr de ani sau un interval („30”, „30-35”, „30 de ani”); un text ca „adult” sau „>50” nu e ghicit. Regula e valabilă de la 18 ani și contează numai cu **Eyes in the fit** bifat. Un fișier de vârstă ales are prioritate. Pasul **Craniometrie** te avertizează când lipsește vârsta, când fișierul ales nu e citit sau când cele două vârste nu se potrivesc.
- **Rezultatul fitului offline rămâne în panou**, sub **Cap GNM și fit**, și se păstrează în fișierul salvat: criteriile C1 și C3–C6, câte un buton pentru fiecare marker peste limită, mandibula, vertecșii de piele din os și celelalte avertismente din raport. Dacă modifici cazul după rulare, apare „Rezultat anterior · date modificate”. Rezultatul nu înlocuiește diagnosticul și nu blochează exportul.
- **Vertecșii de piele din os.** Fiecare rulare offline care primește craniul (`--skull` în CLI, **Include registered bones offline** în Blender sau pielea urmărește craniul) numără vertecșii de piele aflați la peste 0,05 mm în interiorul osului. Numărul e informativ.
- **Distanțele craniometrice.** O distanță bifată, dar neterminată, nu mai golește panoul: pasul **Craniometrie** arată ce lipsește, iar previzualizarea, diagnosticul și exportul așteaptă. Prima bifare alege direct predicția documentată, singurul mod acceptat de fit. Un rând bifat doar ca să te uiți la el, apoi debifat, nu schimbă un caz verificat. Un avertisment apare când o distanță dreapta–stânga nu lasă loc țesutului moale: pielea ar fi trasă la lungimea osului sau sub ea. La `ec-ec` e semnalată numai lungimea osului, fiindcă acolo reperele GNM sunt colțurile externe ale ochilor și pielea poate fi mai scurtă decât osul.

**Ce scene cer un diagnostic nou.** Numai cele cu **Eyes in the fit** bifat, cu ani scriși la pasul Caz și fără fișier de vârstă ales: acolo ochii intră acum în fit, deci fața se schimbă. Restul cazurilor, CSV-urile și pachetele deja exportate dau aceeași față ca în 5.3.1.

## Solverul statistic unic (5.3.0a1 / addon 22.0.0)

Toate căile care transformă markerii într-o față (CLI-ul offline, previzualizarea live, finalizarea din Blender, fluxul ghidat și exportul lui, `cranio.evaluation`, `cranio.uncertainty`) folosesc același solver, `cranio/solver.py`. El potrivește împreună poza rigidă și coeficienții de identitate, cu scara fixată la 1, multiplicatorul priorului 1 și cel mult 50 de iterații. Aceleași intrări dau aceeași față în CLI și în Blender: identică bit cu bit în același mediu și la cel mult 0,001 mm între medii.

- **σ per marker.** Greutatea unui marker vine numai din incertitudinea pe care o declari: `sigma_n_mm` pe normală și `sigma_t_mm` în planul tangent. Nicio valoare σ nu e presupusă: un marker fără σ e sărit, cu motivul „σ neintrodus”. Ponderile de încredere din catalog nu mai intră în fit. Tipuri: `FULL` (3 direcții), `NORMAL` (doar pe normală) și `MINIMUM` (activ numai când pielea e sub țintă).
- **CSV v4** = v3 + `sigma_n_mm`, `sigma_t_mm`, `constraint` (o celulă goală se citește ca `FULL`) și `normal_x/y/z`; Blender exportă v4. Vezi [MARKERS](MARKERS.md#csv-v4-sigma-constraint-and-normal).
- **Declarația σ pentru tot cazul.** Un CSV vechi (v1–v3) nu are σ: CLI-ul cere `--sigma-n-mm X --sigma-t-mm Y`, amândouă, refuzate pe un CSV v4. În Blender, **Declare Case Sigma** completează markerii care nu au încă σ și păstrează valorile deja introduse.
- **Markerii aberanți sunt semnalați, nu excluși.** Un marker cu z peste 4,03 (`FULL`) sau 3,29 (`NORMAL`, `MINIMUM`) trece starea QC în `needs_review` și apare în raport. `--exclude-outliers` scoate pe rând, la cerere, cel mai depărtat marker. În Blender, un marker semnalat blochează exporturile care produc o față până îl repoziționezi sau îl excluzi cu un motiv scris.
- **Criterii raportate** la fiecare rulare: C1 (z), C3 (plauzibilitatea identității), C4 (scară și corzi), C5 (simetrie) și C6 (convergență).
- **Corzi.** Distanțele craniometrice revizuite intră în fit numai cu un σ propriu, confirmat; fără σ, coarda e sărită, cu motiv. Valoarea veche de 2 mm rămâne neconfirmată până o confirmi sau o schimbi.
- **Replay donor.** Un caz ghidat semnat cu metoda veche (donor, reviziile 1–4) își reproduce fața semnată prin `python -m cranio.donor_fit`. CLI-ul pe un astfel de CSV dă fața solverului, nu fața semnată. Un caz real 21.0.10 se reproduce la cel mult 1e-6 mm, nu octet cu octet.
- **Opțiuni retrase.** `--regularization`, `--lambda-*`, `--max-iter`, `--tolerance`, `--clip-sigma`, `--local-correction` și opțiunile TPS, opțiunile dense, `--symmetry-weight`, `--distance-weight`, `--prior-soft-*`, `--measurement-weight` și `--depth-weighting` se opresc cu o explicație; lista completă e în [CHANGELOG](../CHANGELOG.md). Corecția locală TPS și constrângerile dense au fost scoase; runda 2 va aduce osul ca inegalitate și o corecție netezită.

## Construcțiile pentru nas și ochi

- **Nasul** (Gerasimov în interpretarea Ullrich & Stephan 2011, Rynn 2010, Tedeschi-Oliveira 2016) se construiește doar pentru verificare: e desenat și raportat, cu abaterea feței fitate (vertexul 12296) pe axele fiecărei metode, dar nu mută niciodată fața. Formulele vin dintr-o interpretare încă neverificată pe articolele originale și poartă eticheta „source not verified”.
- **Ochii** (Guyomarc'h et al. 2012, varianta proporțională) intră în fit doar dacă: cele 12 puncte de craniometrie `po`, `or`, `d`, `ec`, `sk`, `dlom` (ambele părți) sunt plasate și confirmate pe o sursă osoasă înregistrată (**Add Extended Bone References (+16)** adaugă `sk` și `dlom`); ambele σ sunt introduse în panoul **Eyes (Guyomarc'h 2012)**; **Eyes in the fit** e bifat; vârsta declarată are limita inferioară de cel puțin 18 ani. Vârsta se scrie la pasul Caz, în ani („30”, „30-35”), sau vine din fișierul **Age assessment JSON**, care are prioritate când e ales. Fișierul se citește numai la **Apply** (țesuturi), la exportul markerilor și la **Run diagnostics** din fluxul ghidat. Vârsta doar deschide regula ochilor: nu mută țintele și nu îmbătrânește fața. SEE-ul publicat (1,4 / 1,3 / 2,3 mm) e doar text de referință.
- Raportul spune pentru fiecare ochi de ce e sau nu e în fit și dă abaterea pe sus–jos, medial–lateral și antero-posterior. Stratul de construcții are câte un comutator pe metodă și nu ascultă de **Show GNM Ghosts**. O vârstă dată CLI-ului cu `--case-metadata`, absentă din pachet, poate pune ochii în fitul CLI deși Blender i-a lăsat afară.
- Detalii, motivele din raport și limite: [NOSE_EYE_CONSTRUCTIONS](NOSE_EYE_CONSTRUCTIONS.md) (în engleză).

## Pielea urmărește craniul (opțional)

- **Ce face.** După fitul pe markeri, trei pași țin pielea afară din os și o trag spre grosimile markerilor cazului:
  - pasul 1, în model: observații de câmp în solver;
  - pasul 2, în afara modelului: o corecție netezită cu σ, cu intensitatea aleasă prin GCV;
  - pasul 3: proiecția finală, după care nu mai rămâne piele în os.
- **Câmpul de grosime** vine numai din markerii cazului: în fit, `FULL` sau `NORMAL`, cu adâncime și σ introduse, os observat, pe o zonă GNM a feței. Un marker contează în raza **R** pe care o introduci. R nu are valoare implicită.
- **Tabelul de fond (opțional).** Un tabel de grosimi ales pentru caz (sex și clasă de IMC, de exemplu tabelele De Greef 2006 din `Manual-Test/tissue-tables/`) continuă câmpul acolo unde cazul nu are markeri. Fiecare rând stă pe osul de sub vârful GNM al markerului din catalog și ajunge până la 2 R. Lângă un marker al cazului (aproximativ 0,54 R) contează doar cazul; între markeri și dincolo de ei valoarea trece lin spre tabel, iar treapta de la marginea lui R dispare. În Blender: **Background tissue table** în același panou; în CLI: `--skull-follow-table tabel.csv`. Rândurile tabelului intră în documentul cazului, deci CLI-ul și Blender dau aceeași față.
- **Pielea fără zonă** (calota, ceafa, gâtul) primește doar interdicția de a intra în os, cu sau fără tabel.
- **Pornire.** În Blender: panoul **Skin follows skull** din pasul 6 (Cap GNM și fit), cu comutatorul și **Field radius R (mm)**. În CLI: `--skull-follow --depth-radius-mm R`, cu `--skull` și `--skull-normals-reviewed`. Blocul `skull_follow` din documentul cazului are prioritate. Cu funcția oprită, fața și hash-urile rămân identice.
- **Ieșiri.**
  - `face_statistical.obj` e fața pasului 1, iar `face.obj` fața finală;
  - `face_skull_follow_correction.ply` e harta deplasării din afara modelului;
  - raportul dă C2 înainte și după, conflictele de la markeri (markerii nu se mută), C1 pe fața finală și deplasarea pe zone.
- **Adâncime nepotrivită.** Un marker a cărui adâncime introdusă diferă de distanța țintei lui până la cel mai apropiat os cu peste 2σₙ nu intră în câmp și nici în corecție (de exemplu, Ectomolare, punct intraoral). Rămâne în fit și apare în raport.
- **Cazul tău manual (R = 20 mm):** C2 scade de la 161 la 1, iar cel rămas e markerul fix Eurion_Left. Ectomolare L/R și Infradentale ies din câmp, iar pliul de 25 mm din obraz dispare. Corecția mută pielea doar pe normala markerilor, deci nu mai trage vârfurile lateral. Deplasarea maximă din afara modelului e 15,0 mm, iar la tâmple 5,5/10,8 mm (înainte: 22,4 mm la Zygion_R). Nepotrivirea tangențială rămâne vizibilă la C1: 41 de markeri semnalați, față de 43 la fitul simplu. Detalii și limite: [SKULL_FOLLOWING_SKIN](SKULL_FOLLOWING_SKIN.md) (în engleză).

## Diagnoza markerilor semnalați (ajutor de revizuire)

- **Ce face.** Pentru fiecare marker peste limita C1, separă nepotrivirea pe normală de cea tangențială:
  - **tangențial:** vârful GNM al etichetei stă lângă țintă, deci de revizuit corespondența;
  - **normal:** plasarea sau adâncimea;
  - **mixt.**
- **Propunerea.** Pentru tangențiali (și micști), propune cel mai apropiat vârf de piele liber, dacă apropie ținta cu cel puțin σ-ul markerului. Nu schimbă nimic singură.
- **În Blender:** butonul **Diagnose Flagged Markers** din secțiunea live (pasul 6, Cap GNM și fit). Butonul **#vârf (acum → propus mm)** setează doar override-ul de vârf; corespondența rămâne nerevizuită, până o confirmi.
- **În CLI:** `--marker-diagnosis` (cheia `marker_diagnosis` și o secțiune în raport).
- **Cazul tău:** 42 de markeri semnalați (22 tangențiali, 18 micști, 2 normali), 38 de propuneri. Nu e o cauză globală (scară sau poză): nepotrivirile arată în direcții diferite. Detalii: [MARKER_DIAGNOSIS](MARKER_DIAGNOSIS.md) (în engleză).

## Expresie, dantură, ochi și textură după fit (19.0.0)

După finalizarea și verificarea aproximării, deschide **Post-fit Presentation /
GNM UV**, selectează mesh-ul final la **Fitted source** și apasă **Create
Presentation Copy**. Se păstrează suprafața finală.
Originalul rămâne în scenă, ascuns în viewport și randare; îl poți
reafișa din Outliner. Live se oprește. Într-o scenă live din versiuni mai vechi,
rulează un refit înainte de creare; un rezultat offline trebuie să aibă raportul
JSON complet accesibil.

Alege categoria de controale: expresie/limbă/pupile, forma dinților sau forma
ochilor. Sunt componentele statistice native numerotate ale GNM, nu emoții
denumite. Fiecare rând arată zonele feței pe care le mișcă cel mai mult, iar
pentru controlul selectat vezi, pe unitate, deplasarea maximă, zonele și
markerii mișcați (vârful lor GNM), cu marcaj pentru markerii folosiți în fitul
cazului. Poți modifica și rotația fiecărui ochi, prin vector axă-unghi în radiani.
**Apply Preview** calculează rezultatul; simpla deplasare a sliderelor nu rulează
fitul. **Engineering limits** e oprit implicit cât timp limitele sunt testate:
fără plafon pe control și fără atenuare. Pornit, aplică ±3 pe control, 30° la
ochi și **Max combined shift (mm)** (implicit 3 mm) pe deplasarea totală față
de suprafața neutră salvată. Identitatea capului și rotația cap/gât sunt
blocate. **Reset to Frozen Neutral** revine la coordonatele neutre salvate.

Pentru textură: **Texture region → Load GNM UV Texture**, apoi alege o imagine
adaptată UV-urilor GNM. Sunt materiale separate pentru piele, dinți/gingii,
limbă și componentele ochilor. UV-urile sunt transferate automat, cu păstrarea
cusăturilor. Poți exporta șablonul din UV Editing → **UV → Export UV Layout**.
Nu este inclusă și nu se generează automat o textură. Salvează `.blend`; pentru
transferul imaginilor folosește Pack Resources. Actualizează **Presentation
model** dacă fișierul GNM a fost mutat.

Limita în mm este tehnică: nu împiedică automat intersecțiile buze–dinți și nu
garantează păstrarea reziduurilor la markeri pe fața expresivă. Markerii și
măsurătorile originale nu sunt modificați. Pentru validare folosește mesh-ul
neutru; pentru prezentare exportă separat copia evaluată din Blender. Mesh-urile
remesh/decimate sau cu ordinea vertecșilor schimbată nu sunt acceptate. Detalii
și limite: [POSTFIT_PRESENTATION](POSTFIT_PRESENTATION.md).

## Diagnosticul perechilor în 18.0.2

Mesajul vechi `needs observed bone, reviewed mapping and a tissue source` nu
preciza care condiție lipsea. Acum sunt enumerate problemele concrete pentru
ambii markeri ai perechii. În **Cranial Measurements (Table 3)**, după alegerea
markerilor perechii, secțiunea **Endpoint marker review** afișează direct
**Bone provenance**, **Skin correspondence reviewed** și **Tissue source / method**.
Sunt aceleași proprietăți din panoul principal, nu confirmări noi și independente.
Confirmarea reperului osos și a relației perechii nu confirmă automat markerii.

La Eurion, versiunile vechi puneau automat sursa `legacy-unvalidated` și 5 mm, o valoare
moștenită, fără sursă individuală documentată în registru. Acum nicio adâncime nu este
predefinită: o valoare veche de acest fel apare ca „veche, neconfirmată” (vezi mai jos).
Completează metoda/sursa folosită efectiv și confirmă
corespondența numai după verificare. Actualizarea nu inventează surse și nu
marchează automat osul sau corespondențele drept verificate.

Pentru a continua numai cu măsurarea osului, dezactivează **Use skin-distance
control** pentru perechea incomplet documentată.
Punctele și măsurătorile se păstrează. Afișarea
diagnosticelor nu recitește mesh-ul sau modelul GNM; verificarea sursei și a
ancorării se execută la cererea unui fit.

## Corecția de performanță 18.0.1

V18 construia un snapshot complet la fiecare redesenare a panoului pentru a afișa numărul de markeri și lambda. Cu **Skin-distance strength > 0**, această operație recitea geometria osului și calcula amprenta fișierului GNM, inclusiv cu Live oprit. În 18.0.1, afișarea numărului de markeri este o operație simplă, fără aceste citiri.

Fitul automat pornește după **0,35 s fără modificări**; opțiunea **Refit after idle (s)** controlează pauza. Mutarea reperelor exclusiv osoase nu declanșează fitul când ponderea distanțelor cutanate este zero. (Din 5.3.0a1 LOO nu mai există; fitul rulează în aproximativ 11 ms la 80 de markeri, vezi [PERFORMANCE](PERFORMANCE.md).)

Salvează proiectul, oprește Live, dezactivează addon-ul vechi, instalează ZIP-ul complet 20.0.0 și repornește Blender. Încarcă din nou modelul GNM. **Stop Live** permite plasarea reperelor fără refit automat; **Run Offline Fit and Import** rulează separat de interfață.

Fitul live folosește CPU prin NumPy, nu placa RTX. Mai multă RAM/VRAM nu elimină blocajele de pe firul principal. Dacă problema persistă după actualizare, notează versiunea Blender, procesorul, numărul de triunghiuri și timpul afișat la **Fit**. Măsurătorile de performanță pe un caz sintetic sunt în [PERFORMANCE](PERFORMANCE.md); nu reprezintă o măsurare pe stația ta Windows.

## Măsurătorile craniene din Table 3

În **Cranial Measurements (Table 3)**, apasă **Add 22 Bone References / 14 Measurements**. Selectează reperul, apoi **Place Bone Reference** și clic pe osul înregistrat. **Link Selected Marker** permite reutilizarea punctului osos al markerului selectat în panoul principal. Verifică definiția, statutul osului și poziția, apoi **Confirm Definition / Position**. Deplasarea punctului invalidează verificarea acelei poziții.

Lista afișează distanțele în mm; **Show / Hide Selected Chord** arată segmentul selectat. Dacă lipsește un capăt, valoarea este indisponibilă. Osul reconstruit rămâne etichetat ca atare. **Export Measurements JSON** salvează reperele, statutul și toate cele 14 rezultate; acestea sunt incluse și în CSV-ul markerilor și în rapoartele offline.

Pentru condiționarea opțională a feței, activează **Use skin-distance control**, selectează markerii cutanați ancorați la cele două repere osoase, documentează metoda și confirmă corespondența. Apoi introdu predicția cutanată documentată (valoare și metodă) și sigma coardei; o coardă fără sigma confirmată nu intră în fit. Implicit este dezactivat. Distanța dintre țintele cutanate nu poate fi țintă: ar număra markerii de două ori. Distanța osoasă nu devine automat distanță pe piele. Basion și opisthion rămân numai pentru măsurare; reperele reconstruite nu sunt acceptate în acest termen de fit.

Pentru un reper fără marker cutanat existent, **Create a custom skin control** cere vertex GNM, grosime pozitivă și sursă. Markerul nou pornește exclus și nerevizuit: verifică-l în panoul principal înainte de includere. Multiplicatorul priorului nu depinde de numărul markerilor (implicit 1, `--prior-strength`); fiecare coardă intră în fit cu sigma ei, fără a număra din nou markerii.

**Bregma nu este Vertex; `o` este opisthion, iar `op` opisthocranion.** `ftm` din articol este păstrat ca alias pentru `fmt`. Pentru `n–ns`, implementarea calculează coarda între cele două repere; documentează construcția nasospinale. Această convenție diferă de protocoalele care mediază două înălțimi nazale laterale. Valorile cazului din articol nu sunt precompletate. Detalii, ecuații și limite: [CRANIOMETRY](CRANIOMETRY.md).

## Instalare și eroarea Windows

1. Din repository, creează un mediu Python 3.12 pe calculatorul Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
(Resolve-Path .\.venv\Scripts\python.exe).Path
```

2. Obține modelul oficial conform [INSTALL](INSTALL.md), apoi verifică-l cu `.\.venv\Scripts\python.exe -m cranio.doctor --npz models\gnm_head.npz`. Modelul se păstrează local și nu este inclus în addon.
3. Instalează `gnm_cranio-5.4.0.zip` în Blender prin **Install from Disk** și activează **GNM Scientific Markers**. Dezactivează copia veche înainte de înlocuire. Pentru construirea ZIP-ului din surse: `python tools/build_addon.py`.
4. La **Python executable / venv folder**, selectează `python.exe` din `.venv\Scripts`, sau directorul `.venv` creat pe Windows. Poți lipi calea afișată de ultima comandă de mai sus.
5. Apasă **Check Python Environment**. Rezultatul trebuie să confirme Python 3.10+ pe 64 de biți și `numpy/scipy/trimesh OK`.

Mesajul `%1 is not a valid Win32 application` este eroarea de lansare Windows 193 și apare înainte de fit. Versiunea anterioară verifica numai existența fișierului. În acel câmp nu se introduce `gnm_reconstruct.py`, `blender.exe`, fișierul de activare sau installerul Python. Nici un mediu Linux/macOS copiat nu funcționează ca interpretor Windows. Noua versiune respinge aceste selecții, verifică dependențele și afișează un diagnostic concret. Fără calea selectată pe stația ta nu se poate stabili care dintre aceste situații a produs eroarea inițială.

Pentru instalare complet offline, pregătește kitul de dependențe pe aceeași platformă, conform [INSTALL](INSTALL.md).

## Markerii și valorile din PDF

Există **un singur set de 80 de markeri**, cu denumiri științifice și latura `_Right` / `_Left` (punctele mediane nu au sufix). Sunt cele 48 de poziții de până acum, redenumite, plus 32 de poziții din tabelul de repere craniometrice al autorului. Seturile Paper 32 și Legacy 27, selectorul de set și butonul **Apply Table 2 Tissue Depths** au fost eliminate. Tabelul complet, cu abrevieri, tipuri, vârfuri GNM și etichetele vechi, este în [MARKERS](MARKERS.md). Cele 80 de poziții sunt un meniu: un caz are nevoie doar de markerii pe care îi folosește.

**Add Missing Markers** adaugă numai reperele lipsă, ca neplasate; păstrează obiectele, grosimile introduse și selecțiile manuale de vertex și nu adaugă cerințe noi.

**Nicio adâncime nu este predefinită.** Valoarea fiecărui marker o introduci tu, la pasul 4 (Markeri). Valorile din tabelul PDF rămân doar ca referință în documentație și nu se aplică automat. Tabelele proprii, încărcate dintr-un fișier, funcționează ca înainte.

**Ce înseamnă „marker folosit”.** Un marker este folosit când este plasat, are adâncimea introdusă și este inclus în fit. Doar markerii folosiți intră în fit, în pragurile minime (cel puțin patru constrângeri plasate și trei ținte complete necoliniare) și în verificările fluxului ghidat. Un marker plasat pe os, fără adâncime, este doar informativ: apare „de completat” și nu blochează exportul. Un marker plasat, cu adâncime, dar exclus explicit cere motivul scris al excluderii.

**Valorile vechi.** Adâncimile puse automat de versiunile anterioare (sursa `legacy-unvalidated` sau sursa Table 2) nu se pot deosebi de cele introduse intenționat. Ele rămân vizibile, cu numărul lor, marcate „veche, neconfirmată”, dar nu intră în fit și nu poziționează ținta din previzualizare; markerul se comportă ca „plasat, fără adâncime”. Un marker plasat care avea doar vechea valoare implicită de 5,0 mm, nescrisă niciodată, apare tot ca valoare veche neconfirmată. Markerii neplasați nu primesc nicio valoare veche, pentru că ea nu fusese aplicată. La pasul 5, **Confirmă** păstrează valoarea și sursa pentru markerul selectat, iar **Confirmă toate valorile vechi** (numărul lor este afișat) le confirmă pe toate. Modificarea manuală a valorii o confirmă implicit.

**Fără sursă nu înseamnă confirmat.** Versiunile vechi scriau și rânduri fără sursă: un marker de la pasul 4 copiat din craniometrie primea 0,0 mm și sursa `unspecified`. O adâncime cu sursa goală sau `unspecified` (spațiile și literele mari/mici nu contează) nu devine niciodată automat introdusă, nici la deschiderea scenei, nici la importul CSV. Peste 0 mm apare ca valoare „veche, neconfirmată”; la 0,0 mm markerul este doar „plasat, fără adâncime”, fără valoare veche afișată. Valoarea și sursa se păstrează. Raportul sesiunii afișează valoarea neconfirmată cu numărul ei („legacy value, unconfirmed: X mm”).

**Deschiderea unei scene vechi.** O scenă salvată de o versiune anterioară se migrează o singură dată la deschidere, iar apoi primește amprenta `gnm_landmark_catalog`. Obiectele și etichetele markerilor, precum și cheile din scenă care le menționează, primesc denumirile noi. Revizuirile rămân valabile: redenumirea singură nu invalidează corespondența, diagnosticul, acceptarea sau a doua revizuire. Nu se șterge nicio valoare. Dacă migrarea eșuează, scena rămâne exact cum a fost salvată. Propunerile și previzualizările de articulare în așteptare, create înainte de migrare, trebuie regenerate. Etichetele vechi din CSV-uri și din fișierele cazului se citesc prin aliasuri, iar exportul scrie doar denumirile noi.

**Necesită revizuire anatomică.** Cele 32 de vârfuri noi sunt candidați, nu corespondențe validate. Verifică în special: Basion și Opisthion (nu au un punct natural pe piele; candidații sunt pe ceafă, la 7,6 mm unul de altul); Auriculare (pielea de deasupra meatului este acoperită de pavilion; candidatul e pe linia pretragală, la aproximativ 16 mm anterior); Porion (este pe suprafața conchei); perechile apropiate (Frontomalare orbitale / anterior la aproximativ 3,5 mm, Zygoorbitale – Orbitale la 2,9 mm, Subspinale – Midphiltrum la 2,0 mm, Incision – Infradentale la 6,4 mm); Ectoconchion și Dacryon (stau pe colțurile ochiului, nu pe marginea osoasă); Prosthion și Infradentale (sunt în grupurile protejate ale buzelor); înclinarea șablonului GNM de −8,2° față de orizontala Frankfurt.

Tabelul din PDF este referința „normal, female”, provenită din date Southwestern Native American, utilizată în cazul studiat. Nu este un tabel universal sau un set de măsurători al populației din România. Verifică aplicabilitatea și direcția de măsurare. Nu confunda Orbitale (fost Suborbitale) cu foramenul infraorbital, LateralOrbit cu colțul ochiului sau Menton cu Gnathion.

PDF-ul nu conține corespondențe GNM. Candidații trebuie inspectați pe model și pot fi corectați prin **Pick GNM Vertex**. Candidatul implicit Pogonion a fost corectat: 12284 aparține buzei inferioare în GNM; noul candidat pentru bărbie este 12261. Selecțiile manuale și indicii expliciți din CSV v3 sunt respectați. Revizuiește cazurile vechi.

## Lucrul pe caz

Importă craniul alegând unitățile sursei și verifică o dimensiune cunoscută. Scena folosește 1 coordonată Blender = 1 mm, cu scala metrică 0,001. Plasează reperele pe os, verifică țintele cutanate, direcțiile și grosimile. La Midphiltrum, definiția din articol este de țesut moale: proiecția pe os necesită o alegere explicită a specialistului.

Pentru fiecare reper, completează **Bone provenance** (observat, reparat digital sau inferat), notele și sursa țesutului. Bifează **Skin correspondence reviewed** după revizie. **Include in fit** poate fi dezactivat pentru repere păstrate numai în documentație; acestea nu intră în alinierea și fitul numeric. Greutatea controlează influența relativă, fără a reprezenta o probabilitate.

Înregistrează modificarea craniană și reparațiile în câmpurile cazului. Modelul GNM general poate să nu reprezinte o boltă craniană modificată intenționat. Păstrează scanarea originală și evaluează separat constrângerile de pe boltă.

Selectează directorul cazului, apoi **Run Offline Fit and Import**. Sunt necesari cel puțin patru markeri plasați și incluși; acest minim numeric nu garantează suficiența anatomică. Fiecare rulare creează un subdirector cu `run.log`, mesh-uri și raport JSON. Calculul poate fi anulat.

```bash
python gnm_reconstruct.py --input markeri.csv --npz models/gnm_head.npz --output outputs/caz01/fata.obj --strict
```

`--strict` verifică trasabilitatea și respinge corespondențele incluse marcate explicit ca nerevizuite. Nu certifică științific valorile introduse.

Fitul offline aplică aceeași regulă pentru valorile vechi. Un rând plasat cu sursă automată (`legacy-unvalidated` sau sursa Table 2) ori fără sursă, cu adâncime peste 0, intră în fit numai dacă metadatele `confirmed_legacy_depths` îl listează sau dacă dai opțiunea `--accept-legacy-depths`. Altfel este omis cu motivul `unconfirmed legacy depth`, care apare în raportul rulării. Dacă rămân prea puțini markeri, rularea se oprește cu o eroare care numește opțiunea. `--strict` respinge aceste rânduri, inclusiv sursa Table 2. Exporturile din add-on listează singure adâncimile introduse care au nevoie de confirmare, deci nu cer opțiunea. Un rând fără sursă și cu exact 0,0 mm este locul rezervat pe care îl scriau versiunile vechi: este omis cu motivul `depth not entered (0.0 mm placeholder)`, cu aceleași excepții. Un rând fără nicio adâncime intră în fit ca înainte. Analizele `cranio.evaluation`, `cranio.uncertainty` și `cranio.linear_uncertainty` aplică aceeași regulă și acceptă aceeași opțiune.

## Rezultate și limite

- `fata_statistical.obj`: rezultatul modelului statistic.
- `fata.obj`: rezultatul final; identic implicit cu cel statistic.
- `fata_heatmap.ply`: amplitudinea corecției locale, nu incertitudinea sau eroarea față de fața reală.
- `fata_statistici.txt`: diagnostice pentru specialist.
- `fata_report.json`: parametri, versiuni, amprente, proveniență, repere excluse și reziduuri. Cheia `jaw_open_pairs` numește perechile care dau mandibula deschisă, iar `skin_in_bone` numără vertecșii de piele din os.

RMSE mic arată potrivirea la țintele introduse. Numărul mai mare de markeri nu demonstrează automat acuratețe mai bună. Verificarea interactivă pe stația de lucru și validarea pe cazuri independente rămân necesare. [Protocolul bazat pe PDF](PDF_PROTOCOL.md) delimitează implementarea de metodele anatomice și artistice care nu au fost automatizate.

## Cranii fragmentare și duplicate

Nu mai există alegerea unei jumătăți globale de păstrat. Pentru craniu drept + os nazal + mandibulă stângă, creează trei regiuni prin **Add Active Fragment**: craniu drept cu **Mirror selected region**, os nazal cu **Keep preserved**, mandibulă stângă cu **Mirror selected region**. Poți folosi obiecte separate sau grupuri de vertecși în același mesh. Înregistrează toate fragmentele păstrate.

Mandibula nearticulată necesită propriul obiect-plan; numai după verificarea articulației poți bifa **Mandible articulated with cranium**. Planul unui obiect este planul său local XY. Completările se generează separat; originalele nu sunt tăiate, ascunse sau sudate. Verifică îmbinările și repoziționează/reverifică markerii după modificarea fragmentelor. Detaliile și limitele filtrului de suprapuneri sunt în [FRAGMENT_RESTORATION](FRAGMENT_RESTORATION.md).

**Audit Landmark Duplicates** verifică selecțiile manuale și țintele coincidente. Catalogul are 80 de etichete și 80 de vertecși unici; Nasospinale și Acanthion au candidații cutanați la 1,5 mm distanță și necesită verificarea definițiilor pe os.

În versiunile anterioare lambda se alegea după numărul de repere (`lambda_bază × 48 / N`) sau prin LOO. Din 5.3.0a1 nu mai există nici lambda adaptiv, nici LOO: priorul identității are un singur multiplicator fix, 1 (`--prior-strength`), iar greutatea fiecărui reper vine din σ declarat. Se numără în continuare doar reperele plasate, mapate, distincte și incluse. Vezi [CHANGELOG, secțiunea 5.3.0a1](../CHANGELOG.md).

## Orientarea perpendiculară a markerilor

Folosește **Stabilized local normal**, cu raza inițială de 3 mm. Pentru markerii existenți: selectează markerul → **Preview Normal** → verifică săgeata și avertismentele → **Reorient Selected**. Punctul osos și grosimea tisulară se păstrează. Reexportă CSV-ul înainte de fit offline. Vezi [metoda, limitele și pașii detaliați](MARKER_NORMALS.md).

## Creșterea/scăderea procentuală a grosimilor (18.1.0)

În lista principală, bifează caseta din stânga pentru unul sau mai mulți markeri.
Această selecție este separată de **Include in fit**. Sub listă, în **Manual
tissue-depth adjustment**, poți folosi **Select All / Clear Selection**.
Introdu procentul în **Change (%)**, alege **Increase** (crește) sau **Decrease**
(scade), apoi apasă **Apply to Selected Depths**.

Se modifică direct valorile curente în mm din lista inițială. Exemplu: 10 mm
crescut cu 20% devine 12 mm. Apăsările repetate se cumulează; pentru revenire
folosește Undo, deoarece 12 mm scăzut cu 20% înseamnă 9,6 mm. Scăderea peste
100% este respinsă. 0% nu modifică nimic; 100% scădere produce zero, fără a
recomanda această grosime anatomic. Procentul poate fi aplicat și înainte de
plasare sau unor markeri excluși din fit, fără a-i include automat.

Punctul osos și direcția rămân fixe; ținta și tija își schimbă lungimea. Cu Live
activ, se cere un refit după întregul grup; cu Live oprit, reia fitul explicit.
Măsurătorile osoase rămân neschimbate. Distanțele cutanate derivate din țintele
modificate se pot schimba. Istoricul procentelor, valorilor și surselor se
salvează în `.blend` și la export CSV. Pentru offline, exportă din nou CSV-ul;
solverul nu aplică un al doilea procent.

Este un scenariu manual pentru explorarea grosimilor, nu o conversie validată
din indicele de masă corporală în țesut. [Detalii și limite](MARKER_DEPTH_ADJUSTMENT.md).
