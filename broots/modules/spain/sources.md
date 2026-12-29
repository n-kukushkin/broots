# Spain: sources

Made by ci/countries.py from sources.json. The level says how far we went ourselves. Sites change: if one is gone, look for its name. No search result here is about your family.

## Searched: a record came back

### PARES Migratory Movements (Spanish emigration database) (Movimientos Migratorios Iberoamericanos)

- id: es-pares-migratory
- link: https://pares.cultura.gob.es/MovimientosMigratorios/
- checked: 2026-12-29
- holds: passenger lists, boarding permits, foreigner registers, consular nationality register; Spanish emigrants to Latin America (Mexico, Cuba, Puerto Rico, Dominican Republic, Uruguay, Rosario consulate in Argentina); 19th-20th century, varies by series
- kept by: Spanish Ministry of Culture, State Archives, with Latin American archives
- search by name: yes
- images of the originals: partly
- access: free; account: none; browser needed
- how: Presentation page, tab Search: names, birth year/place, departure, arrival, series.
- gaps: Only the listed series: not all Spanish emigration, and no Buenos Aires port arrivals (use ar-agn-arrivals). Search adds approximate matches automatically.
- programs: not stated
- tried: Surname "Picasso": 211 results including approximate matches (rows with name, birth year and place, place of departure and arrival, image icon on many rows).

### Virtual Library of Historical Newspapers (Biblioteca Virtual de Prensa Historica (BVPH))

- id: es-bvph
- link: https://prensahistorica.mcu.es/es/inicio/inicio.do
- checked: 2026-12-29
- holds: newspapers, magazines; Spain, national and provincial press; 19th-20th century
- kept by: Spanish Ministry of Culture with regional institutions
- search by name: yes
- images of the originals: yes
- access: free; account: none; browser needed
- how: Type words in the top search box with "full text" ticked; filter by library and date.
- gaps: Full-text search over OCR; common words match loosely; only digitised titles.
- limits: Only the first 10,000 results are offered. Plain scripted requests get HTTP 403.
- programs: not stated
- tried: "Ramon y Cajal": 118,988 page results with snippets, JPEG images and PDF links (loose matching of separate words).

### PARES, Spanish Archives Portal (PARES - Portal de Archivos Espanoles)

- id: es-pares
- link: https://pares.cultura.gob.es/inicio.html
- checked: 2026-12-29
- holds: archival descriptions, digitised documents, military, administrative and repression files; Holdings of Spanish State Archives; medieval - 20th century
- kept by: Spanish Ministry of Culture, State Archives
- search by name: partly
- images of the originals: partly
- access: free; account: none; browser needed
- how: Type a name in "Documentos" on the front page; filter by archive and digitisation.
- gaps: Searches archival descriptions, not every name inside documents; most hits in the test were not digitised (6 of 48).
- limits: Plain scripted requests get HTTP 403. A separate HTR text searcher is offered (not tested).
- programs: not stated
- tried: "Santiago Ramon y Cajal": 48 results from the General Administration Archive, National Historical Archive and others, with dates and reference numbers.

### Dokuklik: sacramental registers of the Basque diocesan archives (Dokuklik - Sakramentu erregistroak / Registros sacramentales)

- id: es-dokuklik-sacramental
- link: https://www.artxibo.euskadi.eus/webartxi00-container/eu/ad53aArchivoHistoricoWar/sacramentales/maintSimple?locale=eu
- checked: 2026-12-29
- holds: baptisms, marriages, deaths; Basque Country (dioceses of Vitoria, San Sebastian, Bilbao); 16th/17th century onwards (test returned 1625 onwards)
- kept by: Basque Government with the diocesan archives of Vitoria, San Sebastian and Bilbao
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Front page, Dokuklik menu, sacramental registers: first name, two surnames, town, parish, years.
- gaps: Index entries with parents, town and parish; images not seen in the results list.
- programs: not stated
- tried: Name "Miguel", surname "Unamuno": 100 baptisms, 17 marriages, 15 deaths, with date, person, father, mother, town and parish.

## Opened: read, no search carried out

### Documentary Centre of Historical Memory (Centro Documental de la Memoria Historica (CDMH), Salamanca)

- id: es-cdmh
- link: https://www.cultura.gob.es/cultura/areas/archivos/mc/archivos/cdmh/portada.html
- checked: 2026-12-29
- holds: war and repression files; Spain; mainly Spanish Civil War and dictatorship
- kept by: Spanish Ministry of Culture
- search by name: partly
- images of the originals: partly
- access: free to consult; reproduction terms not read; browser not needed
- note: Portal page read; name search is through PARES, not tested.

### FamilySearch: Spain, Catholic Church Records (Spain, Catholic Church Records, 1307-2005)

- id: es-fs-catholic
- link: https://www.familysearch.org/en/search/collection/1784529
- checked: 2026-12-29
- holds: baptisms, marriages, burials, confirmations; Only the dioceses of Avila, Ciudad Real, Ciudad Rodrigo, Gerona, Lugo, Murcia and Segovia; 1307-2005
- kept by: FamilySearch
- search by name: partly
- images of the originals: yes
- access: free; account: free; browser needed
- how: Search by name or browse about 3.0 million images by diocese and parish.
- gaps: Seven dioceses only.
- limits: Record viewing normally needs a free account; not created.
- programs: not stated
- note: About page read without signing in.

## Found: not opened yet, check before you rely on it

### Hemeroteca Digital, National Library of Spain (Hemeroteca Digital - Biblioteca Nacional de Espana)

- id: es-bne-hemeroteca
- link: https://hemerotecadigital.bne.es/hd/es/advanced
- checked: 2026-12-29
- holds: newspapers, magazines; Spain and Spanish-language press
- kept by: Biblioteca Nacional de Espana
- search by name: yes
- images of the originals: yes
- access: free; account: none; browser needed
- limits: A Cloudflare human-verification check appeared in a browser and scripted requests get HTTP 403: a person must pass it.
- programs: not stated
- note: Search not performed; the check was not completed by the tool.
