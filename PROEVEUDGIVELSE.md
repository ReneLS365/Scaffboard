# SkitseBræt – prøveudgivelse 7

14. december 2026 · gren `samlet-sagsapp` · PWA-build `skitsebraet-flow-7`.

Dette er en prøveudgivelse af den eksisterende app med Bygning → Stillads → Pakning. Den er ikke publiceret på live-siden. Tidligere ZIP-udgaver er bevaret. ZIP’en indeholder også det foregående bygningsbuild i `tidligere-version/` som backup. Hvis det skal køres særskilt, bruges en anden serverport, så de to versioners offlinecacher holdes adskilt.

## Start i Termux

Gem `SkitseBraet-proeve-7.zip` i telefonens Download-mappe. Åbn Termux og kør én linje ad gangen:

```sh
pkg update
pkg install python unzip
termux-setup-storage
mkdir -p ~/skitsebraet-proeve-7
unzip ~/storage/downloads/SkitseBraet-proeve-7.zip -d ~/skitsebraet-proeve-7
cd ~/skitsebraet-proeve-7
python -m http.server 8765 --bind 127.0.0.1
```

Tillad adgang til filer, når Android spørger. Åbn derefter **http://127.0.0.1:8765/** i Chrome. Vent på **Klar til offlinebrug**. Lad Termux køre under første indlæsning. Appen kan derefter åbnes offline fra samme adresse i samme browserprofil.

Hvis port 8765 allerede bruges af din tidligere SkitseBræt-server, stop den med Ctrl+C i dens Termux-session først. Brug fortsat samme adresse og port for at bevare adgang til lokalt gemte sager. Hvis du hidtil brugte en anden port, brug den port i både kommando og Chrome. Skift mellem `localhost` og `127.0.0.1` giver forskellige lokale lagre; behold den adresse, du allerede brugte.

Gem gerne en **redigérbar HTML-kopi** af vigtige sager før afprøvning. ZIP’en indeholder appen, ikke telefonens lokale sager. Ryd ikke Chromes webstedsdata. Når du åbner næste gang fra Termux, er de sidste to kommandoer nok.

## Prøv mobilflowet

1. Opret bygningen og træk eventuelt i et hjørne. Fortsæt til Stillads, vælg sider/niveauer og tryk **Lav forslag**.
2. I **Sammensæt fag** står side, faglængde, niveau og kote samlet i den mørke markering. Søg efter fx `anker`, `halvdæk` eller `190`. Vælg del og antal. Delvalget og niveauet bliver stående, når du går til et andet fag.
3. Tryk **Ret** ved en valgt del for at ændre deltype, antal eller anvendelse. **Fjern** fjerner netop den valgte registrering. Pakning viser samlede antal; udvid **Vis placeringer** ved behov.
4. Under **Ret faglængde eller fjern faget** kan du ændre et konkret fag. Uberørte fag beholder deres valg. Ved nye bygningsmål skal forslaget beregnes igen.
5. Valg, som ikke længere kan placeres sikkert, vises med navn, antal, oprindeligt fag/niveau og årsag under **Delevalg kræver stillingtagen**. De er bevaret i sagen, men tælles ikke i den aktive pakkeliste. Vælg et fag/niveau og **Placér…**, eller vælg **Fjern dette valg…**. Begge kræver din bekræftelse med det konkrete valg. Listen bevares ved genåbning og HTML-eksport.
6. Til nye ankervalg findes **Rør anker alu** og **Rør anker stål**. **Bøjleanker (udgået)** findes fortsat i kataloget og i gamle sagers pakkelister, med oprindeligt ID og antal. Ingen automatisk erstatning.

Alle 99 katalogposter er bevaret; 98 kan vælges til nye registreringer. Begge 190 mm-ståldæk og /35-halvdækkene har fortsat hver deres ID og antal. Egne dele kan gemmes på sagen; ankertyper vælges fra kataloget.

## Kort Samsung-tjekliste – fysisk uverificeret

- **Almindelig brug:** Åbn appen i Chrome via Termux. Opret to sager. Indtast mål, træk i et hjørne, vælg dele på to fag og to niveauer, ret et forkert valg og sammenlign Pakning med dine håndtalte antal. Ændr en faglængde, behandl afklaringslisten, luk Chrome og genåbn offline. Kontrollér begge sager.
- **Direkte HTML:** Eksportér sagen, find filen i Downloads og prøv at åbne den direkte på telefonen. Slå nettet fra og kontrollér valg, antal og afklaringsliste. Notér hvilken app Android åbner filen i; en filviser er ikke nødvendigvis Chrome. Denne adgangsvej er ikke verificeret i browserprøven.
- **Fysisk print 100 %:** Eksportér en tegning med en kendt længde og valgt målestok. Udskriv ved faktisk størrelse/100 %, uden tilpasning til siden. Mål den kendte linje med lineal (fx 10 m ved 1:100 = 100 mm) og kontrollér, at tekst og mål ikke beskæres.

## Afgrænsning

Firmaets afstivningsvalg er firmaoplysninger og bruges kun efter et aktivt valg. Automatiske, uafklarede BOSTA-montagevalg er fortsat slået fra. De indtastede rammesektioner bliver ikke automatisk til producentverificerede dækoversider. Konsoller og andre detaljer er skematiske; småbeslag og ankere kan vises med etiketter frem for fysisk detaljerede 3D-modeller. Antal valgte dele er ikke en kontrol af, om opstillingen er komplet. Ingen visning eller pakkeliste er en godkendt montageplan.

Testresultater ligger i `testresultater/`. Browserprøverne er Chromium med mobilbredde og simuleret touch. **Fysisk Samsung/Chrome, direkte åbning af HTML på Android og fysisk print i 100 % er uverificeret.** Den administrerede testbrowser blokerer `file://`; den selvstændige HTML er i stedet afprøvet i en frisk offlinebrowser med HTML-filen leveret lokalt uden netværksafhængigheder.
