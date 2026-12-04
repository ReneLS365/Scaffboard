# Codex-plan: SkitseBræt + StilladsSkitse

**Anbefaling:** Brug SkitseBræt som appskal og målfast 2D-tegnebræt. Behold StilladsSkitse som selvstændig fagmotor med Husmål, facadeopbygning, 3D og pakkeliste. Forbind dem gennem et adapterlag. Byg ikke ved at lime de to HTML-filer sammen, og omskriv ikke begge motorer samtidig.

**Forudsætning:** Jeg læser »de to projekter« som SkitseBræt og StilladsSkitse. Den verificerede StilladsSkitse-fil er v3, build `00b112105119`, ikke et verificeret nyere live-build. Hvis en senere version skal være grundlag, skal dens originale kildekode erstatte v3-inputtet før første kodeændring. Planen ændrer hverken eksisterende apps, browserlager eller live-sider.

## Kendte kildefiler og integrationspunkter

| Kilde | Verificeret i filerne | Betydning |
|---|---|---|
| `SkitseBraet-claude.zip` | `index.html`, `install.js`, `sw.js`, `manifest.webmanifest`, tre PNG-ikoner. Service worker: `skitsebraet-shell-2`. | PWA-skal og det målestokstro papir. Worker cacher i dag kun startsiden. |
| SkitseBræt `index.html` | `PX_PER_MM = 4`; `resizeViewport()` kan refitte; `drawLoupe()` kopierer skærmens canvas; `collectTargets()` læser historik, ikke aktive objekter. Mållinje er `kind: 'scaffold'` med `scaffoldTool: 'dimension'`. Den nuværende commit gemmer ikke `scaleDenom` på trinnet. | Mållinje må ikke tælles som stillads. Reparér årsagen i model og rendering, ikke kun UI. |
| SkitseBræt lager og eksport | IndexedDB `SkitseBraet-v3:<seed-id eller pathname>`, databaseversion 1, stores `steps`/`meta`, revisionskontrol. Eksport læser/skriver JSON i `#skitseData`, `version: 1`; den nuværende eksport beholder den aktive historik efter seneste nulstilling. | Bevar gamle filer og databaser. Ændr ikke format, cursor eller konfliktbeskyttelse skjult. |
| `StilladsSkitse-v3(2).html` | `SketchModel`, `FrameHeight`, `BuildingPlan`, `makePlannerUI` og `M.bom()`. Planen har facader, fag, samlinger, mål og geometri i meter. Native projekter eksporteres som `.skitse.json`; portabel HTML har `#sketchSeed`. | Bevar faglig geometri og forretningslogik. Konvertér visningen, ikke fagmotoren. |
| StilladsSkitse lager | `stilladsskitse.v1.project.*`, `stilladsskitse.v1.active`, `stilladsskitse.v1.prefs`, `stilladsskitse.v2.maalekladder.*` i localStorage. Hosted build-tjek henter `build.json`. | En ny adresse kan ikke læse det gamle domænes lager. Lav filimport og backup. Ingen skjulte live-opdateringskald fra portabel HTML. |

SHA-256 for de gennemgåede inputs:
- `SkitseBraet-claude.zip`: `4799b829f739911a4b7dd9a47b5b145c6a0de558bf76da7832b443dd41fdbc43`
- `StilladsSkitse-v3(2).html`: `4bddef0a19a6b53a5ecee0e3162e378fdccd078440adc367ca6ae044f0bc35f1`

## Målarkitektur

