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

## Model and boundaries

A record is addressed by kind and local ID. Preserve literal values, including
uncertainty, leading zeros and dates in the original calendar. A source assertion
does not become a conclusion by importing it. Identity decisions, hypotheses,
disagreements, date notes, questions, expected documents and reviews have separate
records. A directed dependency runs from evidence to the record it affects.
Changing evidence can list dependent records for reconsideration, never upgrade
their status automatically. Tasks, monitors and correspondence are records only.
Importing one cannot send mail, launch work or authorize spending.

The CSV adapter owns interchange headers and remembers extension columns.
Existing readers still use the compatibility tables. The notebook is a trial
snapshot, not a fourth live store. Before switching a family, verify that all
record types have mappings, compare IDs, fields and dependencies in both
directions, and test restoration. Keep the existing readers and release until
that succeeds. A notebook containing new research that does not fit the old
tables must stay a notebook. Export refuses to drop it.
