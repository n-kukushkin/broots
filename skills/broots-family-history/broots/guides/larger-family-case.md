# Research mode: when one question becomes a case

## Records

`python3 run.py case CASE --from family.md` creates five tables filled from `family.md`. From then on the tables hold the facts: write that in `family.md`, keep there only the question, open questions, decisions and next step, and build the book with `--case-dir CASE`. Never keep the same fact in both.

- `person-register.csv`: one row per person. `living_status` is `deceased` only when that is known; otherwise the person counts as living.
- `artifact-register.csv`: one row per source, including memories (`source_type` "family memory").
- `claims-register.csv`: one row per statement, with the sources for and against it.
- `relationship-register.csv`: `person_a_id` is the parent, `relationship_type` is `parent-of`, `person_b_id` is the child.
- `search-log.csv`: every search, including empty ones. One book or database has one `source_or_domain`; years, pages and spellings go into `query` or `filters`, written as in the main instructions; `result_status` is `found`, `not-found`, `partial`, `blocked` or empty for a search still to do.

Status is `hypothesis`, `unresolved`, `single-source`, `corroborated` or `contradicted`. Several values in one cell are separated by `;`.

`python3 run.py sources` leads to the guides of every module for the question at hand (see step 7 of the main instructions). kinship, a separate project for the former Russian Empire and USSR, uses the same tables: its programs `register_add.py`, `register_search.py` and `audit_evidence.py` work on this case. Run them as `python3 run.py upstream run kinship -- scripts/audit_evidence.py --case-dir CASE`.

## Order of work

1. Write the question, and what would prove or disprove the answer, before searching.
2. List the records each ancestor should have left (birth, marriage, death, census, service). Mark each: found, searched and empty, not searched, does not survive.
   `python3 run.py coverage CASE` says from the search log which of these were never searched, which empty results cannot be relied on and what to read again after a new find.
   Run `python3 run.py consistency CASE` too. A remark is a question for the records, not a verdict: "conflict" means two statements exclude each other, "unusual" only that it is seldom. Read what it lists under "Not checked".
3. Run `python3 run.py impact --case-dir CASE --root PERSON`. It shows which open link holds up the most ancestors.
4. Read books page by page when it matters. Machine search over scans gives places to look, never proof of absence. Record the two separately.
5. After a correction, find every place that repeated the old value: `python3 run.py revisit FOLDER VALUE --withdrawn`. It matches whole words: for a name give every grammatical form. For a new surname or place run it without `--withdrawn`, with every spelling you know. An empty result says nothing about scans.

## Helpers

Work alone by default. Call a helper for one bounded job and close it afterwards:

- a second reading of a disputed word, without telling it the expected answer;
- a long book, page by page;
- a check of a disputed parent link, giving it the documents and not your conclusion.

Do not call a second opinion for routine records. The main agent keeps the case and decides.

## Many lines at once

Several sessions make sense only when independent lines wait for each other for days. Give each file one owner and pass work through a written list. If coordination takes more than about 15% of the work, go back to fewer sessions.
