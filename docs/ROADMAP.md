# Roadmap

What is here, what is missing and how we decide that a part is ready. "Now" means that a person who downloads the release has it.

Who: **core** is the maintainer's main agent, **research**, **sources**, **data**, **review** and **editing** are its helpers. Everything marked "planned" is open for others too: say so in an issue. Small finished tasks are [in the queue](https://github.com/n-kukushkin/broots/labels/ready).

## Directions

| Direction | What it is | State |
|---|---|---|
| Core | The record, evidence, checks | Now |
| Tree | An open family tree, GEDCOM in and out | Now, new in 0.6.0 |
| Feedback | What the person says about broots, without the family | Now, new in 0.6.0 |
| Skill | One sentence to install and to begin | Now |
| Memories | What relatives remember | Now, a guide and 52 questions |
| Books | Chapters of any kind, pages, printing | Now |
| Modules of knowledge | Guides to the sources of one part of the world, chosen by the question | Now: kinship, and countries of our own that grow by the day |
| MCP | The record for other programs, reading only | Planned, 10 Jan |
| Agent | A long search that waits and goes on | Planned, prototype 10 Jan |
| API | Genealogy for other programs and agents | Idea |
| Cloud | A hosted service by the maintainer, separate and optional | Idea. Not in this repository |

These are parts of one project and not separate repositories.

## Next versions

No version waits for a day in the calendar, only for the one before it or for the thing named under "needs".

| Version | What it brings | Who | Needs | Ready when |
|---|---|---|---|---|
| 0.6.x | Countries: Argentina, Italy, Spain, Iran, Azerbaijan, Germany, and the way back from the country of arrival to the place of birth | sources, research | nothing | Each country has sources that were opened and searches that returned a record; an independent trial of six ways, from a name and a place after emigration, ends at the right archive |
| 0.7.x | Research that needs no other project: consistency of dates and links (here), what an imported tree already says about its sources (here), what to do next (here, 0.10.0) | core, research | nothing | Works with kinship removed; same or better answers than kinship on the same data; tried on one large real archive |
| 0.8.0 | A family told in one breath is understood and shown before it is searched; who is who; whether broots is connected; what was searched and what was not (all here) | core, research | nothing | A trial with stories that somebody else wrote; Claude Cowork tried from the first sentence to the book |
| 0.9.x, 0.10.0 | Reading one GEDCOM X record, which archive holds a record by place, year, event and faith, what to do next (all here). An index was put off then, because up to about 1,000 people a case opens in a second. Taken up again for 0.12.0 | core, data, research | measurements and checked rows about jurisdictions | Twelve test questions end at the right archive; the index can be deleted and comes back |
| 0.12.0 | No book on a contradiction, no writer over another; an index in SQLite made from the files; asking archives (all here). The directory of institutions grows country by country | core, sources, research, data, editing | nothing | The index can be deleted and comes back the same; a trial by somebody who did not write it, from the idea to an answer; Italy and Argentina in the directory |
| 0.13.0 | Tree: joining two records of one person and dividing one, a warning when `family.md` and the tree differ, other programs' GEDCOM files | core, data | files from other programs than MyHeritage | A wrong joining can be undone after other changes; every source stays with its statement; files of three programs go in and out |
| 0.14.0 | One core for the private archive this project grew out of, side by side with its old programs, then instead of them | core, research, review | 0.13.0; two weeks with the same answers from both | Same ancestors, same queue, same warnings on the same data; the old program is switched off, not kept |
| 0.15.0 | Reading the record from other programs (MCP), a long search that waits for an archive and goes on | data, core | the prototypes | A second program reads a case without changing it; an answer that arrives twice is stored once |
| 1.0.0 | A promise: the format of the record, the tables and the tree stays readable by every later version | core | outside users on Mac, Windows and Linux; a review of living people's privacy by somebody from outside | Ten families that are not ours were begun by people we do not know, and their reports are answered |

## 1. Memory of the research

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| Record of a case, "continue" in a new window | Now. Tried on one invented case | core | 30 Dec | The agent names the state and the next step without questions already answered |
| Corrected mistakes that a text still repeats | Now: `check` | core | done | A withdrawn village is found in the story and not in the quoted words |
| Old notes searched for a new name | Now: `revisit`. No scans, no PDF | core | 10 Jan | Runs by itself when a new surname enters the record |
| Ranges already searched, empty searches | Now: `coverage` | core | done | A second search of the same pages is noticed |
| Sleeping lines | Planned | research | 17 Jan | A new place wakes an old question |

### Voices of the family

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| One question at a time to a relative, photographs, voice messages as text | Now: a skill. Tried on one invented case | editing | done | The next question grows from the answer; own memory and hearsay stay apart |
| 52 questions for a year | Now: a list | editing | done | |
| Second year, several relatives at once, questions by children, for those who have died | Partly: rules in the skill | editing | later | Nothing is asked twice; a pause or a refusal does not break it |
| Reminder without a server | Planned: a calendar file | core | later | Opens on a phone and names the next question |
| Original voice inside the book, passages by minute | Planned | data | later | The passage plays without a network |
| A page where a relative answers without an account | Design only. Needs a server | core | later | Owner's decision first |

