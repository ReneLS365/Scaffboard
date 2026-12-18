# SkitseBræt 1.0-udgivelseskandidat · 1.0-rc.1

Bygger videre på opgave 4, `ff1c5d1`. App-commit `243080b` på `samlet-sagsapp`.

## Ændret

- Rettet en fejl, hvor **Klargør offlinebrug** kunne blive stående under en opdatering. Appen kontrollerer igen, når Chromium meddeler et skift, før registreringen følger med. **Klar til offlinebrug** kræver fortsat svar fra den aktive version.
- Offlinepakken har versionsnummer 11. Installationsscriptet har en ny adresse, så en gammel cache ikke leverer den tidligere kontrol ved opdatering.
- Ingen ændringer i sagsformat, katalog, montagevalg, optælling eller PDF-motor. ZIP-filen inkluderer en installations- og backupvejledning, de automatiske testresultater samt et A4-kontrolark fra appens egen PDF-eksport.

## Bestået i Chromium

- Mus og simuleret touch, 320–430 px. Hjørnetræk, Fortryd/Gendan, visninger, gamle kladder og gamle HTML-fildata. Gamle bøjleankre og separate /35- og 190 mm-varianter blev bevaret.
- Håndtællingerne 40 → 64 → 60 → 50 og 52 → 41 → 46 stemte. Pakkelisten og den kopierede tekst var ens for hele sagen og hver facade. De 123 dele i en separat sag blev holdt udenfor.
- Installation og to starter via Chromiums PWA-kommandoer i en isoleret profil. Med serveren stoppet blev sagen oprettet offline, antallet rettet fra 2 til 6 og de 6 genfundet efter fuld browsergenstart.
- Fra opgave 4 på samme adresse beholdt den gamle version kladden efter et afbrudt ikon-download (HTTP 503). Efter fuld opdatering åbnede den nye version offline første gang med samme sags-ID, mål, placeringer og 6 dele.
- 13 digitale PDF-kontroller af A4–A0 og XL med vandret og lodret papir i 1:50 samt stående A4 i 1:100. Både kontrollinje og målestreg målte 100 mm i filen.
- Den samlede berøringsprøve gav 9 → 19 → 14 → 16 stk. på to bygninger. Facaderne gav 5 + 7 + 4 + 0. Tre ankre til afklaring blev holdt uden for totalen. Den ekstra bygning blev indlæst via den validerede sagsmodel.

## Eksport med serveren stoppet

Chromium åbnede de eksporterede HTML-data som en lokal Blob, fordi direkte filadresser er blokeret i testmiljøet. Firefox åbnede selve HTML-filen fra disken. I begge browsere blev ét antal rettet fra 2 til 4. En ny eksport åbnede i en frisk offlinebrowser med 18 stk. mod oprindeligt 16, mål 9,62 × 6,62 m, bevarede placeringer og tre ankre til afklaring.

## Resultater og afgrænsning

- **Automatisk** · 66 beståede kontroller, heraf 44 fra opgave 1–4. Ingen fejlede i den afsluttende kørsel. Se testresultater/release-rc1.json for prøver og tidligere fejl. Klarmeldingen blev desuden afprøvet med en forsinket registrering i en isoleret JavaScript-test.
- **Bestået på fysisk udstyr** · Ingen fysiske prøver er udført.
- **Afventer** · Samsung S24 Ultra med Android-tastatur, Chrome-installation og åbning fra startskærmen i flytilstand, HTML direkte fra Downloads og fysisk print ved 100 %. Chromium bekræftede installation og genstart, men rapporterede ikke selvstændig vinduestilstand i testmiljøet.
