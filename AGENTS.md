# Arbejdsgang for kodeopgaver

Hver kodeopgave afsluttes med **test → kontrol → push → PR → grønne checks → squash merge → verificeret SHA**.

1. Byg med det fulde BOSTA 70-katalog og kør relevante regressionstests.
2. Kontrollér hele den udgående ændring, herunder genererede filer, indlejret kode og arkiver, for hemmeligheder, persondata og private sager.
3. Push opgavegrenen og opret en PR til den aftalte integrationsgren.
4. Afvent grønne checks. Dokumentér de konkrete testresultater og oplys, hvis GitHub ikke har konfigurerede checks. Stop ved fejl eller risiko for utilsigtet liveudgivelse.
5. Brug squash merge. Kontrollér på GitHub, at integrationsgrenen peger på den fulde nye commit-SHA, og aflever SHA og PR-link.

For `main` kræves PR og grønt **SkitseBraet regression**. Kontrollér før fletning, også ved auto-merge, at GitHub Pages bruger `release` og ingen udgivelse udløses fra `main`. Kun en særskilt aftale om udgivelse må opdatere `release`. Ingen direkte push til `main`.
