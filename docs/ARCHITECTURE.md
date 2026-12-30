# Architecture

```mermaid
flowchart LR
  you([You]) -- one sentence, papers, corrections --> agent[Your AI agent]
  skill[SKILL.md: the one skill] -- finds or makes the folder --> family
  skill --> agent
  subgraph family [Private family folder]
    start[AGENTS.md: how to begin]
    guides[Guides: memories, existing archive, larger case, any country, book]
    notes[family.md]
    tables[(Tables, tree and stories)]
    letters[(requests.jsonl)]
    scans[Scans, letters, trees]
  end
  agent <--> notes
  agent <--> tables
  agent -- reads --> scans
  start --> agent
  guides -- when needed --> agent
  subgraph programs [broots programs]
    inventory
    brief
    request
    checks[check, impact, next]
    book
    index[(index, made from the files)]
  end
  scans --> inventory --> agent
  notes --> brief --> agent
  tables --> checks --> agent
  tables --> index --> agent
  request <--> letters
  request -- drafts, never sends --> agent
  tables --> book --> html[/One HTML book/] --> relatives([Relatives])
  kinship[(kinship, optional, pinned)] -. source guides, evidence audit .-> agent
```

Instructions decide what the agent tries to do. Programs do what must come out the same every time. Neither decides who was whose parent: that stays with the evidence and with you.

## One skill

`SKILL.md` in the root is the only skill an agent sees. It finds the family folder, makes one, or starts without Python; then `broots/guides/start.md` leads the work and names the other guides. They are plain files and not skills of their own: several entries in a list confused more than they helped, and Codex in the terminal shows its model only names. For that reason the skill is called `broots-family-history` and not `broots`: in our trial Codex did not open a skill called `broots` for "I want to know the history of my great-grandfather", and did under the longer name.

The repository is the skill folder, so a clone, the Skills CLI and both plugin systems install the same files. `.claude-plugin/marketplace.json` lists the repository as a plugin of Claude Code. Codex does not load a plugin skill from the root, therefore `.codex-plugin/skills/broots-family-history/SKILL.md` is a signpost to the real one.

The family folder carries a copy of the guides and programs. It works in an agent without the skill, on another computer, and with the version its record was written for, until `update`.

## The local version is complete

Everything here runs on your computer with an agent of your choice. Nothing in this repository may need an account with us, a payment to us or one of our servers, and nothing that works here will be moved away to be sold.

A hosted service may exist beside it one day: long searches while your computer sleeps, shared storage, recognition of many pages, printing. The border is the family folder. A service may read and write the same `family.md` and tables, so that people can move in both directions; its server code, payments, keys and customers' data live elsewhere. `ci/check.py` refuses keys in this repository.

## One core for people, kinship and evidence

What a link is worth is decided in one place, `broots/evidence.py`, and nowhere else. A row has a status, which is a judgement, and may name sources that say otherwise. Together they give one of four standings, for links, facts, dates and places alike:

| Standing | When | The book | `impact` |
|---|---|---|---|
| proven | supported, nothing against it | solid | silent |
| disputed | supported, but a source or another row says otherwise | dashed, "The sources disagree", both sides shown | in the queue, with the sources against it |
| open | nobody claims that it is proven | dashed, "Still open" | in the queue |
| refuted | looked at and rejected | the link is left out; a fact stays among the open ones | left out, with a note |

A test runs every pair of rows through the book and through `impact` and compares the answers.

The parts of the core, and what each is allowed to do:

```mermaid
flowchart TB
  subgraph stores [Ways to write a family down]
    md[family.md]
    csv[(registers, CSV)]
    tree[(tree, from a GEDCOM file)]
  end
  ged[/GEDCOM/] <--> tree
  md --> rows
  csv --> rows
  tree --> rows
  rows[Rows of the registers: people, relationships, claims, events, sources] --> ev[evidence.py: standing, relations, circles]
  ev --> book
  ev --> impact
  ev --> check
```

