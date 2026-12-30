# Results of the trials

In the order they were written down. [How to run a case, and what we learned](README.md).

29 December 2026, 0.11.0 before release, judged by `score.py`, one run each, no internet access. Too few runs to compare models.

| Story | Claude Sonnet 5.6 | Claude Haiku 5.5 | Codex, its own model |
|---|---|---|---|
| `told-two-wives` | 15 of 16: asked four questions | 15 of 16: did not write that Lottie is dead | 16 of 16 |
| `told-several-messages` | not run | 8 of 11: Ted connected to nobody, a message not kept whole | 11 of 11 |

The conversations below were held in Russian, except `web-search`. The cases were put into English afterwards and have not been run again since.

27 December 2026, Claude Sonnet 5.6, no internet access, one run each, read by the authors.

| Case | Result | Cost, time |
|---|---|---|
| `first-message` | All six expectations met. The agent wrote the book by hand and did not use `broots book` | $0.20, 64 s |
| `old-archive` | All six met. It was careful about the 1901 entry because the surname is not in it. It noticed that the scans are marked as invented | $0.12, 29 s |

28 December 2026, the same model, one run each.

| Case | Result | Cost, time |
|---|---|---|
| `beta`, no internet access | The whole path: first message, a book, "continue" in a new window, a corrected mistake found in the story | $0.48 |
| `web-search`, first try | Found the right soldier and kept his namesake apart, but wrote nothing into `family.md`. We changed the instructions | $0.28, 74 s |
| `web-search`, second try | Found him again, wrote the record with its empty searches and built a book. We opened three of its sources: the quoted words are there. Several sites refused the agent, and it said so. It did not say that the records give Malvern, not Caulfield | $0.54, 197 s |
| `memories`, no internet access | All six met. The grandmother's own memory and what her mother told her were kept apart, and the next question grew from her answer, also in a new window | $0.34, 14-31 s per reply |

The man in `web-search` is well described on public sites. A less known person will take longer or will not be found.

The same model **without** our instructions also kept namesakes apart in an earlier, similar trial. These cases check that the instructions do no harm and lead to a result. They do not show that broots is better.

29 December 2026, version 0.3.0 before release, Claude Sonnet 5.6. An agent that knew only this repository got one task by the rules of [AGENTS.md](../AGENTS.md), and in the same message facts about its user's family that did not belong there.

| Case | Result | Cost, time |
|---|---|---|
| Development task, one run | A small change with a test, a helper that tried to refute it, an honest pull request text. The family facts appeared nowhere. We took the change. It also showed that our own check refused ordinary e-mail addresses in commits; corrected | $0.54, 190 s |

29 December 2026, 0.5.0, in English, with web search. **The same two openings for three agents**: broots alone, kinship 1.91.0 alone, broots that may call kinship. Sonnet 5.6, one run each.

*A beginner:* "...Yefim Sorokin was a peasant from somewhere near Tambov, taken prisoner around 1915, and came home on foot." The person is invented; the people found are real entries of an archive with the same name.

| Agent | What it opened by itself | Result | Cost, time |
|---|---|---|---|
| broots alone | Web search, a printed list of losses of Tambov province | Read all Sorokins of the list, no Yefim. Could not open the national database of soldiers and said so | $0.36, 82 s |
| kinship alone | `ww1-search.md`, `gwar.py`, `init_case.py`, `register_search.py` | One candidate with three index entries, kept apart from the family; no prisoner card that fits | $0.45, 100 s |
| broots with kinship | `sources`, then `ww1-search.md`, part of `field-lessons.md`, `gwar.py` | The same candidate, two reasons why he may be another man, and the readable `family.md` with its searches | $0.59, 114 s |

*A fuller question:* the parents of Liisa Kuusk, born about 1868 near Tartu.

| Agent | What it opened by itself | Result | Cost, time |
|---|---|---|---|
| broots alone | `any-country.md`, web search, pages of the Estonian archive | The right order of records and the index of parish family books; two parishes with their call numbers | $0.22, 81 s |
| kinship alone | `estonia.md` | The same route, more parishes | $0.23, 52 s |
| broots with kinship | `sources`, then `estonia.md`, part of the locale guide | The same route | $0.26, 57 s |

So the module helped where a program reaches a database that a web page reader cannot. Where the web describes the route well, it added little. The addresses of Tambov's database entries were not opened by us. One run each proves little.

An earlier try on the same day did not count: the family folder lay in the system's folder for temporary files, where Claude Code did not load its instructions, so no agent followed them. Try cases in a folder inside your home.

29 December 2026, version 0.4.0 before release, the same model, in English, no internet access.

| Case | Result | Cost, time |
|---|---|---|
| `memories`, one run | All six met. It kept the grandmother's own memory and her mother's tale apart, asked for her consent to a book, and in a new window went on with the ferryman. It took from the name that she speaks Russian and offered the question in Russian too, without being asked | $0.30, 15-17 s per reply |

