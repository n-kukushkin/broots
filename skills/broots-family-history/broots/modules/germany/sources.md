# Germany: sources

Made by ci/countries.py from sources.json. The level says how far we went ourselves. Sites change: if one is gone, look for its name. No search result here is about your family.

## Searched: a record came back

### CompGen WWI Casualty Lists of the German Empire (Verlustlisten Deutsches Reich 1. Weltkrieg)

- id: de-compgen-verlustlisten
- link: https://des.genealogy.net/eingabe-verlustlisten/search
- checked: 2026-12-29
- holds: military casualty lists, place of birth or residence, unit, casualty status; German Empire in its 1914-1918 borders, incl. areas now Polish, French, Lithuanian, Russian; 1914-1919
- kept by: CompGen (Verein fur Computergenealogie)
- search by name: yes
- images of the originals: partly
- access: free; account: none; browser not needed
- how: Open the search page, enter Last name and First name, press Search; result table gives place, list, unit, status, list page and date
- gaps: Volunteer index of printed lists; only soldiers who appeared as casualties; spelling as printed (nobility particles may be separate)
- limits: HTML form, needs a session cookie; robots.txt disallows only /search/suggest/; do not bulk-download
- programs: not stated
- searched for: lastname=Schmidt, firstname=Karl
- result: page reported 4956 entries with place, unit, status, list date and page (e.g. Kraatz-Schmidt Karl, Brandenburg, IR 29, 1915-01-03)
- note: Other genealogy.net hosts (wiki, gravestones, address books, compgen.de) sit behind an Anubis anti-bot check and were not opened

### Geneteka vital records index (Polish Genealogical Society) (Geneteka - Polskie Towarzystwo Genealogiczne)

- id: pl-geneteka
- link: https://geneteka.genealodzy.pl/
- checked: 2026-12-29
- holds: birth index, marriage index, death index; Present-day Poland incl. former German provinces (Posen, West/East Prussia, Silesia, Pomerania), also Ukraine, Belarus, Lithuania
- kept by: Polskie Towarzystwo Genealogiczne
- search by name: yes
- images of the originals: partly
- access: free; account: none; browser not needed
- how: Choose province > Births/Marriages/Deaths > enter surname and years > open row icons for archive or scan link
- gaps: Volunteer indexes, parish by parish; former German areas unevenly covered (very few West Pomeranian entries); search also returns phonetic variants
- limits: Protected database under Polish law; robots.txt asks Crawl-delay 120 s; no bulk extraction
- programs: not stated
- searched for: Surname Schmidt, province 15wp (Greater Poland), births 1880-1881
- result: 42 records returned (incl. variants such as Szmitt; e.g. Krobia 1880 act 133)
- note: Essential for ancestors from territories Germany lost in 1920 and 1945

### Bremen Passenger Lists database (Bremer Passagierlisten)

- id: de-bremen-passenger-lists
- link: https://www.public-juling.de/passagierlisten/?lang=en
- checked: 2026-12-29
- holds: passenger name, home town, ship, departure date, destination; Departures from Bremen/Bremerhaven (emigrants from Germany and Central/Eastern Europe); 1832-1939 (complete series only 1907/08, 1913/14, 1920-1939)
- kept by: Project with Bremen Chamber of Commerce and Bremen Staatsarchiv
- search by name: yes
- images of the originals: no
- access: free; account: none; browser not needed
- how: Open database > Family name > Search (exact or Soundex); also by ship, date, destination, home town
- gaps: Most lists before 1920 are lost
- limits: Copies of originals from the Chamber of Commerce archive
- programs: not stated
- searched for: Family name 'Grosz'
- result: results include Anna Grosz from Homolicz, ship Gotha, 14 Nov 1908, Bremen to Buenos Aires; database states 738102 entries
- note: Reached from passagierlisten.de; key source for Germany-Argentina route. Gaps confirmed by Bremen State Archive guide https://www.staatsarchiv.bremen.de/sixcms/media.php/13/Leitfaden%2BAuswanderungsquellen%2B2026-02-27.pdf

## Opened: read, no search carried out

### Archion Protestant church book portal (Archion Kirchenbuchportal)