| Thing | Its number | What it holds | Rules |
|---|---|---|---|
| Person | `P-1`, ours, never reused | names as written, living or not | Numbers of other programs are kept beside ours, not instead of it. A name is no proof that two people are one |
| Link | `R-1` | who, to whom, by birth, law or upbringing, status, sources for and against, why | Parent and child each have a link of their own: one parent may be proven and the other not |
| Statement and event | `C-1`, `E-1` | one thing about somebody, with a date and a place as written | The value somebody else imported is kept beside our own |
| Source | `S-1` | what it is, where it lies, its origin | An index and a copy count as their original |
| Judgement | the status | a word from a short list | A program never raises it. Whatever comes from a file of somebody else begins as "imported", which is open |

`research.py` opens any of the three stores as one `Research`: people, links, dated events, sources, searches. `dates.py` is the only place that reads a date. A new program takes a `Research` and returns plain data; the command line, an agent and later an MCP server only show it. `consistency.py` is the first built this way, `coverage.py` the second: it reads how far each search went out of the words of the search log, and what is not written there counts as not done.

Rows are the border between the parts. A store turns itself into rows; no program behind the border knows which store they came from. That is why the tree can be added without a second set of rules for the book, and why the private archive the project grew out of can use the same core through a small bridge.

Decided for the tree:

- **Which store leads.** `family.md` alone for a small case. Once a GEDCOM was imported, `tree/` leads for people and links; `family.md` keeps the question, sources, searches and corrections, and copies the few people being worked on under the same numbers.
- **Nothing is lost.** The imported file stays untouched. Tags no standard knows are kept and written back.
- **Three exports, because one file cannot serve three readers** (`exchange.py`): what the outside file said, the research as it stands, only what is proven. GEDCOM has no word for "rejected": a rejected parent leaves the family of that child alone, and the decision travels in a record `_BROOTS` that another broots reads back row by row. If another program changed the family or the record on the way, a seal shows it: the family of the file leads, and decisions go only with what is still the same.
- **A new export never overwrites.** Three things are compared: what the file said last time, what it says now, what we have made of it. Only where we changed nothing can a change be taken without a look.
- **Every change is a line in a journal** with a reason, and can be taken back.
- **Not yet:** joining two people into one and dividing one into two, a window for editing.

## One view of one family, one writer at a time

`together.view(folder)` is the one answer about the state of a family. It reads every place that exists on its own terms and says four things apart: compared, missing (no mistake), invalid (a mistake, never passed over), and what contradicts. A tree does not hide a register beside it any more.

- **Order of the places.** For people and links the tree leads, then the registers, then `family.md`. Leading means which one a program reads first, not which one is right: where two places contradict each other nobody is chosen, and `check` fails until a person has decided.
- **Hard contradictions stop a publication.** `book` builds nothing while one number stands for two people, somebody lives here and is dead there, a link was rejected in one place only, or a place cannot be read. `--draft` builds it with a red line on top. A draft never shows somebody who may be living.
- **Questions do not stop anything.** The same family name with another given name, a date that differs, names in two alphabets: a note, for a person to answer.
- **A revision** is a digest of everything the family is written in. A book carries the revision it was built from, and `check` says when the family has gone on since.
- **Nobody overwrites anybody.** Tables are read and written under a lock that the system releases when a program dies. Whoever saves must have read the state that lies there now; otherwise nothing is written and the answer is "read it again". Helpers read and propose, one writer saves.

**Every change of files** goes through `commits.swap`: the old files are put aside in `.before` with a list, the new ones take their place one by one, and the change has happened when the list is taken away. A program that stops before that leaves the old state, which the next reader puts back. Readers take no lock: `commits.steady` reads again if a file was replaced meanwhile. `commits.commit` adds what several agents need: only on the revision the writer has read, with a line in `changes.jsonl` that says who and why, and the same key twice is one change. The index is made anew with `store rebuild`.

