# Fase 5 · frigivelsesprøve

Fase 5 bygger videre på fase 4 ved `6207155`. Browserprøverne brugte syntetiske kladder, en lokal testserver og de syv PWA-filer fra den udpakkede ZIP. Appkode, fagmotor og typografi er indlejret i HTML. PWA-installationen bruger de lokale installationsfiler og ikoner.

## Resultater

| Prøve | Resultat |
| --- | --- |
| Første åbning uden net | Chromium gemte en streg i fase 4, indlæste fase 5 online og ventede på »Klar til offlinebrug«. Alle faner blev lukket. Med netværket afbrudt leverede service workeren den nye HTML byte for byte på første navigation. Kladde, cursor og revision var identiske. |
| Afbrudt opdatering | Sidste ikon fik HTTP 503. Chromium afviste den nye worker. Efter lukning af alle faner åbnede fase 4 med den samme kladde på første offline-navigation. En separat prøve viste, at et igangværende strøg blev gemt før den ene automatiske genindlæsning. |
| Gamle formater og tilbageførsel | Originalens shell-2→shell-3 samt shell-2→fase 5 blev afprøvet. Begge originale apps kunne genåbne deres egne testdata. Gamle pixelmasker, skalaskift, Gendan-gren, native JSON, HTML-seeds, målekladder og pakkelister indgik. |
| Redigering og betjening | Mus, simuleret touch, to fingre, lup i fire hjørner, markering, flytning, snap, tekst, sletning og Fortryd/Gendan. 16 størrelsesprøver omfattede 320, 360, 390 og 430 CSS-px, liggende visning og lave vinduer. Parallelle faner og afbrudt lagring bevarede den gemte kladde. |
| Fagmotor | Fagmodel, hjørner, åbninger, højdeprofiler og pakkeliste matchede originalen. Plan-, facade- og 3D-billeder matchede pixel for pixel på referenceprojektet. |
| PNG og PDF | Med og uden JPEG. Alle seks papirformater blev målt i begge retninger i de eksporterede PDF-filer. Kontrolstregen målte 100 mm i PDF-geometrien. Poppler læste de danske tekster og rasteriserede prøverne. |
| Redigérbar HTML | En sag blev hentet fra Stillads-menuen med JPEG, note, mållinje på 2,00 m ved 1:50 og fagplan. Firefox 153 åbnede filen direkte fra disk i en frisk offlineprofil. Et nyt strøg blev gemt, og PDF-eksporten indeholdt foto, note og mål. Der var nul HTTP-kald. |
| Installation | Chromium 156 læste manifestet og aktiverede service workeren. En simuleret installationshændelse viste knappen og aktiverede prompten én gang. Miljøets Chrome-politik deaktiverer brugerinstallation. Et ægte installationssignal blev ikke observeret. |

31 beståede testgrupper fordelt på den historiske opgradering (3), objektmodellen (6), tegneværktøjer og eksport (6), fase 4-integrationen (3) og fase 5-pakken (13). Chromium-miljøet blokerede direkte `file://` i fire delprøver. Her blev de eksporterede HTML-filer åbnet som eneste ressource i en isoleret offlinekontekst. Den separate lokale filprøve i Firefox bestod.

Rå resultater ligger i [opgraderingsprøven](tests/phase5-historical.json), [objektmodellen](tests/phase5-regression.json), [tegneværktøjerne](tests/phase3-run.json), [fagmotoren](tests/phase4-run.json) og [pakkeprøven](tests/phase5-run.json).

## Kør den udpakkede app

Pak ZIP-filen ud i en tom mappe. Kør denne kommando fra mappen, og åbn `http://127.0.0.1:8765/` i browseren.

```sh
python -m http.server 8765 --bind 127.0.0.1
```

På en telefon kræver PWA-installation en HTTPS-adresse. Åbn **Sag**, og vent på **Klar til offlinebrug** før første start uden net. En eksporteret sags-HTML indeholder selv billeder og appkode.

## Backup og tilbageførsel

1. Gem eller afslut åbne redigeringer. Vælg **Sag → Hent hele sagen som HTML**, og gem filen før et versionsskift. Behold også den tidligere apps egen eksport, hvis du vil kunne arbejde videre i den version.
2. På en ny adresse kan du åbne downloadmenuen og vælge **Åbn skitsefil**. Importér sagskopien, og kontrollér tegning og fagplan. Browserens lokale kladder er knyttet til deres adresse.
3. Ved tilbageførsel til fase 4 kan du hente de syv filer i `app/` fra `6207155` og afprøve dem på en særskilt testadresse. På en eksisterende testadresse skal alle syv filer skiftes samlet. Åbn siden online, lad den tidligere worker overtage, og kontrollér kladden før offlinebrug. Lad browserlageret være intakt.
4. Til det oprindelige SkitseBræt eller StilladsSkitse bruges den versions egen backup. Til en kombineret sag bruges sags-HTML’en, som indeholder begge editorer.

## Fysisk kontrol

Samsung/Chrome, installation til startskærm, direkte filåbning og deling på Android, mobiltastatur, fysisk kamera/galleri og to fingre på telefonen er uverificeret. Fysisk print ved 100 % er også uverificeret. PDF’en har en mærket 100 mm kontrolstreg til måling ved »Faktisk størrelse«.

## Gentag browserprøverne

Fra repositoryets rod kræves Python med Playwright og Pillow, systemets Chromium, Playwrights Firefox og Poppler.

```sh
python -m playwright install firefox
python tests/phase2.py
python tests/phase3.py
python tests/phase4.py
python tests/phase5.py SkitseBraet.zip
```
