# Firmaets dele – mål og betegnelser

Opdateret 10. december 2026 i det eksisterende katalog under Stillads → Firmaets dele. Der er nu 99 poster: alle 97 oprindelige ID’er/firmanavne er bevaret, og to smalle ståldæk er tilføjet som `company-098` og `company-099`. Den oprindelige akkordseddel bruges som kilde til betegnelser, ikke som bekræftelse af fysiske mål. Priser og lagerantal er fortsat ikke indført.

## Bekræftede montagebredder

Firmaet har bekræftet ét halvdæk, **Hünnebeck ståldæk 300/32, varenr. 427984**.
Det er firmaets 3 m ståldæk med katalog-ID `company-024`. Det oprindelige
firmanavn Ståldæk 300/35 er bevaret til opslag og gamle sager. /32 er
producentens katalogbetegnelse. Firmaets verificerede montagebredde er
**300 mm**. Øvrige halvdæk har fortsat uafklaret montagebredde og producentmatch.

Firmaets heldæk (Gulvplade /70) har verificeret montagebredde **660 mm**.
Producentnummeret er uafklaret. Målene står under effektiv bredde. Fysisk
bredde, effektiv længde, lemdæk og 190 mm-dæk er uændrede. Ingen af disse
oplysninger dokumenterer en kombination af dæk og konsol eller aktiverer
automatisk valg til pakning.

## Kort ændringslog

- Ramme 80/70: fysisk højde **800 mm uden indstik**, kilde **firmaoplysning**. Indstikslængde og effektiv byggehøjde står som **Mål ikke bekræftet**. Højden er ikke brugt som dækkote.
- Alle fem /70-rammer: fysisk **ydre bredde 800 mm**, kilde firmaoplysning. /70 er bevaret i navnet. Første tal i rammebetegnelsen registreres som angivet **højde**, aldrig længde. For 200/70, 150/70, 100/70 og 66/70 er den angivne højde registreret, mens den fysiske højde uden indstik fortsat står ubekræftet; kun 80/70 er oplyst udtrykkeligt som 800 mm uden indstik.
- /70-gulvplader og stigedæk beholder deres navne. Deres fysiske bredde er ikke sat til rammens 800 mm. Betegnelsens breddekode, faktisk dækbredde, ydre rammebredde og effektivt systemmål er forskellige felter.
- De fem Gulvplade …/35 og tre Ståldæk …/35 vises som **halvdæk**, med oprindeligt navn og materiale-/dæktype bevaret. Fysisk bredde er hverken sat til 350 eller 320 mm.
- Smalt ståldæk **2.500 × 190 mm** og **3.000 × 190 mm** er egne varianter med firmaoplyst fysisk længde/bredde og uden gættet producentnummer.
- Alle poster er gennemgået. Ukendte mål står som **Mål ikke bekræftet**. Diagonaler 203 er firmaoplyst til 3 m fag og Diagonaler 200 til 2,5 m fag. Til 2 m fag vælges efter brugerens ønske Gelænder 250 som afstivning og Kipfingerkobling øverst. Det er anvendelsesoplysninger, ikke fysiske diagonallængder eller universelle montageregler.
- Søgning omfatter gamle firmanavne, visningsnavne og aliaser. Kataloget og kilderne følger med offlineappen og redigérbar HTML.
- Rettet en fejl i den selvstændige HTML: en observer forsøgte at tilgå en PWA-statusindikator, som eksporten korrekt havde udeladt.

## Datamodel og kilder

[company-catalog.json](company-catalog.json) er fortsat katalogets eneste datakilde. Hver post har separate `designation`, `physical` og `effective` grupper, hver med `height`, `length` og `width`. `valueMm` er et helt antal millimeter eller `null`; ukendt er aldrig nul. Hvert mål har status, kilde-ID, målereference og felter til dokumentside og producentvarenummer. Indstikslængde ligger særskilt. Breddekoderne /70 og /35 er tekstkoder, ikke fysiske mm-værdier.

Statusserne er **firmaoplysning**, **målt på delen**, **producentdokumenteret** og **uafklaret**. De nye oplysninger er registreret som firmaoplysninger fra samtalen, ikke som vores egen fysiske opmåling. Det ene bekræftede producentmatch er oplyst af firmaet. Mål fra producentdokumenter kræver side og varenummer.

Kataloget bruges til visning, søgning og eksplicit manuel udvælgelse af dele pr. fag/niveau. Kun de valgte antal summeres i den manuelle pakkeliste. Ingen mål føres automatisk over i sagens bygningsmodel, rammesektioner, profilindstillinger eller pakkeberegning. Montageautomatik for uafklarede BOSTA-dele er fortsat slået fra.

## Én liste over manglende mål og fotos

Alle mål afleveres i mm med angivelse af de flader/punkter, der er målt mellem. Ét foto pr. forskellig type med hele mærkningen er tilstrækkeligt til første identifikation; gentag, hvis firmaet har flere udførelser under samme navn.

1. **Ramme 200/70, 150/70, 100/70 og 66/70:** fysisk højde uden indstik. **Alle fem rammer inklusive 80/70:** indstikslængde, typenummer samt afstand mellem tilsvarende dæk-anlægsflader ved samling. De oplyste 800 mm ydre bredde og 80/70-rammens 800 mm uden indstik behøver ikke gentages.
2. **Alle Gulvplade-, Stigedæk- og Ståldæk-varianter /70 og /35:** fysisk længde, bredde, tykkelse/højde og anlæg-til-anlæg-mål samt mærkning. **De to 190 mm-ståldæk:** kun resterende tykkelse/højde, anlægsgeometri og mærkning; længde og bredde er allerede oplyst.
3. **Diagonaler 200/203:** foto af mærkning og endebeslag samt længde mellem fastgørelsespunkterne. **Stige 200/300 og Stigestøtte:** fysisk længde/højde, bredde og mærkning.
4. **Konsol 35/70/100/140 og Hjulkonsoller:** ydre mål, udkragning fra fastgørelsespunkt og beslag/mærkning. **Gelænder 125–300, Tvær Gel. 70, Dob. Tværgelænder, Dob. G, L Rør, B Rør, Fodspark 125–300, Kanthæk 70/200/250/300 og Opskydeligt rækværk:** foto/type og mål mellem fastgørelser samt ydre længde, højde og bredde/dybde.
5. **Kataloggrupperne Dragere, profiler og koblinger samt Rør og forankring:** foto/type for hver udførelse og ydre mål/diameter; for rør/dragere desuden fysisk længde og relevant spænd-/anlægsmål. Firmanavnenes meterangivelser er kun registreret som betegnelsesmål.
6. **Resterende poster** – Strø/trykudligner, Reklameskilt, Grøn skilt, Startprofil til trappe, Alu trappeløb, Gelænder trpl, Dobb bundramme, Tragt, Skaktrør, Alu.bro, Net, Plast, Geda hejs, El hejs, Kegle med/uden fod, Kirkefod, Plader, Planker og Bræt rød/hvid: foto af type/mærkning og de udførelser/størrelser I faktisk bruger. Mål afhængige af udførelsen forbliver uafklarede; for flade varer oplyses længde/bredde og tykkelse, for øvrige dele ydre højde/længde/bredde. Producentmanual bruges efter identifikation til eventuelle montagemål, ikke alene et opmålt ydermål.

## Testresultater

[Katalogtesten](../../tests/company_catalog_dimensions.py) kontrollerer de 99 ID’er, målenheder, kilder, statustyper og søgning.
