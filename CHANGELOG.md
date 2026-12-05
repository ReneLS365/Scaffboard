# SkitseBræt · fase 5

- **Offline**. Sagsoverblikket viser »Klar til offlinebrug«, når den aktive service worker, som styrer fanen, har bekræftet samme build som siden. Ved afbrudt installation kan den tidligere version stadig åbne kladden offline.
- **Stillads**. Del-menuen kan hente hele sagen som redigérbar HTML. Gentagen import af den aktive fagplan bevarer dens Fortryd-historik. Ændringer i en linket fagplan opdaterer geometrien på arket, når man vender tilbage til tegningen.
- **Objekter og foto**. Tegningens objektjournal bevarer Fortryd og Gendan. Fotos gemmes separat i IndexedDB. Når en ny handling erstatter en Gendan-gren, fjernes kun fotos uden resterende referencer. Fotopanelet genbruger det tegnede vektorlag ved ændring af synlighed og gennemsigtighed.
- **Lup og eksport**. Touchluppen tegner vektorer ved den aktuelle zoom. PNG og målfast PDF kan eksporteres med og uden foto. PDF har en 100 mm kontrolstreg. Den redigérbare HTML indeholder tegning, foto og fagplan. Eksport giver besked, hvis sagens data overskrider importgrænsen.
- **Uverificeret på fysisk udstyr**. Samsung/Chrome, direkte filåbning på Android og print ved 100 %. Se prøver og vejledning i [fase 5-rapporten](PHASE_5.md).
