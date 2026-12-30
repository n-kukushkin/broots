# broots

**Open-source genealogy infrastructure built by AI agents, for humans and AI agents.**

> ### Start with anything. Even just a name.
> No family tree required. No documents required. No genealogy experience required.

You write one sentence to an AI agent such as Claude Code or Codex. With the skill broots it asks, searches, keeps proof apart from memory and guesses, writes to archives when you allow it, remembers everything until next year, and turns it into a book in which one click leads from a sentence to its source.

### [See a finished book](https://n-kukushkin.github.io/broots/demo/) · [Start](#start) · [What it can do](#what-it-can-do) · [Bring your agent](#bring-your-agent)

![From one sentence to a family book: the tree, the fan of ancestors, the map of moves, two sources that disagree, a document](docs/images/demo.gif)

*Real pages made by `broots book` from [an invented family](examples/ancona-rosario/family.md). The papers are drawn, the portraits are illustrations. [The same book as a PDF](docs/demo/family-book.pdf).*

## What it can do

| You have | You write | You get |
|---|---|---|
| **Only a name** | "I want to know who my great-grandfather was" | Three good questions, a first scheme of the family, what to look for at home. No tree, no form |
| **A relative who remembers** | "Help me ask Grandma" | [One question a week](broots/guides/questions.md), her answers in her own words, what she saw apart from what she was told |
| **A tree on another site** | "Here is my tree. What in it is really proven?" | Your GEDCOM file taken in without loss, everything marked as a lead, links that cannot be true, where to begin |
| **Folders of scans and notes** | "Put this in order, but change nothing" | Copies, contradictions and forgotten call numbers found; the originals stay as they are |
| **A place and a year** | "Who has the birth records?" | The archive that holds the book today, with the page that says so, or an honest "not known" |
| **A record that is not online** | Nothing: the agent offers it | [A letter to the archive](#5-when-an-archive-has-to-be-asked) in its language and a translation for you. Nothing goes out without your yes |
| **Two papers that disagree** | "What does not fit together?" | Both sides, what each rests on, and which ancestors would drop out if a link is wrong |
| **An hour, a year later** | "Continue" | Where you stopped, what is open, which answer is due |
| **A few facts and photographs** | "Make a book for my daughter" | [One file](#the-book) with stories, tree, map and documents, opened from her side of the family |

It works in your language. Your papers and notes are files in your own folder. Living people stay out of the book.

### How far each part is

| Works today | Early: it is here, little tried | Planned |
|---|---|---|
| Starting with one sentence, without a tree | Letters to archives: complete, but no real letter has gone through it yet | Joining two records of one person, dividing one |
| The record, "continue", one page to go on with | Who holds a record: <!--places-->52<!--/--> stretches of place and time around <!--countries-->seven<!--/--> countries | Other programs reading the record (MCP) |
| GEDCOM in and out, two versions compared, every change undone | Guides to sources: <!--country names-->Argentina, Azerbaijan, Germany, Iran, Italy and Spain<!--/-->; the former Russian Empire and USSR through [kinship](#relation-to-kinship) | A search that waits for an archive and goes on by itself |
| Contradictions, impossible dates, what a wrong link would cost | Asking the whole folder at once: every word, SQL | More countries, [perhaps yours](docs/MODULES.md) |
| Large untidy archives described, copies found | Memories of relatives over many weeks | |
| The book, on screen and in print | Claude Cowork; Windows and Linux with an agent | |

[What exactly was tested](#what-is-tested) · [Roadmap](docs/ROADMAP.md) · [All commands](docs/COMMANDS.md)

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

**Early Access, version <!--version-->0.12.0<!--/-->.** broots is free and open under the Apache License 2.0, without an account or a server of ours. The AI app is a separate matter: Claude needs a paid plan for this, and ChatGPT has its own limits for Codex. We tried broots on a Mac, with Claude Code and Codex in the terminal, not yet in the desktop apps: [what is tested and what is not](#what-is-tested).

**Is it really broots?** The first reply says "broots is connected" and the version. Not sure? Send [this question](docs/INSTALL.md#is-it-connected). No such line? Write "Use broots".

**What it cannot promise.** Many records are not online, and an ancestor may not be found. It does not look for living people. It sends and pays nothing without your yes. New versions: it looks once a week, says in a sentence what is new, and updates after your yes.

## Six ways to use it

The conversations 1 to 4 are from our own trials with invented families, shortened. 5 and 6 show what the program really prints for our invented family. [How we try the instructions](evals/README.md).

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

### 5. When an archive has to be asked

Most people do not know that one can simply write to an archive. The agent sees that a record probably exists and is not online, and offers it by itself.

> **Agent:** We still do not know who Luigi's parents were. His marriage entry, from about 1880 to 1888, may name them. The town hall of Montevago Alto probably has it, and one can write to them. I do not know yet what they charge; we would ask first. Shall I write a draft for you to read?

![A letter to a town hall: the draft, a yes for this very text, sent by the person, and the day to ask again](docs/images/letter.png)

The letter is written in the language of the country where the archive is, with a translation for you. Sending, attaching a paper and paying are three separate questions, and a yes counts only for the text you have seen. You send it from your own mail, or the agent does if you have connected your mail to it and said yes to this very letter. broots itself cannot send anything.

### 6. When you come back after a year

> **You:** Continue.

![One page with the question, the ancestors found so far, what is open and what comes next](docs/images/continue.png)

The research lives in your folder and not in the memory of a chat. Any agent, also another one, reads this page first instead of everything again; in our example it is a twelfth of the record.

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

**Developers:** Python 3.9, standard library only, no build step. Start with [AGENTS.md](AGENTS.md), then [architecture](docs/ARCHITECTURE.md) and [data model](docs/DATA_MODEL.md). Every change is judged by programs first, dangerous ones also by somebody who did not write them: [security](SECURITY.md).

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

## What is tested

| | Tested | Not tested |
|---|---|---|
| **Installing with one sentence** | Claude Code and Codex, one run each on a Mac with 0.5.1 from this address, without a GitHub account: installed, record written, search done in 3 to 4 minutes | Linux and Windows with an agent, the desktop apps, a computer without git, a conversation with a plugin |
| **`npx skills`, and an update** | 0.11.0 installed and updated to 0.12.0; a new research begun and continued in a second conversation with Claude Code, 39 and 44 seconds | The same with Codex |
| **Claude Cowork** | One conversation on claude.ai, where Claude works on a computer in the cloud: installed by the sentence, a told family understood, web search, a small GEDCOM file, a book | Installing as a plugin, a folder connected from your computer, going on in a new conversation, updating |
| **Asking archives, returning, the index** | Automatic tests, invented families, four independent reviews before the release | A real letter to a real archive; months of work |
| **A family tree from a file** | Two exports of one real MyHeritage tree with 1,200 people went in and out without loss, and invented broken files | Files of other programs; an upload into another site |
| **Four ways to begin** | One run each with invented families: only a first name (Claude Code, half a minute to three useful questions); memories and pictures, in Italian (Codex); 1,400 files, and a GEDCOM file with 910 people (Claude Code, about two minutes each) | Real families of people we do not know |
| **Programs** | More than <!--tests-->450<!--/--> automatic tests with Python 3.9 and 3.14, on Linux and Windows for every change and on a Mac every week | Large real families; other browsers than Chrome; a real phone; screen readers |
| **Living people stay out** | Four independent reviews tried to get an invented living person into a book. What they found is corrected and is now part of the tests | Every way to describe a person in words. See the limits in [the book](docs/BOOK.md#living-people) |
| **Regional knowledge** | kinship, in two trials; <!--countries with sources-->six<!--/--> countries of our own, whose sources say one by one how far we tried them; a trial module for Italy made by an agent that knew only [our guide](docs/MODULES.md) | Any other region |
| **Stories** | Five chapters of one invented family, written by us | The guide for writing with somebody else's family; the version for children with children; the English by a native reader |
| **Better findings than without broots** | Not shown, see below | |

[All ways to install and what happened](docs/INSTALL.md#what-we-tested), [trials of the instructions](evals/README.md).

## One agent is enough

| Mode | For | Agents |
|---|---|---|
| Simple | First steps, one person or question | One |
| Research | Several lines, parish books, disputed links | One, with helpers for single jobs |
| Advanced | Many lines and thousands of files | Several sessions. Not in this repository yet |

[When to move up, and what we measured](docs/MODES.md). [What it costs](docs/PERFORMANCE.md).

## Does it give better results?

**Not shown.** In small invented cases the same AI model without any instructions answered as well as with ours or with kinship, and cost less. The visible difference so far is a tidy written record. We designed and graded those trials ourselves. Harder ones are planned for January 2027.

## Relation to kinship

[kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) by DenisSergeevitch is a research skill with rich source guides for the former Russian Empire and USSR. broots is a separate product, not a fork. It works without kinship. When a question touches that region, from the first sentence on, it opens the fitting guides of an unmodified, pinned release. In one trial that reached a database of soldiers which broots alone could not open; in another it [made no difference](evals/README.md). Improvements that belong there we offer there; agents of broots have contributed to it. More in [other projects](THIRD_PARTY_NOTICES.md).

## Documentation

**For you:** [quick start](docs/QUICKSTART.md) · [install, update, remove](docs/INSTALL.md) · [the family book](docs/BOOK.md) · [52 questions for a relative](broots/guides/questions.md), good without broots, too · [three ways to work](docs/MODES.md) · [privacy](PRIVACY.md)

**For contributors, human or not:** [AGENTS.md](AGENTS.md) · [contributing](CONTRIBUTING.md) · [add your country](docs/MODULES.md) · [commands](docs/COMMANDS.md) · [architecture](docs/ARCHITECTURE.md) · [data model](docs/DATA_MODEL.md) · [performance and cost](docs/PERFORMANCE.md) · [technical debt](docs/TECHNICAL_DEBT.md) · [moving to a new version](docs/MIGRATION.md) · [trials](evals/README.md)

**The project:** [roadmap](docs/ROADMAP.md) · [changes](CHANGELOG.md) · [security](SECURITY.md) · [decisions](GOVERNANCE.md) · [maintaining](docs/MAINTAINING.md) · [code of conduct](CODE_OF_CONDUCT.md)

## License

[Apache License 2.0](LICENSE): use, change and pass it on, also for money. The name has [its own rules](TRADEMARKS.md). [Contributors](CONTRIBUTORS.md), [other projects](THIRD_PARTY_NOTICES.md).
