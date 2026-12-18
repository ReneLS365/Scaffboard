# SkitseBræt 1.0 · Opgave 3 af 5 · Stillads

Bygger videre på opgave 2 (`c7e9b6a`). Appen ligger i ZIP-filens rod. Mappen `tidligere-version` indeholder den tidligere version som backup.

## Start på telefonen med Termux

Gem ZIP-filen i Download. Bevar vigtige sager som redigérbar HTML før versionsskift. Stop en eventuel tidligere server på samme port med Ctrl+C.

```sh
pkg install python unzip
termux-setup-storage
mkdir -p ~/skitsebraet-opgave-3
unzip ~/storage/downloads/SkitseBraet-1.0-opgave-3.zip -d ~/skitsebraet-opgave-3
cd ~/skitsebraet-opgave-3
python -m http.server 8765 --bind 127.0.0.1
```

Tillad filadgang, hvis Android spørger. Åbn http://127.0.0.1:8765/ i Chrome og vent på **Klar til offlinebrug**. Ved opdatering skal du bruge præcis samme adresse, port og browserprofil som tidligere for at finde de lokale sager. Hvis du brugte en anden port, så tilpas kommandoen. Appen behøver ingen internetforbindelse. Næste gang er de sidste to kommandoer nok til at starte serveren.

## Stillads

1. Vælg opgavetype, indtast bygningsmål og gå til **Stillads**. Vælg sider. Ved facade angiver du ønsket dækhøjde. Ved special angiver du fag og øverste dæk på hver side. Egne rammesektioner og kontrolscenarier findes under **Niveauer og firmaets katalog**. Tryk **Lav forslag**.
2. Vælg facade og tryk på et felt i skitsen. Hver søjle er et fag og hver række et niveau. Tallene er antal valgte dele. På den store tegning betyder fx **B2 · N1** side B, fag 2, niveau 1. **Dele ↕** skifter mellem skitsen og delelisten.
3. Vælg arbejds- eller montageniveau. Rollen gælder samme niveaunummer på bygningens facader og ændrer ingen dele. Søg efter en del, vælg varianten, angiv antal og tryk **Tilføj del**. Brug **Ret** eller **Fjern** ved det enkelte valg.
4. Tryk **Kopiér delevalg**, markér dele og udpeg et eller flere mål i skitsen. Du kan skifte målfacade undervejs. Kontrollér ændringer og konflikter før **Bekræft**. Optagede mål, udgåede ankre og kendte længdekonflikter springes over. Hvert kopieret valg kan rettes selvstændigt. Brug **Fortryd** for hele kopieringen.
5. Kontrollér antal og placeringer i **Pakning**. Valg til afklaring er gemt særskilt og tælles ikke med. Brug **Hent hele sagen** til at gemme en redigérbar HTML.

Fag og niveauer er skitsegeometri. Kopieringen sammenholder dæk med katalogets længder og afstivning med firmaets angivne faglængder. Et sammenfald i længde dokumenterer ikke kompatibilitet. Kontrollér især sikring, forankring og faktiske montagehøjder fagligt. Appen leverer ingen montagegodkendelse.

## Samsung-tjekliste · fysisk uverificeret

- Vælg to facader, flere fag og to niveauer i Chrome. Kopiér til et tomt og et optaget mål, prøv Fortryd og Gendan, og tjek antal efter offlinegenåbning.
- Eksportér en redigérbar HTML. Åbn den direkte fra Downloads i flytilstand, kontrollér mål, dele og antal og prøv at ændre et mål.
- Print ved faktisk størrelse, 100 % uden sidetilpasning. Kontrollér en kendt længde med lineal, fx 10 m på en tegning i 1:100 skal være 100 mm.

Browserprøverne anvender simuleret touch. Den administrerede Chromium blokerer direkte file-URL'er. Eksporterne er afprøvet uden server fra de hentede HTML-data i en frisk offlinebrowser. Se de konkrete resultater i mappen testresultater.
