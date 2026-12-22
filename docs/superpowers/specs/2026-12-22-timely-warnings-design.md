# Avertismente la timp: mandibula deschisă, rezultatul offline, distanțele craniometrice

**Data:** 22.12.2026 · **Stare:** aprobat de autor la 22.12.2026, cu o modificare cerută de el: vârsta trecută la pasul 1 intră în fit (4.5). Așteaptă recitirea lui completările făcute după aprobare, marcate [propunere]: rândul de distanță incomplet și limitarea la perechile dreapta–stânga (4.4), prioritatea fișierului de vârstă și regulile pentru `--case-metadata` (4.5) · **Bază:** `main` @ `8462434` (5.3.1 / add-on 23.0.1). **Surse:** analiza din 22.12.2026 pe un caz real al autorului, refăcută pe copii.

Marcaje: **[autor]** = cerut de autor; **[propunere]** = alegere făcută în acest design, de corectat la recitire; **[recenzie]** = schimbat după recenzia independentă a codului, tot la 22.12.2026.

## 1. Intenție

Autorul a cerut îmbunătățiri numai dacă sunt relevante pentru scopul aplicației, din perspectiva utilizatorului final **[autor]**. Analiza a arătat că solverul nu trebuie schimbat. Problema e că aplicația știe despre erori mari de intrare, dar nu le spune la timp sau le explică greșit.

| Ce s-a întâmplat în cazul real | Efect măsurat pe față | Ce a văzut utilizatorul în Blender |
|---|---|---|
| Mandibula e deschisă în mesh, cu bifa „Mandible articulated with cranium” pusă | partea de jos a feței: mediană 3,0 mm la o închidere simulată de 4°, 6,2 mm la 8,2° | nimic înainte de fit; după fit, „11 report warnings” |
| Patru distanțe cu ținta egală cu lungimea osului | lățimi mai mici cu 1,4 mm (zy), 1,8 mm (ft), 1,9 mm (fmt), 2,2 mm (d) | nimic |
| Vârsta „30” completată la pasul 1 | 0,07 mm la cornee (neglijabil) | „age not declared”, ochii scoși din fit |

**Limitele dovezilor.** E un singur craniu. Închiderea mandibulei a fost simulată prin rotirea markerilor în jurul axei porion–porion; 8,2° e unghiul stabilit anterior pe acest caz, nu un adevăr de referință. Interfața nu a fost testată interactiv.

## 2. Obiective, non-obiective, anti-obiective

**Obiective**
1. Mandibula care pare deschisă e semnalată la pasul 5, înainte de fit, cu cauza corectă.
2. După fitul offline, panoul arată criteriile picate, markerii vinovați și avertismentele, fără deschiderea fișierelor.
3. Cu oasele incluse, raportul offline spune câte vârfuri de piele sunt în os.
4. O distanță nouă nu mai pornește într-un mod refuzat de solver, iar o țintă egală cu osul e semnalată.
5. Vârsta trecută la pasul 1 e folosită de regula ochilor **[autor]**; README trimite la pașii corecți.

**Non-obiective**
- Modificări în solver, în praguri C1–C6 sau în catalogul de markeri.
- Îmbătrânirea feței sau alegerea tabelului de țesut după vârstă. GNM nu are parametru de vârstă.
- Separarea sau articularea automată a mandibulei.
- Detectarea etichetelor stânga/dreapta complet inversate (decizie deschisă a autorului).
- Avertismente pentru σ foarte mici. Efectul măsurat pe față a fost de aproximativ 0,3 mm.

**Anti-obiective**
- **Fața se schimbă.** Din același CSV, fața rămâne identică bit cu bit. Singura excepție, cerută de autor, sunt scenele de la 4.5, unde vârsta de la pasul 1 aduce ochii în fit.
- **Un caz semnat devine „modificat”.** Amprenta cazului (`input_digest`) nu se schimbă pentru niciun caz existent, cu aceeași excepție.
- **Blocaje noi.** Tot ce se adaugă e avertisment. Singura problemă blocantă afișată în plus, rândul de distanță incomplet (4.4), oprește fitul și azi, dar fără niciun mesaj în panou.
- **Alarme false dese.** Un avertisment ignorat din obișnuință e mai rău decât lipsa lui.

## 3. Abordări

