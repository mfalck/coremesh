# Facit til øvelsen

De femten ting, der er galt, og hvor de kan ses. Vurderingerne er forslag; andre kan være lige så gode.

| # | Hvad er galt | Hvor | Hvad du kan gøre |
|---|---|---|---|
| 1 | Krav 5.1 (daglig backup) står som opfyldt, men den seneste gendannelsestest fejlede bagefter: 11 timer mod 4 | ContractMesh, **Kræver handling** → Grundlaget er ændret; fund F-03 og kontrolmålet MAAL-01 i AssuranceMesh | Vurdér kravet igen. Delvist opfyldt passer bedre, til en ny test er bestået |
| 2 | Krav 7.3 (exitplan) har ingen kontrol og er ikke stillet videre til underleverandøren | ContractMesh, **Kræver handling** → Uden kontrol eller kontrolmål, og **Underleverandører** → Ikke stillet videre | Lav en kontrol, og få kravet med i aftalen med Fjordby Drift |
| 3 | Krav 6.3 (TLPT) har ingen ansvarlig, og det er ikke afklaret, om det gælder | ContractMesh, krav 6.3 | Spørg kunden, om den er udpeget, og giv kravet en ansvarlig |
| 4 | Kunden skal underrettes inden 4 timer (6.1), men underleverandøren har 24 timer (U-5.1) | ContractMesh, **Underleverandører** → Løsere end vores, og krav 6.1, der viser ordlyden af begge | Forhandl fristen ned, så der også er tid til jeres egen vurdering |
| 5 | Lograpporten for én måned mangler (to måneder tilbage) | AssuranceMesh, **Kræver handling** og på kontrollen DRI-04 | Bed om rapporten, og find ud af, om loggene blev gennemgået |
| 6 | F-01 (høje sårbarheder rettes for sent) er over sin frist | AssuranceMesh, **Kræver handling**. Opgaven under fundet er også forsinket | Aftal en ny frist med begrundelse, og løft det på næste møde |
| 7 | Erklæringen er ikke gennemgået. Den er med forbehold, dækker ikke Klippe Backup og slutter for næsten fire måneder siden | AssuranceMesh, **Erklæringer** | Den er ikke bevis for backup. Få en erklæring fra Klippe Backup og et brev for tiden siden periodens slutning |
| 8 | F-02 (fratrådte beholder adgang) har ingen ansvarlig | AssuranceMesh, **Fund** | Udpeg en, og hold ADG-02 op mod undtagelsen i erklæringen |
| 9 | Fjordby Drifts ISO 27001-certifikat udløber om 20 dage | AssuranceMesh, **Kræver handling** og **Beviser** | Bed om det nye nu |
| 10 | Fjordby Drift er kritisk, men har ingen exitplan, og den årlige gennemgang er overskredet | RiskMesh, **Tredjeparter** | Hold gennemgangen, og lav exitplanen sammen med nr. 2 |
| 11 | Der er intet bevis for, at adgangene blev gennemgået i det seneste hele halvår (ADG-02, krav 5.5) | AssuranceMesh, **Kræver handling** og på kontrollen ADG-02 | Find ud af, om gennemgangen blev lavet. Blev den det, så registrer beviset med perioden; ellers få den lavet nu |
| 12 | Kontrolmålet MAAL-03 (kunden får besked til tiden) er aldrig målt, og ingen har konkluderet på det | AssuranceMesh, **Kræver handling** og **Kontrolmål**; krav 6.1 i ContractMesh | Mål tiden ved den næste hændelse eller en øvelse, og hold resultatet op mod de 24 timer i nr. 4 |
| 13 | Opgaven F-03/1 (flyt backuppen) er meldt udført, men der er intet bevis: kun underleverandørens ord | AssuranceMesh, **Kræver handling** og **Opgaver** | Send den tilbage med en begrundelse, eller vent med at godkende den, til en ny test (F-03/2) viser, at gendannelsen tager højst 4 timer |
| 14 | Undtagelsen UND-01 (driftskonsollen uden to faktorer) udløb for 12 dage siden, og ingen har fulgt op | AssuranceMesh, **Kræver handling** og **Undtagelser**; også på kontrollen ADG-01 | Spørg, om konsollen er opgraderet. Er den det, så afslut undtagelsen; ellers forlæng den, og få en anden til at godkende |
| 15 | Den gældende POL-02 lover kunden besked inden 24 timer, men kravet er 4 (6.1). Den nye version er skrevet, men ikke godkendt | AssuranceMesh, **Kræver handling** og **Politikker** | Få en anden end forfatteren til at godkende version 2 |

