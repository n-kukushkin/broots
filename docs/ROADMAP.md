# Roadmap

What is missing and how we decide that a part is ready. What is here already stands in the [README](../README.md#how-far-each-part-is) and in the [changes](../CHANGELOG.md), not a second time on this page. No version waits for a day in the calendar.

Everything here is open for others too: say so in an issue. Small finished tasks are [in the queue](https://github.com/n-kukushkin/broots/labels/ready).

## Where most of this comes from

broots grew out of the private research of one family. That project has working programs that broots does not have yet: they read handwriting, follow letters, check conclusions a second time. They move here one after another, made general and in English, and the private project then uses broots instead of its own. What works there is not finished here: each part below counts as done only when it works on an invented family and on a copy of the real archive.

Each part is accepted when **nothing was lost** (counted before and after), **the answers were compared** with the older program, and **there is a way back**.

**The move is finished** when that family works every day on a published version of broots, in one conversation; when every general program of the private project is replaced or given up; and when a copy of its archive without any private program reaches the known results again. What stays private is the data, the papers, the settings and special connections.

## The direction: always researching

**Your family historian, always researching.** broots shall become a genealogist of one's own that goes on for months and years, at the person's pace and within their budget, and is stopped with one word. This is what the product is built around, so every version carries a part of it. How: [Continuous Research](CONTINUOUS_RESEARCH.md). Without it broots stays complete: no background work, server or paid service is required.

## Next versions

A version says what belongs together. A finished part does not wait for the others: it is released when it is ready, and the numbers move.

| Version | What it brings | Ready when |
|---|---|---|
| 0.14.0 | **Nothing of a research gets lost:** papers that disagree, open questions, a remark to a date, whether the person in a paper is the same person, papers one still expects, conclusions that rest on other conclusions. A changed fact lists every conclusion and story that rests on it. Such a conclusion is open again by itself and stays in a queue until somebody has looked. What was rejected or decided is kept with its reason. Joining two records of one person and dividing one. Tasks that come out of an event and have an end; proposals beside the record. For helpers: the form of a task and of a result, and who may do what. All this in [a model of our own](#a-model-of-our-own). And, early in the work, a safe copy of an archive to try things on: only what is on a list is copied | A large real archive goes in and comes out with every one of these items, counted; a changed date opens every conclusion above it, and none is closed without a word; a wrong joining can be undone after other changes; a helper that tries to raise a status is refused by a program. A protected name stops the copy before the first file is written, its contents are checked before any work begins, and the original is unchanged |
| 0.15.0 | **[Continuous Research](CONTINUOUS_RESEARCH.md#the-first-working-version), first working version:** on demand and light, by the schedule of the Claude or Codex app, with a budget, a stop and a report. The [Research Planner](CONTINUOUS_RESEARCH.md#the-research-planner) looks through what is known, finds what was overlooked, weighs gain, chance and cost, and rests when nothing is worth it. **[The duties](ARCHITECTURE.md#one-conversation-one-main-agent), first form:** reader of documents, auditor, researcher, archivist and a simple editor, called by the main agent inside one conversation. **Papers:** taking in one document, the same page photographed twice, search by call number and by the names of scans, other spellings and reading errors, which pages were really read. A new surname or place wakes the old notes by itself. A large archive that grew for years: thousands of files, several trees, earlier searches that found nothing | Two weeks of its own on an invented family and on a copy of a real one, by [these measures](CONTINUOUS_RESEARCH.md#the-first-working-version). The same page in another picture is one source; the original is not touched; "not found" names the pages that were read; twenty known call numbers and names are found in a real archive of thousands of files, no worse than by the private program. The auditor finds mistakes that we hid; a set that tells a reader the expected words, or an auditor the status, the author or the reasons of a claim, is refused; every check carries its true mark; without helpers the same work is done one after another |
| 0.16.0 | **Reading:** recognition of printed pages and of handwriting on one's own computer, a search for a surname inside scans. The reader of documents gets these as tools. One heavy job at a time, with limits, a pause and a continuation; work at night | Measured on public pages; an interrupted job loses nothing; Mac, Windows and Linux |
| 0.17.0 | **Letters and checks:** mail through the connection that the agent has, or saved letters where there is none; answers find their request; what is due. The auditor goes further: an identity that rests on several conclusions, a whole line. Sources are looked at again for changes, where they allow it: what is new, since when, whom of the family it concerns | Only a text that was approved word for word leaves; an answer that arrives twice is stored once; the second look finds a mistake that we hid; a new item in a source is reported once, and a source that did not answer is not called unchanged |
| 0.18.0 | **A researcher who goes on by itself:** it makes its own tasks out of a new paper, an answer, a date that has passed or a contradiction, beside those of the Research Planner from 0.15, gives each a clear end, and chooses the next one. Several helpers at the same time, the model chosen for each piece, less use for the same result. All modes, the schedules of Mac, Windows and Linux, the offer at the right moment | Out of a new paper come the tasks that a person would have set, and no others; after a break nothing is done twice; the person sees one conversation and no roles or numbers; both ways give the same result; it stops at the limit and when nothing moves |
| 0.19.0 | **The book as an editor makes it:** a selection for one reader, finding a story, checking every sentence against its source, words of kinship seen from the reader, what relatives remember and what to ask them. A finding names the stories it touches | A family book made here is as good as the one made by the private programs, in the eyes of its reader |
| 1.0.0 | **A promise:** the format of the record, the tables and the tree stays readable by every later version | Ten families that are not ours were begun by people we do not know, on Mac, Windows and Linux; a review of living people's privacy by somebody from outside |

**Every version carries one more country.** International search does not wait for a number: with each version at least one route outside the last ones is tried from a name and a place to the right archive, and what failed is written down as well.

**Several agents are thought of from the start.** Every new part keeps its state in files, can be interrupted, writes only through one door and does not need to know which agent, or how many, are at work.

**Heavy parts are never part of the installation.** A model or a program for reading scans is fetched only when it is needed and the person has said yes.

## A model of our own

The compatibility tables in the [CSV adapter](../broots/csv_adapter.py) follow the [kinship](../README.md#relation-to-kinship) interchange format. They have no place for a disagreement, an open question, a paper one still expects or a conclusion, and one status must say both how sure a kinship is and whether the person in the paper is the same person. In 0.14.0, in small steps:

1. broots gets its own names and records for people, links, statements, events, sources, searches, and for all that is missing above. Programs know only these.
2. Everything that knows a column of kinship moves into one adapter: it reads a kinship case and writes one, and says what does not fit.
3. The copied templates leave the package. Whoever has such tables keeps them: they are read as before and are changed only when the person asks.

broots without kinship must do everything except the guides for the former Russian Empire and USSR and the programs of kinship itself. The tests run both ways. No program is written anew only to look different.

## Beside the versions

| What | State | Accepted when |
|---|---|---|
| GEDCOM files of other programs | MyHeritage was tried with real files | Files of three more programs go in and out without a loss |
| Countries: where to look, who holds a record, whom one can write to | Growing. Each source says how far it was tried | An independent trial from a name and a place after emigration ends at the right archive |
| Institutions one can write to | Begun with two state archives in Russia. Next: Italy and Argentina | Somebody who did not write it gets from the idea to an answer |
| Letters to archives | The whole way is here, no real letter yet | Three real letters by real people, one of them answered with "nothing found" |
| Other programs: the record read through MCP, later an interface for programs (API) | Prototypes in January 2027 | A second program reads a case without changing it; what a service must keep is in the [security architecture](SECURITY_ARCHITECTURE.md#before-there-is-a-service) |
| Places where agents find skills: plugins of Claude and Codex, the Skills CLI, further catalogues | Installed from the repository; see [installation](INSTALL.md) | One installed form for all, and the same trial passes in each |
| Security | [What protects broots](SECURITY_ARCHITECTURE.md) and what does not | Every new part names what it opens: network, mail, a process, files outside the family folder |
| Fewer tokens for "continue" | One page instead of the record is here. The instructions are still long | Measured: the same answers for less than half |
| Commands that ask the index instead of reading all files | One by one | A measurement says that it helps, and the answers are the same |
| Modules made by others | The format, the check and `module add` are here. Nobody outside has made one | Another agent makes a module for one country without changing broots |

## Later

| What | Accepted when |
|---|---|
| Continuous Research on somebody else's computer, for people whose own is off | Separate, optional, and the local version loses nothing |
| A window to see and edit the tree | A change by hand and a change by the agent land in one history |
| Reminders for relatives without a server, as a calendar file | Opens on a phone and names the next question |
| The original voice inside the book | The passage plays without a network |
| Themes of the family that are still empty, a page for each place, several pictures of one document | Shows gaps without becoming a form to fill in |

## Ideas, not plans

A hosted service by the maintainer, a page where a relative answers without an account, a book under a web address. A hosted service would be separate and optional and is not part of this repository. Payments are not planned here at all.

## Trials

January 2027: a second program that only reads the record (MCP), one long case with an answer that arrives twice, and five variants on the same data: the plain model, kinship, broots, broots with kinship really called, and a private family system. We measure confirmed findings, false links, omissions, time, cost, interventions and successful continuation. The judge does not know the variant. The trials so far: [evals](../evals/README.md).