| | Ce presupune | Avantaj | Cost |
|---|---|---|---|
| **A. Avertismente în pașii existenți (recomandată)** | Reguli pure, folosite și de CLI, și de Blender; afișare în panourile de azi | Mesajul apare unde se poate corecta; fața și amprentele rămân neschimbate | Un tabel mic de distanțe înghețate, verificat prin test |
| B. Un panou nou „Starea cazului” | Toate avertismentele într-un singur loc | Vedere de ansamblu | Încă un panou într-o interfață deja densă; dublează lista de probleme din fiecare pas |
| C. Oprirea fitului offline până trec toți pașii | Fitul offline cere aceleași condiții ca exportul | Nicio rulare pe date greșite | Blochează explorarea; nu ajută la mandibulă, care nu e verificată nicăieri în pași |

Varianta A a fost confirmată prin aprobarea acestui document **[autor]**.

## 4. Design

### 4.1 Mandibula pare deschisă (pasul 5)

**Regula.** Se folosesc cele patru perechi craniu–mandibulă din `CONSISTENCY_PAIRS`: Prosthion–Pogonion, Nasion–Pogonion, Nasion–Menton, Prosthion–Infradentale.
- Pentru fiecare pereche din `CONSISTENCY_PAIRS` cu ambii markeri folosiți se calculează raportul dintre distanța țintelor de piele și distanța de referință GNM. Rapoartele se împart la mediana lor, ca în verificarea de azi.
- Avertismentul apare când **cel puțin două** dintre cele patru perechi sunt **mai lungi** cu peste 20%.
- Sunt necesare cel puțin patru perechi care nu leagă craniul de mandibulă; altfel regula nu se evaluează.
- Perechile scurtate nu contează: ele nu indică o mandibulă deschisă.
- „Folosit” înseamnă aici marker care intră în fit: plasat, inclus, cu adâncime și cu σ. CLI-ul sare markerii fără σ, deci altfel cele două verdicte ar putea diferi.

**De ce două perechi.** Am simulat 3000 de fețe GNM cu gura închisă, la pragul de 20%:

| Eroare de plasare pe axă | O pereche suspectă | Cel puțin două |
|---|---|---|
| 0 mm | aprox. 14% | sub 1% |
| 2 mm | aprox. 30% | 3–4% |
| 3 mm | aprox. 40% | aprox. 7% |

Cifrele sunt optimiste: simularea nu conține diferența sistematică dintre țintele obținute din os și vârfurile GNM. Pe acest craniu, Prosthion–Infradentale rămâne cu 81% peste referință și după închiderea de 8,2°, deci regula depinde aici de celelalte trei perechi. În simulare, cel puțin una dintre ele trece pragul în sub 1%, 5%, respectiv 9% din cazuri. Rata reală trebuie urmărită pe cazuri noi.

Pe cazul real regula avertizează în starea actuală și după o închidere de 4°, dar nu și la 8,2°. Un al doilea set de markeri pe același craniu e și el semnalat. O deschidere mică poate trece neobservată, iar documentația o va spune.

**Fără modelul GNM.** Pașii 1–5 funcționează doar pe os și valori introduse. Distanțele de referință se îngheață deci în cod, pentru vârfurile din catalog, după modelul `GNM_NEAR_PAIRS`. Un test le recalculează din modelul oficial. CLI-ul și Blender folosesc aceeași funcție și același tabel, deci dau același verdict.

**Mereu vârfurile din catalog**, chiar dacă operatorul a ales alt vârf GNM pentru un marker: pasul 5 vine înaintea corespondențelor. Tabelul de perechi din raport folosește însă vârfurile cazului. Pe cazul real, Infradentale are alt vârf decât cel din catalog, iar aceeași pereche iese +87% în tabel și +169% cu catalogul. De aceea avertismentul numește perechile, fără procente.

**Mesajul la pasul 5** (avertisment, o singură dată, nu pe fiecare marker):

> Mandibula pare deschisă: distanțele de mai jos, dintre craniu și mandibulă, sunt mult mai mari decât pe referința GNM. Verifică articulația mandibulei la pasul Craniu. Dacă mandibula e lipită de craniu în mesh, separ-o întâi. Dacă ocluzia e corectă, verifică plasarea acestor markeri.
>
> Prosthion–Pogonion · Prosthion–Infradentale

- Perechile stau pe un rând separat, ca mesajul să se poată traduce.
- Lângă mesaj e un buton către pasul 2 (Craniu).
- Avertismentul apare indiferent de bifa „Mandible articulated with cranium”. Bifa nu se schimbă automat.

