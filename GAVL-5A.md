# SkitseBræt 1.0-rc.2 · Gavle ved tagudskiftning

App-commit `b72dd12` på `samlet-sagsapp`. Udgivelseskandidat til fysisk prøve. Se **TERMUX.txt** for udpakning og start.

## Før opdatering

Vent på **Gemt på enheden** i den gamle app. Hent hver sag via **Pakning → Hent hele sagen · redigérbar HTML** og gem en kopi uden for telefonen. Kontrollér en kopi på en separat testadresse via **Sager → Importér / eksportér fil → Åbn skitsefil**. Behold den tidligere appmappe og browserens lager. Stop den gamle server med Ctrl+C. Brug samme adresse, port og Chrome-profil som før ved opdatering. Vent på **Klar til offlinebrug**.

## Ændringer

- Vælg en gavl under **Stillads → Sammensæt fag → Facade** og slå **Gavlkontrol** til for den valgte side. Angiv overkantens kote i meter fra sagens nulpunkt pr. fag. Tom slutkote betyder vandret overkant. Brug begge felter til en skrå overkant. En tom startkote betyder manglende mål. Afkryds **Åbning i skitsen** for et fag uden tegnet overkant.
- Den brune linje viser tagprofilen. Den stiplede linje er 1.000 mm lodret over den. Den blå linje viser den indtastede overkant. Dækkoterne vises separat. Kontrollér placeringerne i **Facade** og **3D**. Rød angiver en for lav overkant, orange en åbning og lilla et manglende mål. Afstande går fra murens start i den valgte sides retning.
- Beregningen deler tagkanten ved knæk, kip, faggrænser og krydsninger. Ved udhæng skal målepunktet være kendt. Når højder kun er angivet ved muren, omfatter resultatet kun strækningen mellem murene. Manglende mål skal afklares, før man kan sammenligne hele tagkanten.
- Valg af gavlkontrol ændrer ingen dele, dæk eller antal. Overkanter gemmes efter gavl og fagets vandrette interval. Tjek dem igen efter ændringer af fag, mål eller højdenul. Tegn en ny overkant, hvis et fag har fået et nyt interval.
- Resultatet gælder udelukkende de tegnede linjer. Det siger intet om stilladsets sikkerhed eller egnethed.

## Samsung S24 Ultra · kort prøve

1. Brug **Ny sag** eller en kopi. Vælg **Tagudskiftning** og rektangel, 12 × 8 m, tagfod 4 m, kip 7,50 m, udhæng 0 og terrænnul 0. Lad centreret kip være slået fra og skriv 3 m fra mur A til kip. Vælg **Stillads → Lav forslag**.
2. Vælg side B og slå **Gavlkontrol** til. Sammenlign med din tegning. Kippen skal ligge 3 m fra sidens start og mållinjen ved 8,50 m. Skriv 9 m i startfelterne, lad slutfelterne stå tomme, sænk første fag til 4 m og markér fag 2 som åbning. Se efter den røde strækning og den orange åbning.
3. Vælg D og slå kontrollen til. Kippen skal ligge 5 m fra denne sides start. Indtast 9 m på alle fag. Sammenlign B og D i **Facade** og drej **3D**. B skal stadig have sine egne markeringer. Sammenlign pakkelisten før og efter.
4. Genåbn fra startskærmen i flytilstand med serveren stoppet. Åbn også en eksporteret HTML direkte fra **Mine filer → Downloads** og kontrollér begge profiler. Print **Printkontrol-A4.pdf** på A4 ved 100 % uden sidetilpasning. Kontrollinjen skal måle 100 mm.

Fysisk Samsung, direkte Android-filåbning og fysisk print er uverificerede. Browserprøverne er beskrevet i **testresultater.json**.

## Opdatering fra den tidligere Termux-pakke

Den tidligere pakke gemte taggeometrien. De manuelle overkanter blev introduceret i 5A. Slå kontrollen til på hver ønsket gavl, når du har åbnet den gamle sag. Hvis den første klarmelding udebliver efter opdateringen, beder appen nu den aktive version om svar igen. Den viser først **Klar til offlinebrug**, når versionen passer.