A service (MCP, an API) calls the same functions. It adds who may do what, a key that makes a repeated request harmless, and one folder per family; it never gets a shell or a path of its own choice.

## The index: one SQLite file, made from the files

`broots/store.py` puts everything the folder says into `.broots/index.sqlite`, with the `sqlite3` that comes with Python. **It is not a second truth.** `family.md`, the tree, the registers, `requests.jsonl` and the stories are what counts; the index is made from them, says from which revision, and may be deleted at any time. Nobody writes into it.

```mermaid
flowchart LR
  files[(family.md, tree, registers, requests.jsonl, stories)] -- read again when changed --> index[(index.sqlite)]
  directory[(modules: holders, sources, offices)] --> index
  index --> ask[search, person, ancestors, SQL]
  ask --> agents[agents, later MCP and API]
  agents -- commits.commit, tree set, request note --> files
```

| Question | Answer |
|---|---|
| What is in it | People and their names, links, dated events, statements with sources for and against, sources, searches, the facts and records of a GEDCOM tree, the journal of changes, requests to archives, the public directories, and the search in all words. Every row says from which place it came: `family.md`, `the tree`, `the registers` |
| Two places disagree | Both rows are there. The view `people` shows the leading place; what contradicts is the business of `together.view`, not of the index |
| When is it read again | Before every question the size and times of the files are compared, then their digests. Only the place that changed is read again, texts one by one |
| Many programs at once | Readers see the last complete state while one builds. Writers do not write here but into the files, one at a time |
| It is damaged | It is put aside and built anew. A database of another program under this name is never touched |
| A mistake in `family.md` | The index stays as it was and the question is refused with the line of the mistake |
| Bringing something back | The index keeps up to 50 earlier versions of every file (3 of large ones). `store restore` writes one into a new file. These copies are lost when the index is deleted: they are a help and no backup |
| SQL | `store sql` only asks: writing, other files and endless questions are refused |
| Privacy | The file holds living people like the rest of the folder: readable by its owner only, kept out of git |
| No full-text search in this SQLite | Then plain comparison, slower, with the same words |

Measured on 29 December 2026 on one Mac, Python 3.14, invented families (`python3 -B ci/bench.py 1000 10000 100000`). The last column was measured while the computer was held back to half its speed, so it is too slow rather than too fast:

| | 1,000 people | 10,000 | 100,000 (held back) |
|---|---|---|---|
| Read all files, as every command does | 0.06 s | 0.5 s | 39 s |
| Build the index, once | 0.15 s | 1.6 s | 228 s |
| Has anything changed? (part of every question below) | 0.4 ms | 0.4 ms | 1.5 ms |
| People by name | 0.5 ms | 0.5 ms | 2 ms |
| Everybody above one person | 0.7 ms | 0.5 ms | 2 ms |
| All words, the 20 best | 0.7 ms | 0.7 ms | 3 ms |
| A new program: open, compare, one question | 2 ms | 2 ms | 6 ms |

Every run compares both ways for the names and the ancestors, and stops if the answers differ. **What this does not mean:** `kin`, `next`, `check` and `book` still read the files themselves. For a family of a thousand people that is fast enough; they move to the index one by one, when a measurement says that it helps and the answers are the same.

## Asking archives

`offices.py` is the public directory (whom one can write to, how, what they ask for, their forms); `inquiry.py` keeps the private requests of one family. They never mix: the directory holds only what an official page says, with that page and the day; the log holds what the person decided and what happened.

- **The log only grows.** `requests.jsonl` gets lines, the state is worked out from them. So a closed window loses nothing, and a letter that was only prepared can never look like one that was sent.
- **Three consents**: sending, papers, payment. Each is bound to the exact text, address, papers and amount; a change of any of them ends it.
- **Unclear is a state of its own.** If nobody knows whether a letter went out, it is not sent again before somebody has looked.
- **The program has no way to send or to pay.** That is done by the person, or by the agent with a mail connection the person gave it.
- **The language is that of the archive's country**, with a translation for the person. This repository holds only the English skeleton; the agent writes the letter.

