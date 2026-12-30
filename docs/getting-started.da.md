# Kom i gang med RiskMesh, ContractMesh og AssuranceMesh

Målet er ét lille, rigtigt område: 5-10 krav fra én kontrakt, de kontroller der
hører til, og 2-3 risici. Så ved du, om værktøjerne hjælper dig i hverdagen, før
du lægger mere ind.

| Dag | Hvad | Program | Resultat |
|---|---|---|---|
| 1 | Installér, klargør, og læg krav ind | ContractMesh | Du ved, hvilke krav der gælder |
| 2 | Opret og vurdér kontroller | AssuranceMesh | Du ved, hvad der er bevist |
| 3 | Forbind krav og kontroller | Begge | En ændret kontrol peger på kravet |
| 4 | Beskriv risici | RiskMesh | Du ved, hvad en mangel kan koste |
| 5 | Se på resultatet | Alle | Du beslutter, om du fortsætter |

Trin 1 og 2 er nyttige alene. Stop der, hvis du ikke har brug for resten.

**Data:** Alt bliver på din maskine. Læg kun data ind, som du må have der, og brug
henvisninger til dokumenter i stedet for kopier. Det officielle svar på
compliance og risikoaccept hører stadig til i organisationens egne systemer.

**Computeren:** Guiden er til Windows. Alt lægges i én mappe, `mesh`, i din brugermappe.
Slet den, og så er alt væk igen, også dine data.

## Installér (15-30 minutter, kun én gang)

Spring over, hvis mappen `mesh` allerede er der med programmerne i.

**Du skal bruge** Git, Python 3.10 eller nyere og cirka 1 GB plads. Du behøver ikke
logge ind på GitHub. Er det firmaets computer, så spørg it-afdelingen, om du må
installere programmer.

Åbn PowerShell, og se, om Git og Python er der. Begge linjer skal svare med et versionsnummer:

```powershell
git --version
```

```powershell
py --version
```

Kør så disse linjer én ad gangen. Lav mappen, og gå ind i den:

```powershell
New-Item -ItemType Directory "$HOME\mesh\data"; cd "$HOME\mesh"
```

Hent de fire repoer. RiskMesh skal ligge i `riskmesh-program`, for ellers kan den ikke starte herfra:

```powershell
git clone https://github.com/mfalck/coremesh.git
```

```powershell
git clone https://github.com/mfalck/contractmesh.git
```

```powershell
git clone https://github.com/mfalck/assurancemesh.git
```

```powershell
git clone https://github.com/mfalck/riskmesh.git riskmesh-program
```

Installér dem i deres eget Python-miljø, så de ikke blander sig med andet på computeren. Den sidste linje tager
nogle minutter:

```powershell
py -m venv venv
```

```powershell
.\venv\Scripts\python.exe -m pip install -e "./contractmesh[gui]" -e "./assurancemesh[gui,pdf]" -e "./riskmesh-program[gui,api]"
```

**Færdig, når** den sidste linje slutter med `Successfully installed`.

### Øv dig først

Øvelsen er et opdigtet eksempel med en kunde under DORA. Lav den, og åbn de tre
programmer:

```powershell
cd "$HOME\mesh"; .\venv\Scripts\python.exe coremesh\examples\practice\make_practice.py oevelse
```

```powershell
.\venv\Scripts\python.exe coremesh\tools\start_mesh.py oevelse --cmd
```

Opgaverne står i [øvelsen](../examples/practice/exercise.da.md), og svarene i
[facit](../examples/practice/answers.da.md). Næste gang dobbeltklikker du på `Start Mesh.cmd` i
`mesh\oevelse`. Luk øvelsen, før du går videre.

## Dag 1: Klargør, og læg krav ind

### Klargør (kun én gang)

Dine data samles i `mesh\data`, uden for programmernes mapper. Kommandoen
laver det, der mangler, og åbner alle tre programmer:

```powershell
cd "$HOME\mesh"; .\venv\Scripts\python.exe coremesh\tools\start_mesh.py data
```

