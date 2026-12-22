# Ghid de lucru în cei opt pași ai add-onului GNM

**Fluxul cu opt pași.** Până la pasul 5 lucrezi doar pe os, fără modelul GNM; modelul și corespondențele vin la pasul 6. Un caz salvat cu un add-on dinaintea acestui flux e refuzat la deschidere (**Caz nou** pornește unul nou).

**Versiunea 21.1.0.** Există un singur set de 80 de markeri, fără adâncimi predefinite; scenele salvate înainte de catalogul unic se migrau la deschidere, iar valorile puse automat de versiunile anterioare rămân „vechi, neconfirmate” până le confirmi (detalii în [GHID_RO](GHID_RO.md) și [MARKERS](MARKERS.md)).

**Versiunea 21.0.10.** Într-o scenă deja începută, deschide pasul 4 (Markeri) și alege **Adaugă markerii corespondenți lipsă**. Operația completează pozițiile disponibile din punctele osoase plasate anterior și păstrează pozițiile independente existente. Poți reveni la oricare dintre pași pentru a corecta un câmp sau o plasare. [Istoricul versiunii](ISTORIC_IMPLEMENTARE_V21.md)

| Pas | Ce faci | Ce verifici înainte să continui |
|---|---|---|
| **1. Caz** | Introdu identificatorul cazului, protocolul, operatorul, modalitatea de scanare, postura, intervalele declarate pentru sex și vârstă și identificarea donorului. | Câmpurile obligatorii și hashul donorului sunt completate. |
| **2. Craniu** | Înregistrează craniul și fragmentele, stabilește sistemul de coordonate, verifică o lungime cunoscută (alege capetele A și B cu pipeta, direct pe vârfurile craniului) și lateralitatea. Aici găsești restaurarea fragmentelor, sistemul de referință și articulația mandibulei. | Scena folosește Metric cu scala 0,001. Verifică lungimea în toleranța cazului și sursele osoase. |
| **3. Craniometrie** | Plasează punctele osoase din Table 3, măsurătorile, trăsăturile craniene și ochii. | Verifică punctele și capetele fiecărei distanțe activate; o distanță are nevoie de σ. |
| **4. Markeri** | Apasă **Adaugă markerii lipsă** pentru markerii din catalog care nu sunt încă în caz (cei copiați din craniometrie rămân, fără dubluri). Consultă **Puncte plasate în Craniometrie**. Plasează reperele osoase rămase, revizuiește normala și stabilește tipul și modul de constrângere. În **Valori pentru acest reper** introdu adâncimea (nu există adâncimi predefinite; o valoare veche, neconfirmată, se confirmă cu **Confirmă** sau **Confirmă toate valorile vechi**), direcția, σ normal, σ tangențial, sursa și nota; lângă câmpurile σ ai explicația cum le alegi. Poți edita tabelul prin CSV sau copia valorile la perechea bilaterală. | Lista și culorile din viewport semnalează reperele lipsă, sursele modificate și datele de completat. Un marker plasat fără adâncime este doar informativ; doar markerii folosiți (plasați, cu adâncime, incluși) intră în fit. Verifică unitățile în mm și cele două valori σ pozitive. |
| **5. Verificări markeri** | Verifică poziția țintelor, perechile, excluderile și eventualele constrângeri unilaterale. Aici sunt și instrumentele de comparație dentară. Nu e nevoie de modelul GNM. | Motivează excluderile. Fitul cere cel puțin patru constrângeri plasate și cel puțin trei ținte complete necoliniare pentru poziția globală. |
| **6. Cap GNM și fit** | Încarcă GNM și examinează în atlas corespondențele dintre repere și vârfurile donorului. Pornește live-ul sau previzualizarea manuală, setează skin follows skull și rulează diagnosticul. Examinează reziduul și influența fiecărui marker, lungimile obținute, pliurile, contactele și distanța piele–os; folosește diagnoza markerilor pentru cei semnalați. | Verifică topologia și vârful fiecărui reper; o schimbare a vârfului sau a donorului cere reconfirmarea corespondenței. Diagnosticul, Finalize și exportul cer toate corespondențele revizuite. Rezolvă blocajele și documentează constatările care admit asumare. |
| **7. Informații anatomice** (opțional) | Construcțiile pentru nas și ochi, regulile anatomice și prezentarea după fit. | Nu blochează. |
| **8. Export** | Alege dosarul de ieșire. Poți salva raportul TXT, trei imagini PNG, CSV-ul markerilor și pachetul revizuit cu mesh, hartă de deplasare, raport și hashuri. Poți înregistra a doua revizuire. | Verifică dosarul și fișierul de destinație. Exportul pachetului revizuit verifică starea cazului. Pe Windows, un fișier deschis în alt program poate împiedica înlocuirea sa. |