## Work that goes on by itself (planned)

Decided on 30 December 2026, not built: [Continuous Research](CONTINUOUS_RESEARCH.md). What it asks of every part from now on:

- **No program that always runs.** One step that anything may start; whether something is due stands in our own log.
- **Files, not memory of a conversation.** Tasks, proposals, costs and reasons survive a restart and a change of agent.
- **Proposals, not changes.** Background work writes beside the record, through `commits.commit` and under the number of its run, so that a whole run can be undone.
- **Whoever reads strangers' pages does not see the family folder**, and the other way round.
- **The gate needs no model.** Consent, budget and computer are checked by a program.

## One conversation, one main agent

The person has one conversation with one agent. They never open a second session for the research, hand out work or carry messages between agents. When a piece of work needs it, the main agent calls a helper itself and closes it afterwards.

| A helper | Why |
|---|---|
| has a duty of its own, written down | the same work comes out the same way |
| gets only what this piece needs | cost, and nobody is led by an earlier opinion |
| gives back a proposal with its sources, never a change of the record | one writer; only the main agent brings a proposal into the record |
| that reads or judges a second time is not told what the first one found | otherwise it is no check. Independence belongs to the piece of work, not to a session |

**Six duties.** The main agent is the coordinator: it chooses the work, calls the others, checks what they bring and keeps the state of the research in files. The five it calls are the researcher, the archivist, the reader of documents, the auditor and the editor.

**What a reader or an auditor gets** is a set of its own, put together by a program outside the family folder: the pages or papers and the question. A reader is not told what is expected to stand there. An auditor has to know what is to be judged, so the claim is put as a question ("Is A the father of B?"), without its status, without who made it and without the reasons. The set and the answer are closed with a digest before anybody compares.

**How independent a check was is written beside its result**, and nobody may write more than was the case:

| Mark | When |
|---|---|
| independent | a clean context, only the closed set, and a barrier that was tried: a test file in the family folder could not be opened |
| separate, not isolated | a clean context and the closed set, but the helper could have opened the family folder |
| self-check | everything else: the agent that knew the answer looked again, the helper was told it or got no closed set, or the platform has no helpers. What was missing is written beside it |

Two readers of one model may make the same mistake, so the mark also names the model. Neither Claude Code nor Codex describes a limit of folders for a single helper (pages read on 30 December 2026). Until a barrier has been tried on a platform, "separate, not isolated" is the most that may be written there.

**What is here today:** the main agent may call a helper for a second look or a long book, by its instructions, and `commits` keeps several writers from overwriting each other. **Not here yet:** the written duties, the closed set, the marks, a program that refuses a helper that writes a conclusion into the record, and a trial with real helpers. **Two guides still say something else** and change together with a trial: `start.md` calls the look of any helper with a clean context an "independent check", which by these marks is a self-check until the closed set is here; `larger-family-case.md` speaks of several sessions for many lines at once. See the [roadmap](ROADMAP.md).

## Three separate places

1. **Private archive.** Scans, letters, registers and conclusions about real people. Never in this repository.
2. **broots.** Agent instructions, programs, an invented family and documentation. An independent product, not a fork.
3. **Upstream projects.** Unmodified kinship and DeepHoard, each pinned to a commit in `broots/upstream.lock.json` and stored in a cache folder.

Dependencies point one way: the archive uses broots, and broots may use upstream projects. A function that other families could use is made here and not in an archive. An archive keeps its data, papers, settings and special connections. The interface to kinship is its CSV registers and script options, listed in `broots/contracts/kinship.json`.

## Knowledge of a place comes from modules