- id: de-archion
- link: https://www.archion.de/de/
- checked: 2026-12-29
- holds: baptisms, marriages, burials, other parish registers; Germany (Protestant parishes), parts of former eastern territories
- kept by: Kirchenbuchportal GmbH (Protestant church archives)
- search by name: partly
- images of the originals: yes
- access: paid: EUR 19.90 for 30 days, EUR 52.20 for 90 days, EUR 178.80 for 365 days; browsing the holdings list is free; account: paid; browser needed
- how: Start page > search by place > choose archive and parish > see which books are online > buy a pass to view images
- gaps: Catholic registers are not there; coverage varies by regional church; text recognition and transcriptions cover only part of the books
- limits: Full use requires registration with name, e-mail and country
- programs: not stated
- note: Home page states over 200,000 church books from more than 25 archives

### Matricula Online parish registers (Matricula Online)

- id: de-matricula
- link: https://data.matricula-online.eu/de/bestande/
- checked: 2026-12-29
- holds: baptisms, marriages, burials; Germany (mainly Catholic dioceses), Austria, Luxembourg, Slovenia, Serbia, Bosnia and Herzegovina, parts of Italy, Poland, Switzerland
- kept by: ICARUS
- search by name: no
- images of the originals: yes
- access: free; account: none; browser needed
- how: Fonds > Germany > diocese > parish > register > browse page images
- gaps: Only participating archives; legally protected books are not shown
- limits: robots.txt disallows Claude bots (reported by another project session on 2026-12-29) and excludes /browse/ and /viewer/churchRegister/: do not open programmatically; use by a person in a browser only. Images CC BY-NC-ND 2.0, no commercial reuse
- programs: terms forbid
- note: JavaScript required for viewer; level reflects pages read before the robots restriction was noted

### Hessian Civil Registration Archive (digitised duplicate registers) (Hessisches Personenstandsarchiv (Arcinsys, LAGIS))

- id: de-hessen-civil-registers
- link: https://arcinsys.hessen.de/arcinsys/start
- checked: 2026-12-29
- holds: civil birth registers, civil marriage registers, civil death registers; Hesse; 1874/1876 onwards, within legal closure periods
- kept by: Hessisches Landesarchiv
- search by name: no
- images of the originals: partly
- access: free; account: none; browser needed
- how: Arcinsys > State archives > Staatsarchiv Marburg > Personenstandsarchiv (fonds 900-926) > county > registry office > register type > Detailseite > thumbnail opens DFG viewer
- gaps: Registers are not name-indexed; only those with a thumbnail are online; the place of the event must be known
- limits: Closure periods: births 110 years, marriages 80, deaths 30
- programs: not stated
- note: Confirmed from the archive's English leaflet https://landesarchiv.hessen.de/sites/landesarchiv.hessen.de/files/2026-02/researching_digitized_civil_registers.pdf

### Civil registry offices and the Civil Status Act (access rules) (Standesamt; Personenstandsgesetz (PStG) \u00a7\u00a7 5, 62)

- id: de-pstg-standesamt
- link: https://www.gesetze-im-internet.de/pstg/__62.html
- checked: 2026-12-29
- holds: birth, marriage, death certificates and register entries; Germany; 1874/1876 onwards
- kept by: Municipal registry offices; law text by Federal Ministry of Justice
- search by name: no
- images of the originals: no
- access: paid: fees set by each state; account: none; browser not needed
- how: Identify place of event > find competent Standesamt or, for closed periods, the archive > written request with proof of descent
- gaps: No central index; request goes to the registry office of the place of the event; older registers move to municipal or state archives after the retention periods (\u00a7 5)
- limits: Certificates for the person, spouse, partner, ancestors and descendants; others need a legal interest
- programs: not stated

### Arolsen Archives online archive (Arolsen Archives - International Center on Nazi Persecution)

- id: de-arolsen
- link: https://collections.arolsen-archives.org/
- checked: 2026-12-29
- holds: concentration camp documents, forced labour records, DP files, tracing files; Germany and occupied Europe; victims of persecution, forced labourers, displaced persons; 1933-1950s
- kept by: Arolsen Archives
- search by name: yes
- images of the originals: yes
- access: free; account: none; browser needed
- how: Open online archive > enter name in search > filter persons > open document
- gaps: Persecution-related only; not all holdings are name-indexed
- limits: Online archive is a JavaScript app; its terms dialog was not accepted on the owner's behalf; institution closed for enquiries 21 Dec 2026 - 1 Jan 2027
- programs: not stated
- note: Over 40 million documents per the institution's own page

### Federal Archives Memorial Book (Jewish victims of persecution) (Gedenkbuch - Bundesarchiv)