- **Én app, ét sagsoverblik og to arbejdsvisninger:** **Tegning** til 2D, papir, annotering og foto. **Stillads** til husmål, facadeeditor, pakkeliste og plan/facade/3D. Hold egne kameraer og gestusmodeller. 3D skal ikke presses ind i papirets 2D-koordinater.
- **Én faglig sandhed:** StilladsSkitse ejer den parametriske plan. SkitseBræt ejer frie objekter, noter, foto og papir. Brug et linket referenceobjekt på arket til at vise en valgt facade eller plan fra den faglige model. Gem linket med plan-ID, visning/facade-ID, placering og målestok. Flytning på arket ændrer placeringen på arket, ikke husmål eller fag. En evt. omdannelse til frie streger skal være en eksplicit løsrevet kopi.
- **Mål:** Konvertér kun i adapteren: `worldPx = meter × 1000 × 4 / scaleDenom`. Ingen afrunding på model- eller eksportgrænsen; afrund kun synlige tal. Angiv eksplicit akser, nulpunkt, retning og hvilken visning en facade tilhører. 3D er forhåndsvisning, ikke målestokstro PDF-kilde.
- **Historik:** En valideret handling opdaterer sit deldokument atomisk. Definér om Fortryd/Gendan gælder den aktive visning, og mærk det tydeligt. Tværgående handlinger, fx indsæt en facade fra en plan, må aldrig gøre et eksisterende link ugyldigt uden synlig status.
- **Distribution:** Codex må organisere kildekoden modulært under udvikling, men det byggede `index.html` skal indeholde al app-CSS og app-JS inline. Kun PWA-elementer markeret `data-pwa` er eksterne. Portabel eksport fjerner dem og rummer begge typer data og alle nødvendige fotos. Ingen CDN, fjernskrifter, runtime-pakker eller netværksafhængig PDF-generator.

## Rækkefølge og stopkriterier

### 0. Fastfrys versioner og mål adfærd
- Læg originalerne urørt i `baseline/`; registrér versions-ID, SHA-256 og filmanifest. Opret integrationsgren og behold en kørbar reference til begge apps.
- Læs **hele** SkitseBræt `index.html`, `sw.js`, `install.js` og `manifest.webmanifest` før første kodeændring. Læs alle dele af StilladsSkitse, der håndterer model, gendannelse, plan, højde, fag, katalog, rendering, lager og eksport. Angiv præcise fil-/funktionshenvisninger i `SOURCE_MAP.md`.
- Gem testprojekter fra begge kilder: SkitseBræt v1-HTML og en IndexedDB-kladde med skalaskift, pixelviskelæder, tomt ark og Gendan. StilladsSkitse JSON, HTML og localStorage med en målekladde, et flersidet hus, hjørnesamling, facade med rettede mål, noter og pakkeliste med manuelt antal. Adskil syntetiske testdata fra brugerens egne.
- Kør mus og simuleret touch i Chromium. Dokumentér reproducerede baseline-fejl separat fra beståede funktioner. **Stop:** Ingen skrivning til originalerne. Ingen appkode før kildekort og testgrundlag er klar.

### 1. Stabiliser SkitseBræt uden integration
- Afgræns rettelser til shell, kamera, chip, skalapinning og rendergrænseflade. Byg en fælles `renderScene` med separate lag til papir, foto, objekter, preview og UI-overlay. Lup: klip cirkel, centrer på `state.currWorld`, tegn scenen direkte ved `camera.zoom × 2.6`. Tegn snap-symbol, ikke snaptekst, mål-mærkater eller HUD, inde i luppen. Foto er billedlag; vektorstregen må ikke tages fra skærmens raster.
- Skel mellem tastatur/visual viewport og reel ændring i orientering/layout. Bevar kameraets zoom og verdenspunkt under fokus. Reserver plads til `#zoomBar`, brug ellipsis på `#snapChip`, respekter safe areas og lave displays.
- Gem `scaleDenom` for nye `scaffold`-objekter, inklusive mållinje-undertypen. For legacy rekonstrueres den ved replay fra den senest gældende `paper`-handling på oprettelsestidspunktet, ellers den oprindelige dokumentstandard. Brug ikke den nu valgte målestok som gæt for gamle objekter. Test eksisterende måltekst særskilt fra beregnet værdi.
- Implementér `skitsebraet-shell-3`: precache `./`, `./install.js?v=2`, `./manifest.webmanifest`, `./icon-192.png`, `./icon-512.png`, `./icon-512-maskable.png`. Godkend status, origin og indholdstype; undgå at cache login-side som app. Aktivér med `skipWaiting()` efter komplet shell; `clients.claim()` og én `controllerchange`-genindlæsning pr. version, men først når brugeren ikke er i gang med en gestus eller et ikke-gemt redigeringsforløb. Ved fejl behold gemte data og fungerende shell. Ryd kun appens egne gamle shell-caches.
- **Stop:** Ingen forskel i gamle projektdata, ingen duplikat-genindlæsning, ingen kamerahop ved tekstfokus og ingen bundkollision ved 320 px eller landscape.

