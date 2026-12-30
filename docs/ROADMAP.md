# Roadmap

What is missing and how we decide that a part is ready. What is here already stands in the [README](../README.md#how-far-each-part-is) and in the [changes](../CHANGELOG.md), not a second time on this page. No version waits for a day in the calendar.

Everything here is open for others too: say so in an issue. Small finished tasks are [in the queue](https://github.com/n-kukushkin/broots/labels/ready).

## Where most of this comes from

broots grew out of the private research of one family. That project has working programs that broots does not have yet: they read handwriting, follow letters, check conclusions a second time. They move here one after another, made general and in English, and the private project then uses broots instead of its own. What works there is not finished here: each part below counts as done only when it works on an invented family and on a copy of the real archive.

Each part is accepted when **nothing was lost** (counted before and after), **the answers were compared** with the older program, and **there is a way back**.

## Next versions

A version says what belongs together. A finished part does not wait for the others: it is released when it is ready, and the numbers move.

| Version | What it brings | Ready when |
|---|---|---|
| 0.14.0 | **Nothing of a research gets lost:** papers that disagree, open questions, a remark to a date, whether the person in a paper is the same person, papers one still expects, conclusions that rest on other conclusions. A changed fact lists every conclusion and story that rests on it. Joining two records of one person and dividing one | A large real archive goes in and comes out with every one of these items, counted; a wrong joining can be undone after other changes |
| 0.15.0 | **Papers:** taking in one document, the same page photographed twice, search by call number and by the names of scans, other spellings and reading errors, which pages were really read. A new surname or place wakes the old notes by itself | The same page in another picture is one source; the original is not touched; "not found" names the pages that were read |
| 0.16.0 | **Reading:** recognition of printed pages and of handwriting on one's own computer, a search for a surname inside scans, a blind second reading that is stored with its kind. One heavy job at a time, with limits, a pause and a continuation | Measured on public pages; an interrupted job loses nothing; Mac, Windows and Linux |
| 0.17.0 | **Letters and checks:** mail through the connection that the agent has, or saved letters where there is none; answers find their request; what is due. A second look at a conclusion that sees the evidence and not the opinion. A look at sources for changes, where they allow it | Only a text that was approved word for word leaves; an answer that arrives twice is stored once; the second look finds a mistake that we hid |
| 0.18.0 | **Work that goes on by itself:** tasks with a clear end, helpers where the agent has them and one step after another where it has none, long work with a limit | The person sees one conversation and no roles or numbers; both ways give the same result; it stops at the limit and when nothing moves |
| 0.19.0 | **The book as an editor makes it:** a selection for one reader, finding a story, checking every sentence against its source, words of kinship seen from the reader | A family book made here is as good as the one made by the private programs, in the eyes of its reader |
| 1.0.0 | **A promise:** the format of the record, the tables and the tree stays readable by every later version | Ten families that are not ours were begun by people we do not know, on Mac, Windows and Linux; a review of living people's privacy by somebody from outside |

**Several agents are thought of from the start.** Every new part keeps its state in files, can be interrupted, writes only through one door and does not need to know which agent, or how many, are at work.

**Heavy parts are never part of the installation.** A model or a program for reading scans is fetched only when it is needed and the person has said yes.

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
| A window to see and edit the tree | A change by hand and a change by the agent land in one history |
| Reminders for relatives without a server, as a calendar file | Opens on a phone and names the next question |
| The original voice inside the book | The passage plays without a network |
| Themes of the family that are still empty, a page for each place, several pictures of one document | Shows gaps without becoming a form to fill in |

## Ideas, not plans

A hosted service by the maintainer, a page where a relative answers without an account, a book under a web address. A hosted service would be separate and optional and is not part of this repository. Payments are not planned here at all.

## Trials

January 2027: a second program that only reads the record (MCP), one long case with an answer that arrives twice, and five variants on the same data: the plain model, kinship, broots, broots with kinship really called, and a private family system. We measure confirmed findings, false links, omissions, time, cost, interventions and successful continuation. The judge does not know the variant. The trials so far: [evals](../evals/README.md).