1. Programmerne starter på engelsk. Vælg *Dansk* nederst til venstre i ContractMesh og AssuranceMesh, og under
   *Help > Language…* i RiskMesh. De husker det. Opret så i RiskMesh en enhed under *Organisation*. Det er den,
   kontroller og services lægges i. Har du allerede lagt en kontrol ind, skriver vinduet `is new here: give the unit`.
   Det er i orden: enheden får den i punkt 3.
2. Luk alle tre programmer.
3. Start igen med enhedens navn, og få samtidig en fil at dobbeltklikke på:

```powershell
cd "$HOME\mesh"; .\venv\Scripts\python.exe coremesh\tools\start_mesh.py data --unit "Enhedens navn" --cmd
```

**Fra nu af** dobbeltklikker du på `Start Mesh.cmd` i `mesh\data`. Den henter
det nyeste mellem programmerne og åbner dem. Lad det sorte vindue stå åbent; det
lukker selv, når du har lukket de tre programmer.

### Læg krav ind

I ContractMesh:

1. Vælg *Nyt projekt…*. Giv det et kort navn, fx `PILOT`, og kontraktens startdato.
   Frister som "30 dage efter start" regnes fra den.
2. Vælg *Krav > Nyt krav*. Skriv nummer, titel, ordlyd og kilde, som de står i
   kontrakten. Vælg *Type*: et kontraktkrav er ikke det samme som en anbefaling.
3. Vælg *Gælder det?…* for hvert krav.
4. Notér det, du er i tvivl om, med *Note…*.

Har du kravene i Excel, så brug *Fra Excel*. Du ser hver række, før noget gemmes.
Formatér kolonnen med numre som tekst, ellers bliver 4.10 til 4.1.

**Færdig, når** hvert krav har en ejer, og du har taget stilling til, om det gælder.

## Dag 2: Opret og vurdér kontroller

I AssuranceMesh:

1. Vælg *Kontroller > Ny kontrol* for hver kontrol, der understøtter dine krav.
   Beskriv, hvad der gøres, hvor ofte og af hvem.
2. Vælg *Hvor er den på plads?…*, og registrér stedet.
3. Har du set en test, så vælg *Registrer test…*. Findes der en rapport eller en
   erklæring, så registrér, hvor den ligger.
4. Vælg *Vurder…*. Du svarer på tre spørgsmål hver for sig:

| Spørgsmål | Hvad du skal bruge |
|---|---|
| Er kontrollen designet rigtigt? | Beskrivelsen |
| Er den implementeret? | At du har set den på plads |
| Virker den over tid? | En test eller et bevis |

Lad svaret stå som ikke vurderet, når du ikke ved det. Det er et resultat i sig
selv: det viser, hvad du mangler at spørge om.

Skriv perioden på hvert bevis og hver test. Så viser *Kræver handling*, hvilke måneder,
kvartaler eller år der mangler dokumentation, regnet fra den dag kontrollen kom på plads.

**Det betyder noget for tallene i RiskMesh:** En kontrol mindsker først en risiko, når du har vurderet, at
den virker over tid. En konklusion gælder i højst et år. Udføres kontrollen mindst hver måned, må det
seneste bevis desuden højst være 90 dage gammelt, og ved kvartalsvise kontroller 185 dage. Ellers tæller
den 0 %, til der er nyt.

**Færdig, når** du kan sige, hvilke kontroller der mangler bevis.

## Dag 3: Forbind krav og kontroller

### Knyt en kontrol til et krav

I ContractMesh:

1. Vælg kravet på siden *Krav*, og tryk *Map til en kontrol…*.
2. Vælg kontrollen på listen. Den kommer fra AssuranceMesh.
3. Angiv, hvor meget den dækker, og hvorfor. Er du i tvivl, så lad den stå som ikke
   vurderet.

Mangler der noget, før kravet er opfyldt, så tryk *Nyt gap…*.

### Konkludér på kravene

