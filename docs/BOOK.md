# The family book

Tell your agent: **"Make a book for my daughter."** You get one file, `book.html`, in your family folder. Double-click it: it opens in your browser, even without the internet. For a PDF choose Print, then Save as PDF. Cannot find it? Ask: "Where is my book?"

**See one first:** [the demonstration](https://n-kukushkin.github.io/broots/demo/) and [the same book as a PDF](demo/family-book.pdf). The family is invented.

## Chapters come first

The book is a collection of stories. **A chapter is a thing of its own**, not a page of a person: it can be about any number of people, families, places, papers and events, and it links to other chapters and says why. The tree, the fan, the map, the timeline and the figures stand beside the stories and can be drawn inside them.

Each chapter is a file in `stories/` with a short head: its kind, its part and place in the contents, whom and what it is about. Kinds the program knows by name: a story, a biography, a couple, several generations, a family line, an event, a place, an investigation, forgotten relatives, paths that cross, a photograph, an heirloom, a theme, history, a version for children, research notes, open questions. Any other word works, too. Everybody whom a chapter names finds it on their own page, and every document shows the chapters that use it.

How to find the story and write it, and the format of the file: [the guide for the agent](../broots/guides/family-book.md). Examples of five kinds: [stories of the demonstration](../examples/ancona-rosario/stories/). Without chapters the book opens with the tree, as before.

## What is in it

| Page | What it shows | Drawn from |
|---|---|---|
| Start | Title, portraits, a few opening sentences, the chapters part by part, short lives, the family in figures | `stories/opening.md`, the heads of the chapters |
| A chapter | The story with pictures, documents side by side, a map or lives of its people, boxes about the time and about the search; then its people, papers and the next chapters | `stories/NAME.md` |
| Family tree | Everybody, generation by generation. The reader's own line lights up | `parent:`, `spouse:` |
| Ancestors | A fan around a person you choose. Empty fields are ancestors not found yet | `parent:`; adoptive and other roles stand in the tree, not in the fan |
| Map | Moves of each person, by year | `born:`, `lived:`, `died:` and the list `Places` |
| Timeline | A bar for each life, a dot for each document, and all events year by year | dates |
| A person | Story, relatives, what is known and what is open, memories | everything |
| Documents, memories | Picture, words, where it is kept, which statements and chapters rest on it | sources |
| The world around | Pages about a time, a place or a trade. They explain and prove nothing about a person | sources of the kind `background` |

**Dashed means not proven**, in the tree, the fan and the map. Where a source speaks against a statement, both stand side by side with the reason in `because:`. A click on a source opens the document over the page.

The figures are counted from the record: a life counts only with two exact years that a document supports, a way only between places of the record and in straight lines.

The agent should use the language of your conversation for the book, including navigation.
You can ask for another language for a particular reader. Source quotations keep their original wording.

For a manual build, `python3 run.py book --label-template` prints the complete English label set.
Translate the values as described in [Book language](../broots/guides/family-book.md#book-language)
and pass the local file with `--labels labels-fr.json`. Without a file the command uses English.
No translation service is contacted. Existing stories, dates and register values stay as written.

## What a reader can do

- Pick someone they know in the book and say who they are to that person. Each page then shows the path from them, and the tree and the fan turn to their line. `--for` and `--as` set this in advance, for a copy that is a gift. The words are neutral, such as "your grandparent", because the registers have no column for sex.
- See "possibly" beside every relative whose link is not proven, and on every path that crosses such a link.
- Read a copy made of chosen chapters in a chosen order: `--chapters the-saw,the-road`.
- Go from a statement to its source and to everybody named in it.
- Print, or save as PDF from the print dialog. Every page is printed, including the chosen reader's path. Without JavaScript the whole book is one long page.

## Living people

Only people with `living_status` equal to `deceased` appear. An empty or unknown status counts as living. A document, statement, story or chapter is left out as a whole when it

- concerns someone who is not shown,
- lists nobody in its people column (a source of the kind `background` need not),
- or names someone who is not shown, or links to their number.

Names are taken from `preferred_label`, `names_as_written` and `normalized_name_variants`. A given name beside a surname counts in either order and in Russian grammatical forms: Anna Petrovna Lesnaya, written in Cyrillic, is also found as "to Anna Lesnaya" in the dative, as "Lesnaya Anna" and as "Anna Petrovna" alone. After the given name up to two words may stand before the surname. After the surname the given name is found only next to it. With a word such as "born", "married", "name" or their Russian equivalents the gap may be up to four words in either order. Words in brackets do not count. The Cyrillic letters ye and yo are equal. Email addresses, web addresses and handles are searched too. In tables write a name that begins with the surname with a comma: `Vance, Gertrude`. When in doubt a record is left out, and the program says which one.

Before writing, the program reads the finished page once more: names, dates, titles, numbers and the data for the script, without markup. If a hidden person is still named, **no book is written** and the message gives the place.

A deceased person may share a name with a living one. The program cannot tell them apart and refuses. If you are sure, add `--namesake P-0002` with the number of the deceased person. Their name is then allowed everywhere, so check by eye that no text means the living one. Close pairs such as Alexander and Alexandra in Cyrillic need this too.

**Not recognised:** a first name or surname alone, initials, pet names, a surname missing from the register, another alphabet or spelling (Muller and Mueller), misspellings, a longer gap between the names, and descriptions such as "her daughter in Zarechye". An SVG drawing is left out when both names stand anywhere in its visible text, even letter by letter, when it is not in UTF-8 or when it defines its own entities. A name drawn as lines, or divided between hidden labels (`aria-label`), is not seen. A name divided between two paragraphs or list items is not seen either. **A name or a face in a photograph or scan is not seen.** What the camera wrote into a JPEG or PNG file (place, owner, date, comments) does not go into the book. A picture whose document is left out is left out too. Read the book before you share it. File paths and web addresses from the source column of registers, search logs and working notes are never printed.

`--include-living` makes a private copy with everybody. It carries a warning at the top.

## Not here yet

Several pictures of one document, a chosen branch, a page for each place, a voice that can be heard inside a chapter, and marked pages for readers' own memories are planned. The book does not check whether a story agrees with the record: a wrong age or a word that is not in the source passes. `check` finds only links that lead nowhere and mistakes already listed under Corrections.

## Tested

Built from the invented families with Python 3.9 and 3.14. Viewed in Chrome at 390 and 1280 pixels and as a PDF of 80 pages. An invented family of 399 people is laid out by the tests; how it looks was not judged. The coast is rough: a map of villages in one district shows their places, but hardly any land. Not tested on a real phone, in other browsers or with a screen reader.

## For developers

`broots book` turns `family.md` with the folder `stories/`, or the registers of a larger case, into one HTML file. It opens in any browser, works without a network and loads nothing from outside.

```sh
python3 -m broots book --family examples/ancona-rosario/family.md --out book.html
python3 -m broots book --case-dir examples/gavrilov --out book.html
python3 -m broots book --case-dir examples/gavrilov --out book.html --title "The Gavrilovs" --subtitle "Three generations"
python3 -m broots book --family examples/ancona-rosario/family.md --out for-a-grandchild.html --for P-17 --as grandchild
```

### What it reads

From `family.md` the program makes the tables below by itself, in a temporary folder. A `picture:` line of a source brings its image; a photograph also stands on the page of the person. A web address in a `link:` line is printed beside the source, and so is the whole `kept:` line: write "at home" there, not the address or telephone of a relative.

| File | Needed | Becomes |
|---|---|---|
| `person-register.csv` | yes | A page for each person |
| `relationship-register.csv` | no | Parents, children, spouses and the path from the reader. It uses `parent-of` and `spouse-of` |
| `claims-register.csv` | no | "What we know" and "Still open", with the strength of each statement |
| `artifact-register.csv` | no | Documents. A source whose type contains memory, oral, interview, recollection or memoir goes to "Family memories" |
| `place-register.csv` | no | Places with latitude and longitude, for the map |
| `event-register.csv` | no | `born`, `lived` or `died`, with a date and a place of that list |
| `documents/ID.svg`, `.jpg`, `.png` | no | The picture of that document, stored inside the book file. One for each document |
| `stories/opening.md` | no | The first page |
| `stories/NAME.md` | no | A chapter, if it has a title, a line `- kind:` and a line `---` |
| `stories/ID.md` | no | The short text on that person's page. Headings, paragraphs, lists, *emphasis* and Markdown links whose address is a person or document number, such as `P-0001` |

The columns are listed in `broots/contracts/kinship.json`, those of the place and event registers in `broots/registers`. The program never changes these files.

### Why the drawings are our own

We read two programs of kinship v1.88.0, before the book was written, and did not run them.

| Program | Decision |
|---|---|
| `kinship_charts.py` draws pedigrees, fans and descendants as SVG | Not called. The book must work without kinship and pass our filter for living people, so it has its own drawings, written from nothing |
| `build_pdf.py` prints a report to PDF through Chrome | Not called. The print dialog of any browser is enough for a first version |
