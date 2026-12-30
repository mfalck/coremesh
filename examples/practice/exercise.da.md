# Øvelse: en kunde under DORA, og drift hos underleverandører

I er it-leverandør for pensionsselskabet Nordlys Pension, som er omfattet af DORA. Driften ligger hos Fjordby Drift,
der igen bruger Klippe Backup. Alt er opdigtet, så du kan ændre og slette frit.

Der er **femten ting galt med vilje**. Find dem, før du læser [facit](answers.da.md). Regn med en til to timer.

## Kom i gang

De tre programmer skal være installeret i samme Python. Lav eksemplet i en ny mappe:

```powershell
py examples/practice/make_practice.py D:\oevelse
```

Kommandoen skriver til sidst, hvordan du åbner de tre programmer. Lad PowerShell-vinduet stå åbent imens. Vil du begynde
forfra, så lav eksemplet igen i en ny mappe.

Programmerne starter på engelsk. Opgaverne bruger de danske navne: Vælg *Dansk* nederst til venstre i ContractMesh og
AssuranceMesh, og under *Help > Language…* i RiskMesh.

| Program | Hvad det har |
|---|---|
| ContractMesh | Kundens krav (4.1–7.3) og de krav, I har stillet videre til Fjordby Drift (U-1.3–U-6.2) |
| AssuranceMesh | Politikkerne, kontrolmålene, reglerne, kontrollerne, testene, beviserne for hver måned, fundene med deres opgaver, sårbarhedsscanningerne og underleverandørens erklæring |
| RiskMesh | Tre risici i kroner, leverandørerne, og det, der er hentet fra de to andre |

## 1. Hvad skal du se på først? (ContractMesh)

1. Åbn **Kræver handling**, og gå listerne igennem.
2. Et krav står som opfyldt, men grundlaget er ændret. Hvilket, og hvad er der sket?
3. To krav har ingen kontrol. Hvilke? Det ene mangler også en ansvarlig. Hvorfor kan det ikke vurderes endnu?

## 2. Holder kravene hele vejen ned? (ContractMesh)

1. Åbn krav 6.1, og læs fristen. Under *Afhænger af U-5.1* står det, underleverandøren har lovet jer.
2. Kan I overholde kundens frist, hvis hændelsen sker hos underleverandøren?
3. Sammenlign på samme måde 4.1 med U-2.1 og 5.2 med U-4.2. Er de i orden?
4. Åbn **Underleverandører**. Dér er det sammenlignet for jer. Hvad er løsere, end I har lovet, hvilke krav er ikke
   stillet videre, og hvilken kontrakt slutter først?

## 3. Virker kontrollerne, og kan I vise det? (AssuranceMesh)

1. Åbn **Kræver handling**. Hvilket fund er over sin frist?
2. Åbn **Fund**. Hvilket fund har ingen ansvarlig?
3. Åbn **Beviser**, og søg på `Lograpport`. Kontrollen er månedlig. Er der en rapport for hver måned?
4. Find certifikatet under **Beviser**. Hvornår udløber det?
5. Adgange skal gennemgås hvert halve år (kontrollen ADG-02). Kan I vise det for det seneste hele halvår?
6. Åbn **Kontrolmål**. Hvert mål går fra en bestemmelse til noget, der kan måles. Hvilket er ikke opfyldt, hvilket er målt
   uden for målet, efter at det blev konkluderet opfyldt, og hvilket er aldrig målt?
7. Åbn krav 5.1 i ContractMesh. Hvad står der om kontrolmålet MAAL-01?
8. Åbn **Opgaver**. Én opgave er meldt udført og venter på godkendelse. Ville du godkende den?
9. Åbn **Politikker**. Hvad lover den gældende version af POL-02 kunden, og hvad siger krav 6.1? Hvad mangler der, før
   den nye version gælder?
10. Åbn **Undtagelser**. Hvad er der sket med UND-01, og hvad gør I nu?
11. Åbn **Regler**. Hvilke to er ikke opfyldt, og hvilke to er ukendte? Hvorfor er de ukendte og ikke bare
    opfyldt?

12. Åbn **Sårbarhedsscanninger**, vælg *Fjordby Drift, servere*, og tryk **Næste scanning…**. Vælg `scanning-2.csv` i
    øvelsens mappe, skriv datoen for i dag, og sæt hak ved, at den dækkede alt. Læs, hvad der sker, før du gemmer.
13. Åbn **Regler** igen. Hvad svarer REGEL-05 nu? Hvilken sårbarhed er skyld i det, og hvorfor tæller den kritiske ikke?

## 4. Hvad viser erklæringen? (AssuranceMesh)

1. Åbn **Erklæringer**, og læs ISAE 3402-erklæringen: konklusion, periode, undtagelser og det, der er holdt udenfor.
2. Kan I bruge den som bevis for backup (krav 5.1)?
3. Tryk **Gennemgå**, og skriv din konklusion. Hvad skal I selv gøre, for at erklæringen holder?
4. Åbn **Regler** igen. Hvad svarer REGEL-03 nu, og hvorfor?

## 5. Hvad betyder det i kroner? (RiskMesh)

1. Åbn **Tredjeparter**. Hvad siger programmet om Fjordby Drift?
2. Tryk **Vis alle sider** nederst i menuen, åbn **Beslutninger**, og tryk **Før eller efter kontroller…**.
   De tre estimater er fra før kontrollerne. Hvad sker der med tabet, når du svarer det? Hvorfor?
3. Åbn **Kontroller**, og tryk **Ikke konkluderet effektive…**. Hvilke fire kontroller tæller 0 %, og hvad er grunden til
   hver af dem? Hvor meget lavere ville tabet være, hvis de virkede?
4. Åbn **Risici**, og find de to, der kommer fra Fjordby Drift. Hvilken koster mest i et gennemsnitligt år?
5. Kontrollen DRI-02, Test af gendannelse, fejlede. Hvilken risiko virker den på, og hvad skal der til, før den tæller
   igen?

## 6. Gør noget ved det

1. Vurdér krav 5.1 igen i ContractMesh, nu hvor gendannelsen tog 11 timer.
2. Giv F-02 en ansvarlig og F-01 en ny frist. Skriv hvorfor.
3. Tag stilling til opgaven F-03/1: tryk **Godkend…**, og godkend den, eller send den tilbage. Prøv også at godkende den
   i navnet *Driftsansvarlig*. Hvad siger programmet?
4. Beslut om POL-02, version 2. Prøv først i navnet *Mig*, som har skrevet den. Prøv så i navnet *Direktør*, og sæt en
   dato for næste gennemgang.
5. Få én kontrol til at tælle: Forestil dig, at I lige har holdt en øvelse, hvor kunden fik besked til tiden. Vælg HAE-01
   under **Kontroller** i AssuranceMesh, tryk **Registrer test…**, og skriv den ind som bestået i dag. Tryk så
   **Vurder…**, og konkludér, at den virker over tid, med testen som grundlag. Luk de tre programmer, og åbn dem igen, så
   RiskMesh henter konklusionen. Hvad er tabet nu?
6. Skriv tre linjer til din leder: det vigtigste problem, hvad det kan koste, og hvad du foreslår.