I ContractMesh vælger du et krav og derefter *Vurder…*. Et krav kan kun være
opfyldt, hvis du peger på et bevis. Programmet konkluderer aldrig for dig. Ændrer
en kontrol sig senere, vises kravet under *Kræver handling* næste gang du starter.

**Færdig, når** hvert krav enten er vurderet eller har en note om, hvad der mangler.

## Dag 4: Beskriv risici

Brug en ny, tom RiskMesh til afprøvningen. Når RiskMesh er koblet til de to andre,
kan leverandører, services, kunder og kontroller nemlig ikke længere rettes i
RiskMesh. Har du allerede data i RiskMesh, rører afprøvningen dem ikke.

### Se, hvad der er hentet

Luk programmerne, og start dem igen. Kontrollerne fra AssuranceMesh ligger nu i
RiskMesh, i den enhed du oprettede på dag 1.

### Beskriv 2-3 risici

Tryk først *Vis alle sider* nederst i menuen i RiskMesh. Ellers kan du ikke se *Analyse* og *Beslutninger*.

Vælg *Risici > Ny risiko* i RiskMesh. Tag udgangspunkt i det, du
manglede bevis for på dag 2 og 3.

1. **Hvor ofte** sker det om året: min., sandsynligt og maks.
2. **Hvad koster én hændelse**: min., sandsynligt og maks. Er du i tvivl, så gør
   spændet bredere i stedet for at gætte præcist.
3. Skriv, hvor estimaterne kommer fra.
4. Knyt kontrollerne til risikoen under *Kontroller*, og angiv, hvor stor en del af
   hændelserne eller tabet de fjerner.
5. Programmet spørger, om dit estimat er fra **før** kontrollerne eller **med dem på plads**.
   Svar *Før kontrollerne*, hvis du har vurderet risikoen, som om de ikke fandtes. Så regnes
   virkningen med af de kontroller, der er konkluderet effektive. Indtil du svarer, er den ikke
   med i tallene. Du kan svare senere på siden *Beslutninger* med *Før eller efter kontroller…*.
6. Tryk *Ikke konkluderet effektive…* på siden *Kontroller*. Den viser de kontroller, der tæller
   0 %, hvorfor, og hvor meget lavere tabet ville være, hvis de virkede. I starten er det
   normalt de fleste: det er manglende bevis, ikke en ny risiko.
7. Vælg *Analyse > Kør*.
8. Skal andre læse listen, så vælg *Risikoregister…* på siden *Risici*. Du får et
   Excel-ark med ejer, kontroller og tal. Det er kun til læsning og er internt.
   Til kunden er der *Tredjeparter > Kunderapport…* i Word. Læs den, før du sender den.

**Færdig, når** du kan forklare en kollega, hvorfor den største risiko er størst.