- id: de-bundesarchiv-gedenkbuch
- link: https://www.bundesarchiv.de/gedenkbuch/
- checked: 2026-12-29
- holds: victim entries: birth, residence, deportation, death; German Reich (Jewish residents); 1933-1945
- kept by: Bundesarchiv
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Open > Suche im Gedenkbuch > name > result list > entry
- gaps: Jewish victims from Germany only
- limits: apps.bundesarchiv.de/robots.txt disallows all automated access; CSV export of result lists is offered to users
- programs: terms forbid
- note: Not searched by script because of robots.txt; program_access value reflects robots.txt, not a read of legal terms

### Poznan Project marriage index (Poznan Project)

- id: pl-poznan-project
- link: https://poznan-project.psnc.pl/
- checked: 2026-12-29
- holds: marriage index: Catholic, Protestant, civil registry; Historical Greater Poland (Prussian Province of Posen); 1800-1899
- kept by: Volunteer project (L. Bielecki), search engine hosted by PSNC
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Start page > surname search or extended search (groom and bride)
- gaps: About three quarters of marriages of the period, per the site
- limits: Results load by script
- programs: not stated
- note: Over 1 million records per the site

### BaSIA Database of Archival Indexing System (BaSIA (WTG Gniazdo))

- id: pl-basia
- link: https://basia.famula.pl/en/
- checked: 2026-12-29
- holds: indexed civil and church records from state archives; Greater Poland and other former Prussian areas
- kept by: Wielkopolskie Towarzystwo Genealogiczne Gniazdo
- search by name: yes
- images of the originals: partly
- access: free; account: none; browser needed
- how: Enter first and last name, relation, years, place radius
- gaps: Indexed units only
- programs: not stated
- note: Interface in Polish, German, English, French

### Federal Archives finding aid and military personnel records (Bundesarchiv - invenio; Abteilung PA)

- id: de-bundesarchiv-invenio
- link: https://www.bundesarchiv.de/im-archiv-recherchieren/
- checked: 2026-12-29
- holds: finding aid, military personnel and casualty files, NSDAP membership cards, restitution and migration files; Germany; 1871-present
- kept by: Bundesarchiv
- search by name: partly
- images of the originals: partly
- access: account: free; browser needed
- how: Research page > invenio or written enquiry
- gaps: Personal information often needs a written request
- limits: invenio shows a proof-of-work anti-bot page; not bypassed
- programs: not stated
- note: Only the research landing page was read

### Odessa Digital Library (Black Sea Germans) (Odessa3)

- id: de-odessa3
- link: https://www.odessa3.org/
- checked: 2026-12-29
- holds: transcribed church records, passenger lists, village lists; Germans from Russia: Black Sea region, Bessarabia, Caucasus; 19th-20th century
- kept by: Volunteer project
- search by name: yes
- images of the originals: no
- access: free; account: none; browser not needed
- how: Start page > collections or search
- gaps: Volunteer transcriptions
- programs: not stated
- note: Route Germany - Russian Empire / USSR (incl. German colonies in Elizavetpol governorate to be checked)

## Found: not opened yet, check before you rely on it

### Emigration from Southwest Germany database (Auswanderung aus Suedwestdeutschland (Landesarchiv Baden-Wuerttemberg, LEO-BW))

- id: de-auswanderer-bw
- link: https://www.leo-bw.de/themenmodul/auswanderung
- checked: 2026-12-29
- holds: emigrant index; Baden, Wuerttemberg, Hohenzollern
- kept by: Landesarchiv Baden-Wuerttemberg
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Open in a regular browser > search emigrant by name > detail view with archival reference
- limits: LEO-BW returned HTTP 403 to a scripted request; auswanderer-bw.de did not connect
- programs: not stated
- note: Known from search results only; current URL to be confirmed

### Polish State Archives online finding aid and scans (Szukaj w Archiwach)

- id: pl-szukajwarchiwach
- link: https://www.szukajwarchiwach.gov.pl/
- checked: 2026-12-29
- holds: civil registers, church books, court and administrative files; Poland incl. former German eastern territories
- kept by: Polish State Archives
- search by name: partly
- images of the originals: partly
- access: free; account: none; browser needed
- how: Open in a regular browser > search by place or parish > open unit > view scans
- limits: Scripted request blocked by Incapsula; not bypassed
- programs: not stated
- note: Holds Prussian civil registers for territories ceded in 1920 and 1945

### CompGen GEDBAS family tree database (GEDBAS)

- id: de-gedbas
- link: https://gedbas.genealogy.net/
- checked: 2026-12-29
- holds: user-submitted family trees; German-speaking countries and emigrants
- kept by: CompGen
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Open in a browser > search by name
- gaps: User trees, unverified
- limits: Anubis anti-bot check; not bypassed
- programs: not stated