## Svar på resten

- **MAAL-01** står stadig som opfyldt, selv om den seneste måling er 11 timer: programmet ændrer ikke en konklusion, det
  viser kun, at der er målt uden for målet bagefter. **MAAL-02** er sat til ikke opfyldt af et menneske: 85 % mod 95 %.
- **Opgaver:** Den, der udførte en opgave, kan ikke godkende den. En godkendt opgave lukker ikke fundet, og kontrollen
  DRI-02 virker heller ikke af den grund: det kræver en ny test og din konklusion.
- **Regler:** REGEL-01 er ikke opfyldt på grund af F-01 (nr. 6). REGEL-03 er ikke opfyldt, fordi erklæringen ikke er
  gennemgået (nr. 7); når du har gennemgået den, er reglen opfyldt, uden at nogen har rettet i den. REGEL-04 er ukendt, for
  MAAL-03 er aldrig målt (nr. 12): programmet kalder ikke noget opfyldt, når intet viser det. REGEL-02 er opfyldt.
  REGEL-05 er ukendt, fordi den nyeste scanning er 40 dage gammel, og reglen højst tillader 35.
  En regel ændrer ingen konklusion. Den siger kun, hvor du skal se efter.
- **Scanningen:** Når `scanning-2.csv` er gemt, er REGEL-05 ikke opfyldt: "Outdated web server" på srv-03 har været åben i
  36 dage, og krav 5.2 giver 30. Den kritiske på srv-12 er kun 5 dage gammel, så den tæller ikke endnu. Hold det op mod
  F-01: det er samme problem, nu vist af scanneren selv.
- **Undtagelser:** En undtagelse udløber af sig selv, og mere tid er en ny undtagelse, som en anden skal godkende. Den
  ændrer ikke konklusionen på kontrollen: ADG-01 virker ikke bedre, fordi afvigelsen er tilladt.
- **4.1 og U-2.1** er i orden: underleverandøren varsler 90 dage før, og I skal varsle 60 dage før. **5.2 og U-4.2** har
  samme frister, så der er ingen luft, men de passer.
- **6.3** er heller ikke stillet videre til Fjordby Drift. Det afhænger af, om kunden er udpeget (nr. 3). Er den ikke det,
  gælder kravet ikke, og så forsvinder det fra listen. Fem krav er stillet videre uden tal. Dem skal du selv læse.
- **Kontrakten med Fjordby Drift slutter før kundens.** Den skal forlænges i tide, eller exitplanen skal være klar.
- **Erklæringen kræver noget af jer selv:** I skal gennemgå egne brugeres adgange. Det er kontrollen ADG-02. Den
  mangler bevis for det seneste halvår (nr. 11), og der er ikke konkluderet på, om den virker.
- **Før eller efter kontroller:** Når du svarer *Før kontrollerne* for alle tre risici, bliver det forventede tab stående på
  cirka 509.000 kr. om året. En kontrol fra AssuranceMesh tæller først, når den er konkluderet effektiv, og det er ingen af
  de fire, der er knyttet til risiciene.
- **Ikke konkluderet effektive:** Hvis alle fire virkede, ville tabet være cirka 252.000 kr. lavere om året. Det er
  manglende bevis, ikke en ny risiko:

  | Kontrol | Hvorfor den tæller 0 % | Lavere tab, hvis den virkede |
  |---|---|---|
  | ADG-01 og HAE-01 | Ingen har vurderet, om de virker over tid | 117.000 kr. |
  | DRI-02 | En test er fejlet, siden den blev vurderet (nr. 1) | 91.000 kr. |
  | DRI-03 | Den virker kun delvist (nr. 6) | 63.000 kr. |

- **DRI-02** virker på "Langt nedbrud hos underleverandør". Den er sat til at fjerne 40 % af tabet ved et nedbrud, men
  tæller ikke, så længe den fejlede test er den nyeste viden. Den tæller igen, når en ny test er bestået, og du har
  vurderet kontrollen på ny. Du behøver ikke selv sætte skønnet ned.
- **HAE-01:** Når den er testet og vurderet, falder tabet fra cirka 509.000 til cirka 455.000 kr. om året. Den tester kun
  jeres egen del: Fjordby Drift har stadig 24 timer (nr. 4). Den udføres løbende, så beviset må højst være 90 dage gammelt.
  Derefter tæller den 0 % igen, til der er et nyere.
- **Kroner:** Beløbene er opdigtede. Brug dem til at øve dig i at sammenligne, ikke som pejlemærke for din egen kunde.
