# Baseline-resultater · fase 0

Begge inputs matcher planens SHA-256. Den kørbare baseline er SkitseBræt 3 med `skitsebraet-shell-2` og StilladsSkitse v3, build `00b112105119`. Kilderne ligger byte-identiske i `baseline/` og er fastfrosset på Git-tagget `phase-0-inputs`. Den lokale integrationsgren indeholder fase 0-materialet. [Kildekort](SOURCE_MAP.md) · [Filmanifest](baseline/SHA256SUMS)

Testen brugte headless Chromium 156.0.8078.79, Playwright, mus og simuleret CDP-touch. De vedhæftede apps kørte fra en kortlivet loopback-server og fik rene browserkontekster og udelukkende syntetiske projekter. Canvas-instrumentering registrerede tegnekald i browseren. Originalfiler, brugerkladder og live-installationer var uden for testmiljøet. [Testkode](tests/baseline.py) · [Maskinlog](tests/test-run.json)

## Reproducerede afvigelser

| Prøve | Resultat |
| --- | --- |
| **SB-05** · præcisionslup | Under touch kaldte luppen `drawImage(viewportCanvas,…)` med viewport-canvas som både kilde og destination og forstørrede udsnittet 2,6×. Måle- og snapoverlays ligger i samme canvas før kopieringen. |
| **SB-06-320-lav** · knapoverlap | Ved 320 × 360 CSS-px gik snap-chippen til x=248,19, mens den vandrette zoombjælke startede ved x=88. Elementerne overlappede også lodret. [Skærmbillede](fixtures/skitsebraet/layout-320x360.png) |
| **SB-07** · zoom ved tekstfokus | På 390 CSS-px bredde, med fokus i projektnavnet og simuleret højdereduktion fra 620 til 310 CSS-px, ændrede fit-kameraet zoom fra 28 % til 9 %. |
| **SB-10-offline** · ufuldstændig shell | Efter første cache og lukning af begge faner åbnede rodnavigationen igen offline med kladden. `CacheStorage` indeholdt kun startsiden. Direkte offline-forespørgsler på installer, manifest og alle tre ikoner fejlede. |
| **SB-11** · snap til udvisket streg | Pixels over en helt udvisket linje var ensfarvede hvide. Hover 2 CSS-px fra det gamle slutpunkt viste stadig »Endepunkt«. |

## Funktioner der bestod

