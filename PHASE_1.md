# Fase 1 · SkitseBræt

Arbejdskopien ligger i `app/`. Den originale fase 0-reference ligger i `baseline/` på tagget `phase-0-inputs`. [Kildekort](SOURCE_MAP.md)

| Ændring | Verifikation |
| --- | --- |
| Snap-chippen reserverer plads til zoomknapperne. På lave, smalle skærme har chip og zoomknapper hver sin række. Chiptekst afkortes med ellipsis ved pladsmangel. | **F1-03** prøver 16 viewports, inklusive den tidligere overlappende 320 × 360 CSS-px, med mindst 44 px chiphøjde. |
| Tastatur- og visual viewport-ændringer fastholder zoom og det verdenspunkt, der ligger under det visuelle centrum. Fit-kamera kan stadig refitte ved layoutrotation. | **F1-04** måler kameraets transform ved fokus og 620→310→620 px. |
| Nye stilladsfigurer og mållinjer gemmer `scaleDenom`. Historiske trin får deres målestok via afspilning af den gældende papirhandling. Egen måltekst bevares. | **F1-01/02** indlæser den oprindelige v1-kladdes metadata og trin uændret, sammenligner canvas og genåbner gamle og nye mål. 160 verdens-px ved 1:50 vises som 2,00 m. |
| Luppen bruger scenens papir, afspiller geometri i egen zoom og tegner preview og snap-symbol. Legacy-viskelæder kompositteres på et separat gennemsigtigt blæklag. Hovedvisning og PNG bruger fortsat dokumentets eksisterende rasterblæk. | **F1-05** registrerer vektorkald og legacy-udviskning ved 2,6× viewportens zoom ved fire kanter. Vektorlaget hentes ikke fra viewporten, og mållinjens tekst tegnes ikke i luppen. |
| Shell-3 henter seks ressourcer, validerer respons, origin og indholdstype og kontrollerer HTML-markører, manifest og PNG-signaturer. Klienten venter med versionsgenindlæsning til efter gestus, skrivekø, dialoger og ugemt måltekst. | **F1-06–09** prøver afvist loginrespons, genåbning med shell-2, opgradering til shell-3, kold offline-åbning, og udskudt enkeltgenindlæsning under ugemt måltekst og aktivt pennestrøg. |

## Kør

```bash
PYTHONDONTWRITEBYTECODE=1 python tests/phase1.py
```

Testen starter sin egen localhost-server og bruger adskilte Chromium-kontekster. `tests/phase1-run.json` gemmer resultaterne. En manuel test kan serveres med `python -m http.server 8765 --bind 127.0.0.1 --directory app` og åbnes på `http://127.0.0.1:8765/`.

## Testgrænser

- Ved skift fra original shell-2 kan en allerede åben fane fortsætte med den gamle klientkode. Den nye klient aktiveres ved almindelig navigation. Versionsgenindlæsningen kræver den nye klients kendskab til gestus og skrivestatus.
- Pakken bruger det eksisterende v1-format med et valgfrit felt på nye stilladstrin. Originale historiktrin og IndexedDB-schema har fortsat deres oprindelige form. Der er fortsat ingen objektmodel eller integration af StilladsSkitse i arbejdskopien på dette trin.
- Cloud Chromium blokerer `file://`. Portabel v1-reeksport blev genåbnet i en isoleret HTML-route i frisk offline kontekst med identiske pixels og uden yderligere HTTP(S)-kald. Fysisk telefon, Android-tastatur og Chrome-installationsprompt kræver fortsat afprøvning.
