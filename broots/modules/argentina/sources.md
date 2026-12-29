# Argentina: sources

Made by ci/countries.py from sources.json. The level says how far we went ourselves. Sites change: if one is gone, look for its name. No search result here is about your family.

## Searched: a record came back

### General Archive of the Nation: immigrant arrivals search (Archivo General de la Naci\u00f3n: Consulta de antecedentes migratorios)

- id: ar-agn-arrivals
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
- searched for: Surname "Gardel", no years
- result: 313 rows (e.g. GARDELLA, GARDELLINI) with age, nationality, arrival date, ship, port of embarkation. Surname "Gardes", 1893-1893: no results.

### Find a Grave: Argentine cemeteries (volunteer database) (Find a Grave)

- id: ar-findagrave
- link: https://www.findagrave.com/memorial/search
- checked: 2026-12-29
- holds: graves, memorials, headstone photos; Worldwide; used here for Argentina
- kept by: Ancestry (volunteer-contributed)
- search by name: yes
- images of the originals: partly
- access: free; account: none for searching; browser needed
- how: Search by first name, last name and location.
- gaps: Volunteer entries only; no completeness for any cemetery.
- limits: Terms of use not read.
- programs: not stated
- searched for: "Carlos Gardel", Argentina
- result: 3 matches, incl. Carlos Gardel (11 Dec 1890 - 24 Jun 1935), Cementerio de la Chacarita, plot Calle 33 y 6.

## Opened: read, no search carried out

### CEMLA passenger arrivals search (CEMLA \u2013 Centro de Estudios Migratorios Latinoamericanos: Buscador)

- id: ar-cemla
- link: https://cemla.com/buscador/
- checked: 2026-12-29
- holds: passenger arrivals; Arrivals in Argentina
- kept by: CEMLA (Buenos Aires)
- search by name: yes
- access: account: none; browser needed
- how: Enter surname (required), optional first name and date range, solve the CAPTCHA, press Buscar.
- gaps: Coverage years not confirmed from the search page (form default range 1800-1960).
- limits: Every search requires a CAPTCHA: a person must run it. robots.txt is reported (by a second check, 2026-12-29) to disallow Claude bots: do not open the site programmatically.
- programs: terms forbid
- note: No test search: CAPTCHA is not solved by the tool.

### FamilySearch: Argentina, National Census, 1895 (Argentina, censo nacional, 1895)

- id: ar-fs-census-1895
- link: https://www.familysearch.org/es/search/collection/1410078
- checked: 2026-12-29
- holds: census; Argentina, national; 1895
- kept by: FamilySearch; originals at Archivo General de la Nacion
- search by name: yes
- images of the originals: yes
- access: free; account: free; browser needed
- how: Open the collection page, search by name and place, or browse 338,844 images by province and district.
- gaps: Collection page says it includes indexed records and images; completeness of the index not checked.
- limits: Plain scripted requests get HTTP 403. Record viewing normally needs a free account; not created.
- programs: not stated
- note: About page read in a browser without signing in.

### Buenos Aires City Civil Registry: copies of archived certificate documents (Solicitud de copia de documentaci\u00f3n archivada de partidas)

- id: ar-caba-civil-archive
- link: https://buenosaires.gob.ar/tramites/solicitud-de-copia-de-documentacion-archivada-de-partidas
- checked: 2026-12-29
- holds: civil registration attachments; City of Buenos Aires; births from 1959, marriages from 1992, deaths from 1913
- kept by: Government of the City of Buenos Aires
- search by name: no
- images of the originals: partly
- access: account: free; browser needed
- how: Log in to TAD with miBA, start the procedure.
- gaps: Older births and marriages are not offered through this procedure.
- limits: Needs a miBA level 3 account with identity validation and an Argentine ID (DNI).
- programs: not stated
- note: Not usable for most foreigners without a DNI.

### Buenos Aires Province: digital certificate request (Solicitud de Partidas Digitales)

- id: ar-pba-certificates
- link: https://www.gba.gob.ar/REGISTRODELASPERSONAS/solicitud_de_partidas_online
- checked: 2026-12-29
- holds: birth, marriage, death certificates; Buenos Aires province
- kept by: Registro de las Personas, Province of Buenos Aires
- search by name: no
- images of the originals: no
- access: browser needed
- how: Open the page and start the online request.
- programs: not stated
- note: Fees, account requirements and year coverage not yet read.

### Ahira: historical Argentine magazines archive (Archivo Hist\u00f3rico de Revistas Argentinas)

