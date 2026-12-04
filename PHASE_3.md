# Fase 3 · Redigering og eksport

Åbn **Objekt** i den nederste værktøjslinje for at vælge geometri, placere tekst, se skitseoversigten eller arbejde med baggrundsfotoet. PDF findes under **Hent tegning**.

| Funktion | Adfærd |
| --- | --- |
| Vælg | Et tryk inden for 19 CSS-pixel vælger den øverste synlige geometri. Træk direkte eller vælg **Flyt** og tryk på den nye placering for objektets startpunkt. En afsluttet flytning gemmer ét historiktrin. |
| Tekst og mål | En note kan have flere linjer, millimeterhøjde, farve og hvid kontrastplade. Vælg noten eller en mållinje for at redigere teksten. |
| Skitseoversigt | Optællingen følger den aktive historik. Hver stilladssektion vises med sin egen fagbredde, dæklag, mål og skala. Bygningens bruttoareal er den rektangulære væg under taget. Åbninger tælles separat. **Kopiér oversigt** kopierer resultatet som tekst. |
| Foto | Galleri og kamera bruger browserens filvælger. Appen komprimerer til JPEG med højst 2048 px på længste led. Fotoet har placering, lås, synlighed, opacitet og eksportvalg. Kalibrering fastholder A og skalerer begge akser ud fra den indtastede afstand til B. |
| Lager | Hvert foto er en separat Blob i kladdens IndexedDB. Blob, reference, cursor og revision skrives i samme transaktion. Redigérbar HTML medtager fotos fra hele historikken, inklusive Gendan. |
| PDF | PDF 1.4 bruger papirets fysiske format og de samme tegnemetoder som lærredet til papir og objekter. Fotos bliver JPEG-billedstrømme. Ved forskellige objektmålestokke mærkes stilladsobjekterne hver for sig. Under tegningen ligger en 100 mm kontrolstreg. Print med **100 % / faktisk størrelse**. |

## Kontrol

De seks fase 3-prøver dækker blandt andet touch-annullering, overlappende geometri, tekst, oversigt, fotokalibrering, afbrudt fotolagring, Gendan og genåbning. PDF-prøverne kontrollerer bytepositioner, streamlængder, MediaBox i begge A3-retninger og udtræk af dansk tekst. Poppler har desuden rasteriseret filer med og uden foto. Fase 2-regressionen er gentaget på shell-5.

- [Resultater fra fase 3](tests/phase3-run.json)
- [Gentaget fase 2-regression](tests/phase3-regression.json)

Kør fra projektroden med Python, Playwright, Pillow, Chromium og Poppler:

```bash
PYTHONDONTWRITEBYTECODE=1 python tests/phase2.py
PYTHONDONTWRITEBYTECODE=1 python tests/phase3.py
```

## Afgrænsning

- Gamle pixelmasker bevares i redigérbar HTML og PNG. PDF-dialogen forklarer begrænsningen, når arket indeholder en aktiv pixelmaske.
- PDF bruger Helvetica med WinAnsi. Ved tegn uden for kodningen viser dialogen det pågældende tegn. Skyggepenslens sløring er en lærredseffekt. I PDF vises penslens vektorstreg og opacitet.
- Den selvstændige HTML er prøvet på en isoleret offline-rute. Cloud Chromium blokerer direkte åbning via `file://`.
- Den fysiske Samsung-prøve med kamera, skærmtastatur og filåbning samt måling af kontrolstregen på et fysisk print udestår. StilladsSkitse-adapteren hører til fase 4.
