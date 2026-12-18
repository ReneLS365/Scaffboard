# BOSTA 70 – dokumentkontrol og oplysninger fra materiellet

Kontrolleret 10. december 2026. **Automatiske montagevalg er fortsat slået fra.** Producentdokumenter er identificeret; brugerens konkrete materiel er endnu ikke identificeret. Der er ikke udstedt en godkendelse af en opstilling.

## Dokumentudgaver

1. Brugerens direkte producentlink er hentet med HTTP 200: [BOSTA 70 Aufbau- und Verwendungsanleitung, april 2019](https://www.huennebeck.com/uploads/files/bosta_70_aufbauanleitung_de_2019-04_2.pdf). 132 PDF-sider, dokumentkode **1100 DE 2019-04-05** på bagsiden. Ændringshistorik s.131 sammenligner med 2018-03. PDF-metadata viser oprettelse 18. april 2019 og ændring 15. maj 2019; disse metadata erstatter ikke den trykte udgavebetegnelse.
2. [Producentens produktside](https://products.huennebeck.com/de/systeme/geruestsysteme/bosta-70/form) linker nu til [BOSTA 70 Aufbau- und Verwendungsanleitung](https://products.huennebeck.com/fileadmin/redakteur/bilder/produkte/Scaffolding_systems/BOSTA_70/DE_BOSTA_70_aufbauanleitung.pdf), **AuV 2046 DE 2024-09-16**. 168 PDF-sider. Ændringshistorik s.165 refererer til 2023-12. Denne udgave er nyere end brugerens link; den er ikke uden videre erklæret anvendelig på alle ældre komponenter.

URL, hentningsdato, PDF-længde, SHA-256 og konkrete afsnitshenvisninger findes i [sources.json](sources.json). Dokumenterne må ikke blandes til én automatisk regelsamling uden kontrol af anvendelsesområde og materiel.

## Identifikation: producentmatch

**Senere firmaoplysninger:** Ramme 80/70 er oplyst som 800 mm uden indstik; /70-rammernes ydre bredde er oplyst til 800 mm. Firmaets /35-dæk er halvdæk uden bekræftet fysisk bredde, og 2.500/3.000 × 190 mm ståldæk er tilføjet. Det ændrer ikke producentnumre eller effektive montagemål. Se den aktuelle [katalogstatus og samlede måleliste](COMPANY_CATALOG.md). De følgende producentnumre er fortsat kandidater til match.

Start med fuld mærkning eller foto af **2 m-rammen, 66 cm-rammen og et normalt dæk**. Kopiér hele teksten/nummeret; hvis der ikke står varenummer, så send hele producent-/typestemplet, eventuelt årstal og eventuel godkendelsesmærkning. Varenumrene her er opslagshjælp, ikke en påstand om, at alle dele har nummeret stemplet samme sted.

| Komponent | Varenumre i vejledningen | Reference |
|---|---|---|
| Let stålramme 200/70 og 66/70 | **652044**, **652064** | 2019 §3.1 s.9; 2024 §5.1 s.13 |
| Ældre stålramme 200/70 og 66/70 | **119000**, **132982** | 2019 §3.1 s.9, angivet som ikke længere fremstillet |
| Aluminiumsramme 200/70 | **410644** | 2019 §3.1 s.10; 2024 §5.1 s.13. En alu-66/70 er ikke identificeret i disse rammeoversigter. |
| Dæk – eksempel ved 2,50 m fag | **437487** (alu-rammetavle 250/70); **531334** (hulprofil 250/32); **427973** (stål 250/32) | 2019 §3.1 s.11–12. Oplys faktisk type, bredde, længde og nummer – eksemplerne er ikke en udtømmende liste. |

For næste kontrol af konsoller/tagkantsikring: find også nummeret på konsol og sikringsdele. Konsol 35: **402599**, **652089** (uden startstykke) eller **652883** (let), 2019 §3.2 s.20–21. Tagkantsikring: **543204** (Dachdeckerpfosten 70), **652875** (70 Q let) eller **544860** (70 Q), s.26–27; beskyttelsesgitter 250: **543330**, s.25. Diagonal for 2,50 × 2,00 m fag: **110020**, §3.1 s.13. Faktiske fagmål skal matches; navne alene kan ikke erstatte identifikation.

## Højder og systembredde

Det tidligere fodmålsscenarie og tilhørende identifikationsspørgsmål er udgået efter brugerens rettelse. Rammesektioner er fortsat kontrolinput, ikke automatisk verificerede dækoversider.

Vejledningen opgiver **systembredde 0,74 m** (2019 §1 s.4 og rammetegning s.9). Det eksisterende generiske profilmål 0,70 m er ikke automatisk ændret: systembredde, dækkets bredde og modellens afstandsreference skal først matches.

## Montageoplysninger registreret, ikke aktiveret

- 2019 §10.4 s.95 omtaler konsol 35 indvendigt på hver belægningseben samt sikringer. Det underbygger, at flere konsolniveauer findes i systemets anvendelser; det er ikke en universel regel for en vilkårlig facade.
- §10.4 s.96 har andre betingelser for konsol 70/70-200, herunder forankring. Disse overføres ikke til konsol 35.
- §12 og §12.1 s.112–113 beskriver tagfangstillads med geometriske betingelser og bestemte sikringsdele/forankring. De er ikke anvendt som generiske danske tagarbejdsregler.
- Dokumentmatch mod det faktiske materiel, relevant godkendelse/anvendelsesområde og danske krav er fortsat åbent. Ingen brochure eller ScaFix-kilde er brugt som montagegrundlag.

## Appændring og kontrol

Den eksisterende app viser nu de to dokumentudgaver og de nødvendige identifikationsoplysninger. Dokumentregistreringen er inline og medtages i redigérbar HTML; der er ingen ny runtime-afhængighed. Automatiske montagevalg er fortsat slået fra. Eksplicit manuelt valgte komponenter kan summeres pr. fag og niveau. Sagsdata får ikke en verificeret kilde ved blot at hente en PDF.
