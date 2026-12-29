# Argentina: sources

Made by ci/countries.py from sources.json. The level says how far we went ourselves. Sites change: if one is gone, look for its name. No search result here is about your family.

## Searched: a record came back

### General Archive of the Nation: immigrant arrivals search (Archivo General de la Nacion: Consulta de antecedentes migratorios)

- link: https://www.argentina.gob.ar/node/478702
- checked: 2026-12-29
- holds: passenger arrivals; Port of Buenos Aires, sea arrivals; 1882-1937
- kept by: Archivo General de la Nacion (Argentina)
- search by name: yes
- images of the originals: partly
- access: free; account: none; browser needed
- how: Open the page; fill surname and optionally first name, ship, year range (1882-1937); press Consultar; "Ver detalle" gives a PDF certificate and, where digitised, the ledger.
- gaps: Sea arrivals through Buenos Aires only; no river, land or other-port entries. Surname match is by substring. A well-known 1893 arrival (surname Gardes, Carlos Gardel as a child) was not returned, so a negative result does not prove absence.
- limits: The JSON endpoint used by the form (agnbicentenario.mininterior.gob.ar/api/migrante/search) answered a scripted request with a bot-protection page; use the web form, do not bypass. Page content is CC BY 4.0 per footer.
- programs: not stated
- tried: Surname "Gardel", no years: 313 rows (e.g. GARDELLA, GARDELLINI) with age, nationality, arrival date, ship, port of embarkation. Surname "Gardes", 1893-1893: no results.