## Folosirea unei măsurători fără markeri tisulari

1. La pasul 3 (Craniometrie), plasează și confirmă două puncte pe osul observat. Poți folosi puncte din catalog sau puncte denumite pentru caz.
2. Selectează măsurătoarea și adaug-o în **Constrângeri de distanță fără markeri de țesut**. Verifică punctele A și B. Pentru fiecare capăt alege vârful corespunzător pe donor. Selectarea prin clic devine disponibilă după încărcarea donorului la pasul 6.
3. Introdu corecția os–piele și toleranța. Ținta pe donor este lungimea osoasă măsurată plus corecția semnată. De exemplu, la o măsurătoare de 84 mm, o corecție de +3 mm cere o lungime de 87 mm între cele două vârfuri. Aceasta este o alegere explicită pentru caz. Pe o distanță dreapta–stânga, o corecție de 0 sau negativă e semnalată: pielea ar fi trasă la lungimea osului sau sub ea, fără loc pentru țesut.
4. Lasă bifată distanța. Orice distanță activă intră în fit cu σ ei, după ce ai introdus-o; nu mai există un comutator separat sau o pondere globală. La pasul 6, raportul fitului arată lungimea cerută, lungimea obținută și abaterea.

Pragul **strict sub 1 mm** se aplică atunci când o pereche de markeri tisulari folosește punctele craniometrice ca ancore pe aceeași sursă osoasă actuală. O distanță independentă între două vârfuri GNM folosește propriile capete osoase confirmate. [Protocol și condiții de folosire](CRANIOMETRY.md)

## Interpretarea capătului markerului

**Normala** este perpendiculara locală pe suprafața osului. **Planul tangent** conține direcțiile de-a lungul suprafeței în acel punct. Cele două valori σ exprimă toleranțele introduse pentru aceste componente. Tipul I descrie o joncțiune anatomică, tipul II un reper definit prin forma locală, iar tipul III o poziție definită relativ la alte repere sau la un extrem.

Numai într-un caz semnat cu metoda veche (donor) apare opțiunea **Adu pielea la capetele markerilor**, activă implicit. Cu **Full 3D**, vârful asociat ajunge la ținta de la capătul markerului. Cu **Normal only**, se impune componenta pe normală. Cu **Minimum along normal**, pielea poate trece dincolo de limita minimă. Dacă protecția unei regiuni intră în conflict cu ținta, pasul 6 (Cap GNM și fit) identifică reperul. [Normalele markerilor](MARKER_NORMALS.md) · [Direcții pentru valorile tisulare](TISSUE_DIRECTIONS.md)

## Salvare și reproducere

În pasul 8 (Export), destinația implicită este `GNM Exports` din profilul utilizatorului. Raportul de sesiune poate fi salvat ca TXT inclusiv dintr-o scenă nesalvată. Cele trei imagini standard sunt frontală, trei sferturi și profil. Pentru reluarea fitului, păstrează CSV-ul v3, donorul corespunzător și fișierele cazului. Raportul de sesiune și pachetul de export revizuit sunt livrabile distincte. [Instalare](INSTALL.md) · [Validare și reproducere](VALIDATION.md)