**În CLI și în raport.** Tabelul de perechi rămâne neschimbat. Când regula se aplică:
- raportul primește un singur avertisment cu textul de mai sus;
- markerii suspecți **numai** prin perechi craniu–mandibulă alungite nu mai primesc mesajul „suspected of misplacement”, care sugera excluderea lor;
- markerii suspecți și prin alte perechi, sau printr-o pereche scurtată, îl păstrează: mandibula deschisă nu explică așa ceva.

### 4.2 Rezultatul fitului offline, în panou (pasul 6)

La importul rezultatului, Blender păstrează în scenă un rezumat scurt al `face_report.json`. Desenarea panoului nu citește fișiere. Sub starea de azi apar, în ordine:

```
Fit offline <dosarul rulării>
Mandibula pare deschisă                [Pasul 2]
C1  Semnalat     C3  Semnalat     C4  Semnalat
C5  Trece        C6  Trece
  C1 global fit 1.30 exceeds 1; ...
Rhinion · Repoziționează sau exclude   [→]
Vârfuri de piele în os: 1
▸ Alte avertismente (6)
```

- Criteriile folosesc afișarea existentă de la diagnostic (`acceptance()` din `workflow_ui.py`).
- Fiecare marker din `blocking_markers` are buton către pasul 5. La fel cei care trec de limită abia pe fața corectată de „pielea urmărește craniul”; propoziția care explică asta rămâne la „Alte avertismente” **[recenzie]**. Un ochi peste limită nu e marker, deci butonul lui duce la pasul 3, unde stau punctele orbitale și σ-urile ochilor.
- „Alte avertismente” e o secțiune închisă implicit; mesajele deja afișate mai sus nu se repetă.
- Dacă intrările s-au schimbat de la lansare, apare „Rezultat anterior · date modificate”, ca la diagnostic. Fitul offline are propria amprentă, luată la lansare:
  - cazul, craniul, markerii și setările din `input_digest`, plus priorul ales și ponderea lui, puterea priorului, subspațiul de identitate, „Include registered bones offline”, rafinarea profilului și setările „pielea urmărește craniul”;
  - starea de verificare a modelului GNM nu intră în ea: încărcarea modelului după rulare nu schimbă rezultatul;
  - se ia după exportul markerilor, care citește fișierul de vârstă; altfel un rezultat proaspăt ar apărea ca vechi;
  - se compară numai cu sursele plasărilor verificate; cât timp starea e „Checking placement source”, panoul nu afirmă nici că rezultatul e actual, nici că e vechi;
  - dacă nu se poate calcula, fitul pornește oricum, iar panoul nu afirmă nimic despre actualitate.
- O rulare nouă pornită șterge rezumatul vechi, iar una eșuată sau anulată nu lasă altul. O lansare refuzată înainte de pornire îl păstrează. Un rezultat importat cu o versiune anterioară nu are rezumat și arată doar starea de azi.
- Raportul comparației de prior își păstrează afișarea actuală.

### 4.3 Piele în os, în fitul offline

„Include registered bones offline” promite o verificare piele–os, dar raportul scrie „not assessed”, fiindcă fitul rulează cu verificarea geometrică de bază.

**Nu activăm verificarea completă.** Pe cazul real ea raportează 2352 din 5000 de puncte cu distanță negativă, iar propriul ei text spune că nu certifică pielea în os. Afișată în panou, ar părea o eroare gravă.

**Folosim C2**, măsura din „pielea urmărește craniul” (`c2_count`): vârfurile de piele aflate la cel mult 30 mm de os și la peste 0,05 mm în el. Pe cazul real C2 = 1.
- Când CLI-ul primește `--skull` (care cere deja `--skull-normals-reviewed`), raportul adaugă numărul C2 al feței finale. Costă aproximativ 4 secunde pe acest craniu.
- Când „pielea urmărește craniul” e pornită, se folosește valoarea C2 deja calculată, fără recalcul.
- Semnul distanței depinde de orientarea suprafeței, deci C2 respectă `--skull-flip-normals`.
- Fără oase scrie „neevaluat”, cu motivul. La fel când osul nu poate fi citit pentru C2, de exemplu un OBJ cu fețe de patru laturi. **C2 nu oprește niciodată o rulare.**
- Numărul e informativ: nu schimbă starea QC și nu blochează.
- Starea din panou scrie „piele în os: 1” sau „piele în os: neevaluat” în locul textului „bone clearance not assessed”.

### 4.4 Distanțele craniometrice (pasul 3)

