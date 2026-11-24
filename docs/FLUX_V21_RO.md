# Ghid de lucru în cei opt pași ai add-onului GNM

**Versiunea 21.1.0.** Există un singur set de 80 de markeri, fără adâncimi predefinite; scenele vechi se migrează la deschidere, iar valorile puse automat de versiunile anterioare rămân „vechi, neconfirmate” până le confirmi (detalii în [GHID_RO](GHID_RO.md) și [MARKERS](MARKERS.md)).

**Versiunea 21.0.10.** Într-o scenă deja începută, deschide pasul 2 și alege **Adaugă markerii corespondenți lipsă**. Operația completează pozițiile disponibile din punctele osoase plasate anterior și păstrează pozițiile independente existente. Poți reveni la oricare dintre pași pentru a corecta un câmp sau o plasare. [Istoricul versiunii](ISTORIC_IMPLEMENTARE_V21.md)

| Pas | Ce faci | Ce verifici înainte să continui |
|---|---|---|
| **1. Caz și protocol** | Introdu identificatorul cazului, protocolul, operatorul, modalitatea de scanare, postura, intervalele declarate pentru sex și vârstă și identificarea donorului. | Câmpurile obligatorii și hashul donorului sunt completate. |
| **2. Craniu** | Înregistrează craniul și fragmentele, stabilește sistemul de coordonate, verifică o lungime cunoscută și lateralitatea. Aici găsești craniometria, restaurarea fragmentelor, sistemul de referință și articulația mandibulei. | Scena folosește Metric cu scala 0,001. Verifică lungimea în toleranța cazului, sursele osoase și capetele fiecărei distanțe activate. |
| **3. Donor și definiții** | Încarcă GNM, adaugă setul de 80 de definiții (un singur set; folosești doar markerii de care ai nevoie) și examinează în atlas corespondențele dintre repere și vârfurile donorului. | Verifică topologia și vârful fiecărui reper. O schimbare a vârfului sau a donorului cere reconfirmarea corespondenței. |
| **4. Markeri** | Consultă **Puncte plasate în pasul 2**. Plasează reperele osoase rămase, revizuiește normala și stabilește tipul și modul de constrângere. Poți deschide **Valori pentru acest reper** imediat după plasare. | Lista și culorile din viewport semnalează reperele lipsă, sursele modificate și datele de completat. Un marker plasat fără adâncime este doar informativ („de completat”); doar markerii folosiți (plasați, cu adâncime, incluși) intră în fit. Dacryon dreapta și stânga au corespondenți în markerii orbitali interni. |
| **5. Valori** | Pentru markerul selectat introdu adâncimea (nu există adâncimi predefinite; o valoare veche, neconfirmată, se confirmă cu **Confirmă** sau **Confirmă toate valorile vechi**), direcția, σ normal, σ tangențial, sursa și nota. Poți edita tabelul prin CSV sau copia valorile la perechea bilaterală și apoi le poți ajusta separat. | Verifică unitățile în mm, cele două valori σ pozitive și direcția aleasă pentru fiecare marker inclus. |
| **6. Revizuire** | Verifică poziția țintelor, perechile, excluderile, protecția regiunilor și eventualele constrângeri unilaterale. Aici sunt disponibile și instrumentele de comparație dentară. | Motivează excluderile. Fitul manual cere cel puțin patru constrângeri plasate (markeri folosiți) și cel puțin trei ținte complete necoliniare pentru poziția globală. |
| **7. Rezultat și diagnostic** | Rulează diagnosticul donorului. Examinează reziduul și influența fiecărui marker, lungimile obținute, pliurile, contactele și porțiunea pentru care s-a evaluat distanța piele–os. Fitul statistic, ICP și rularea statistică offline au secțiuni proprii. | Rezolvă blocajele și documentează constatările care admit asumare. După modificarea intrărilor, rulează diagnosticul din nou. |
| **8. Export** | Alege dosarul de ieșire. Poți salva raportul TXT, trei imagini PNG, CSV-ul markerilor și pachetul revizuit cu mesh, hartă de deplasare, raport și hashuri. Poți înregistra a doua revizuire. | Verifică dosarul și fișierul de destinație. Exportul pachetului revizuit verifică starea cazului. Pe Windows, un fișier deschis în alt program poate împiedica înlocuirea sa. |

## Folosirea unei măsurători fără markeri tisulari

1. La pasul 2, plasează și confirmă două puncte pe osul observat. Poți folosi puncte din catalog sau puncte denumite pentru caz.
2. Selectează măsurătoarea și adaug-o în **Constrângeri de distanță fără markeri de țesut**. Verifică punctele A și B. Pentru fiecare capăt alege vârful corespunzător pe donor. Selectarea prin clic devine disponibilă după încărcarea donorului la pasul 3.
3. Introdu corecția os–piele și toleranța. Ținta pe donor este lungimea osoasă măsurată plus corecția semnată. De exemplu, la o măsurătoare de 84 mm, o corecție de +3 mm cere o lungime de 87 mm între cele două vârfuri. Aceasta este o alegere explicită pentru caz.
4. Activează fitul dorit. Pentru fitul statistic bifează **Folosește în fitul statistic** și stabilește o pondere pozitivă. La pasul 7, raportul donorului manual arată lungimea cerută, lungimea obținută și abaterea.

Pragul **strict sub 1 mm** se aplică atunci când o pereche de markeri tisulari folosește punctele craniometrice ca ancore pe aceeași sursă osoasă actuală. O distanță independentă între două vârfuri GNM folosește propriile capete osoase confirmate. [Protocol și condiții de folosire](CRANIOMETRY.md)

## Interpretarea capătului markerului

**Normala** este perpendiculara locală pe suprafața osului. **Planul tangent** conține direcțiile de-a lungul suprafeței în acel punct. Cele două valori σ exprimă toleranțele introduse pentru aceste componente. Tipul I descrie o joncțiune anatomică, tipul II un reper definit prin forma locală, iar tipul III o poziție definită relativ la alte repere sau la un extrem.

În deformarea manuală, opțiunea **Adu pielea la capetele markerilor** este activă implicit. Cu **Full 3D**, vârful asociat ajunge la ținta de la capătul markerului. Cu **Normal only**, se impune componenta pe normală. Cu **Minimum along normal**, pielea poate trece dincolo de limita minimă. Dacă protecția unei regiuni intră în conflict cu ținta, pasul 7 identifică reperul. [Normalele markerilor](MARKER_NORMALS.md) · [Direcții pentru valorile tisulare](TISSUE_DIRECTIONS.md)

## Salvare și reproducere

În pasul 8, destinația implicită este `GNM Exports` din profilul utilizatorului. Raportul de sesiune poate fi salvat ca TXT inclusiv dintr-o scenă nesalvată. Cele trei imagini standard sunt frontală, trei sferturi și profil. Pentru reluarea fitului, păstrează CSV-ul v3, donorul corespunzător și fișierele cazului. Raportul de sesiune și pachetul de export revizuit sunt livrabile distincte. [Instalare](INSTALL.md) · [Validare și reproducere](VALIDATION.md)
