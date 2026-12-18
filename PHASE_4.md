# Fase 4

Sagsoverblikket åbnes med **Sag · Tegning**. **Stillads** åbner Husmål, facadeeditor, plan, 3D og pakkeliste. Begge arbejdsvisninger gemmes i samme kladde med revisionskontrol.

**Tilføj fagplan** læser native JSON eller HTML-seed som data. **Åbn skitsefil** åbner også gamle SkitseBræt-filer og samlede Scaffboard-filer. Den indlejrede fagmotor kommer fra den fastfrosne reference og har en script-hash i sin Content Security Policy.

**Placér på arket** indsætter en reference til den valgte plan eller facade. Referencen viser fag og dækkoter. Placering og målestok tilhører tegningen. Husmål, komponenter og pakkeliste redigeres i Stillads. Gentagne referencer til samme facade optræder én gang i skitseoversigten. En slettet plan eller facade giver en synlig manglende reference.

Fortryd/Gendan gælder den aktive visning. StilladsSkitse har sin oprindelige sessionshistorik. Tegningens journal og Gendan-gren bevares efter genåbning. Gem en åben målkladde før eksport.

## Kontrol og kravstatus

| Oprindeligt punkt | Leverance eller resterende kontrol |
| --- | --- |
| 0 · Originalfiler, SHA-256, kildekort og fixtures | baseline/, SOURCE_MAP.md, BASELINE_RESULTS.md, fixtures/ |
| 1 · Shell, kamera, lup og skalapinning | PHASE_1.md |
| 2 · Objektjournal, migration og gamle pixelmasker | PHASE_2.md og gentaget regression |
| 3 · Markering, tekst, oversigt, foto og PDF | PHASE_3.md og gentagne prøver |
| 4 · Fagmotor, import, referencer og fælles sag | tests/phase4-run.json |
| 5 · Samlet aflevering | Fysisk Samsung/Chrome, filåbning og printkontrol udestår. Den fulde afsluttende skærmstørrelses- og opgraderingsmatrix skal gennemføres før live-erstatning. |

Kør integration/build_engine.py efter ændringer i adapterfilerne. Tests køres med Python, Playwright, Pillow, Chromium og Poppler via tests/phase2.py, tests/phase3.py og tests/phase4.py.

Cloud Chromium blokerer file://. Den portable HTML testes på en isoleret offline-rute. Referencen på arket viser en målfast fagoversigt. Den komplette komponenttegning, husprofil, noter og de oprindelige ubekræftede forslag findes i Stilladsvisningen. PDF-begrænsningerne for gamle pixelmasker, WinAnsi og skyggepenslens sløring er beskrevet i fase 3.

## Backup og tilbageførsel

Hent hele sagen som HTML fra sagsoverblikket før versionsskift. Åbn kopien gennem **Åbn skitsefil** for at gendanne en særskilt sag. På en ny adresse eksporteres først fra den gamle apps adresse og importeres derefter i Scaffboard.

De originale apps ligger i baseline/ og på tagget phase-0-inputs. Fase 3-koden ligger på grenen phase-3-drawing-tools. Brug den tilsvarende versions egen eksport til tilbageførsel. En sag med nye fagreferencer kræver fase 4.
