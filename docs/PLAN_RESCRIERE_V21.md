# Planul de rescriere și optimizare a add-onului GNM

**Situația la 23 noiembrie 2026** · Add-on 21.0.10 · pachet 5.2.0a11

Obiectivul rescrierii a fost ca specialistul să poată urmări, pentru fiecare rezultat, traseul de la observația de pe craniu la ținta de pe piele și apoi la meshul exportat. Inițial, un singur panou reunea aproximativ 40 de operatori, iar ordinea de lucru se găsea în ghidul separat. Acest document reconstituie planul din cerințele proiectului și îl confruntă cu implementarea disponibilă în v21. [Fluxul specialistului](SPECIALIST_WORKFLOW.md) · [Istoricul pe versiuni](ISTORIC_IMPLEMENTARE_V21.md)

## Etapele planului

| Etapă | Decizie de proiectare | Ce există în 21.0.10 | Cum se verifică |
|---|---|---|---|
| 1. Navigare și stare | Introducerea registrului de opt pași înainte de schimbarea metodei de deformare. | Scena păstrează pasul activ. Predicatele verifică datele cazului, sursele, markerii și diagnosticul. O problemă asociată unui marker poate conduce direct la acel marker. | Se modifică o intrare după diagnostic. Exportul revizuit trebuie să solicite un diagnostic actual. |
| 2. Reorganizarea instrumentelor | Mutarea funcțiilor de specialist lângă operația pe care o servesc. | Craniometria, fragmentele și sistemul de referință sunt la pasul 2, atlasul la 3, propunerile și repetabilitatea la 4, tabelele tisulare la 5, verificările dentare la 6, ICP și fitul statistic la 7, documentarea la 8. | Se verifică pasul în care apare fiecare subpanou și operarea în scene existente. |
| 3. Valori și proveniență | Editarea markerului selectat, schimb de valori prin CSV și verificări explicite. | Formular comun în pașii 4 și 5, copiere bilaterală, sursă, notă, direcție, σ normal și tangențial. Revizuirea corespondenței este legată de etichetă, vârf și donor. | Se schimbă un vârf sau suprafața osoasă. Sistemul trebuie să semnaleze revizuirea devenită neactuală. |
| 4. Deformare și diagnostic | Introducerea fitului manual cu donor GNM, păstrând metoda statistică și rularea offline. | Potrivirea globală și deformarea RBF folosesc țintele tisulare. Măsurătorile pot constrânge lungimi între vârfuri GNM alese separat. Pasul 7 raportează reziduuri, influență, conflicte cu zonele protejate, pliuri și contacte. | Se compară rezultatul Blender cu rezultatul obținut din CSV. Se măsoară separat eroarea la capătul markerului și eroarea distanței cerute. |

## Arhitectura actuală

| Unde se face schimbarea | Responsabilitate |
|---|---|
| [Registrul și predicatele](../cranio/workflow.py) | Reguli pe dicționare de date, amprenta intrărilor, starea pașilor și verificarea schimbului CSV. Se pot testa fără Blender. |
| [Adaptorul Blender](../cranio/blender_workflow.py) | Citește scena, construiește starea pentru reguli și solver, actualizează previzualizarea și execută diagnosticul și exportul. |
| [Panourile](../cranio/workflow_ui.py), [instrumentele avansate](../cranio/workflow_expert.py) și [traducerile](../cranio/workflow_ro.py) | Controlează afișarea și navigarea. Pașii 4 și 5 editează aceleași proprietăți ale markerului. |
| [Craniometria](../cranio/craniometry.py) și [plasarea în Blender](../cranio/blender_craniometry.py) | Separă punctul osos observat, markerul tisular și perechea de vârfuri folosită pentru o distanță. Verifică definiția, poziția și sursa. |
| [Fitul manual](../cranio/donor_fit.py) și [constrângerile de distanță](../cranio/donor_distances.py) | Calculează meshul în milimetri pentru previzualizare și reproducere offline. Revizia solverului se salvează cu cazul exportat. |
| [Punctul de intrare](../addon_v13.py) | Înregistrează add-onul și păstrează operatori existenți. Separarea interfeței și a regulilor este implementată. Mai există logică în fișierul principal. |

## Optimizări aplicate

- Previzualizarea compară amprenta intrărilor și reface fitul când acestea se schimbă. Geometria surselor și topologia donorului au verificări memorate și invalidate la modificări. Diagnosticul și exportul pot cere reverificare. [Previzualizare](../cranio/blender_workflow.py) · [Verificarea plasării](../cranio/blender_placement.py)
- Câmpul de deformare se evaluează în blocuri de până la 2.048 de vârfuri. Constrângerile de lungime au un calcul separat, activ când există distanțe selectate. Latența depinde de caz, hardware și operația cerută. [Solver](../cranio/donor_fit.py) · [Documentație de performanță](PERFORMANCE.md)
- Raportul de sesiune, imaginile și pachetul revizuit folosesc o destinație de export vizibilă. Testele acoperă nume cu diacritice, fișiere blocate și păstrarea rezultatelor anterioare la erori de scriere. [Destinații și publicarea imaginilor](../cranio/blender_export_paths.py) · [Teste în Blender](../tools/blender_reference_frame_checks.py)

## Ce mai este de făcut sau de verificat

| Subiect | Situație și criteriu de închidere |
|---|---|
| Validare pe subiect | Comparația CT pentru cazurile 03260 și 03266 rămâne manuală, la autorul proiectului. Rezultatele testelor software documentate aici măsoară comportamentul implementării. Acuratețea facială pe subiect necesită referința independentă și rezultatul comparației. [Protocol de validare](validation_protocol.md) |
| Migrarea fiecărei scene vechi | Specialistul verifică sursele și corespondențele semnalate, completează observațiile lipsă și rulează din nou diagnosticul. Jurnalul conține rezultatele inspecției a două scene. [Observații de migrare](ISTORIC_IMPLEMENTARE_V21.md) |
| Continuarea modularizării | Fișierul principal mai conține operatori de plasare, fit live și documentare. Dacă se continuă extragerea lor, criteriul este păstrarea identificatorilor Blender, a încărcării scenelor și a parității CSV. Aceasta este o direcție de mentenanță, fără o versiune de livrare stabilită. |

Pentru ipotezele despre grosimea țesuturilor, direcție și interpretarea incertitudinii, proiectul păstrează sursele și limitele metodelor în documentația științifică. Pragul de ancorare sub 1 mm și interpolarea exactă sunt alegeri de implementare ale acestui flux. [Baza științifică](SCIENCE.md) · [Protocolul de craniometrie](CRANIOMETRY.md) · [Incertitudine](UNCERTAINTY.md)
