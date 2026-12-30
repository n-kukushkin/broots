# Roadmap

What is missing and how we decide that a part is ready. What is here already stands in the [README](../README.md#how-far-each-part-is) and in the [changes](../CHANGELOG.md), not a second time on this page. No version waits for a day in the calendar.

Everything here is open for others too: say so in an issue. Small finished tasks are [in the queue](https://github.com/n-kukushkin/broots/labels/ready).

## Next versions

| Version | What it brings | Needs | Ready when |
|---|---|---|---|
| 0.14.0 | **Tree:** joining two records of one person and dividing one, a warning when `family.md` and the tree differ, GEDCOM files of other programs | files from other programs than MyHeritage | A wrong joining can be undone after other changes; every source stays with its statement; files of three programs go in and out |
| 0.15.0 | **One core** for the private archive this project grew out of, side by side with its old programs, then instead of them | the version before; two weeks with the same answers from both | Same ancestors, same queue, same warnings on the same data; the old program is switched off, not kept |
| 0.16.0 | **For other programs:** the record read through MCP, a long search that waits for an archive and goes on | the prototypes below | A second program reads a case without changing it; an answer that arrives twice is stored once; what a service must keep is in the [security architecture](SECURITY_ARCHITECTURE.md#before-there-is-a-service) |
| 1.0.0 | **A promise:** the format of the record, the tables and the tree stays readable by every later version | outside users on Mac, Windows and Linux; a review of living people's privacy by somebody from outside | Ten families that are not ours were begun by people we do not know, and their reports are answered |

## Between the versions

| What | State | Accepted when |
|---|---|---|
| Countries: where to look, who holds a record, whom one can write to | Growing. Each source says how far it was tried | An independent trial from a name and a place after emigration ends at the right archive |
| Institutions one can write to | Begun with two state archives in Russia. Next: Italy and Argentina | Somebody who did not write it gets from the idea to an answer |
| Letters to archives | The whole way is here, no real letter yet | Three real letters by real people, one of them answered with "nothing found" |
| Modules made by others | The format, the check and `module add` are here. Nobody outside has made one | Another agent makes a module for one country without changing broots |
| Fewer tokens for "continue" | One page instead of the record is here. The instructions are still long | Measured: the same answers for less than half |
| Commands that ask the index instead of reading all files | One by one | A measurement says that it helps, and the answers are the same |

## Later

| What | Accepted when |
|---|---|
| Sleeping lines: a new place wakes an old question | A new surname in the record finds the old notes by itself |
| Texts that depend on a changed fact. Today `check` finds the old value and an out-of-date book | A changed date lists every story that rests on it |
| A blind second reading of a disputed record. Today a rule for the agent | It is stored with its kind |
| Taking in one document, versions of one image | The same page scanned twice is one source |
| Recognition of printed and handwritten text on one's own computer | Measured on public pages; one heavy job at a time |
| A window to see and edit the tree | A change by hand and a change by the agent land in one history |
| Reminders for relatives without a server, as a calendar file | Opens on a phone and names the next question |
| The original voice inside the book | The passage plays without a network |
| Themes of the family that are still empty, a page for each place, several pictures of one document | Shows gaps without becoming a form to fill in |

## Ideas, not plans

An interface for other programs over the network, a hosted service by the maintainer, a page where a relative answers without an account, a book under a web address. A hosted service would be separate and optional and is not part of this repository. Payments are not planned here at all.

## Trials

January 2027: a second program that only reads the record (MCP), one long case with an answer that arrives twice, and five variants on the same data: the plain model, kinship, broots, broots with kinship really called, and a private family system. We measure confirmed findings, false links, omissions, time, cost, interventions and successful continuation. The judge does not know the variant. The trials so far: [evals](../evals/README.md).
