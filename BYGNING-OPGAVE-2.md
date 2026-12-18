# SkitseBræt 1.0 · Opgave 2 af 5 · Bygning

Bygger videre på prøveversion 7 (`ec9e639`). Appen ligger i ZIP-filens rod. Mappen `tidligere-version` indeholder den tidligere version som backup.

## Start på telefonen med Termux

Gem ZIP-filen i Download. Bevar vigtige sager som redigérbar HTML før versionsskift. Stop en eventuel tidligere server på samme port med Ctrl+C.

```sh
pkg install python unzip
termux-setup-storage
mkdir -p ~/skitsebraet-opgave-2
unzip ~/storage/downloads/SkitseBraet-1.0-opgave-2.zip -d ~/skitsebraet-opgave-2
cd ~/skitsebraet-opgave-2
python -m http.server 8765 --bind 127.0.0.1
```

Tillad filadgang, hvis Android spørger. Åbn http://127.0.0.1:8765/ i Chrome og vent på **Klar til offlinebrug**. Ved opdatering skal du bruge præcis samme adresse, port og browserprofil som tidligere for at finde de lokale sager. Hvis du brugte en anden port, så tilpas kommandoen. Appen behøver ingen internetforbindelse. Næste gang er de sidste to kommandoer nok til at starte serveren.

## Bygning

1. Vælg opgave og grundform. Indtast murmål uden udhæng. L-huset har to ekstra mål til indhakket. Indtast udhæng separat, også når det er nul.
2. I nye sager måles tagfod fra det fælles terrænnul til undersiden af udhænget. Kip måles fra det samme nulpunkt. Nulpunktet er som udgangspunkt kote 0 og kan ændres under **Terrænnul og fælles mål**. Lokale terrænkoter under Stillads forskyder ikke husets fælles målereference. Tidligere sager bevarer deres oprindelige højdereference.
3. Ved tagarbejde skal du vælge centreret kip eller indtaste det vandrette mål fra mur A til kip. Ved udhæng vælger du også, hvor løbet starter. En gavl på 8 m med centreret kip, tagfod 3,20 m og kip 5,20 m giver 26,565° ved løb fra mur. L-husets gavle kræver sidetype og kipplacering langs hver gavl. Her kan løbet bekræftes fra mur. Facadesager kræver ingen kip.
4. Træk i hjørnerne på millimeterpapiret. Brug + og − til zoom, træk i papiret for at panorere, og vælg **Tilpas** for at se hele huset. Snap gælder for træk. Mål skrives i meter med højst to decimaler for murene. Den frie tegning åbnes under **Frihånd og noter**.
5. Tryk **Stillads** og **Lav forslag**. Ved ændrede mål skal forslaget beregnes igen. Kontrollér eventuelle valg til afklaring. De bliver i sagen og medregnes først i Pakning, når de er placeret.

## Samsung-tjekliste · fysisk uverificeret

- Prøv begge grundformer i Chrome. Åbn og luk tastaturet ved zoom, træk et hjørne, brug Fortryd og gå direkte til Stillads. Kontrollér offlinegenåbning.
- Eksportér en redigérbar HTML. Åbn den direkte fra Downloads i flytilstand, kontrollér mål, dele og antal og prøv at ændre et mål.
- Print ved faktisk størrelse, 100 % uden sidetilpasning. Kontrollér en kendt længde med lineal, fx 10 m på en tegning i 1:100 skal være 100 mm.

Browserprøverne anvender simuleret touch. Den administrerede Chromium blokerer direkte file-URL'er. Eksporterne er afprøvet uden server fra de hentede HTML-data i en frisk offlinebrowser. Se de konkrete resultater i mappen testresultater.
