# Technical debt

What we know to be wrong, clumsy or doubtful, with the reason why it is still here. Take one when you come by. Gaps of the data model are in [DATA_MODEL.md](DATA_MODEL.md), wishes in [ROADMAP.md](ROADMAP.md).

| What | What it costs | What to do | When |
|---|---|---|---|
| Three ways to write a family down | Every reader and every comparison knows three | See DATA_MODEL: `family.md` for small, the tree for large, registers only to be read | before 1.0 |
| `guides/start.md` is read whole with every conversation, also the part for the first reply | about 1,700 tokens each time somebody goes on | Divide it into "begin" and "go on"; try both with `evals/` before and after | next |
| `store.py` (638 lines) and `tree.py` hold commands, reading and writing together | Harder to change than the rest | Take the command line out of both when one of them is changed anyway | when needed |
| `tree take`, `exchange.py`, `gedcomx.py` compare two families in ways of their own | Three comparisons to correct | One comparison of people for all, on top of `names.py` and `dates.py` | with joining and dividing people |
| `case.py` reads the registers beside `research.py` | A field added in one place was forgotten in the other; a review found it | The book should be made from `research.Research` | next change of the book |
| The tree is written whole | See PERFORMANCE: a second for 10,000 people | Nothing before somebody needs it | |
| `docs/demo/family-book.pdf` is 2.9 MB in git | Every clone and `npx skills add` copies it | The branch `plugin` has no such files; later take the PDF out of `main` and into the release | next release |
| Windows and Linux | Tests run there, no conversation has been held | One trial on each | before Early Access ends |

## Looked at and kept

- **No unused function was found** by a search for names that nobody calls (December 2026).
- `charts.py`, `book.py`, `chapters.py` are long because pages are; dividing them would save nobody a line of reading.
- `tasks.py` and `upstream.py` are for maintainers and are installed with everybody. Together 21 KB, never read by an agent that does research.
