# SkitseBræt – Bygning → Stillads → Pakning

Denne selvstændige kopi ligger i `app-flow/`. `app/`, baselinefilerne og de tidligere ZIP-udgaver er uændrede. Gren: `samlet-sagsapp`.

## Brug

Appen åbner med **Tilføj bygning**. Indtast murmål uden udhæng, tagfod, kip og udhæng (også 0). Rektanglets længde og bredde tastes én gang. Fælles højder anvendes straks på sider uden individuelle værdier; **Samme på alle sider · anvend** fjerner sideundtagelser. A–D vælger en side. Gavlenes tagfødder følger de tilstødende langsider. Ved forskellige tagfødder angives kipplaceringen udtrykkeligt.

Under **Stillads** vælges opgave, sider og materielprofil. **Lav forslag** anvender den eksisterende fag- og højdemotor. Plan, Facade og 3D viser samme beregning. **Pakning** viser fag pr. længde, beregnelige dæklag og uafklarede forhold for bygningen i det nye flow. Eksisterende bygninger i en importeret sag har fortsat deres samlede pakkeliste i den oprindelige editor. Ændringer af mål, profiler eller native bygningsdata gør det viste forslag forældet; visninger og pakning blokeres indtil en ny beregning.

**Flere indstillinger** indeholder system, bredde, afstand/reference, faglængder, fælles og individuelle terrænkoter, spindelgrænser, standardindstik og dæk pr. fag/lag. Profiler genbruges på samme browser/origin. Sagens kopi af indstillingerne følger med dens HTML-eksport. Nye sager tilbyder ikke afskåret indstik; gamle sagers valg bevares i den oprindelige editor.

**Sager** viser browserens lokale sager og giver adgang til filimport/-eksport. **Redigér skitse** åbner den bevarede tegneeditor med noter, fotos, frihånd og de tidligere eksportfunktioner. Gamle sager åbnes uden at konvertere eller overskrive deres bygninger. Nye mål i det nye flow tilføjer en bygning; den gamle fagplan kan fortsat redigeres i den oprindelige editor.

## L-hus og afgrænsning

L-hus bruger ydre længde/bredde og indhak bredde/dybde. Side A–F får en udtrykkeligt valgt sidetype; gavle kræver en kipplacering målt langs den pågældende mur. Ingen gavl eller kipplacering udledes alene af L-omridset. Terrænkoter pr. side følger med til spindel- og dækhøjdeberegningen.

L-husets sammenhængende tagflader/skotrender og tagflader med udhæng er ikke modelleret i 3D. Vægge og gavlprofiler vises, og forholdet står under uafklarede punkter. T-hus, U-hus, eget omrids og avancerede specialløsninger er ikke tilføjet til det nye flow. Kameraet er en drejelig modelvisning med zoom, ikke et gåkamera.

Der er ikke tilknyttet producentkataloger. Pakningen viser derfor ikke varenummer- eller komponentantal som verificerede dele. Dæklag vises kun, når højdemotoren kan løse dem; manglende eller uforenelige spindelgrænser står til afklaring. Eksempelgrænser i testene er syntetiske testdata, ikke en anbefalet materielopsætning.

## Byg og test

```sh
PYTHONDONTWRITEBYTECODE=1 python integration/build_flow.py
PYTHONDONTWRITEBYTECODE=1 python tests/building_flow.py
PYTHONDONTWRITEBYTECODE=1 python tests/flow_upgrade.py
```

`tests/building-flow-results.json` indeholder resultaterne. Testene bruger Chromium, mus og simuleret touch. De omfatter 12 × 8 m / 3,20 m / 5,20 m → 26,6°, ændrede mål, fælles visninger, to adskilte sager, mobilbredder 320–430 px, offlinegenåbning, profil, L-hus, terræn, forskudt kip, manuelt specialstillads, Fortryd/Gendan, gamle sager og redigérbar HTML i en frisk browser uden net.

Opdateringstesten starter med den bevarede gamle app. Den kontrollerer både første offlineåbning efter fuld aktivering og fortsat offlinebrug af den gamle app ved en afbrudt installation.

Fysisk Samsung/Chrome, direkte HTML-åbning på Android, fysisk print ved 100 % og to-minuttersforløbet med en bruger på stedet er uverificeret. Ingen udgivelse på live-siden.

## Termux

Hent `SkitseBraet-bygning.zip` til telefonens Download-mappe. Brug en ny mappe, så tidligere appfiler bevares:

```sh
pkg update
pkg install python unzip
termux-setup-storage
mkdir -p ~/skitsebraet-bygning
unzip ~/storage/downloads/SkitseBraet-bygning.zip -d ~/skitsebraet-bygning
cd ~/skitsebraet-bygning
python -m http.server 8765 --bind 127.0.0.1
```

Åbn **http://127.0.0.1:8765/** i Chrome. Behold Termux kørende under første indlæsning. Vent på **Klar til offlinebrug**. Brug samme adresse/port fremover; kladder er knyttet til browser og adresse. Tag en HTML-kopi af vigtige sager. Hvis en server allerede bruger 8765, stop den med Ctrl+C før den nye startes.

Den uændrede tidligere app er med i ZIP-mappen `tidligere-version/`. Den har sit eget app-scope. Importér en eksporteret HTML-sag via **Sager → Importér / eksportér fil**, når du vil flytte den mellem versioner eller adresser.
