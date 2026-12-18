# Scaffboard · SkitseBræt + StilladsSkitse

**Ny separat bygningsudgave:** [Hent ZIP](SkitseBraet-bygning.zip) · [Flow, test og Termux](BUILDING_FLOW.md). Åbner med Tilføj bygning og fører gennem Bygning → Stillads → Pakning. Kilde i `app-flow/`; den tidligere `app/` er bevaret.

[Hent den samlede ScaffBoard-app](ScaffBoard.zip)

Åbn **Sag** fra tegnearket eller stilladseditoren for at skifte mellem Tegneark, Husmål, Facade forfra, 3D-visning og Pakkeliste i samme sag. **Luk** og **Escape** fører tilbage til arbejdsområdet bag oversigten. **Hent hele sagen som HTML** gemmer tegning, fotos og fagplan i én redigérbar fil.

Pak ZIP-filen ud og servér mappen på HTTPS eller på localhost. Frigivelsesprøven køres fra repositoryets rod med `python tests/phase5.py ScaffBoard.zip`. Den afprøver appfilerne fra arkivet, inklusive områdeskift og offline-genåbning af to separate sager. [Resultater fra den udpakkede app](tests/phase5-run.json).

## Hus og stillads

Vælg **Sag → Husmål**. Indtast bygningens grundform og mål, og angiv tagfod ved hver sides start og slut. Gavlsider har desuden felter til kiphøjde og kippens placering. Under **Fælles højder for huset** kan tagfod og gavlenes kip indsættes samlet og derefter justeres for hver side.

I plantegningen kan en side med stillads åbnes forfra ved at trykke på muren. Brug facadevisningen til at tilpasse fag og dele. Vælg **Kamera → 3D / Fri** for at dreje modellen med mus eller én finger og zoome med hjul eller to fingre. Kameraet er en drejelig modelvisning.

Rektangulære gavlhuse med to modsatte gavle og sammenhængende tagmål vises med tagflader, når der ikke er indtastet udhæng eller ekstra højdepunkter. Øvrige former vises med vægge og gavlprofiler. De oprindelige fagregler og åbne punkter skal stadig gennemgås.

- [Hent appen med husværktøjer](SkitseBraet-hus.zip)
- [Fase 5-udgaven](SkitseBraet.zip)
- [Fase 5, testresultater og tilbageførsel](PHASE_5.md) · [Ændringslog](CHANGELOG.md)
- [Fase 4 og kravstatus](PHASE_4.md)
- [Fase 3 og verifikation](PHASE_3.md)
- [Fase 2 og verifikation](PHASE_2.md)
- [Fase 1 og verifikation](PHASE_1.md)
- [Baseline-resultater](BASELINE_RESULTS.md)
- [Kildekort](SOURCE_MAP.md)
- [Migrations- og regressionsmatrix](MIGRATION_REGRESSION.md)
- [Filmanifest med SHA-256](baseline/SHA256SUMS)
- [Vedhæftet plan](PLAN.md)

## Kør arbejdskopien lokalt

```bash
python -m http.server 8765 --bind 127.0.0.1 --directory app
```

Åbn `http://127.0.0.1:8765/` i Chromium. Se fase 3-rapporten for begge testkommandoer og afhængigheder. Fase 1-prøverne kan køres fra commit `4796aae`.

## Kør referencerne lokalt

**Automatiske prøver.** Kør fra projektroden med Python, Playwright og Chromium. Testen starter en kortlivet loopback-server på en ledig port, bruger friske browserkontekster og opdaterer de syntetiske fixtures og `tests/test-run.json`.

```bash
sha256sum -c baseline/SHA256SUMS
python tests/baseline.py
```

Brug `python tests/baseline.py --chromium /sti/til/chromium` hvis Chromium findes et andet sted. Brug `--only skitse_mouse` eller tilsvarende gruppenavn for en enkelt prøve. Før en ny kørsel kan fixture-filerne kopieres, hvis den nuværende filidentitet eller de aktuelle billeder skal beholdes til direkte sammenligning.

**Manuel reference.** Kør i en ny, lokal browserprofil og vælg en ledig localhost-port. Åbn SkitseBræt på mappens rod-URL, så service workerens navigation matcher dens scope.

```bash
python -m http.server 8765 --bind 127.0.0.1 --directory baseline
```

- SkitseBræt på `http://127.0.0.1:8765/SkitseBraet/`
- StilladsSkitse på `http://127.0.0.1:8765/StilladsSkitse-v3.html`

## Syntetiske testdata

| Fil | Indhold |
| --- | --- |
| [SkitseBræt v1 HTML](fixtures/skitsebraet/drawing-v1.html) | To mållinjer ved 1:50, eget dansk mål, skift til 1:100, delvist og helt maskeret streg |
| [SkitseBræt tomt v1-ark](fixtures/skitsebraet/blank-after-reset-v1.html) | Portabel kopi efter blankt ark ved 1:50 |
| [SkitseBræt IndexedDB-snapshot](fixtures/skitsebraet/indexeddb-v1.json) | Faktiske records med den blanke handling i Gendan-grenen og den aktive tegning ved cursor 7 |
| [SkitseBræt PNG](fixtures/skitsebraet/drawing.png) | Original PNG-eksport til sammenligning |
| [StilladsSkitse JSON](fixtures/stilladsskitse/project.skitse.json) · [HTML](fixtures/stilladsskitse/project-offline.html) | Samme syntetiske fagplan med native og portable eksport |
| [StilladsSkitse localStorage](fixtures/stilladsskitse/localstorage.json) | Aktuel fagplan, målkladde og præferencer som de lokale værdier |
| [StilladsSkitse modelresultat](fixtures/stilladsskitse/model-reference.json) · [Højde](fixtures/stilladsskitse/height-reference.json) | Sammenligningsgrundlag for koordinater, fag, højder, åbne punkter, noter og pakkeliste |
| [Plan](fixtures/stilladsskitse/view-plan.png) · [Facade](fixtures/stilladsskitse/view-front.png) · [3D](fixtures/stilladsskitse/view-iso.png) · [CSV](fixtures/stilladsskitse/packing.csv) | Originale eksporter til visuel og faglig regression |

Den fastfrosne kode er på Git-tagget `phase-0-inputs`.

## Tidligere prøveudgivelse 7

[SkitseBraet-proeve-7.zip](SkitseBraet-proeve-7.zip) indeholder den eksisterende app med manuel sammensætning af fag fra firmaets 99 dele. Se [Termux og afprøvning](PROEVEUDGIVELSE.md) og [ændringslog](CHANGELOG-PROEVE.md). Ingen live-publicering; uafklarede BOSTA-montagevalg er fortsat slået fra.


## SkitseBræt 1.0 · Opgave 2 af 5 · Bygning

[Hent ZIP](SkitseBraet-1.0-opgave-2.zip) · [Start og mobilprøve](BYGNING-OPGAVE-2.md) · [Ændringer](CHANGELOG-BYGNING.md)

Byg med `python -B integration/build_flow.py` og pak med `python -B integration/package_trial.py`. Testprogrammerne i [testrapporten](tests/trial-release-results.json) kan køres med stien til den udpakkede mappe som argument.