### 2. Indfør den deterministiske objektmodel
- Stabilt ID pr. objekt. Læs historik med `add`, `update`, `delete`, `paper`, `clear`, `photo`, inkl. gamle handlinger via adapter. Brug en deterministisk reducer gennem `historyIndex`, ikke canvas-pixels som datakilde. Migrér til nyt lager navngivet særskilt eller eksplicit, ikke-destruktivt; skriv atomisk, bevar originalhistorik med Gendan og bevar fanekonflikt-/kvotebeskyttelse. Genåbning og gentagen import må ikke skabe dubletter.
- Nye viskelæderstrøg samler de ramte objekt-ID'er i én fortrydelig `delete`-transaktion. `collectTargets()` bruger kun aktuelle synlige geometriobjekter; flyttet objekt kan ikke snappe til sin gamle placering eller sig selv under træk.
- Gamle `eraser`-trin må ikke oversættes til objektsletning. Bevar nøjagtig legacy-visning inkl. kronologi, masker og undo/redo. Test delvist og helt viskede streger. Hvis en gammel maskering ikke kan repræsenteres/tabsløst behandles som redigérbare eller PDF-vektorer, markér den som legacy og dokumentér begrænsningen. Lever ikke en flad raster-PDF under mærket »ægte vektor«.
- **Stop:** Replay, afhugget Gendan-gren, sletning, snap og gem/genåbn består på både gamle og nye fixtures. Ugyldig import ændrer ikke den åbne sag.

### 3. Byg funktionerne i små commits
1. **Vælg:** 18–20 CSS-px hit-radius uanset zoom, øverste hit først, præcis test af linje/bue/streg/tekst. Vis ramme og knapper på mindst 44 × 44 px: Flyt, Duplikér, Slet, Redigér tekst/mål hvor relevant. Træk viser preview og udløser ét `update`; pinch eller annullering ændrer intet.
2. **Tekst:** Flerlinjer, skriftstørrelse i mm på papiret, farve og valgfri kontrastplade. Dansk tekst gemmes som data og må ikke injiceres som HTML. Samme layoutdata til PNG, PDF og HTML.
3. **Oversigt:** Beregn kun fra aktive objekter. Facader: vist antal sektioner, fag pr. sektion og total, dæklag, bredde/højde, fagbredde og summeret facadeareal (bredde × højde). Vis ikke gennemsnitsbredde som faktiske individuelle mål, hvis fag varierer. Trappetårne: antal, løb og tårnhøjder. Bygninger/åbninger: mærk beregningsgrundlag som bruttofacade; vinduer/døre tælles, areal fratrækkes ikke uden eksplicit definition og verifikation. Vis målestok, datakilde og **Kopiér oversigt**; ingen nye styktal, vægte eller priser.
4. **Foto:** Gallerivælger plus kameramulighed, max 2048 px på længste led, komprimer lokalt til JPEG. Gem Blob separat i IndexedDB med referencer fra historikken; eksportér billedet inline i den portable HTML. Ændr ikke kladden, hvis billedet ikke kunne gemmes. Kalibrér ud fra A/B på fotoet: ønsket verdensafstand = `meter × 1000 × 4 / scaleDenom`. Behold A som forankring, skalér ens i begge retninger; afvis sammenfaldende punkter og ugyldige afstande. Fotopanel med gennemsigtighed 10–100 %, placer/flyt, lås, skjul, medtag i PNG/PDF og fjern. Fotos, der bruges af Gendan, må ikke blive slettet af oprydning.
5. **PDF 1.4:** En fælles vektorbeskrivelse for papir, meterlineal, tegningshoved, figurer og mål. PDF-omregning `worldPx × 72 / (4 × 25.4)`; `/MediaBox` fra papirets mm-mål, uafhængigt af viewport/DPR. A3 stående bruger `841.889764 × 1190.551181 pt` før afrunding til bedømmelse. JPEG som billedstream og valgfri transparens med PDF-grafiktilstand. Validér streamlængder og xref som **bytes**, WinAnsi for `æøåÆØÅ × ·`, og tydelig håndtering af tegn uden for kodningen. Vis »Print i 100 % / faktisk størrelse«. Ved blandede objektmålestokke: mærk dem pr. objekt eller vis ensartede målestokke på separate ark; hævd ikke én global målestok.
- **Stop:** Hver funktion er uafhængigt testet. PDF må ikke substitueres med skærmprint eller canvas-snapshot. Medtag en kendt kontrolstreg, fx 100 mm, til fysisk printtest.

