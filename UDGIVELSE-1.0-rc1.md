# SkitseBræt 1.0-udgivelseskandidat · 1.0-rc.1

App-commit `243080b59145fcdd2f5e2a0a6bad1cb2deba894b` på `samlet-sagsapp`. Appen ligger i ZIP-filens rod. Prøv den først med testdata på en anden port end den, hvor du har dine egne sager.

## Tag backup før en opdatering

1. Åbn din nuværende app i den sædvanlige Chrome-profil. Gå til **Sager**. Åbn hver vigtig sag, vent på **Gemt på enheden**, og vælg **Pakning → Hent hele sagen · redigérbar HTML**. Du kan også vælge **Sager → Importér / eksportér fil → Redigérbar skitse · HTML**.
2. Gem én dateret HTML-fil pr. sag. Gem også en kopi uden for telefonen. Kontrollér en kopi på en separat testadresse via **Sager → Importér / eksportér fil → Åbn skitsefil**. Tjek mål, dele, antal og afklaringer. Behold den tidligere appmappe og den gamle ZIP.
3. Notér hele din gamle adresse inkl. port. Kladder ligger lokalt i browserens lager. Undlad at rydde webstedsdata, afinstallere eller bruge inkognito. Hvis sagerne mangler, så kontrollér først profil og adresse. `localhost` og `127.0.0.1` har separate lagre.

## Installer i Chrome med Termux

Gem **SkitseBraet-1.0-rc.1.zip** i Downloads. Kør de to første kommandoer ved første opsætning, og tillad filadgang, når Android spørger. Brug en ledig port til prøven, her 8766. Udpak i en ny mappe.

```sh
pkg install python unzip
termux-setup-storage
mkdir -p ~/skitsebraet-1.0-rc1
unzip ~/storage/downloads/SkitseBraet-1.0-rc.1.zip -d ~/skitsebraet-1.0-rc1
cd ~/skitsebraet-1.0-rc1
python -m http.server 8766 --bind 127.0.0.1
```

Åbn **http://127.0.0.1:8766/** i Chrome på telefonen. Vent på **Klar til offlinebrug**. Vælg **⋮ → Føj til startskærm → Installer**. Nogle Chrome-versioner viser **Installer app** direkte. Start fra ikonet én gang, mens serveren kører. Ved senere serverstart skal du kun bruge de sidste to kommandoer.

**Ved opdatering fra opgave 4** skal du efter backup lukke den gamle app og stoppe dens server med Ctrl+C i Termux. Start den nye mappe på den oprindelige port, fx `python -m http.server 8765 --bind 127.0.0.1` fra den nye mappe, hvis du brugte 8765. Åbn samme adresse og Chrome-profil som før. Lad serveren køre, indtil appen er genindlæst og viser **Klar til offlinebrug**. Kontrollér sagerne før offlinebrug. Afbrydes opdateringen, så start serveren igen og gentag fra samme adresse. Behold alle kladder.

## Kort prøve på Samsung S24 Ultra

Brug kun en prøvesag eller en kopi. Tallene er til optælling og er ingen montageanvisning.

1. Vælg **Ny sag → Specialstillads** og rektangel. Tast 9 × 6 m, tagfod 4 m og udhæng 0 med Android-tastaturet. Se efter, om planen flytter sig ved tastaturåbning. Træk nederste højre hjørne lidt udad, og notér de nye mål. Tryk **Stillads** én gang.
2. Behold kun side A og B. Skriv `3;3;3` i **Fag** på A og `3;3` på B. Sæt **Øverste dæk** til 4 m på begge. Under **Niveauer og firmaets katalog** skriver du `2;2` i rammesektioner og 4 i ønsket dækoverside. Tryk **Lav forslag**.
3. Vælg A, fag 1, niveau 1. Tilføj 2 **Smalt ståldæk 3000 × 190 mm** og 3 **Rør anker alu**. Brug **Kopiér delevalg**, markér begge og vælg A fag 2 niveau 2 samt B fag 1 niveau 1. Bekræft. **Pakning** skal vise 15 stk. (A 10, B 5).
4. Fjern A fag 2 via **Ret faglængde eller fjern faget**. Forvent 10 stk. og to valg til afklaring. Brug **Afklar i Stillads** og placér kun de to dæk på B fag 2 niveau 2. Kontrollér **12 stk.** (A 5, B 7), heraf 6 dæk og 6 ankre. Tre ankre står stadig til afklaring. Kopiér listen til en note og sammenlign.
5. Hent hele sagen som HTML. Vent på **Gemt på enheden**. Luk appen og alle dens faner, stop serveren med Ctrl+C i Termux og slå flytilstand til med Wi-Fi slukket. Genåbn fra startskærmen, vælg prøvesagen i **Sager**, og kontrollér målene og de 12 stk. Ret et antal, luk og åbn igen.
6. Lad serveren være stoppet. Åbn den oprindelige eksport direkte fra **Mine filer → Downloads** i Chrome. Kontrollér de oprindelige 12 dele og de tre uafklarede ankre. Ret ét antal, hent en ny HTML og åbn den. Hvis Android kun viser en forhåndsvisning eller blokerer filen, så notér det som en mislykket direkte åbning. Prøv separat **Åbn skitsefil** i appen.
7. Udskriv **Printkontrol-A4.pdf** fra ZIP-filen på A4, stående, **100 % / faktisk størrelse**, med **Tilpas til side** slået fra. Mål mellem de to lodrette mærker midt på arket. 5 m i 1:50 skal være **100 mm**. Notér det faktiske mål. Hvis printdialogen kun tilbyder automatisk skalering, afventer kontrollen en printdialog med faktisk størrelse.

## Teststatus

Se **CHANGELOG.md** og **testresultater/release-rc1.json** for de udførte prøver. Ingen fysiske prøver er bekræftet. Notér telefonens Android- og Chrome-version, resultat pr. trin og eventuelle fejl, før versionen kan kaldes endelig.