| Prøve | Resultat |
| --- | --- |
| **SB-01** · gamle mållinjer | 159,47 verdens-px ved 1:50 viste 1,99 m både før og efter skift til 1:100 og genindlæsning. Den selvvalgte tekst »Fast mål · æøå« overlevede. |
| **SB-02/03** · maskering, historik og eksport | Delvis og fuld pixelmaskering gav resterende streg samt to hvide kontrolpixel. Canvas var byte-identisk efter genåbning i samme viewport. Gendan viste blankt ark. Ny tegning efter Fortryd afkortede Gendan. Original v1-HTML indeholdt otte aktive trin før reset og ét papirtrin efter reset. PNG var 1839 × 2600. |
| **SB-04** · portabel SkitseBræt-HTML | Ved levering af kun HTML i frisk offline kontekst fik filen identisk canvas og historik. Ingen PWA-elementer og ingen ekstra HTTP(S)-forespørgsler. Filprotokollen er særskilt blokeret i denne Cloud Chromium. |
| **SB-06/08** · normale skærmhøjder og gestus | 320, 360, 390 og 430 CSS-px stående og de tilsvarende liggende viewports viste ingen chipoverlap i den testede konfiguration. Simuleret touch gemte ét linjetrin, pinch ændrede zoom uden et ekstra trin, skærmlås stoppede pinch, og `touchCancel` kasserede preview. |
| **SB-09** · samtidige faner | Den anden fane viste »Ændret i anden fane · hent kopi«. Den første fanes gemte trin og revision var uændrede. |
| **SS-01/02** · fagmodel og pakkeliste | Seks sider i et L-hus plus to frie facader forbundet med 90° hjørne gav otte facader og 25 fag. Bygningsnote, facadenote, manuelt fag og supplerende mål overlevede. Efter JSON-import var alle 28 pakkelinjer identiske, inklusive `foot` +3, 65 pakket, og CSV indeholdt åbne punkter. |
| **SS-03** · visninger | Plan, facade og 3D gav tre forskellige PNG på 2400 × 1616. Den vedhæftede HTML lavede hverken `build.json`- eller worker-kald ved HTTP-start. |
| **SS-04** · målkladde og ugyldig import | Målkladde genåbnede 3,67 m, mens den gemte plan holdt 3,41 m. Forsøg på schema 999 ændrede ingen localStorage-værdier. |
| **SS-05** · portabel StilladsSkitse-HTML | Ved levering af kun HTML i frisk offline kontekst var den genåbnede fagmodel og pakkeliste identiske med forlægget. Ingen ekstra HTTP(S)-forespørgsler. Målkladden var med i localStorage-snapshot, mens de native eksporter kun indeholdt den gemte model. |
| **SS-06** · touch | Ved 390 CSS-px ændrede pinch visningen uden at ændre det gemte projekt. Tryk skiftede mellem facade og 3D. |
| **SS-07** · højde og akser | Modelprøven med 4,12 m dækkote gav 12 cm spindel, rammer på 200 + 200 cm og dækkoter 2,12/4,12 m. Manglende spindelgrænse gav et åbent punkt. Projektionen gav `[2,0]` i plan og `[2,-3]` i facade for prøvepunktet. |
| **G-01** · gendannelse | Begge snapshot-filer blev indlæst i hver sin friske Chromium-kontekst. SkitseBræt gendannede den blanke handling fra Gendan-grenen. StilladsSkitse åbnede både den gemte plan og målkladden med oprindelige værdier. |

## Kildeobservationer og testgrænser

- SkitseBræts scaffold-trin, inklusive mållinjer, mangler `scaleDenom`. SB-01 viser, at originalens kronologiske rasterreplay bevarer målteksten i det prøvede skalaskift. En ny renderer skal bevare denne egenskab ved at udlede skalaen ved oprettelsestidspunktet. [Commit](baseline/SkitseBraet/index.html#L2610)
- Planen nævner hosted versionskontrol. Den findes i StilladsSkitse-koden, og den vedhæftede fil starter den med `portable:true`. SS-03 bekræfter den inaktive netværksgren for denne fil. En eventuel nyere hosted version kræver sit eget kildeinput. [Versionsstart](baseline/StilladsSkitse-v3.html#L4966)
- `file://` returnerede `ERR_BLOCKED_BY_ADMINISTRATOR` for begge portable filer. Playwright leverede hver fil byte-for-byte gennem en isoleret HTML-route i en offline kontekst. Selvstændig offline indlæsning af payload og fravær af yderligere HTTP(S)-kald er afprøvet. Direkte lokal filåbning i Chrome kræver en separat prøve.
- Headless Chromium leverede nul `beforeinstallprompt`-signaler i prøven. Fysisk Samsung/Chrome, det indbyggede Android-tastatur, installation, versionsskift, kamera og fysisk print ligger uden for fase 0. [Regressionsmatrix](MIGRATION_REGRESSION.md)

## Mindste sikre første commit i fase 1

Ret kun layoutet omkring `#snapChip` og `#zoomBar` i en arbejdskopi af SkitseBræt. Reservér plads til zoombjælken, brug safe-area-afstande og kort den synlige chiptekst med ellipsis ved pladsmangel. På lave, smalle skærme kan chip og vandret zoombjælke få hver sin række. Bevar chippens tilgængelige navn og mindst 44 px højde. Brug SB-06-320-lav som fejlprøve, og genkør alle stående og liggende SB-06-prøver. Denne afgrænsning gør første commit uafhængigt af kamera, dataformat og service worker.
