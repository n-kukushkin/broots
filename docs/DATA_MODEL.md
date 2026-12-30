# Data model

What a family consists of, where each thing is kept, and which place counts. The rule behind it: **one thing has one authoritative place; everything else is made from it and may be deleted.**

## Where things live

| Thing | Authoritative place | Number | History | Undo |
|---|---|---|---|---|
| Person, name, sex, living or not | The leading place: `tree/` once a GEDCOM was imported, otherwise the registers, otherwise `family.md` | `P-1`, never reused | `tree/journal.jsonl`; for files changed through `commits.commit`, `changes.jsonl` | `tree undo`; `store restore` |
| Family (a couple and its children) | None of its own: it follows from the links. `F-1` in the tree groups them for GEDCOM | `F-1` | with the links | with the links |
| Link between two people | As for people. Each parent is a link of its own | the pair, `R-1` in registers | as above | as above |
| Event, place, date | A statement about a person, in the leading place, as written. `dates.py` reads it, nothing rewrites it | `E-1`, `C-1`, `F` fact in the tree | as above | as above |
| Document and source | `family.md` or `artifact-register.csv`; an imported source stays a record of the tree | `S-1` | `changes.jsonl` | `store restore` |
| Statement (claim) | `family.md` or `claims-register.csv`; for people of the tree, its facts | `C-1` | as above | as above |
| Evidence | Not a thing but a tie: statement or link, source, for or against | the two numbers | with the statement | |
| Hypothesis | A statement or link whose status says so. No list of its own | as above | the change of the status, with its reason | |
| Contradiction | **Never stored.** `together.view`, `consistency` and `evidence.standing` find it anew each time. The decision about it is stored: the status and "because" | none | the decision | |
| Search | `family.md`, Searches, or `search-log.csv` | `L-1` | lines are added | |
| Task: what to do next | **Never stored** as far as it follows from the record: `next`. What the person or agent planned is a search without a result. `tasks` is only for work divided among agents | none | | |
| Request to an archive | `requests.jsonl`, lines are only added | `Q-1` | it is its own history | a new line |
| Memory of a relative | A source of kind `memory` with the words as they were said | `S-1` | | |
| Story, chapter | `stories/*.md` | file name | `changes.jsonl` | `store restore` |
| Imported file | `tree/imports/`, never changed | date and digest | | |
| Scans and papers | Where the person keeps them. broots reads and never moves them | path in the source | | |
| Institutions, sources, keepers of a country | `broots/modules/COUNTRY/*.json`, public | `ru-...` | git | git |

**Made from these and never authoritative:** the book, the page of a chart, a GEDCOM export, `.broots/index.sqlite`, the answer of any command. A book carries the revision it was made from.

## Rules that hold it together

1. **Provenance.** A statement names its sources or is open. An import is "imported" until a person has judged it.
2. **Judgement is a word, not a number**, and only `evidence.py` turns words into one of four standings.
3. **Two places disagree:** nobody is chosen. A hard contradiction stops a publication until a person has decided.
4. **One writer at a time, and only on what it has read** (`commits.py`). The revision is a digest of the files, not a counter, so it is the same on every computer.
5. **Names as written.** Any number of names, alphabets and calendars; the original first, the conversion beside it. Matching is the work of `names.py`, storage knows nothing of surnames.
6. **A place is what the source calls it.** Which state, office and archive that means in a year is an answer of `routing.py` from the modules, never written into the family.

## What is not solved yet

| Gap | What happens today | Plan |
|---|---|---|
| Joining two records of one person, and dividing one | Links and statuses can be changed, the numbers stay two | In the tree: the number that goes stays as a pointer; dividing writes down which facts went where; both can be undone |
| Three ways to write one family down (`family.md`, registers, tree) | Compared, not joined | Keep `family.md` for small cases and the tree for large ones; registers stay readable for people who come from kinship, and are not written by new functions |
| `family.md` holds copies of people whom the tree leads | Compared by `check` | `family.md` beside a tree keeps the question, sources, searches and decisions; the cards of people become a view |
| A place has no number | Compared as text | Only when two spellings of one village cost somebody a finding |
| Versions of the formats | The tree and modules have one, `family.md` has none | One number in the first line before 1.0, with a reader for the old form |