### 4. Integrér StilladsSkitse bag adapteren
- Flyt først fagmotoren med eksisterende model-, validerings-, højde- og pakkelistefunktioner uændret. Afgræns DOM, events og stilarter; to hovedvisninger må ikke registrere konkurrerende touch-/tastaturhandlers. Ét projekt kan indeholde en fri tegning, en fagplan eller begge.
- Sammenlign samme input før/efter på plan, facade og 3D samt identiske mål, fag, højdeprofiler, åbninger og pakkeliste. Først derefter tilslut referenceobjektet og import af ældre `.skitse.json`, `#sketchSeed` og `#skitseData` som valideret data. Kør aldrig scripts fra en importeret HTML.
- Hold **skitseoversigt** (geometri og optælling) og **StilladsSkitse-pakkeliste** (oprindelige fagregler) tydeligt adskilt. Tæl en linket facade én gang. Vis originale ubekræftede forslag og åbne punkter som sådan. Vis »Skitsen er ikke en godkendt montageplan«. Ingen nye antagelser om bæreevne, stykantal eller akkord.
- **Stop:** Samme projekt kan gemmes/genåbnes med begge delmodeller. Originalernes data er urørte. Ved ny origin eller mappe sker flytning via eksport/import, ikke løfte om automatisk lageradgang. Hvis eksisterende kladder er bundet til fil eller anden origin, åbnes den gamle app først og projektet eksporteres derfra.

### 5. Aflever først efter regression og rollback-prøve
- Chromium med mus og simuleret touch, portrait/landscape (320, 360, 390 og 430 CSS-px). Test lukket net, PWA-installationssignal, offline kold genåbning efter første online cache, shell-2→shell-3, parallelle faner, lagersvigt, pinch og lup ved alle kanter. Test tegning, markering, move/snap, redigering, sletning og Fortryd/Gendan efter genindlæsning.
- Genåbn den eksporterede HTML som selvstændig fil i frisk browserprofil uden net og uden PWA-filer. Bekræft indlejret foto, noter, aktive objekter, fagplan og nul uventede netværkskald. Validér PNG og PDF med/uden foto, sideformater begge veje, tegningshoved, tekstudtræk og kendt vektorafstand. Test fotokalibrering: fx 2,00 m ved 1:50 skal være 40 mm på papir / 160 verdens-px og vise 2,00 m med mållinje. Gentag efter genåbning.
- Verificér at den gamle version stadig kan åbne sine egne data, og at det nye output kan gendannes fra backup. Ny app åbnes i et særskilt testmiljø som standard. Udgiv ikke oven på live-versionen, før rollback og fysisk telefonprøve er godkendt.
- **Fysisk Samsung/Chrome:** installation fra HTTPS til startskærm, offline åbning, versionsskift med ufærdig kladde, Android-tastatur i projekt/tekst/mål/kalibrering, to fingre og skærmkanter, kamera/galleri (inkl. roterede mobilfotos), del/åbn filer og print ved faktisk størrelse. Simuleret touch er ikke en telefonprøve.
- **Slutleverance:** `SkitseBraet.zip` med `index.html`, PWA-filer og ikoner, plus kort `CHANGELOG.md` med rettelser, objektmodel/lup/PDF/fotolager og uverificerede punkter. Vedlæg testresultater samt backup-/rollbackvejledning. En ZIP kan udpakkes; Chrome-installation kræver, at den udpakkede app serveres på HTTPS (eller localhost til udvikling). Portabel HTML behøver ikke server.

## Første prompt til Codex

> Vedhæftet er denne plan, den originale `SkitseBraet-claude.zip` og den tilsigtede StilladsSkitse-kilde. **Kør kun fase 0 nu.** Begynd med filmanifest og SHA-256; bekræft begge kildebuilds. Læs hele `index.html`, `sw.js`, `install.js` og `manifest.webmanifest` samt StilladsSkitse-modellerne, lagringen og eksport-/importkoden. Gem en urørt baseline. Lever `SOURCE_MAP.md`, en konkret migrations- og regressionsmatrix med de eksisterende formater, og baseline-resultater fra Chromium. Skeln kendte kildefund fra reproducerede fejl. Ingen appkode, ingen deploy og ingen skrivning i originale kladder. Stop efter rapporten; foreslå det mindste sikre første commit til fase 1.

Teknisk reference: [MDN: Service workers og deres livscyklus](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API/Using_Service_Workers).
