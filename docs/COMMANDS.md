# Commands

Your agent runs these; nobody has to learn them. In a family folder it writes `python3 run.py COMMAND`, after an installation with pip `broots COMMAND`. Every command explains itself with `--help`. Python 3.9 or newer is enough, nothing else is installed.

What each part is allowed to do: `request`, `tree`, `case`, `book`, `start`, `update`, `feedback`, `backup` and `store restore` write files, each into the family folder or where you say; `sources`, `module` and `upstream` keep public guides in a cache. The rest only reads. Nothing sends or pays anything, except `feedback send` after your yes. The network is used only by `about --online`, `sources`, `module`, `tasks` and `upstream`, all for public pages of GitHub: [privacy](../PRIVACY.md).

## Begin and go on

| Command | What it does |
|---|---|
| `broots about` | Says whether broots is connected, which version, whether there is a newer one or yours was withdrawn, and what works in this program |
| `broots start` | Creates a private folder for your family with the instructions and the program inside, so that it works on its own |
| `broots update` | Brings a family folder to a new version without touching your files. What you changed by hand stays |
| `broots brief` | Where the research stands, on one page, so that an agent can go on without reading the whole record again. In our example it is a twelfth of the record. Questions and decisions stay in order across sections. Only the last nonempty next step is shown. The text view shortens long sections and `--json` keeps them in full. The last three corrections come from across the record |
| `broots next` | Proposes what to check next and says why: what could overturn the picture first, then line by line upwards, and nothing above a parent link that is not proven. Names the archive where broots knows it, and what was searched before |
| `broots feedback` | Shows what you want to tell us, without your family, and sends it only after your yes |

## Understand the family

| Command | What it does |
|---|---|
| `broots check` | Finds broken references and corrected mistakes that a text still repeats |
| `broots kin` | Shows the family from the side of the one who tells it: a small scheme of the ancestors, how everybody else is connected, and who is connected to nobody. The agent uses it to say what it understood before it asks or searches |
| `broots consistency` | Finds dates, places and links that cannot all be true: a child older than the parent, a marriage after death, two places on one day, two people taken for one. Knows approximate dates, intervals and the Julian, Hijri and Iranian calendars. Explains every remark, lists what it could not check, and never rejects anybody |
| `broots impact` | Shows which ancestors drop out if one or several parent links are wrong, and ranks open and disputed links by consequence |
| `broots tree` | A family tree in open tables. Takes a GEDCOM file in and gives it out without losing anything, compares two versions, takes only the changes you choose, remembers and undoes every change. What comes from a file stays "imported" until a source proves it. `tree survey` says what an imported tree already tells about its sources: forgotten call numbers, web addresses, copies of other trees, people with no source at all, and where to go first |
| `broots gedcomx` | Reads one record saved as GEDCOM X JSON, the format of FamilySearch, into proposed people, links and events. Names who in your case has the same name, keeps the date as written, and reports what it could not read. Fetches nothing, writes nothing, proves nothing |
| `broots case` | Creates tables for a larger case, empty or filled from `family.md` |

## Search

| Command | What it does |
|---|---|
| `broots sources` | From one sentence about an ancestor names the few regional guides worth reading, and archives to try. Knows only the regions of its [modules](MODULES.md): kinship for the former Russian Empire and USSR, and our own for Argentina, Azerbaijan, Germany, Iran, Italy and Spain |
| `broots where` | Who recorded a birth, marriage or death in this place and year, and which archive has the book now. It knows <!--places-->52<!--/--> stretches of place and time around <!--countries-->seven<!--/--> countries, each with the page that says so, and says "not known" for the rest |
| `broots coverage` | Says from the search log what was really read, in part or not at all, which "nothing found" cannot be relied on and why, what to look at again after a new spelling, date, place or person, and what is left. It can only be as true as the log |
| `broots revisit` | Finds old notes, tables and trees that mention a new surname or place, or still repeat a value that proved wrong. Does not read scans. [Details](REVISIT.md) |
| `broots module` | Adds, checks and removes modules of knowledge that others publish |

## Ask archives