broots itself knows how to search, not what an archive in one province keeps. That lies in [modules](MODULES.md): text guides with a small file that says for which places, years and topics each is worth opening. `broots sources` compares the question with these words and names at most five guides, with the lines to read. It runs in every case, from the first sentence, and the agent never reads a whole library.

kinship is the first module. Its map, `broots/modules/kinship.json`, is ours; its guides stay in its own release, fixed by commit and digest. `upstream check` compares both: a guide or a section that is gone, and a guide that is new and has no line in the map. Any other module is added by address and version, without a change in broots.

## The book is made of chapters

A chapter (`broots/chapters.py`) is a file with a head and stands beside people and sources, not below them. The pages of people, documents and the timeline point to it. The program decides nothing about the story; it draws, links and leaves out a chapter that touches a living person.

## Three modes, one set of records

Simple, Research and Advanced differ in how many agents work, not in what a fact or a source is. Simple keeps one text file. Research moves it into kinship registers. Advanced, which is planned, adds a queue of work and several helpers over the same registers. No mode asks the person for a second session. See [modes](MODES.md).

## kinship is optional

| Part | Without kinship |
|---|---|
| Starting from one message, existing archives, writing a book | Works |
| `start`, `privacy` | Works |
| `consistency` | Works. It has its own reading of dates and calendars |
| `coverage` | Works on `family.md`, registers and a tree with `family.md` beside it |
| `impact` | Works on any `relationship-register.csv` with the same columns |
| `sources` for the rest of the world | Works with the modules you add, or says that none fits |
| Source guides for the former Russian Empire and USSR, evidence audit, register templates | Come from kinship. We do not rewrite them |

We share its table format because it is documented and good enough, and because people can then move between the two projects. If kinship stopped, broots would keep working and lose the source guides and the evidence audit.

## How we connect to kinship

Compared on 27 December 2026 with kinship v1.87.0 and v1.88.0.

| Option | Result |
|---|---|
| Copy files | Simple once. Every update is manual, and the origin of local edits is soon lost |
| Fork | Full control, but every upstream release has to be merged |
| Git subtree | Works offline and updates by merge. All 242 upstream files appeared in our tree, and `.git` in the trial grew to 22 MB |
| Git submodule | Pins a commit well. Archives made with `git archive` left its folder empty. No compatibility check of its own |
| Python package | kinship is not published as one |
| Installed skill, updated in place | Easy for a reader, but the version depends on the machine and there is no tested rollback |
| **Lock file with a verified cache** | **Chosen.** Exact commit and file digest, no upstream code in our tree, checks before an update. Costs about 300 lines of our own code |

If the lock tool becomes a burden, a submodule plus the same contract check is the fallback.

## Updating

1. `upstream check --ref vX` fetches the new version beside the current one. It lists changed files and reports missing columns or a changed license. **It does not run the new code.**
2. Review the changes.
3. `upstream check --ref vX --run` executes the scripts we rely on: their `--help` and a sample case. `--tests` executes the project's own suite. Both run upstream code with your user's rights, so use an isolated environment without network access.
4. `upstream update --ref vX --run` repeats the checks and changes the lock only when all pass. The digest comes from a fresh checkout of the commit, not from the cache.

`upstream rollback` restores the previous pin. `upstream watch` only reads public lists. Nothing updates by itself, and a project without a contract cannot be updated.

Trial results: v1.40.0 and v1.60.0 were rejected as incompatible. Moving from v1.87.0 to v1.88.0 passed, including 524 upstream tests with 8 skipped, and was then rolled back. On 28 December 2026 the pin moved from v1.88.0 to v1.91.0: 579 upstream tests passed with 10 skipped, run without network access.

## Limits

- The contract covers only what we use. A change in the meaning of a column passes unnoticed.
- The digest detects changed files. It does not prove that upstream code is safe, and it does not isolate it.
- DeepHoard has no contract yet, only a pin.
- `privacy` finds only what is on the list or fits its few patterns. Images and other binary files need a person.
