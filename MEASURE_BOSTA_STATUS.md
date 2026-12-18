# Fælles måleflow og Bosta-kontrol – arbejdsstatus

Arbejdet fortsætter i den eksisterende `app-flow/` på `samlet-sagsapp`. Ingen ny appmappe, editor eller hustype er tilføjet, og intet er publiceret. Den tidligere ZIP er ikke opdateret til en endelig Bosta-udgave.

## Måleflow

Opgave vælges før mål. Facade og specialarbejde kræver ikke kip; native vægsider kan gemmes med `ridge: null`. Nye sager mærkes `measurementMode: terrain-underside`: indtastet tagfod er afstanden fra terræn til udhængets underside, mens motorens h0/h1 er absolutte koter fra fælles nulpunkt. Kip indtastes som kote. Eksisterende sagers absolutte tagfodskoter genfortolkes ikke.

Rektangel vises på et millimeterpapirgitter med separat mur- og udhængsomrids. Alle fire hjørner kan trækkes med mus/touch; rette vinkler bevares, modstående sider opdateres samtidigt, og mål vises på linjerne. Et afsluttet træk giver ét Fortryd-trin; pointercancel ruller trækket tilbage. Den eksisterende sagslagring, native fagmotor og frihånds-/noteværktøjer genbruges. En ændring gør tidligere forslag forældet, før Pakning kan anvendes. Service worker-genstart blokeres under et aktivt hjørnetræk.

Vinkler beregnes geometrisk fra de angivne højde- og vandrette mål, inklusive udhængets vandrette længde i nye sager. De er ikke dokumentation for tagopbygningens tykkelse eller montagebetingelser. Alle indtastede højder skal høre til samme nulpunkt.

## Bosta: kontrolmodel, ikke færdige systemregler

Bosta 70 er startprofil. Rammesektioner kan indtastes som kontrolkæde. Det tidligere fodmålsscenarie er fjernet fra brugerfladen. Hvert fag gemmer samtlige niveauer, koter, dækvalg, arbejds-/montagerolle og ønsker om konsol, kanthæk og diagonalfelter. Samme lag ligger i Facade og 3D. Montagelag får ikke automatisk reduceret rækværk. Dæk kan fravælges særskilt fra rammesektionen.

Dimensionerede konsoller/kanthæk og angivne diagonalfelter tegnes orange stiplet som kontrolgeometri; manglende dimensioner bliver ikke gættet. Scenarierne med konsol øverst, konsoller på flere niveauer  er kontrolinput, ikke universelle regler.

Sikringens top er adskilt fra dækkoten; ukendt sikring mærkes til afklaring. Gamle sager bevarer deres indtastede data.

Automatiske komponentantal for Bosta-kontrolkæder er udelukket både i flowets Pakning og i den eksisterende motors BOM. Lag og ønsker vises særskilt. Bosta-data har `source: null` og status `Til faglig afklaring`; en import kan ikke erklære dem verificerede ved at indsætte en kilde.

## Firmaets sortiment

Det eksisterende firmakatalog indeholder nu 99 poster: 97 bevarede ID’er og to nye smalle ståldæk. Firmanavn, fysiske mål og effektive montagemål er skilt ad med hele mm, kilder og status. Brugerens oplysninger om Ramme 80/70, 800 mm ydre rammebredde, halvdæk og 190 mm-ståldæk er registreret. Katalogmål ændrer ikke sager, profilindstillinger eller beregninger. [Ændringslog, test og én liste over manglende mål](evidence/bosta70/COMPANY_CATALOG.md).

## Åben blokering før færdiggørelse

Systemet er bekræftet af brugeren som Hünnebeck BOSTA 70 rammestillads. Producentens direkte PDF er nu hentet og kontrolleret: april 2019, 1100 DE 2019-04-05. Produktsidens download viser også en nyere udgave: AuV 2046 DE 2024-09-16. Se [dokumentkontrol og konkrete varenumre](evidence/bosta70/REVIEW.md). Den tidligere HTTP 403 er ikke længere en blokering. Det åbne punkt er match mod de faktiske rammer, dæk og tilbehør.

Der er derfor **ingen dokumenterede automatiske Bosta-montagevalg** endnu. Konsoller, tagkantsikring, diagonaler, forankring, effektiv sektion/indstik og relevante danske krav skal stadig underbygges med udgave, afsnit og anvendelsesbetingelser. Denne kontroludgave må ikke mærkes færdig eller som en godkendt montageplan.

## Test

- `tests/measure_flow.py`: simuleret mobil-touch, levende mål, ét Fortryd-trin, facade uden kip, Plan/Facade/3D, forældet pakning, offline-genåbning og mobilbredde.
- `tests/bosta_control.py`: fuld 0,66/2,66/4,66-kæde, montagerolle med uændret rækværk, afvigelse −0,34 m, visninger og redigérbar HTML åbnet i frisk offlinebrowser.
- `tests/building_flow.py`: 11 beståede regressionsgrupper, herunder gamle sager og sagsadskillelse. Felterne vælges nu efter opgavetype, så testene vælger Tagarbejde før redigering af gavle.
- `tests/flow_upgrade.py`: komplet offlineopdatering og afbrudt installation består. Testen åbner en ny kontrolleret fane efter den gamle apps første service worker-aktivering, så testkald ikke kolliderer med den gamle apps automatiske navigation. En særskilt prøve verificerer nu automatisk opdatering fra flow-version 6 til 7 og efterfølgende offlineåbning med sagen intakt.

Alle browserprøver er Chromium. Fysisk Samsung/Chrome og fysisk print er ikke afprøvet. Den tidligere ZIP er bevaret; denne arbejdsudgave findes i `app-flow/` og er ikke publiceret.

## Opdatering efter firmakatalog

PWA-installationskoden genkender nu både `skitsebraet-shell-*` og `skitsebraet-flow-*`. Før rettelsen blev flow-versionernes versionsbesked ignoreret. En allerede indlæst side med samme version genindlæses ikke unødigt. Den oprindelige app i `app/` er uændret; rettelsen bygges ind i den eksisterende `app-flow/`. Tre opdateringsscenarier består: gammel app til bygningsflow, afbrudt installation samt automatisk flow-til-flow-opdatering. Intet er publiceret.

## Aktuel prøveudgivelse

Se PROEVEUDGIVELSE.md. Alle 99 katalogdele kan nu vælges manuelt pr. fag/niveau og summeres særskilt. Dette ændrer ikke uafklarede montagevalg til verificerede regler. Identifikationsspørgsmålet og 19 cm-scenariet er udgået; ingen ny sag kræver dem.