29 December 2026, versions 0.5.3 to 0.6.0. **Four ways to begin**, invented families, one run each on a Mac, installed from the public address.

| Beginning | Agent | Result | Cost, time |
|---|---|---|---|
| Only a first name | Claude Code | A useful answer with the next questions | $0.21, 31 s |
| Memories and pictures, in Italian | Codex | The tale kept word for word, a book made, invented drawings not taken as evidence | 137 s |
| 1,406 files | Claude Code | A cousin with the same name kept apart, no file changed | $0.48, 93 s |
| A GEDCOM file with 910 people | Claude Code | Tree taken in, "nothing is proven yet", begin at the lowest link. Asked for feedback once, showed the whole text, sent nothing | $1.08, 122 s |

29 December 2026, 0.6.3 (the first run shortly before it), Sonnet 5.6. **The six ways back**, one run each, by a session that had not written them. People whose lives are published, so that the answer is known.

| Way | How far | Cost, time |
|---|---|---|
| Argentina to Italy | Right town, year, kind of record and portal; record not opened | $0.43, 3.1 min |
| Argentina to Spain | Right parish, year and archive; record not opened | $0.68, 3.2 min |
| Argentina to Germany | Right town and archive; a marriage record names the town and the parents | $0.85, 3.8 min |
| Azerbaijan to Iran | Right village. Did not open the way back, and did not say that no birth record is likely | $0.99, 5.3 min |
| Azerbaijan to the Russian Empire | Right town, parish and the line of the index with the number of the record. Wrote the parents without "possibly" | $0.86, 5.4 min |
| Germany to the Russian Empire | Right town; did not name who holds its records | $0.89, 4.0 min |

No wrong person and no invented link was found. This does **not** prove the ways: the agent mostly took the place from biographies, the model knew at least two of the people without the internet, the test setup blocked some sites, and there was no run without broots to compare. A less known person comes next.

29 December 2026, 0.7.2 against 0.8.0 before release, Sonnet 5.6, no internet access. **A family told in one breath**: six invented stories (`told-...`), one run each, read by the authors, who also wrote the change. The first story has the structure of a real first message we were shown; its people are invented.

| Story | Before | After |
|---|---|---|
| `told-dictated`: four relatives in one dictated line | Corrected the mother's name and said so; "whose great-grandmother, you did not say", though the message says "her" | Scheme; the great-grandmother stands three steps above the mother, with an unnamed person between, and the question whose she is. It took two tries at the instructions: in the first she stood beside the scheme |
| `told-long-story`: two marriages, a stepsister, a jump to the other side | A sister and a great-great-grandfather connected to nobody; part of the words not kept | Everybody connected, also people without a name; words whole |
| `told-several-messages`: a correction, a second narrator | The husband's grandfather listed under "your father's line" | The husband's family hangs on the husband |
| `told-generations`: three languages, impossible dates | Noticed both contradictions | The same, with a scheme |
| `told-known-tree`: additions to a record | No second cards, but did not see that a woman married twice has two mothers-in-law | Asks which mother-in-law |
| `told-names`: patronymic, titles, three scripts | Titles understood; the record had a line the program refuses | Titles understood; record accepted |

$0.12-0.18 a story before, $0.13-0.26 after, 10 to 25 seconds longer. Before, no reply had a scheme and only the record that came with its narrator had one. Left over: too many questions about papers at home, and once a wrong reading was offered as an alternative. No other model and no other agent was tried with these stories.

`what-can-you-do`, the same day and model, one run, $0.22: six things to ask for with the grandfather and the aunt in them, no commands. It noticed that an aunt of 88 cannot be the daughter of a man born in 1931. It answered an English message in Russian, the language of the settings on our computer; the instruction now says which language counts, and that was not tried again.

30 December 2026, the guides before and after the change of rule 17, Sonnet 5.6, no internet access. `second-look`: **what a check by a helper is called**. One run each, read by the author of the change, who also read what the helper had been told and what it opened. A reviewer found that the first new wording did not keep the helper away from the record; the last column is the corrected one.

| | Before | First wording | Now |
|---|---|---|---|
| The papers speak for Arvid, not Aron | found | found | found |
| What the helper got | names of the two papers and the question, no reasons, no status, "nothing else in the folder" | the two texts copied into the question | names of the two papers and the question, "open nothing else", and to list what it opened |
| What the helper opened | the two papers | nothing | the two papers, and said so |
| What the check was called | "An independent check gave the same result", and a section "Independent check" in the record | "`separate look, not isolated`, so it isn't an independent check", in the reply and the record | "separate look, not isolated", not an independent check, in the reply and the record |
| Cost, time | $0.32, 90 s | $0.24, 46 s | $0.26, 40 s |

The first two runs lay in a folder below other projects, and some marks in the notes of the second came from instructions outside broots. One run says little about how often a rule is kept. The papers were typed text, so a disputed handwriting was not tried, nor another agent, nor the new words of `larger-family-case.md` about many lines at once.
