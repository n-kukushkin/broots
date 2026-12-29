# The family book

`broots book` turns `family.md` with the folder `stories/`, or the registers of a larger case, into one HTML file. It opens in any browser, works without a network and loads nothing from outside.

```sh
python3 -m broots book --family examples/ancona-rosario/family.md --out book.html
python3 -m broots book --case-dir examples/gavrilov --out book.html
python3 -m broots book --case-dir examples/gavrilov --out book.html --title "The Gavrilovs"
```

The headings are in English. Your own title and texts stay in the language you wrote them in.

## What it reads

From `family.md` the program makes the tables below by itself, in a temporary folder. A `picture:` line of a source brings its image; a photograph also stands on the page of the person. A web address in a `link:` line is printed beside the source, and so is the whole `kept:` line: write "at home" there, not the address or telephone of a relative.

| File | Needed | Becomes |
|---|---|---|
| `person-register.csv` | yes | A page for each person |
| `relationship-register.csv` | no | Parents, children, spouses and the path from the reader. It uses `parent-of` and `spouse-of` |
| `claims-register.csv` | no | "What we know" and "Still open", with the strength of each statement |
| `artifact-register.csv` | no | Documents. A source whose type contains memory, oral, interview, recollection or memoir goes to "Family memories" |
| `documents/ID.svg`, `.jpg`, `.png` | no | The picture of that document, stored inside the book file. One for each document |
| `stories/ID.md` | no | The story on that person's page. Headings, paragraphs, lists, *emphasis* and Markdown links whose address is a person or document number, such as `P-0001` |

The columns are listed in `broots/contracts/kinship.json`. The program never changes these files.

## What a reader can do

- Pick someone they know in the book and say who they are to that person. Each page then shows the path from them. The words are neutral, such as "your grandparent", because the registers have no column for sex.
- See "possibly" beside every relative whose link is not proven, and on every path that crosses such a link.
- Go from a statement to its source and to everybody named in it.
- Print, or save as PDF from the print dialog. Every page is printed, including the chosen reader's path. Without JavaScript the whole book is one long page.

## Living people

Only people with `living_status` equal to `deceased` appear. An empty or unknown status counts as living. A document, statement or story is left out as a whole when it

- concerns someone who is not shown,
- lists nobody in its people column,
- or names someone who is not shown.

Names are taken from `preferred_label`, `names_as_written` and `normalized_name_variants`. A given name beside a surname counts in either order and in Russian grammatical forms: Anna Petrovna Lesnaya, written in Cyrillic, is also found as "to Anna Lesnaya" in the dative, as "Lesnaya Anna" and as "Anna Petrovna" alone. After the given name up to two words may stand before the surname. After the surname the given name is found only next to it. With a word such as "born", "married", "name" or their Russian equivalents the gap may be up to four words in either order. Words in brackets do not count. The Cyrillic letters ye and yo are equal. When in doubt a record is left out, and the program says which one.

Before writing, the program reads the finished page once more: names, dates, titles, numbers and the data for the script, without markup. If a hidden person is still named, **no book is written** and the message gives the place.

A deceased person may share a name with a living one. The program cannot tell them apart and refuses. If you are sure, add `--namesake P-0002` with the number of the deceased person. Their name is then allowed everywhere, so check by eye that no text means the living one. Close pairs such as Alexander and Alexandra in Cyrillic need this too.

**Not recognised:** a first name or surname alone, initials, pet names, a surname missing from the register, another alphabet or spelling (Muller and Mueller), misspellings, a longer gap between the names, and descriptions such as "her daughter in Zarechye". An SVG drawing is left out when both names stand anywhere in its visible text, even letter by letter, when it is not in UTF-8 or when it defines its own entities. A name drawn as lines, or divided between hidden labels (`aria-label`), is not seen. **A name or a face in a photograph or scan is not seen**, and a photograph may carry the place and date where it was taken. A picture whose document is left out is left out too. Read the book before you share it. File paths and web addresses from the source column of registers, search logs and working notes are never printed.

`--include-living` makes a private copy with everybody. It carries a warning at the top.

## kinship tools

We read two programs of kinship v1.88.0 and did not run them for this version.

| Program | Decision |
|---|---|
| `kinship_charts.py` draws pedigrees, fans and descendants as SVG | Not called. The book must work without kinship, and a chart made separately does not pass our filter for living people. It is the first choice for charts later: its `--href-template '#p-{person_id}'` fits the addresses in this book |
| `build_pdf.py` prints a report to PDF through Chrome | Not called. The print dialog of any browser is enough for a first version |

## Not here yet

Several pictures of one document, maps, family tree charts, a marked place for readers' own memories, and separate books for different readers are planned. The book does not check whether a story agrees with the registers.

## Tested

Built from the invented Gavrilov family in both languages with Python 3.9 and 3.14. Viewed in Chrome at 390 pixels wide and as a PDF. Not tested on a real phone, in other browsers, with a screen reader or on a large family.