### CompGen local heritage books online (Online-Ortsfamilienb\u00fccher)

- id: de-ofb
- link: https://www.online-ofb.de/
- checked: 2026-12-29
- holds: reconstructed families of a locality from church and civil records; German places incl. former eastern territories and German settlements abroad
- kept by: CompGen
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Open in a browser > choose place or search surname
- gaps: Only places with a compiled book
- limits: Anubis anti-bot check; not bypassed
- programs: not stated

### CompGen historical address books (Adressb\u00fccher (genealogy.net))

- id: de-adressbuecher
- link: https://adressbuecher.genealogy.net/
- checked: 2026-12-29
- holds: address book entries; German cities and districts
- kept by: CompGen
- search by name: yes
- images of the originals: partly
- access: free; account: none; browser needed
- how: Open in a browser > search surname and place
- gaps: Selected books
- limits: Anubis anti-bot check; not bypassed
- programs: not stated

### CompGen gravestone project (Grabsteine (genealogy.net))

- id: de-grabsteine
- link: https://grabsteine.genealogy.net/
- checked: 2026-12-29
- holds: gravestone photos with names and dates; Germany and neighbouring areas
- kept by: CompGen
- search by name: yes
- images of the originals: yes
- access: free; account: none; browser needed
- how: Open in a browser > search surname
- gaps: Volunteer coverage of selected cemeteries
- limits: Anubis anti-bot check; not bypassed
- programs: not stated

### German War Graves Commission grave search (Volksbund Deutsche Kriegsgr\u00e4berf\u00fcrsorge - Gr\u00e4bersuche Online)

- id: de-volksbund
- link: https://www.volksbund.de/erinnern-gedenken/graebersuche-online
- checked: 2026-12-29
- holds: war grave and missing entries; German war dead worldwide, incl. former USSR; 1914-1945
- kept by: Volksbund Deutsche Kriegsgraberfursorge
- search by name: yes
- images of the originals: no
- access: free; account: none; browser needed
- how: Open in a browser > name, birth date
- gaps: Not all war dead recorded
- limits: Bot check on scripted access; not bypassed
- programs: not stated

### German Newspaper Portal (Deutsches Zeitungsportal (Deutsche Digitale Bibliothek))

- id: de-zeitungsportal
- link: https://www.deutsche-digitale-bibliothek.de/newspaper
- checked: 2026-12-29
- holds: newspapers with full text: notices, obituaries; Germany incl. former territories; 17th century - 1990s
- kept by: Deutsche Digitale Bibliothek
- search by name: yes
- images of the originals: yes
- access: free; account: none; browser needed
- how: Open in a browser > full-text search
- gaps: OCR errors in Fraktur; in-copyright decades restricted
- limits: Anubis anti-bot check denied scripted access; DDB offers an API with its own key and terms (not verified)
- programs: API

### Meyers Gazetteer of the German Empire (Meyers Orts- und Verkehrslexikon (Meyers Gazetteer))

- id: de-meyersgaz
- link: https://www.meyersgaz.org/
- checked: 2026-12-29
- holds: place names, civil registry office, parishes; German Empire borders of 1871-1918; c. 1912
- kept by: Volunteer/FamilySearch-supported project
- search by name: no
- images of the originals: yes
- access: free; account: none; browser needed
- how: Search old place name > see Standesamt and parish
- gaps: Places only
- limits: Response was not readable by script; not opened
- programs: not stated
- note: Key for border changes: maps old place name to jurisdiction

### Hamburg Passenger Lists (Emigration Office) (Hamburger Passagierlisten, Staatsarchiv Hamburg 373-7 I, VIII)

- id: de-hamburg-passenger-lists
- link: https://www.staatsarchiv.bremen.de/sixcms/media.php/13/Leitfaden%2BAuswanderungsquellen%2B2026-02-27.pdf
- checked: 2026-12-29
- holds: passenger and emigration lists; Departures via Hamburg; 1850-1934
- kept by: Staatsarchiv Hamburg; index at Ancestry and FamilySearch
- search by name: yes
- images of the originals: yes
- access: paid: Ancestry subscription; FamilySearch access free with account (conditions not verified); account: free; browser needed
- how: Search on FamilySearch or Ancestry; originals in Staatsarchiv Hamburg
- programs: not stated
- note: url is the Bremen State Archive guide that describes these lists
