# Istoricul rescrierii GNM v21

**Actualizat la 23 noiembrie 2026.** Cronologia urmărește versiunile publicate în folderul de dezvoltare. Punctul de plecare a fost add-onul 20.0.0, pachetul 5.1.0rc1. Auditul și loturile de lucru anterioare au propriile documente. [Audit și plan anterior](TASKS_V19_REVIEW.md) · [Progres anterior](IMPLEMENTATION_PROGRESS.md) · [Note de versiune](../CHANGELOG.md)

| Add-on | Pachet | Ce s-a schimbat pentru specialist |
|---|---|---|
| 21.0.0 | 5.2.0a1 | Instrumentele de specialist au fost integrate în fluxul de opt pași. Fragmentele din aceeași achiziție pot folosi un reper comun la import și recentrare. |
| 21.0.1 | 5.2.0a2 | Revizia 2 a fitului manual folosește toleranțele normală și tangențială la estimarea poziției donorului. Conflictele peste toleranță cu vârfuri protejate blochează exportul revizuit. CSV-urile istorice fără revizie păstrează metoda inițială. |
| 21.0.2 | 5.2.0a3 | Pasul 7 indică suprafața exterioară evaluată și ce surse osoase au normale revizuite. Importul rezultatului offline afișează și convergența și controlul calității. |
| 21.0.3 | 5.2.0a4 | Pozițiile markerilor sunt verificate față de geometria osoasă evaluată. Recentrarea transferă observațiile compatibile prin translația verificată. |
| 21.0.4 | 5.2.0a5 | Diagnosticul compară contactele dintre triunghiurile exterioare neadiacente ale donorului și rezultatului. Perechile noi păstrează indicii fețelor pentru revizuire. |
| 21.0.5 | 5.2.0a6 | Confirmarea corespondenței este asociată markerului, vârfului și hashului donorului. Alegerea pe donor folosește triunghiul atins. Exportul utilizează harta încărcată pentru caz. |
| 21.0.6 | 5.2.0a7 | Lista de markeri și culorile din viewport reflectă plasarea, valorile și revizuirile. O modificare a sursei osoase actualizează starea și când previzualizarea este oprită. |
| 21.0.7 | 5.2.0a8 | Pașii 4–6 explică în română și engleză tipul reperului, direcția țintei și cele două valori σ. La revizuire sunt afișate componentele normală și tangențială ale deplasării. |
| 21.0.8 | 5.2.0a9 | Au fost adăugate punctele de caz, distanțele între două vârfuri de donor fără markeri tisulari la capete și copierea corespondenților osoși din pasul 2 în pasul 4. Valorile pot fi completate direct la pasul 4. Lungimea obținută și reziduul sunt raportate la pasul 7. |
| 21.0.9 | 5.2.0a10 | După sesizarea erorii Windows de acces la scriere, pasul 8 a primit un dosar de export comun, salvarea raportului ca TXT și salvarea celor trei PNG-uri. Mesajul de eroare identifică destinația refuzată. |
| 21.0.10 | 5.2.0a11 | Ancorarea unei perechi marker–punct pe aceeași sursă acceptă diferențe strict sub 1 mm. Au fost adăugați ambii corespondenți Dacryon și recuperarea markerilor lipsă. Distanțele independente pot intra și în fitul statistic. Revizia 4 a donorului manual aduce vârfurile cu constrângere completă la capetele markerilor. |
| 21.1.0 | 5.2.0a12 | Un singur catalog de 80 de markeri, cu denumiri științifice și aliasuri pentru etichetele vechi. Nu mai există adâncimi predefinite, seturile Paper 32 și Legacy 27 sau „Apply Table 2”. Scenele vechi se migrează la deschidere, iar valorile puse automat rămân „vechi, neconfirmate” până sunt confirmate. Vezi [MARKERS](MARKERS.md). |

## Ce demonstrează verificările înregistrate

| Verificare | Rezultatul păstrat în proiect |
|---|---|
| Suita Python a versiunii 21.0.10 | 1.680 de teste trecute, 3 omise pe Windows și un avertisment. [Jurnal pytest](../v21-tests.log) |
| Fluxul complet în Blender 5.0.1 | Verificări de achiziție, markeri, stări din viewport, blocarea exportului când datele sunt neactuale și reproducerea meshului din CSV. Jurnalul se încheie cu `BLENDER_WORKFLOW_PASS`. [Jurnal Blender](../v21-workflow.log) · [Scenariul de test](../tools/blender_workflow_checks.py) |
| Instalare și operatori reali | Suita a verificat craniometria, controalele independente, raportul și capturile PNG, printre celelalte instrumente. Rezultatul final este `BLENDER_SMOKE_PASS`. [Jurnal de integrare](../v21-blender-smoke.log) |
| Prag și capete de markeri | Cazurile automate acceptă 0,9999 mm și resping 1,0000 mm. Testul Blender cu o distanță independentă cere o abatere sub 0,0001 mm la țintele complete incluse. Valorile se referă la țintele geometrice introduse. [Teste de ancorare](../tests/test_craniometry.py) · [Teste de deformare](../tests/test_manual_workflow.py) |
| Compatibilitate istorică | Rularea arhivată `LEGACY_A3_REPLAY_PASS` a raportat 17.821 de vârfuri și diferență maximă 0,0 pentru exemplul respectiv. [Jurnal de reproducere CSV](../v21-legacy-csv.log) |

La inspecția scenelor mai vechi, jurnalul pentru `Aproximare_PLY.blend` a înregistrat 16 plasări care necesitau reorientare pe osul înregistrat sau replasare și 2 verificate. Pentru `Aproximare.blend` contorul a fost gol. Acestea sunt constatări ale rulării arhivate pe acele fișiere. Pentru un caz redeschis astăzi, verdictul îl dau verificările pe geometria curentă. [Jurnalul scenelor existente](../v21-legacy-scenes.log)

## Punctul de reluare

Pentru dezvoltare, se pornește de la sursele 21.0.10 din acest folder. Pentru lucrul într-o scenă existentă, prima acțiune utilă este recuperarea corespondenților la pasul 2, urmată de revizuirea pozițiilor și rularea diagnosticului curent. Evaluarea CT a cazurilor 03260 și 03266 rămâne în sarcina autorului. [Plan și stare](PLAN_RESCRIERE_V21.md) · [Ghidul operatorului](FLUX_V21_RO.md)
