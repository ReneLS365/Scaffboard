# SkitseBræt 1.0 · Opgave 4 af 5 · Pakning

Bygger videre på opgave 3 (`8c21f20`). Appen ligger i ZIP-filens rod. Mappen `tidligere-version` indeholder den tidligere version som backup.

## Start på telefonen med Termux

Gem ZIP-filen i Download. Bevar vigtige sager som redigérbar HTML før versionsskift. Stop en eventuel tidligere server på samme port med Ctrl+C.

```sh
pkg install python unzip
termux-setup-storage
mkdir -p ~/skitsebraet-opgave-4
unzip ~/storage/downloads/SkitseBraet-1.0-opgave-4.zip -d ~/skitsebraet-opgave-4
cd ~/skitsebraet-opgave-4
python -m http.server 8765 --bind 127.0.0.1
```

Tillad filadgang, hvis Android spørger. Åbn http://127.0.0.1:8765/ i Chrome og vent på **Klar til offlinebrug**. Ved opdatering skal du bruge præcis samme adresse, port og browserprofil som tidligere for at finde de lokale sager. Hvis du brugte en anden port, så tilpas kommandoen. Appen behøver ingen internetforbindelse. Næste gang er de sidste to kommandoer nok til at starte serveren.

## Pakning

1. Åbn **Pakning**. **Hele sagen** viser de placerede dele fra samtlige gemte fagplaner og bygninger i denne sag. Tallet på hver knap er det registrerede antal dele. Tryk på en facade for at filtrere. Når du åbner Pakning på ny, starter du i **Hele sagen**.
2. Tryk på **Vis placeringer** ved en variant for at se fag, niveau og antal. Fritstående fag uden tilknytning til en bygning tæller med under **Uden facadetilknytning**. Ældre manuelle tillæg uden placering vises særskilt og tæller ikke med.
3. **Til afklaring** viser alle sagens uafklarede valg, også når du ser én facade. Brug **Afklar i Stillads** ved den aktuelle bygnings valg. Vælg fag og niveau, og bekræft placeringen i Stillads. Først nu tæller delen med. Ændrer du bygningsmål, skal forslaget genberegnes før kopiering.
4. **Kopiér pakkeliste** giver en dansk tekst for det valgte udsnit. Hvis browseren blokerer udklipsholderen, vises teksten i et felt. Hold fingeren på den markerede tekst og vælg **Kopiér**.
5. Gem hele sagen med **Hent hele sagen · redigérbar HTML**. En facadeknap afgrænser kun pakkelisten. Den begrænser ikke eksporten.

Listen summerer registreringer. Den dokumenterer ikke, at opstillingen er komplet, kontrolleret eller godkendt. Fysiske mål og montageforhold skal afklares særskilt.

## Samsung-tjekliste · fysisk uverificeret

- Sammenlign Hele sagen og to facader i Chrome. Vis placeringer. Kopiér listen i flytilstand og indsæt den i en note. Tjek antal efter offlinegenåbning.
- Eksportér en redigérbar HTML. Åbn den direkte fra Downloads i flytilstand, kontrollér mål, dele og antal og prøv at ændre et mål.
- Print ved faktisk størrelse, 100 % uden sidetilpasning. Kontrollér en kendt længde med lineal, fx 10 m på en tegning i 1:100 skal være 100 mm.

Browserprøverne anvender simuleret touch. Den administrerede Chromium blokerer direkte file-URL'er. Eksporterne er afprøvet uden server fra de hentede HTML-data i en frisk offlinebrowser. Se de konkrete resultater i mappen testresultater.