- id: ar-ahira
- link: https://ahira.com.ar/
- checked: 2026-12-29
- holds: magazines; Argentina
- kept by: Instituto Ravignani (project)
- images of the originals: yes
- access: free; account: none; browser not needed
- gaps: Cultural magazines rather than newspapers with notices; limited genealogical value.

### FamilySearch: Catholic Church Records, Buenos Aires (Catholic Church Records, Buenos Aires)

- id: ar-fs-church-1972912
- link: https://www.familysearch.org/en/search/collection/1972912
- checked: 2026-12-29
- holds: baptisms, confirmations, marriages, deaths; Buenos Aires province (as of late 20th century); 1635-2017 (page title says 1635-1981)
- kept by: FamilySearch
- search by name: partly
- images of the originals: yes
- access: free; account: free; browser needed
- gaps: Only part of the records is indexed; browse images otherwise (about 978,000 images for Buenos Aires, 420,000 for Cordoba).
- limits: Record viewing normally needs a free account; not created.
- programs: not stated
- note: Collection page read in a browser without signing in.

### FamilySearch: Catholic Church Records, Cordoba (Catholic Church Records, C\u00f3rdoba)

- id: ar-fs-church-1974182
- link: https://www.familysearch.org/en/search/collection/1974182
- checked: 2026-12-29
- holds: baptisms, confirmations, marriages, deaths; Cordoba province; 1557-1974
- kept by: FamilySearch
- search by name: partly
- images of the originals: yes
- access: free; account: free; browser needed
- gaps: Only part of the records is indexed; browse images otherwise (about 978,000 images for Buenos Aires, 420,000 for Cordoba).
- limits: Record viewing normally needs a free account; not created.
- programs: not stated
- note: Collection page read in a browser without signing in.

## Found: not opened yet, check before you rely on it

### FamilySearch: Argentina, National Census, 1869 (Primer censo nacional 1869)

- id: ar-fs-census-1869
- link: https://www.familysearch.org/en/search/collection/1462401
- checked: 2026-12-29
- holds: census; Argentina as of 1869; 1869
- kept by: FamilySearch; originals at Archivo General de la Nacion
- search by name: yes
- images of the originals: yes
- access: free; account: free; browser needed
- programs: not stated
- note: Known from search results only.

### FamilySearch: Parish registers, Santa Fe (Argentina, Santa Fe, registros parroquiales)

- id: ar-fs-church-1974196
- link: https://www.familysearch.org/en/search/collection/1974196
- checked: 2026-12-29
- holds: baptisms, marriages, burials; Santa Fe province; 1634-2003
- kept by: FamilySearch
- search by name: partly
- images of the originals: partly
- access: free; account: free; browser needed
- gaps: Only part of the records is indexed.
- programs: not stated
- note: From search results; page not opened.

### FamilySearch: Catholic Church Records, Entre Rios (Argentina, Entre R\u00edos, Catholic Church Records)

- id: ar-fs-church-1974185
- link: https://www.familysearch.org/en/search/collection/1974185
- checked: 2026-12-29
- holds: baptisms, marriages, burials; Entre Rios province; 1764-2011
- kept by: FamilySearch
- search by name: partly
- images of the originals: partly
- access: free; account: free; browser needed
- gaps: Only part of the records is indexed.
- programs: not stated
- note: From search results; page not opened.

### FamilySearch: Buenos Aires province civil registration (Argentina, Buenos Aires, Civil Registration)

- id: ar-fs-civil-ba
- link: https://www.familysearch.org/en/search/collection/5000041
- checked: 2026-12-29
- holds: births, marriages, deaths; Buenos Aires province; 1861-2018
- kept by: FamilySearch
- search by name: partly
- access: free; account: free; browser needed
- programs: not stated
- note: From search results only.

### AGN archival description catalogue (AtoM) (Archivo General de la Naci\u00f3n \u2013 AtoM)

- id: ar-agn-atom
- link: https://atom.mininterior.gob.ar/
- checked: 2026-12-29
- holds: finding aids, fonds descriptions; National
- kept by: Archivo General de la Nacion (Argentina)
- search by name: partly
- note: Linked from the AGN research-resources page. On 2026-12-29 https://atom.mininterior.gob.ar/ showed a WAF "Website Not Found" page for an archive browse URL.

### City of Buenos Aires cemeteries (Recoleta, Chacarita, Flores) (Cementerios de la Ciudad de Buenos Aires)

- id: ar-caba-cemeteries
- link: https://buenosaires.gob.ar/cementerio-de-la-chacarita
- checked: 2026-12-29
- holds: burials; City of Buenos Aires
- kept by: Government of the City of Buenos Aires
- gaps: No official online name search was found in one web search; this does not prove there is none.
- note: Ask the cemetery administration.