**Modul implicit.** Un rând nou pornește pe „Distance between reviewed skin targets”, pe care solverul îl refuză cu eroare fatală.
- Valoarea implicită a proprietății **nu** se schimbă: modul celor 14 rânduri, inclusiv al celor nefolosite, intră în amprenta cazului, deci cazurile semnate ar apărea modificate.
- În schimb, când utilizatorul bifează „Use skin-distance control” pe un rând al cărui mod nu a fost ales niciodată (`not is_property_set('target_mode')`), acesta trece pe „Documented skin-distance prediction”. Ținta rămâne 0 și trebuie introdusă.
- La debifare, un mod ales de bifă revine la starea nealeasă **[recenzie]**. Altfel, un rând bifat doar ca să fie privit ar schimba amprenta unui caz semnat. Un mod ales de utilizator rămâne.
- Modul vechi rămâne în listă pentru scenele existente, cu mențiunea „refuzat de fit”. Un rând activ cu acest mod arată imediat eroarea sub câmp.

**Rând bifat, dar incomplet [propunere].** Găsit la pregătirea planului și verificat în Blender 5.0, în fundal. În 5.3.1, din clipa în care un rând nou e bifat și până primește markerii și metoda, panoul principal și panoul pasului dau eroare la desenare, deci rămân goale. Cu predicția aleasă din start, ținta 0 ar prelungi situația. De aceea:
- panourile se desenează mai departe, iar pasul 3 arată problema, cu motivul exact;
- previzualizarea, diagnosticul, fitul și exportul refuză rândul incomplet, ca azi.

**Ținta care nu lasă loc țesutului.** Pentru un rând activ cu predicție, dacă ținta e mai scurtă decât osul măsurat sau mai lungă cu cel mult 0,5 mm, pasul 3 avertizează:

> Distanța de piele prezisă nu lasă loc țesutului moale: pielea ar fi trasă la lățimea osului sau în interiorul lui. Scrie predicția pentru piele sau oprește distanța
> zy-zy · 120.00 = 120.00 mm

- Rândul al doilea compară pielea cu osul. Prima variantă a regulii semnala numai egalitatea, deci o țintă greșită și mai mică făcea avertismentul să dispară **[recenzie]**.
- La `ec-ec` rămâne semnalată numai egalitatea: reperul GNM pentru Ectoconchion e colțul extern al ochiului, aflat în interiorul marginii orbitale, deci pielea poate fi corect mai scurtă decât osul **[recenzie]**.
- Același avertisment apare și în raportul CLI.
- Distanțele „fără markeri de țesut” dintre două puncte pereche, cu corecția 0 sau negativă, primesc un avertisment similar, despre corecția os–piele.
- Avertismentul privește numai perechile dreapta–stânga **[propunere]**: acolo țesutul se adaugă la ambele capete. La o înălțime ca nasion–nasospinale el stă aproape perpendicular pe distanță, deci o lungime egală cu osul poate fi corectă. g-op, n-b, b-l și n-ns nu sunt verificate.
- Pragul de 0,5 mm e **[propunere]**: acoperă valorile rotunjite și rămâne mult sub grosimea țesutului la aceste repere.

### 4.5 Vârsta de la pasul 1

Vârsta scrisă în câmpul „Declared age interval” intră în fit **[autor]**. Azi câmpul e doar text, iar regula ochilor citește numai fișierul „Age assessment JSON”.

