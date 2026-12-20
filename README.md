# Scaffboard

Mobil skitseapp med Bygning → Stillads → Pakning, tegneark, facadevisning og 3D. Appen gemmer sager og fotos lokalt og kan eksportere en hel sag som redigérbar HTML.

## Byg og start

Kør i projektroden med Python 3.10 eller nyere. Appen kan bygges uden Git, npm eller netadgang.

```sh
python -B integration/build_flow.py --profile evidence/bosta70/profile.json
python -m http.server 8766 --bind 127.0.0.1 --directory app-flow
```

Åbn [den lokale app](http://127.0.0.1:8766/). Vent på **Klar til offlinebrug**. Ved opdatering skal browserprofil, protokol, værtsnavn, port og sti være de samme som før. Gem først hver sag via **Pakning → Hent hele sagen · redigérbar HTML**. Behold den tidligere servermappe.

### Termux

```sh
python -B integration/package_termux.py
```

Kommandoen bygger fra kilderne i en tom mappe, kontrollerer filerne og skriver `dist/Scaffboard-Termux.zip`. [Vejledning til telefonen](termux/TERMUX.txt). Serveren lytter kun på 127.0.0.1 og kontrollerer filernes SHA-256 før start. Tilbagevenden til tidligere serverfiler gendanner ikke sagsdata.

## Hvor skal jeg ændre noget?

| Område | Kilde |
| --- | --- |
| Tegneark, sagslager, foto, import og eksport | [app/index.template.html](app/index.template.html) |
| Knapper, mål, gavle, kopiering og pakning | [integration/flow](integration/flow) |
| Motor og kobling til sagens lager | [build_engine.py](integration/build_engine.py), [engine_bridge.js](integration/engine_bridge.js), [engine_storage.js](integration/engine_storage.js) |
| Oprindelig motor, der bruges ved hvert byg | [frosset motorgrundlag](baseline/StilladsSkitse-v3.html) |
| BOSTA 70 | [Profil](evidence/bosta70/profile.json), [katalog](evidence/bosta70/company-catalog.json), [mål og kilder](evidence/bosta70/COMPANY_CATALOG.md), [bilag](evidence/bosta70/PRODUCENTLINKS.md) |
| Offlineopdatering | [sw.js](app/sw.js), [install.js](app/install.js), [shell.js](integration/flow/shell.js) |

Redigér kilderne. `app-flow/` og `dist/` gendannes lokalt og er udeladt fra Git. [build_flow.py](integration/build_flow.py) beregner automatisk et ID fra SHA-256 af appens indhold inklusive katalog, motor og service worker før indsættelse af versionsfelter. De første 128 bit skrives som decimaltal af hensyn til ældre installationer. HTML, service worker og ZIP-filens `VERSION.txt` bruger samme ID. Bygget stopper ved manglende eller tvetydige indsætningspunkter.

Service workeren kontrollerer filtype, adresse og SHA-256 for alle seks appfiler før aktivering. Ved afbrudt hentning kan den installerede version fortsat åbnes offline. En åben fane venter med at genindlæse, mens sagen gemmes. Oprydning gælder kun tidligere appfiler med matchende version og sti i Cache Storage. Sager og fotos i IndexedDB berøres ikke. På Termux skal den nye ZIP først pakkes ud og serveres på den hidtidige adresse.

### Kompatibilitet ved navneskift

Appen hedder Scaffboard. Behold den eksisterende installation og adresse. Manifestets `id`, `start_url`, `scope` og ikonfiler er de samme. Browseren kan fortsat vise en tidligere gemt etiket på et installeret ikon, indtil den opdaterer installationsoplysningerne.

- IndexedDB-navnene `SkitseBraet-v4:` og `SkitseBraet-v3:`, præferencen `skitsebraet.prefs.v1` og `skitsebraet.materialProfiles.v1` åbner de eksisterende sager, migreringsdata og indstillinger. Motorens `stilladsskitse.v1.*` og `stilladsskitse.v2.maalekladder.*` bruges til at genkende tidligere fagplaner og kladder.
- `skitsebraet-shell`, `skitsebraet-flow-…`, den tidligere `skitsebraet-shell-…`-variant, versionsbeskeden `skitsebraet-shell-version`, fanenøglen `skitsebraet.reloaded.*` og `skitsebraetCanReload` indgår i protokollen mellem installerede versioner. De bevarer versionskontrol, cacheoprydning og sikker genindlæsning under opdateringen.
- Den indlejrede motor beholder de tekniske mærker `StilladsSkitse-shell` og `stilladsskitse-build`. Eksisterende `.skitse.json`-filer, redigérbar HTML og sagslinks med `?skitse=` bevarer deres formater og adresser.
- Historiske kildefiler, testdata og arkiver bevarer deres oprindelige navne og indhold, så tidligere versioner kan genskabes og testes. Den aktive Termux-bygning skriver `Scaffboard-Termux.zip`. GitHub-tjekket **SkitseBraet regression** beholder det navn, som grenreglerne kræver.

### GitHub og liveudgivelse

1. Indstil GitHub Pages til `release` og `/(root)`. Stop før fletning, hvis Pages bruger `main`, eller hvis en anden arbejdsgang udgiver fra `main`.
2. Kræv pull request og det grønne GitHub Actions-tjek **SkitseBraet regression** på `main` via et aktivt regelsæt uden undtagelser. Tjekket kører `python -B tests/check.py --history` på PR'er til `main` og `release`.
3. Brug squash merge til `main` efter beståede tests. Automatisk fletning kræver, at grenreglerne håndhæver testen. Opdatér kun `release` ved en særskilt beslutning om liveudgivelse.

### Data og faglige grænser

- Bevar de 99 ID’er. 98 dele kan vælges. Gamle bøjleankre bevares som udgåede. De to rørankre kan vælges særskilt.
- Kataloget i tegne- og pakkemotoren skal matche brugerfladen. Revisionsmærket gælder delvalget. Gamle rækker beholder navn og revision ved ændringer af nabodele.
- Valg uden gyldig placering står til afklaring uden for totalen. Ukendte og udgåede dele med placering bevarer antal og markeres.
- Ved kopiering bruges effektiv længde, dernæst fysisk længde og til sidst betegnelsesmål. 17 poster i Dæk og adgang bruger betegnelsesmålet. Det dokumenterer ingen montagekompatibilitet.
- Skitsen er ikke en godkendt montageplan. Automatisk valg af uafklarede BOSTA-dele er slået fra. Se [åbne faglige punkter](evidence/bosta70/REVIEW.md).

## Kontrol før ændringer flettes

Hurtig kontrol kræver Python og Node.js. Den bygger appen to gange, sammenholder Termux-indhold, kontrollerer katalog og motor og tester gavlgeometri og offlinebeskeder.

```sh
python -B tests/check.py --quick
```

Browserprøverne kræver også Poppler (`pdftotext` og `pdftoppm`, pakken `poppler-utils` på Debian), Playwright og Chromium. Brug eventuelt et virtuelt Python-miljø.

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python -B tests/check.py
```

Sæt eventuelt miljøvariablen `CHROMIUM` til en lokal browserfil. Testene bruger lokale servere og midlertidige browserprofiler. De dækker blandt andet tegning, mobilbredder, fotos, samtidige faner, lagersvigt, offlinebrug, gamle tegninger, HTML-geneksport og PDF-mål.

### Historiske prøver

Kør den udvidede kontrol fra en Git-klon med [den oprindelige revision](https://github.com/ReneLS365/Scaffboard/tree/9846699f93b6e612498361d574ca67fe7be1e398) i historikken.

```sh
python -B tests/check.py --history
```

Ved en udpakket kildeudgave kan den oprindelige GitHub-ZIP for samme revision bruges med `--history /sti/til/Scaffboard-main.zip`. Versionerne 6, 7, 8, 11, 12 og 15 kontrolleres med SHA-256 og pakkes kun ud midlertidigt. Brug eventuelt `--jobs 2` på en hurtig maskine. Opdateringsprøverne kører sekventielt.

Før udgivelse på telefonen skal fysisk Samsung/Chrome, kamera, tastatur, genåbning fra Downloads og print ved 100 % kontrolleres særskilt. Kontrollér også opdatering med en gemt sag og genåbning i flytilstand.
