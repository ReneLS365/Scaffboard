# Fase 2 · objektmodel og migrering

SkitseBræt gemmer nu tegnehandlinger som en journal med stabilt objekt-ID. Den aktive tegning afledes ved at afspille journalen frem til dens cursor. Lærredet bruges til visning og PNG-eksport. Det bruges ikke til at afgøre, hvilke objekter der er i kladden, eller hvor snap kan fange.

| Handling | Virkning |
| --- | --- |
| `add` | Opretter et objekt med stabilt ID, geometri og stil. Stilladsfigurer og mållinjer beholder målestokken fra oprettelsen. |
| `update` | Erstatter et objekts geometri og stil under samme ID. Opdateret geometri tegnes oven på tidligere blæk. Fase 3 tilføjer værktøjerne til redigering og flytning. |
| `delete` | Fjerner de valgte ID'er. Et viskelæderstrøg samler alle ramte objekter i én handling. Et strøg uden træf opretter intet trin. |
| `paper` og `clear` | Ændrer papir eller nulstiller den aktive tegning. Fortryd og Gendan kan stadig gå tilbage over nulstillingen. |
| `eraser` | Genafspiller en gammel pixelmaske i dens oprindelige rækkefølge. Nye gestus opretter `delete`. |
| `photo` | Bevarer fotooplysninger i journalen. Visning, billedfiler og kalibrering kommer i fase 3. |

Både objekter og snap bruger den aktive journal. Objekter efter cursor, slettede objekter og skjulte legacy-punkter giver ingen snap-mål. Et objekt kan udelukkes fra snap ved sit ID. Ældre penselstregers virkning bevares. Geometriske træf mod bløde penselkanter, ellipser og udviskede områder beregnes med kurveapproksimationer.

## Kladder, import og rollback

- Ved første åbning på samme adresse kopieres den gamle IndexedDB-kladde fra `SkitseBraet-v3:` til `SkitseBraet-v4:`. Kilden læses i en transaktion uden skrivning. Kopien får målestokke og deterministiske ID'er ud fra de oprindelige handlinger. Migreringen overfører både cursor og Gendan-gren.
- Både tegnetrin og cursor gemmes atomisk. Ved fanekonflikt eller skrivefejl kan de lokale ændringer hentes som en HTML-kopi.
- Vælg **Hent tegning → Åbn skitsefil** for at åbne en eksisterende SkitseBræt-HTML som separat kladde. Kun `#skitseData` læses. Den samme fil åbner samme kladde ved gentagen import. **Tilbage til lokal kladde** åbner den oprindelige kladde igen. En fil med en ugyldig handling i Gendan-grenen afvises før skrivning.
- Nye portable HTML-filer bruger `version: 2` og indeholder hele journalen inklusive Gendan. Åbn dem i deres indbyggede app eller importér dem i SkitseBræt fra fase 2. SkitseBræt fra fase 1 kan fortsat læse sin oprindelige v3-kladde og sine v1-eksporter.
- Ved skift af origin eller sti bruges fileksport og import. Til rollback bruges den oprindelige v3-kladde eller en v1-backup. Ændringer lavet i v4 findes i v4-kladden og dens v2-eksport.

## Gamle pixelmasker

En kladde med en aktiv gammel maske viser **Gamle pixelmasker**. Masken genafspilles til lærredet, så tidligere blæk og senere streger bevarer deres rækkefølge. Opdatering af objekter, hvis oprindelige geometri kan være omfattet af en gammel maske, afvises konservativt. De kan slettes som objekter, når viskelæderet rammer en synlig del. En fremtidig vektor-PDF skal håndtere masken tabsløst eller gøre begrænsningen synlig.

## Verifikation

```bash
PYTHONDONTWRITEBYTECODE=1 python tests/phase2.py
```

[Maskinlog](tests/phase2-run.json) viser Chromium-prøverne for v3→v4-migrering, Gendan og grenafkortning, snap, importerede flyttehandlinger, datasikker filimport, parallelle faner, afbrudt skrivning og kold offline-åbning. Den gamle tegning, inklusive maskeret blæk, blev sammenlignet pixel for pixel med originalen før og efter papirskift. Cloud Chromium tillader ikke direkte `file://`-åbning. Den portable fil blev prøvet i en isoleret HTML-rute i offline kontekst. Fysisk telefon og installationsprompt er fortsat uverificerede.