**Ce face vârsta.** Deschide sau închide regula ochilor (Guyomarc'h 2012), valabilă numai la adulți: limita de jos trebuie să fie de cel puțin 18 ani. Contează doar cu „Eyes in the fit” bifat. Nu îmbătrânește fața și nu schimbă nicio țintă sau σ. Pe cazul real, ochii mută corneea cu 0,07 mm, iar vârsta de la pasul 1 dă exact fața dată de fișierul de vârstă.

**Ce se citește [propunere].** Un număr de ani sau un interval, cu unitate opțională: „30”, „30-35”, „30–35 ani”, „30 de ani” **[recenzie]**, „30 years”. Alt text („adult”, „>50”, „35-30”, „30 35”) și valorile peste 120 nu se citesc și nu se ghicesc.

**Care vârstă se folosește [propunere].** Fișierul are metodă și sursă documentate, deci are prioritate când e ales:

| Fișier de vârstă ales | Textul de la pasul 1 | Ochii folosesc | Avertisment la pasul 3 |
|---|---|---|---|
| nu | ani lizibili | vârsta de la pasul 1 | – |
| nu | fără ani lizibili | nimic, rămân afară | scrie anii la pasul 1 (cu buton) |
| da, citit, cu interval | oricare | fișierul | numai dacă cele două intervale nu au niciun an comun |
| da, necitit sau fără interval | oricare | nimic, rămân afară | rulează diagnosticul, care citește fișierul, sau golește câmpul lui |

Starea cazului nu reține dacă e ales un fișier, iar o cheie nouă i-ar schimba amprenta. Când lipsesc și anii de la pasul 1, și cei din fișier, apare deci mesajul de pe rândul doi, care pomenește și fișierul.

**Unde ajunge.** În previzualizarea live și în cea manuală, în diagnostic, în Finalize, în CSV-ul exportat și, prin el, în CLI. Editarea câmpului cere un fit live nou. În CSV vârsta se scrie numai când ochii sunt în fit și nu e ales un fișier; e marcată nerevizuită, cu pasul 1 ca metodă. Rapoartele acestor cazuri primesc cele două avertismente existente despre vârstă (estimare nerevizuită; îmbătrânirea țesuturilor nu e modelată).

**`--case-metadata` în CLI [propunere].** Azi, două vârste diferite opresc rularea; verificat pe cazul real, la fel se întâmplă cu vârsta de la pasul 1 lângă fișierul de vârstă al cazului. Regula nouă:
- vârsta documentată din fișier înlocuiește vârsta de la pasul 1, iar raportul numește ambele intervale;
- un fișier fără interval de vârstă nu o înlocuiește;
- la un pachet ghidat, deja revizuit cu ochii în fit, un interval diferit oprește rularea în continuare, cu explicația ce e de făcut. Altfel ochii ar putea ieși din fit fără știrea revizuirii;
- două vârste documentate diferite rămân un conflict, ca azi.

Când un ochi rămâne afară pentru „age not declared”, avertismentul din CLI spune ce e de făcut, după starea cazului **[recenzie]**:
- CSV nerevizuit: anii la pasul 1 sau `--case-metadata`;
- pachet ghidat, revizuit fără vârstă: anii la pasul 1, în Blender, apoi diagnostic și export; cu `--case-metadata`, ochii ar intra într-o față pe care n-a revizuit-o nimeni;
- fișier de vârstă fără interval: completarea fișierului sau golirea câmpului lui; anii de la pasul 1 nu contează cât timp fișierul e ales, iar alt fișier ar fi un conflict.

**Auditul tabelelor de țesut rămâne pe fișier [propunere].** O vârstă nerevizuită nu se compară cu tabelul, deci textul de la pasul 1 ar adăuga doar două avertismente la fiecare Apply.

**Consecința.** Fața și amprenta se schimbă numai pentru scenele cu „Eyes in the fit” bifat, cu ani lizibili la pasul 1 și fără fișier de vârstă ales. Acolo diagnosticul trebuie rulat din nou. CSV-urile și pachetele deja exportate dau aceeași față ca înainte.

### 4.6 Numerele pașilor în documentație

Greutățile GNM sunt la pasul 6, craniometria și distanțele la pasul 3, sistemul de referință și articulația la pasul 2. `README.md`, `docs/CRANIOMETRY.md`, `docs/MARKERS.md` și `docs/EXTENDED_BONE_REFERENCES.md` folosesc încă numerotarea veche. `docs/CRANIOMETRY.md` și `docs/FLUX_V21_RO.md` descriu și opțiunea retrasă „Folosește în fitul statistic”.

## 5. Unde se modifică

| Zonă | Fișiere |
|---|---|
| Regula mandibulei, tabelul înghețat | `cranio/checks.py`, `cranio/workflow.py`, `cranio/pipeline.py`, `cranio/workflow_ui.py` |
| Vârsta de la pasul 1 | `cranio/age_context.py`, `cranio/tissue_context.py`, `cranio/blender_tissue.py`, `cranio/blender_workflow.py`, `cranio/blender_craniometry.py` (panoul ochilor), `cranio/workflow.py`, `cranio/pipeline.py`, `addon_v13.py` (exportul) |
| Rezumatul offline și panoul | `cranio/report.py`, `addon_v13.py` (lansarea și importul), `cranio/blender_workflow.py`, `cranio/workflow_ui.py` |
| C2 în raport | `cranio/pipeline.py`, `cranio/report.py`, `cranio/skull_follow/projection.py` (doar folosit) |
| Distanțe | `cranio/craniometry.py`, `cranio/blender_craniometry.py`, `cranio/workflow.py`, `cranio/blender_workflow.py`, `cranio/workflow_ui.py`, `cranio/pipeline.py` |
| Teste existente de adaptat | `tools/blender_smoke.py:282` (verifică textul „bone clearance not assessed”) |
| Texte | `cranio/workflow_ro.py`, `README.md`, `docs/GHID_RO.md`, `docs/FLUX_V21_RO.md`, `docs/CRANIOMETRY.md`, `docs/MARKERS.md`, `docs/EXTENDED_BONE_REFERENCES.md`, `docs/MANDIBLE_ARTICULATION.md`, `docs/NOSE_EYE_CONSTRUCTIONS.md`, `docs/AGE_CONTEXT.md`, `CHANGELOG.md` |

Textele noi au variantă în engleză și în română. Versiune propusă: 5.4.0 / add-on 23.1.0.

## 6. Criterii de acceptare

1. **Fața neschimbată.** Suita `examples/regression` dă aceleași coordonate; din același CSV, `face.obj` pe cazul real e identic octet cu octet cu cel produs de 5.3.1 în același mediu.
2. **Amprente neschimbate.** O scenă salvată cu 5.3.1 are același `input_digest` în versiunea nouă, cu excepția scenelor de la 4.5; reluarea cazurilor semnate trece.
3. **Mandibula.**
   - Avertizează pe geometria cazului real și după închiderea de 4°.
   - Nu avertizează pe fața medie GNM, cu o singură pereche alungită, cu perechi scurtate sau când lipsesc markerii mandibulari.
   - Tabelul înghețat coincide cu modelul oficial.
   - CLI-ul și Blender dau același verdict, inclusiv când un marker are alt vârf GNM decât cel din catalog sau nu are σ.
4. **Raportul.** Pe cazul real, Prosthion, Pogonion și Infradentale nu mai apar ca „plasate greșit”. Nasion e suspect tot prin Nasion–Pogonion, deci nici el.
5. **Vârsta.**
   - Cu ochii în fit, „30” la pasul 1 și niciun fișier, previzualizarea live, diagnosticul și CLI-ul pe CSV-ul exportat pun ambii ochi în fit și dau aceeași față.
   - „12-15” îi lasă afară, cu motivul existent; editarea câmpului cere un fit live nou.
   - Fiecare rând din tabelul de la 4.5 și fiecare regulă pentru `--case-metadata` are un test.
   - Fără ochi în fit, CSV-ul și raportul nu primesc vârsta de la pasul 1.
6. **Panoul offline.** Verificarea din Blender importă un raport cu criterii picate și găsește criteriile, markerii, C2 și marcajul de intrări schimbate; schimbarea priorului după rulare îl activează. Un rezultat proaspăt nu apare ca vechi.
7. **C2.** Raportul dă C2 = 1 pe cazul real; aceeași valoare ca la „pielea urmărește craniul” când aceasta e pornită. Un craniu OBJ cu fețe de patru laturi nu oprește rularea.
8. **Distanțe.** Activarea unui rând nou alege predicția; un rând existent nu se schimbă la deschidere; la perechile dreapta–stânga ținta egală cu osul sau mai scurtă avertizează, iar cea cu 3 mm mai mare nu; bifarea urmată de debifare nu schimbă amprenta, nici cu ochii în fit; la nasion–nasospinale nu avertizează nici egalitatea. Cu un rând bifat și incomplet, panourile se desenează și pasul 3 spune ce lipsește, iar diagnosticul îl refuză.
9. **Fără blocaje noi.** Niciun avertisment nu oprește „Next step”, Finalize sau exportul.

Datele cazului real nu intră în repository. Testele folosesc coordonate sintetice cu aceleași rapoarte între perechi, iar criteriile pe cazul real se verifică local.

## 7. Livrare

Patru livrări, în această ordine, fiecare cu testele ei:
1. mandibula (4.1);
2. vârsta de la pasul 1 (4.5), separat, fiindcă e singura care poate schimba o față;
3. rezultatul offline și C2 (4.2, 4.3);
4. distanțele și numerele pașilor în documentație (4.4, 4.6).

## 8. Lăsat implementatorului

- Forma internă a rezumatului offline și numele funcțiilor.
- Cum primește un avertisment butonul către alt pas.
- Formularea exactă în engleză.
