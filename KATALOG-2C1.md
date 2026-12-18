# SkitseBræt 2C.1 · privat BOSTA 70-profil

Byg i projektroden med `python -B integration/build_flow.py --profile evidence/bosta70/profile.json`.
Profilen skal vælges udtrykkeligt under bygning. Brug et separat output med
`--out MAPPE` til prøver. Ved en ny privat udgivelse skal shell-versionen
ændres, også når kun kataloget ændres.

Begge dokumenter bruger samme indlejrede profil og opslag fra
`integration/flow/catalog.js`. Profilrevisionen er SHA-256 af de sorterede
profil- og katalogdata. Den beskriver appens datagrundlag og siger intet
om producentens dokumentudgave. En gemt række har fortsat sit eget navn,
ID og antal. Nye og eksplicit ændrede kendte valg får revision. Ældre
rækker uden revision får ingen ved åbning eller redigering af nabodele.

Placerede ukendte og udgåede dele tælles på deres hidtidige placering og
mærkes til afklaring. Valg uden gyldig placering forbliver uden for totalen.
Ingen erstatning eller automatisk montage. Private HTML-eksporter indeholder
kataloget. De skal behandles ligesom den private pakke.

## Særskilt observation om kopiering

Den hidtidige kontrol bruger effektiv længde, derefter fysisk længde og til
sidst betegnelsens længde. I det aktuelle katalog falder 17 poster i gruppen
for dæk og adgang tilbage på betegnelsen. Et opslag i begge afkodede motorer
med en post med nominelt 3.000 mm, uden fysisk og effektiv længde, gav ingen
længdekonflikt på 3 m og en konflikt på 2,5 m. Det dokumenterer eksisterende
adfærd i flow-14 og flow-15. Resultatet beviser ingen kompatibilitet.

## Prøver

Brug kun en ny tom prøvemappe og udpakkede kopier af 5B og 2C.1.
Kør fra projektroden med Playwright, Chromium og Pillow.

```sh
python -B tests/profile_upgrade.py base PRØVEMAPPE NY GAMMEL
python -B tests/profile_upgrade.py verify PRØVEMAPPE NY GAMMEL
python -B tests/update_5b.py NY 14 15 GAMMEL
python -B tests/profile_isolation.py
```

Den syntetiske prøve bygger i et midlertidigt træ uden private kilder.
Den sammenholder profiler i HTML og motor og søger efter kendte interne
markører. Det er ikke en godkendelse af en offentlig udgivelse.