| Command | What it does |
|---|---|
| `broots request` | Asking an archive: sees by itself which open record an institution could be asked for, keeps the letter in the language of that country with a translation for you, your consent to exactly that text, and what was answered. It sends and pays nothing itself. New; tried on invented families only |
| `broots office` | Whom one can write to, what they ask for, whether their form has changed, and how sure that is. Begun: <!--institutions-->two<!--/--> state archives in Russia |

## Papers, copies, the whole folder

| Command | What it does |
|---|---|
| `broots inventory` | Describes an archive you already have: file kinds, copies, family trees, names that carry an archive reference. Changes nothing |
| `broots store` | Asks the whole folder at once: people, sources, every word of letters and stories, SQL. Made from your files with the SQLite that comes with Python; delete it and it comes back |
| `broots backup` | Copies everything written about the family into one file, checks such a copy, and brings it back into a new folder. Replaces nothing |
| `broots privacy` | Looks for your private words, email addresses, phone numbers and home paths in files and git history before you publish. It cannot find what the list lacks |

## Show it

| Command | What it does |
|---|---|
| `broots book` | Turns `family.md` and the stories into the book above. See [the book](BOOK.md) |

## For those who develop broots

| Command | What it does |
|---|---|
| `broots tasks` | Lists open tasks of this project for people and agents who want to help |
| `broots upstream` | Pins other projects to a tested version, checks a new one before an update and rolls back |

## Review a family export before sharing

Run `broots privacy --sharing --terms ~/private-words.txt story.txt book.html`.
Keep the private list outside the files you share, with one name or word stem per line.
In this sharing check, spaces within a literal phrase also match tabs, repeated spaces
and nonbreaking spaces. A phrase can also span two adjacent lines of text, for example
in a saved letter. A blank line separates paragraphs. Explicit `re:` patterns stay on one line.
Use `--generic-only` if you have no list. Supply individual files in the order you want to check them.
The report uses item numbers in that order and never quotes an input line.
Exit 0 means no pattern matched, 1 means inspect the findings, and 2 means the check failed.

This extra check looks for date-like text within the last 110 years, English birth labels with a year,
and a few street address patterns. It includes ISO timestamps and some Spanish and Portuguese
day-month-year forms. Dates can refer to deceased people or archive events.
The check also recognizes renamed files starting with a GEDCOM header, an HTML doctype
or an opening HTML tag. Keep the usual extension for fragments without a header.
For UTF-8 GEDCOM exports (`.ged` or `.gedcom`) with continuation lines, the check
also reads reconstructed fields. A field finding has no single line number.
For HTML with an .html or .htm extension it also checks decoded entities and joins inline text.
It flags private broots books and recent years in birth claims marked by the translated book
generator, regardless of the label language. Older translations may lack these markers.
The reported line can be the start of the enclosing block. A finding may appear at both locations.
Use UTF-8 text. Review PDFs, photos, metadata, names, consent and other languages yourself.
A clean report cannot establish that a file is safe to share. The default Git check is unchanged.

### Check names in a local family record

From the family folder, run
`python3 run.py privacy --sharing --family . story.html`.
An agent can run this for the person. The command builds a temporary name list
from available local sources. A tree alone or a person table alone is enough.

- People and "written as" fields in family.md.
- Names and variants in person-register.csv in the folder, case/ or tree/.
- Names in people.csv and name facts in facts.csv in the folder or tree/.
- Nicknames, surname parts and alternate scripts in imported NAME details.
  This includes GEDCOM 7 name translations and their surname prefixes.
  Place translations do not add names to the list.
- Person and identity labels, names and variants from notebook.json in the
  folder, case/ or tree/ when the notebook reader is installed. A notebook
  without a working reader stops the check, even if other sources are valid.

For imported trees, point `--family` at the folder containing the tree.
A notebook converted from summary tables alone can lack alternate names
that are still present in the tree.

It reads the current record on every run. It writes no list, sends nothing and prints
no names. Missing, empty or invalid records need attention before sharing.
It checks individual words, including those of deceased people. Short or
common names can trigger many warnings. It can miss spelling variations and
names found only in raw GEDCOM, nested annotations, scans or other folders. Add `--terms` for other private
words. Do not send the record to an agent just to run the local check.