Mere om selve RiskMesh: [RiskMesh på ti minutter](https://github.com/mfalck/riskmesh/blob/main/docs/QUICK_GUIDE.da.md).

## Dag 5: Hjalp det?

- Fandt du et krav uden kontrol, eller en kontrol uden bevis, du ikke kendte?
- Ville du bruge resultatet på et møde i næste uge?
- Hvad tog længst tid, og var det tiden værd?

Fortsæt med næste kontraktbilag, hvis svaret på de to første er ja. Ellers skriv
ned, hvad der manglede. Det er den bedste liste over, hvad der skal bygges nu.

## Hver uge (cirka 15 minutter)

1. Dobbeltklik på `Start Mesh.cmd`. Så er alt opdateret.
2. Se *Kræver handling* i ContractMesh og AssuranceMesh.
3. Tag backup af alle tre. Hver fil skal have et nyt navn, så datoen er med:

```powershell
$d = Get-Date -Format yyyy-MM-dd; $m = "$HOME\mesh"; $py = "$m\venv\Scripts\python.exe"
$env:CONTRACTMESH_DB = "$m\data\contractmesh.db"; $env:ASSURANCEMESH_DB = "$m\data\assurancemesh.db"
& $py -m contractmesh.cli backup "$m\backup\contractmesh-$d.db"
& $py -m assurancemesh.cli backup "$m\backup\assurancemesh-$d.db"
& $py -m riskmesh --config "$m\data\riskmesh.toml" backup "$m\backup\riskmesh-$d.json"
```

Kopiér alle linjerne ind på én gang. Filerne lægges i `mesh\backup`. De er lige så
følsomme som dine data. Kopiér dem til et godkendt sted.

## Lav en samlet rapport

Rapporten viser for hvert krav: kontrollerne, dokumentationen for perioden, åbne
fund og risici - og hvad der mangler. Til sidst samler den hver underleverandør:
hvad den har lovet mod det, I har lovet kunden, dens kontroller og erklæringer. Luk RiskMesh først. Ret projektets navn og
perioden:

```powershell
cd "$HOME\mesh"; .\venv\Scripts\python.exe coremesh\tools\mesh_report.py data --project PILOT --period 2027-Q1 --out rapport.docx rapport.xlsx --language da
```

Filerne ligger i `mesh`. Læs dem, før du sender dem videre: fundene står med jeres
egne ord. Til en kunde: tilføj `--contract` med kontraktens nummer og
`--without-risks`. Resten står i [report.md](report.md) (på engelsk).

## Se status i ét dashboard

Dashboardet viser krav, kontroller, underleverandører, fund og frister samt risici
fordelt på organisationen. Luk RiskMesh først; det skal kun være lukket, mens
dashboardet læser:

```powershell
cd "$HOME\mesh"; .\venv\Scripts\python.exe coremesh\tools\mesh_dashboard.py data --language da
```

Siden åbner i browseren og kan kun ses på din egen computer. Tallene er fra det
tidspunkt, der står øverst; *Læs igen* henter nye. Er der flere projekter, så tilføj
`--project` med projektets navn. I vinduet, hvor du startede det, åbner Enter siden
igen, og Ctrl+C lukker den.

## Hent nye versioner

Luk programmerne, og tag en kopi af mappen `mesh\data`. Kør så:

```powershell
cd "$HOME\mesh"; foreach ($d in 'coremesh', 'contractmesh', 'assurancemesh', 'riskmesh-program') { git -C $d pull --ff-only }
```

```powershell
.\venv\Scripts\python.exe -m pip install -e "./contractmesh[gui]" -e "./assurancemesh[gui,pdf]" -e "./riskmesh-program[gui,api]"
```

## Hvis noget driller

| Du ser | Årsag | Gør dette |
|---|---|---|
| `git` eller `py` er ikke genkendt | Programmet mangler | Installér det, eller spørg it-afdelingen, og åbn et nyt PowerShell-vindue |
| Fejl med `SSL`, `certificate` eller `proxy` | Firmaets netværk stopper hentningen | Spørg it-afdelingen. Slå ikke certifikatkontrollen fra |
| `cannot import name '__version__'` | RiskMesh ligger i en mappe, der hedder `riskmesh` | Omdøb den til `riskmesh-program`, og kør installationslinjen igen |
| Et tomt program, selv om du har lagt data ind | Det læser en anden database | Se adressen nederst til venstre. Start fra `Start Mesh.cmd` |
| `Port 8100 ... is in use` | Det kører allerede | Luk programmerne og det sorte vindue, og prøv igen |
| `did not start` | Et program kunne ikke starte | Se logfilen, som beskeden nævner |
| `is new here: give the unit` | RiskMesh ved ikke, hvor noget nyt skal ligge | Start med `--unit` som på dag 1 |
| `Configuration error` | Filen er gemt forkert, eller en linje står to gange | Gem den i Notesblok som UTF-8, og se linjenummeret i beskeden |

## Vent med dette

- **Login og flere brugere.** Det er ikke nødvendigt, så længe du arbejder alene på
  din egen maskine. Når I bliver flere, står opsætningen i
  [running-together.md](running-together.md) (på engelsk).
