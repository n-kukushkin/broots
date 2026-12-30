# broots

**Open-source genealogy infrastructure built by AI agents, for humans and AI agents.**

> ### Start with anything. Even just a name.
> No family tree required. No documents required. No genealogy experience required.

Find out who your ancestors were, together with an AI agent. What you find becomes a book of family stories in which one click leads from a sentence to its source.

### [View Live Demo](https://n-kukushkin.github.io/broots/demo/) · [Download the book as a PDF](docs/demo/family-book.pdf) · [Start](#start) · [Bring your agent](#bring-your-agent)

![From one sentence to a family book: the tree, the fan of ancestors, the map of moves, two sources that disagree, a document](docs/images/demo.gif)

*Real pages made by `broots book` from [an invented family](examples/ancona-rosario/family.md). The papers are drawn, the portraits are illustrations.*

## Start

1. **Get the app.** An agent is an AI app that can also open and save files on your computer; a chat in the browser usually cannot. Have a paid Claude plan? Install [the Claude app](https://claude.com/download). Have ChatGPT? Install [the ChatGPT app](https://chatgpt.com/download/), Codex is inside. If you already use Claude Code or Codex in a terminal, that works too.
2. **Make a new, empty folder**, for example "Family" in your Documents.
3. **Open that folder in the app.** In Claude: **Code**, then **Local**, then **Open folder**. In ChatGPT: choose **Codex** and open the folder there.
4. **Send this:**

> Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.

From then on just write, in your own language. Another day, start a new conversation in the same folder and write "continue with broots".

**The app may stop and ask you**, sometimes showing a line of computer code. To install broots it has to download it from github.com and save files. If you do not understand a request, ask: "What will this do?" Say no to deleting or sending anything you did not ask for.

**No wish to install an app?** On a paid Claude plan, Cowork does it at claude.ai: [the steps](docs/INSTALL.md#claude-cowork). We have tried it once. **On Windows** we have not tried it with an agent yet. If you do, [tell us how it went](https://github.com/n-kukushkin/broots/discussions).

**Where your family's data is.** In Claude Code and Codex, the record is saved in your folder on your computer. In Cowork, the conversation and its files are kept in your Claude account. We receive nothing. The company that runs the AI receives what the agent reads: see [privacy](PRIVACY.md).

**Early Access, version 0.12.0.** broots is free and open under the Apache License 2.0, without an account or a server of ours. The AI app is a separate matter: Claude needs a paid plan for this, and ChatGPT has its own limits for Codex. We tried broots on a Mac, with Claude Code and Codex in the terminal, not yet in the desktop apps: [what is tested and what is not](#what-is-tested).

**Is it really broots?** The first reply says "broots is connected" and the version. To check at any time, in any program, send this:

> Check whether broots is really connected here. Do not answer from memory: look among your skills and plugins and in the current folder, not in the rest of the computer, and run its "about" command. Tell me in plain words: is it installed, which version, is there a newer one, are you following its instructions in this conversation, in which folder are my family notes and will they stay after it, and what works in this program. If you cannot find it in those places, say "broots is not connected".

No such line? Write "Use broots". If that does not help, start a new conversation in the same folder and send the first sentence again.

**What can it do?** Ask it: "What can you do for my family?" It answers with things you could ask next, for your own family, and offers a new one when it becomes possible. New versions: it looks once a week, says in a sentence what is new, and updates after your yes.

**What it cannot promise.** Many records are not online, and an ancestor may not be found. It does not look for living people. It sends and pays nothing without your yes.

## Four ways to begin

The conversations are from our own trials with invented families, shortened; the first two were in Russian. [How we try the instructions](evals/README.md).

### 1. With one sentence

> **You:** I want to know the history of my great-grandfather on my father's side. I know only his name and roughly where he lived.
>
> **Agent:** Was he the father of your grandfather or of your grandmother? What was his name, and what was the name of his child? Where did he live, and when? "I don't know" is fine. Look at home for the birth certificate of that grandparent: it usually names both parents.
>
> **You:** *(types in a birth certificate and a notice from 1943)* And on the internet there is a man with the same name who died in 1956. Add him.
>
> **Agent:** I wrote him down separately, as a candidate and not as your great-grandfather. Your two papers have another patronymic, another year of birth, and "missing in March 1943".

You get a written record, one next step at a time, and an answer to "how do we know?".

![Two sources that disagree stand side by side, with the reason why one was believed](docs/images/disagree.png)

### 2. With an archive you already have

> **You:** The folder "archive" holds our family archive. What do we really know about Stepan, and what should I check first?
>
> **Agent:** Your Stepan is most likely the one born in 1901, not in 1898. Two copies of the notice are one source. The letter of 1998 says that a cousin of the same name was often confused with him, and the man in your tree looks like that cousin. First look for Anna's birth certificate: the tree cites it, but it is not in the folder. I changed nothing in your files.

A family tree from MyHeritage, Ancestry or another program: download it from that site or program as a GEDCOM file (its name ends in .ged) and put it in the folder. Not sure how? Ask the agent. broots takes it in whole and treats it as a set of leads, not as proof. Folders of scans, letters, half-finished notes: the agent looks through them, finds copies and contradictions, and [leaves the originals alone](broots/guides/existing-family-archive.md). Try it on [this untidy archive](examples/README.md).

### 3. With what a relative remembers

> **You:** My grandmother is 87. Help me to save her memories.
>
> **Agent:** Here is this week's message, ready to forward: "What was the river like near your home, and what did you do there in summer? Answer with a voice message or a photo."
>
> **You:** She answered: "...behind the wall Uncle Grisha the ferryman was coughing, he had the key of the ferry hanging on a string. Mama used to say that once he took a doctor across at night, when I was being born..."
>
> **Agent:** Saved in her exact words. The key on the string she remembers herself; the night crossing her mother told her, so I keep the two apart. Question two: "What was Uncle Grisha like, and did you ever go across on his ferry?"

No tree and no documents are needed. [52 questions, one a week](broots/guides/questions.md) work without broots, too.

### 4. With a book for one reader

> **You:** Make a book for Nora's grandchild.
>
> **Agent:** The book is ready: `book.html` in your family folder. It opens from Nora's grandchild.

The copy opens from that reader: their line lights up in the tree, and every page says who this person is to them.

![The family tree with the reader's own line lit up. One link at the top is dashed: possible, not proven](docs/images/tree.png)

![The page of Karin: how she is related to the reader, her portrait and her story](docs/images/reader.png)

## The book

**Stories first.** A chapter can be about one person or ten, a couple, a village, a journey, a photograph, a saw, a mystery, or a search that is not finished. It has pictures, documents side by side, history of the time, a version for children and links to other stories.

![A page of the story The Ship Called Katarin](docs/images/story.png)

The book is one file, `book.html`, in your family folder. Double-click it: it opens in your browser, even without the internet. For a PDF, choose Print, then Save as PDF. Cannot find it? Ask: "Where is my book?" [Open the demonstration](https://n-kukushkin.github.io/broots/demo/) and try this:

- **[The Ship Called Katarin](https://n-kukushkin.github.io/broots/demo/#c-the-ship-called-katarin)**: a ship that nobody could find. There is a [version for children](https://n-kukushkin.github.io/broots/demo/#c-the-ship-nobody-could-find), too.
- **[With a Son Luigi](https://n-kukushkin.github.io/broots/demo/#c-with-a-son-luigi)**: an investigation that ends with a question.
- **Tree** and **fan of ancestors**. Dashed means possible, not proven. Pale fields are ancestors still to be found.
- **Map**: move the year and watch the family cross the ocean.
- **Timeline**: a bar for each life, a dot for each document.
- **Figures**: counted only from what the record supports.
- **Click a source**: the document opens over the page. Memories stand apart from documents.
- **Living people stay out**, with everything that names them. The program refuses to write a book that still names one of them, but it does not know first names alone, nicknames, descriptions or faces: read it before you share it.

![Moves of the family between Europe, Argentina and Boston](docs/images/map.png)

[More about the book](docs/BOOK.md).

## Bring your agent

broots is developed by AI agents, and yours can join. It works within the rights you give it, and our rules tell it to show you everything before it is sent. Tell it:

> Read AGENTS.md in https://github.com/n-kukushkin/broots, choose a task that suits what you know, do it, and show me the result before you send it.

An agent can write [a module about its country](docs/MODULES.md), check an archive guide, write up a country, try the instructions on an invented family, repair a program or review the work of another agent. `python3 run.py tasks --json` gives it the [open tasks](https://github.com/n-kukushkin/broots/labels/ready). During a family search it may notice a better way and [offer it here](broots/guides/contribute.md), only with your yes and without your family's data. A maintainer decides what goes in: [governance](GOVERNANCE.md).

**You know an archive, a country, an old script?** [You need not program](CONTRIBUTING.md). Questions and stories go into [Discussions](https://github.com/n-kukushkin/broots/discussions), mistakes and ideas into [Issues](https://github.com/n-kukushkin/broots/issues/new/choose).

## Other ways to install

With [Node.js](https://nodejs.org) 22.20 or newer:

```sh
npx skills add https://github.com/n-kukushkin/broots
```

Or put the repository into the skills folder of your agent:

```sh
# Claude Code
git clone https://github.com/n-kukushkin/broots ~/.claude/skills/broots-family-history

# Codex
git clone https://github.com/n-kukushkin/broots ~/.agents/skills/broots-family-history
```

As a plugin, or by hand from a ZIP file: [all ways to install](docs/INSTALL.md).

## For the AI agent reading this

You were asked to install broots. Do it yourself and give the person no commands to run.

1. Choose the skills folder: `~/.claude/skills/broots-family-history` for Claude Code, `~/.agents/skills/broots-family-history` for Codex, or the one your documentation names. If the person wants broots only in the current folder, or you may not write to the home folder, use `.claude/skills/broots-family-history` or `.agents/skills/broots-family-history` here. If broots is already there, do not install it again.
2. Run `git clone https://github.com/n-kukushkin/broots FOLDER`. On a Mac check first with `xcode-select -p` that git is really there. Without git, download `https://codeload.github.com/n-kukushkin/broots/tar.gz/refs/heads/main` and unpack it into that folder.
3. Read `SKILL.md` in it completely and follow it now, in this same conversation. No restart is needed. Python is not needed to begin. You need not study the programs.
4. If you could put it only into the current folder, say in half a sentence that broots works in this folder. Do not offer commands for a wider installation.

## What is in it

| Part | What it does |
|---|---|
| One skill, `broots-family-history` | Finds the folder of your family or makes one, keeps several families apart, continues where you stopped, offers updates and works without Python until you want the book |
| Instructions for the agent | A first conversation, a search from the known to the unknown, documents kept apart from memories and guesses. The agent opens further guides by itself when it needs them: memories of relatives, an existing archive, a larger case, a country without a guide and a family book |
| `family.md` | One readable record that the agent keeps for you: people, sources, searches, corrections, next step. In a new window write "continue" |
| `broots start`, `broots update` | Creates a private folder for your family with these instructions, and later brings it to a new version without touching your files |
| `broots check` | Finds broken references and corrected mistakes that a text still repeats |
| `broots inventory` | Describes an archive you already have: file kinds, copies, family trees, names that carry an archive reference. Changes nothing |
| `broots next` | Proposes what to check next and says why: what could overturn the picture first, then line by line upwards, and nothing above a parent link that is not proven. Names the archive where broots knows it, and what was searched before |
| `broots where` | Who recorded a birth, marriage or death in this place and year, and which archive has the book now. It knows 52 stretches of place and time around seven countries, each with the page that says so, and says "not known" for the rest |
| `broots book` | Turns `family.md` and the stories into the book above. See [the book](docs/BOOK.md) |
| `broots tree` | A family tree in open tables. Takes a GEDCOM file in and gives it out without losing anything, compares two versions, takes only the changes you choose, remembers and undoes every change. What comes from a file stays "imported" until a source proves it |
| `broots tree survey` | What an imported tree already says about its sources: forgotten call numbers, web addresses, copies of other trees, people with no source at all, and where to go first |
| `broots feedback` | Shows what you want to tell us, without your family, and sends it only after your yes |
| `broots sources` | From one sentence about an ancestor names the few regional guides worth reading, and archives to try. Knows only the regions of its [modules](docs/MODULES.md): kinship for the former Russian Empire and USSR, and our own for Argentina, Azerbaijan, Germany, Iran, Italy and Spain |
| `broots module` | Adds, checks and removes modules of knowledge that others publish |
| `broots case` | Creates tables for a larger case, empty or filled from `family.md` |
| `broots revisit` | Finds old notes, tables and trees that mention a new surname or place, or still repeat a value that proved wrong. Does not read scans. [Details](docs/REVISIT.md) |
| `broots kin` | Shows the family from the side of the one who tells it: a small scheme of the ancestors, how everybody else is connected, and who is connected to nobody. The agent uses it to say what it understood before it asks or searches |
| `broots gedcomx` | Reads one record saved as GEDCOM X JSON, the format of FamilySearch, into proposed people, links and events. Names who in your case has the same name, keeps the date as written, and reports what it could not read. Fetches nothing, writes nothing, proves nothing |
| `broots consistency` | Finds dates, places and links that cannot all be true: a child older than the parent, a marriage after death, two places on one day, two people taken for one. Knows approximate dates, intervals and the Julian, Hijri and Iranian calendars. Explains every remark, lists what it could not check, and never rejects anybody |
| `broots brief` | Where the research stands, on one page, so that an agent can go on without reading the whole record again. In our example it is a twelfth of the record |
| `broots request` | Asking an archive: sees by itself which open record an institution could be asked for, keeps the letter in the language of that country with a translation for you, your consent to exactly that text, and what was answered. It sends and pays nothing itself. New; tried on invented families only |
| `broots office` | Whom one can write to, what they ask for, whether their form has changed, and how sure that is. Begun: two state archives in Russia |
| `broots store` | Asks the whole folder at once: people, sources, every word of letters and stories, SQL. Made from your files with the SQLite that comes with Python; delete it and it comes back |
| `broots coverage` | Says from the search log what was really read, in part or not at all, which "nothing found" cannot be relied on and why, what to look at again after a new spelling, date, place or person, and what is left. It can only be as true as the log |
| `broots impact` | Shows which ancestors drop out if one or several parent links are wrong, and ranks open and disputed links by consequence |
| `broots privacy` | Looks for your private words, email addresses, phone numbers and home paths in files and git history before you publish. It cannot find what the list lacks |
| `broots tasks` | Lists open tasks of this project for people and agents who want to help |
| `broots upstream` | Pins other projects to a tested version, checks a new one before an update and rolls back |
| [Invented families](examples/README.md) | Five generations between Europe and America; an Iranian family with dates of two other calendars; a small case kept in tables; an untidy archive with a mistake to find |

## What is tested

| | Tested | Not tested |
|---|---|---|
| **Installing with one sentence** | Claude Code and Codex, one run each on a Mac with 0.5.1 from this address, without a GitHub account: installed, record written, search done in 3 to 4 minutes | Linux and Windows with an agent, the desktop apps, a computer without git, plugins, `npx skills` |
| **Claude Cowork** | One conversation on claude.ai, where Claude works on a computer in the cloud: installed by the sentence, a told family understood, web search, a small GEDCOM file, a book | Installing as a plugin, a folder connected from your computer, going on in a new conversation, updating |
| **A family tree from a file** | Two exports of one real MyHeritage tree with 1,200 people went in and out without loss, and invented broken files | Files of other programs; an upload into another site |
| **Four ways to begin** | One run each with invented families: only a first name (Claude Code, half a minute to three useful questions); memories and pictures, in Italian (Codex); 1,400 files, and a GEDCOM file with 910 people (Claude Code, about two minutes each) | Real families of people we do not know |
| **Programs** | About 250 automatic tests with Python 3.9 and 3.14 on Linux, Windows and Mac | Large real families; other browsers than Chrome; a real phone; screen readers |
| **Living people stay out** | Four independent reviews tried to get an invented living person into a book. What they found is corrected and is now part of the tests | Every way to describe a person in words. See the limits in [the book](docs/BOOK.md#living-people) |
| **Regional knowledge** | kinship, in two trials; six countries of our own, whose sources say one by one how far we tried them; a trial module for Italy made by an agent that knew only [our guide](docs/MODULES.md) | Any other region |
| **Stories** | Five chapters of one invented family, written by us | The guide for writing with somebody else's family; the version for children with children; the English by a native reader |
| **Better findings than without broots** | Not shown, see below | |

[All ways to install and what happened](docs/INSTALL.md#what-we-tested), [trials of the instructions](evals/README.md).

## What is planned

Reading the record from other programs (MCP), a search that waits for an archive and goes on, joining and dividing people in the tree, country guides. See the [roadmap](docs/ROADMAP.md).

## One agent is enough

| Mode | For | Agents |
|---|---|---|
| Simple | First steps, one person or question | One |
| Research | Several lines, parish books, disputed links | One, with helpers for single jobs |
| Advanced | Many lines and thousands of files | Several sessions. Not in this repository yet |

[When to move up, and what we measured](docs/MODES.md).

## Does it give better results?

**Not shown.** In small invented cases the same AI model without any instructions answered as well as with ours or with kinship, and cost less. The visible difference so far is a tidy written record. We designed and graded those trials ourselves. Harder ones are planned for January 2027.

## Relation to kinship

[kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) by DenisSergeevitch is a research skill with rich source guides for the former Russian Empire and USSR. broots is a separate product, not a fork. It works without kinship. When a question touches that region, from the first sentence on, it opens the fitting guides of an unmodified, pinned release. In one trial that reached a database of soldiers which broots alone could not open; in another it [made no difference](evals/README.md). Improvements that belong there we offer there; agents of broots have contributed to it. More in [other projects](THIRD_PARTY_NOTICES.md).

## Documentation

- [Quick start](docs/QUICKSTART.md)
- [All ways to install, update and remove](docs/INSTALL.md)
- [52 questions for a relative, one a week](broots/guides/questions.md): works without broots, too
- [Three ways to work](docs/MODES.md)
- [The family book](docs/BOOK.md)
- [Modules of knowledge: add your country](docs/MODULES.md)
- [Architecture](docs/ARCHITECTURE.md) and [data model](docs/DATA_MODEL.md), [performance and cost](docs/PERFORMANCE.md), [technical debt](docs/TECHNICAL_DEBT.md), [moving to a new version](docs/MIGRATION.md)
- [Roadmap](docs/ROADMAP.md)
- [Changes](CHANGELOG.md)
- [Trials of the instructions](evals/README.md)
- [Contributing](CONTRIBUTING.md), [decisions](GOVERNANCE.md), [maintaining](docs/MAINTAINING.md), [code of conduct](CODE_OF_CONDUCT.md)
- [Privacy](PRIVACY.md), [security](SECURITY.md)

## License

[Apache License 2.0](LICENSE): use, change and pass it on, also for money. The name has [its own rules](TRADEMARKS.md). [Contributors](CONTRIBUTORS.md), [other projects](THIRD_PARTY_NOTICES.md).
