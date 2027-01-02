# Rehearse a table migration

The working case stays where it is. This preview transfers only the seven recognized
CSV tables present in a case directory. It does not move stories, scans, mail,
tree files or family.md. Keep those together with the original tables.
Use two new private directories outside the checkout. From the source checkout:

```sh
python3 -m broots.migrate examples/gavrilov ~/trial-records
python3 -m broots.migrate --restore ~/trial-records/notebook.json ~/trial-tables
```

The notebook is private research data. Never attach it to an issue.
The check compares parsed values, column order, extensions and record order within
each table. CSV quoting, BOM and line endings may change. Unexpected CSV files,
duplicate IDs within a kind, malformed rows and lossy exports stop the rehearsal.
Limits are 64 MiB per input table and 256 MiB per notebook. If a disk write fails,
discard the incomplete destination and choose a fresh one. Originals stay untouched.

## Check the snapshot before and after reimport

Run `python3 run.py brief --notebook ~/trial-records/notebook.json` for each snapshot.
Add `--json` to compare totals and counts by kind, including zero counts. This reads
only the named file. It includes all states and counts repeated dependency edges.
A question count includes answered questions. It does not measure outstanding work.
Matching counts cannot prove that IDs, text or links are unchanged.

The ordinary `brief --case`, `book` and `next` still use their existing inputs.
Do not use a restored table folder to check for notebook-only research.

## Read kinship from the snapshot

Run `python3 run.py kin P-0001 --notebook ~/trial-records/notebook.json --json`.
Omit the person ID to start with the first person. Only people and relationship
statements in this file contribute to the answer. The command does not compare
other files, merge identities or treat a question as a link. Keep this report
private as it can name living people. It is not a publication check.

## Check which parent links matter

Run `python3 run.py impact --notebook ~/trial-records/notebook.json --root P-0001 --json`
to rank uncertain parent links by the number of ancestors at stake. Add
`--link R-0001` to test one link, or repeat the option for several at once.
Use IDs from your own snapshot. The command reads only relationship records
after validating the notebook. It does not infer parentage from hypotheses,
questions or dependency edges. A relationship state and its contrary evidence
are assessed by the same rules as in `impact --case-dir`. No record is changed.

## Check which pages were read

Run `python3 run.py coverage --notebook ~/trial-records/notebook.json --json`
and optionally add `--person P-0006`. This trial reads one snapshot, even if
there is a family record next to it. It maps people, events, places, assertions,
relationships, documents and search activities to the existing coverage rules
in memory. The activity scope records page ranges, gaps and illegible pages.
The report does not resolve contradictions or use questions, date notes,
expected documents, reviews or dependency edges. Check those separately
before relying on a negative result. The command creates no tables and
does not change the notebook or relax the checks on restoring a spreadsheet.

## Names from imported trees

Regenerate the summary with `tree case` in a fresh folder to include alternate
names, nicknames, translations and phonetic forms in the variants column.
A spelling recorded only as a name component stays separate. It does not
establish a new full name or a shared identity. Earlier summary tables cannot
recover omitted spellings on their own. If this changes an existing person,
compare a fresh trial with the previous notebook before carrying work forward.
Keep the original tree for name structure, languages, sources and privacy checks.

## Model and boundaries

A record is addressed by kind and local ID. Preserve literal values, including
uncertainty, leading zeros and dates in the original calendar. A source assertion
does not become a conclusion by importing it. Identity decisions, hypotheses,
disagreements, date notes, questions, expected documents and reviews have separate
records. An identity must reference a person in the same notebook. If the
person is missing, check the original identity record before repeating the
import. A later table row with that ID cannot repair the link.
An answer references an existing question and keeps the original wording,
including line breaks and spaces. A decision records an outcome and a reason,
including for a rejection. Neither is a fresh authorization to act.
A directed dependency runs from evidence to the record it affects.
Import follows explicit supporting and contrary references, including assertions
cited by a relationship. Missing targets remain in the original fields and in
`adapters.unresolved_citations`. A mention in a document alone is not evidence
for a relationship. `notebook.affected(book, "document", "A-0001")` lists
dependent records for reconsideration. Changing evidence must never upgrade
their status automatically. Tasks, monitors and correspondence are records only.
Importing one cannot send mail, launch work or authorize spending.

The CSV adapter owns interchange headers and remembers extension columns.
Existing readers still use the compatibility tables. The notebook is a trial
snapshot, not a fourth live store. Before switching a family, verify that all
record types have mappings, compare IDs, fields and dependencies in both
directions, and test restoration. Keep the existing readers and release until
that succeeds. A notebook containing new research that does not fit the old
tables must stay a notebook. Export refuses to drop it.

## Remaining dependencies

An inventory of references to the five legacy filenames in the Python package
before this change found eleven modules. A filename in help is not a reader.

| Boundary | Modules | Next acceptance check |
|---|---|---|
| Generate rows | family, tree | Use the same native IDs and values for notes and GEDCOM. Compare both exports. |
| Read and index | research, store, commits | The shared adapter now loads tables. Move remaining dictionary projections behind it. Compare search, revision and undo. |
| Interpret evidence | evidence, impact | Preserve contrary evidence and alternatives on each path. |
| Publication and privacy | case, feedback | Compare hidden people, document filtering and redaction before switching readers. |
| Help and descriptions | book, coverage | Keep compatibility examples while legacy folders exist. |

This is separate from optional regional guides and scripts. Removing that
module loses routes for the former Russian Empire and USSR. It should not
change a book or the evidence already recorded. No network access is needed
for the rehearsal.

## Repeat an import after adding rows

Keep the earlier notebook separate from the tables. To carry its questions,
date notes, decisions and dependencies into a fresh trial directory, run:

```sh
python3 -m broots.migrate examples/gavrilov ~/second-trial --previous ~/trial-records/notebook.json
```

Use the earlier notebook for this same case. Without this option the import
starts from the tables alone. Existing records stay in notebook order. New
table IDs are appended once. A change to an existing table record, a deletion,
a different column layout or a change in unresolved citations stops the import
before writing. If an old row still cites a source but its dependency was
removed in the notebook, import stops for review. Only new rows can add
citations automatically. Compare the two versions by hand. No automatic
identity merge or approval is attempted. CSV restore still refuses any loss.

For table-only notebooks, restore keeps the row order within each table.
CSV cannot express the order of records across different tables. Reading
the tables again can therefore group records and their citations differently.
Every field and the number of copies of each dependency must still match.
Keep the notebook for its original order and any research beyond the tables.
