# Changes

## 0.4.0, December 2026

- **The book is new.** A first page with an opening story, a family tree, a fan of ancestors, a map of moves with a year slider, a line for each life, and the family in figures. What is not proven is dashed everywhere.
- A click on a source opens the document over the page. Each document lists the statements that rest on it. Where sources disagree, both stand side by side with the reason.
- `broots book --for P-1 --as grandchild` makes a copy that opens from one reader; `--subtitle` adds a line under the title.
- `family.md` has three new words, all optional: `lived:`, `because:` and the section `Places`. Tables have `place-register.csv` and `event-register.csv`.
- The invented family "Three Harbours" with 20 people, and a public demonstration made from it.
- **Living people, two corrections.** "died: unknown, still alive in 2019" no longer counts as a death. A story that links to a person who is not shown is left out, even when it gives only a first name. If you made a book with an earlier version, build it again and look.
- The checks run on GitHub on Linux, macOS and Windows.

To move from 0.3.0 write "update broots". An old `family.md` works as it is; build the book again to get the new pages.

## 0.3.0, December 2026, first public version

- Open under the Apache License 2.0.
- **Agents can take part.** `AGENTS.md` for agents that develop broots, `broots tasks` with the open tasks as text or JSON, and a guide for offering an improvement found during a search, only with the user's yes and without family data.
- Country guides have a place, a template and an automatic check. None is finished yet.
- `inventory` names every empty file: a damaged copy of a scan often looks like that.
- The check before every change also looks for keys and passwords.
- Rules for contributions, decisions, conduct and the name.

What broots could do before, from private trials in December 2026:

- One sentence installs it, or `npx skills add`, a clone, a plugin of Claude Code or Codex, a ZIP file. It begins without Python.
- The agent keeps `family.md`: people, sources, searches, corrections. "Continue" goes on from it. Several families stay apart.
- Guides for relatives' memories, existing archives, larger cases, countries without a guide and a family book.
- `check`, `book`, `inventory`, `case`, `impact`, `revisit`, `privacy`, `upstream`.
- Original dates, names and places beside converted ones. Living people stay out of the book.
- `update` brings a family folder to a new version and keeps your files.