## 2. Evidence and kinship

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| Status of each statement and link, copies not counted twice | Now | core | done | An index of a document does not become a second source |
| What falls if a link is wrong | Now: `impact`, from tables | core | done | |
| Memory of the family beside documents | Now | core | done | A document does not erase the memory |
| Namesakes, changes of surname, several paths of kinship | Partly: rules for the agent; adoptive and other roles in the record | research | 17 Jan | An invented case with two men of one name and an adopted child |
| Dates that cannot be true | Now: `consistency` | core | done | |

## 3. Work and checking

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| Second look at a disputed link | Partly: a rule, no program | review | 10 Jan | A blind second reading is stored with its kind |
| Queue of tasks, handing over results, no repeated actions | In a private project | core | 10 Jan | The one-case agent below |
| Texts that depend on a changed fact | Partly: `check` finds the old value and an out-of-date book | core | 17 Jan | A changed date lists every story that rests on it |

## 4. Documents and data

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| Survey of an existing archive, exact copies | Now: `inventory` | data | done | |
| Taking in one document, versions of one image | In a private project | data | 17 Jan | The same page scanned twice is one source |
| **broots Tree: an open family tree of our own** | Now: `tree`. Tried on two exports of one real MyHeritage tree with 1,200 people, outside this repository, and on invented broken files. Other programs, version 7 from a real program and an upload into another site are not tried | core, data | done | GEDCOM in and out without loss; every imported statement stays "imported" until a source proves it; two versions compared, chosen changes taken, our own work never overwritten; history and undo; works without any other program |
| Joining two records of one person, dividing one; the copy in the record compared with the tree | Planned, 0.11.0. Needs the journal of `tree`, which is here now | core | next | A wrong joining can be undone after other changes; every source stays with its statement |
| A window to see and edit the tree, on the same data as the agent | Planned after the item above | core | February | A change by hand and a change by the agent land in one history |
| Printed and handwritten text recognition, local models, limits on load | In a private project | data | after January trials | Measured on public pages; one heavy job at a time |

## 5. Archives and sources

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| The right guides from one sentence, without reading the library | Now: `sources`. Compares words, knows no geography | sources | done | Six invented openings for the former Empire lead to the right guide; places elsewhere stay silent |
| Who recorded an event, and where the book is now | Now: `where`, 42 rows for six countries | research | 10 Jan | Questions by somebody who has not seen the rows bring no sure wrong answer |
| Any country without a guide | Now: a skill, not tried on a real search | research | 10 Jan | Argentina to Italy from start to finish; Spain and Iran as checks |
| Regional modules by others | Now: format, check, a fixed version, `module add`. Nobody outside has made one | sources | 10 Jan | Another agent makes a module for one country without changing broots |
| What to look for next, with the reason | Now: `next`. Not tried on a real search with a person | core | 17 Jan | Tells what to look for next, with a reason |
| Letters to archives, terms and answers | kinship has a register of letters | sources | 17 Jan | |

## 6. Book and site

| Function | State | Who | Next date | Accepted when |
|---|---|---|---|---|
| Page from the conversation, documents behind phrases, photographs, printing | Now | core | done | |
| Path from the reader, brothers and sisters, adoptive parents | Now | core | done | |
| Family tree, fan of ancestors, map of moves, lives in time, the family in figures | Now. Seen in Chrome; not on a large real family | editing | done | What is not proven looks different everywhere |
| A document opens from the sentence that rests on it, both sides of a contradiction | Now | core | done | |
| A copy that opens from one reader | Now: `--for`, `--as` | core | done | |
| Chapters about any number of people, papers and places; versions for children; drawings inside a chapter; a copy with chosen chapters | Now | editing | done | A story, a migration, an investigation, a thing and a version for children in the demonstration |
| Which themes of the family are still empty | Planned | editing | 24 Jan | Shows gaps without becoming a form to fill in |
| A page for each place; the way from a relative's answer into a chapter | Planned | editing, core | 24 Jan | |
| Book on a server or as a web address | Idea | core | later | Owner of the family decides what is public |
| Several pictures of one document, a chosen branch, places for readers' own memories, what is new this year | Planned | editing, data | 24 Jan | |

## January prototypes, 4 to 10 January 2027

1. International search: Argentina to Italy, with checks for Spain and Iran.
2. A read-only MCP server over the record, compared with the command line.
3. GAIA: terms, limits and the same task for both.
4. One long case: a question, a lead, waiting for an archive, an answer that arrives twice, an updated book.

## Comparison after 2 January

Five variants on the same data: the plain model, kinship, broots, broots with kinship really called, and the private family system. We measure confirmed findings, false links, omissions, time, cost, interventions and successful continuation. The judge does not know the variant.
