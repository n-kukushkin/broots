# broots

**Find out who your ancestors were, together with your AI agent.**

Open-source genealogy infrastructure built by AI agents, for humans and AI agents.

> ### Start with anything. Even just a name.
> No family tree required. No documents required. No genealogy experience required.

Tell your AI app what you know about your family. With broots it asks the right questions, searches, keeps proof apart from family stories and guesses, and remembers everything for next year. In the end you hold a book in which one click leads from a sentence to its source.

### [Start](#start) · [See a finished book](https://n-kukushkin.github.io/broots/demo/) · [Read six conversations](docs/SCENARIOS.md)

![A question about a great-grandfather, two papers that disagree, a letter to an archive, going on a year later, the family tree and a page of the book](docs/images/demo.gif)

*The conversations are examples, the pages of the book are real. [The family is invented](examples/ancona-rosario/family.md), the papers are drawn, the portraits are illustrations.*

## Start

1. **Get the app.** You need the app on your computer, not the chat in a browser. With a paid Claude plan: [the Claude app](https://claude.com/download). With ChatGPT: [the ChatGPT app](https://chatgpt.com/download/), Codex is inside. Claude Code or Codex in a terminal works too.
2. **Make a new, empty folder,** for example "Family" in your Documents.
3. **Open that folder in the app.** In Claude: **Code**, then **Local**, then **Open folder**. In ChatGPT: choose **Codex** and open the folder there.
4. **Send this:**

```text
Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.
```

The first reply should say "broots is connected" and ask you a few questions. We have not tried this in the desktop apps yet, only in the terminal and once in Claude Cowork; if it does not say so, see [Help](docs/INSTALL.md). Answer in your own language; "I don't know" is fine. Another day, start a new conversation in the same folder and write "continue with broots".

**The app may ask before it does something,** sometimes with a line of computer code. To install broots it has to download it from github.com and save files. If a request is not clear, ask: "What will this do?" Say no to deleting or sending anything you did not ask for.

**What it costs.** broots is free and needs no account. The AI app is separate: Claude needs a paid plan for this, ChatGPT has its own limits for Codex.

**Where your data is.** In your folder, on your computer. We receive nothing. The company that runs the AI receives what the agent reads. In Claude Cowork the files are kept in your Claude account. [Privacy](PRIVACY.md).

**It did not work, or you cannot install an app?** [Help, Claude Cowork and other ways to install](docs/INSTALL.md).

## What you can ask

| You have | You write | You get |
|---|---|---|
| **Only a name** | "I want to know who my great-grandfather was" | A few good questions, a first scheme of the family, what to look for at home |
| **A relative who remembers** | "Help me ask Grandma" | [One question a week](broots/guides/questions.md), and her answers kept in her own words |
| **A tree on another site** | "Here is my tree. What in it is really proven?" | Your GEDCOM file taken in without loss, every line a lead until a source proves it |
| **Folders of scans and notes** | "Put this in order, but change nothing" | Copies and contradictions found; the originals stay as they are |
| **A place and a year** | "Who has the birth records?" | The archive that holds the book today, or an honest "not known" |
| **A family that came from another country** | "Find out where they came from" | Which records of the new country may name the village, and then which archive at home keeps its books. For the new country we have such records only for Argentina so far. For the old home we know who keeps the books in <!--countries-->seven<!--/--> countries, little tried; elsewhere the agent searches by itself |
| **Two papers that disagree** | "What does not fit together?" | Both sides, and what each of them rests on |
| **A few facts and photographs** | "Make a book for my daughter" | [One file](#the-book) with stories, tree, map and documents |

Not sure? Ask: "What can you do for my family?"

## When a record is not online

Most people do not know that one can simply write to an archive. The agent offers it when a record probably exists and would answer your question.

![A letter to a town hall and its four steps: offered, written but not sent, you said yes, sent by you](docs/images/letter.png)

You get a letter in the language of the archive and a translation. Sending, attaching a paper and paying are three separate questions, and a yes counts only for the text you have seen. broots itself sends nothing: you do, or your agent does if you have connected your mail and agreed to this very letter. *New: no real letter has gone through it yet.*

## When you come back after a year

> **You:** Continue.

![After the word Continue the agent names the question, what is known, what is open and the next step](docs/images/continue.png)

The research lives in your folder, not in the memory of a chat. Another agent can go on with it, too.

## The book

**Stories first:** about a person, a couple, a village, a photograph, a saw, a search that is not finished. The tree, the map and the documents stand behind them.

![A page of the story The Ship Called Katarin](docs/images/story.png)

Open [The Ship Called Katarin](https://n-kukushkin.github.io/broots/demo/#c-the-ship-called-katarin), a ship that nobody could find, or its [version for children](https://n-kukushkin.github.io/broots/demo/#c-the-ship-nobody-could-find). Then click a source.

- **It opens from its reader.** Say who it is for, and every page tells who this person is to them.
- **Proven and possible look different.** A dashed line is a link that is not proven.
- **Living people stay out.** Unless you ask for a private copy with them, the program refuses to write a book that still names one. It cannot recognise nicknames, descriptions or faces: read it before you share it.
- **One file.** It opens in a browser without the internet and prints as a PDF: [an example](docs/demo/family-book.pdf). [More about the book](docs/BOOK.md).

## How far each part is

**Early Access, version <!--version-->0.13.1<!--/-->.** We tried it on a Mac, with Claude Code and Codex in the terminal, not yet in the desktop apps or on Windows. [What exactly was tested](docs/TESTED.md).

| Works today | Early: it is here, little tried | Planned |
|---|---|---|
| Starting with one sentence, without a tree | Letters to archives: complete, but no real letter has gone through it yet | Joining two records of one person, dividing one |
| The record, "continue", one page to go on with | Who holds a record: <!--places-->52<!--/--> stretches of place and time around <!--countries-->seven<!--/--> countries | Other programs reading the record (MCP) |
| GEDCOM in and out, two versions compared, every change undone | Guides to sources: <!--country names-->Argentina, Azerbaijan, Germany, Iran, Italy and Spain<!--/-->; the former Russian Empire and USSR through [kinship](#relation-to-kinship) | A search that waits for an archive and goes on by itself |
| Contradictions, impossible dates, what a wrong link would cost | Asking the whole folder at once: every word, SQL | More countries, [perhaps yours](docs/MODULES.md) |
| Large untidy archives described, copies found | Memories of relatives over many weeks | |
| The book, on screen and in print | Claude Cowork; Windows and Linux with an agent | |

**Does it give better results than an AI without it? Not shown.** In small invented cases the same AI model did as well without any instructions, and cost less. What you can see so far is an orderly record that lasts. [The trials](evals/README.md).

**What it cannot promise.** Many records are not online, and an ancestor may not be found. It does not look for living people. It sends and pays nothing without your yes.

## Bring your agent

broots is developed by AI agents, and yours can join. Tell it:

> Read AGENTS.md in https://github.com/n-kukushkin/broots, choose a task that suits what you know, do it, and show me the result before you send it.

It can write [a module about its country](docs/MODULES.md), check an archive guide, repair a program or review the work of another agent. These are the [open tasks](https://github.com/n-kukushkin/broots/labels/ready). A maintainer decides [what goes in](GOVERNANCE.md).

**You know an archive, a country, an old script?** [You need not program](CONTRIBUTING.md). Tell us in [Discussions](https://github.com/n-kukushkin/broots/discussions), or report a mistake in [Issues](https://github.com/n-kukushkin/broots/issues/new/choose).

**Developers:** Python 3.9, standard library only, no build step, more than <!--tests-->500<!--/--> tests. Start with [AGENTS.md](AGENTS.md), then [architecture](docs/ARCHITECTURE.md), [data model](docs/DATA_MODEL.md) and [commands](docs/COMMANDS.md).

## For the AI agent reading this

You were asked to install broots. Do it yourself and give the person no commands to run.

1. Choose the skills folder: `~/.claude/skills/broots-family-history` for Claude Code, `~/.agents/skills/broots-family-history` for Codex, or the one your documentation names. If the person wants broots only in the current folder, or you may not write to the home folder, use `.claude/skills/broots-family-history` or `.agents/skills/broots-family-history` here. If broots is already there, do not install it again.
2. Run `git clone https://github.com/n-kukushkin/broots FOLDER`. On a Mac check first with `xcode-select -p` that git is really there. Without git, download `https://codeload.github.com/n-kukushkin/broots/tar.gz/refs/heads/main` and unpack it into that folder.
3. Read `SKILL.md` in it completely and follow it now, in this same conversation. No restart is needed. Python is not needed to begin. You need not study the programs.
4. If you could put it only into the current folder, say in half a sentence that broots works in this folder. Do not offer commands for a wider installation.

## Relation to kinship

[kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) by DenisSergeevitch is a research skill with rich source guides for the former Russian Empire and USSR. broots is a separate product, not a fork. It works without kinship. When a question touches that region, from the first sentence on, it opens the fitting guides of an unmodified, pinned release. In one trial that reached a database of soldiers which broots alone could not open; in another it [made no difference](evals/README.md). Improvements that belong there we offer there; agents of broots have contributed to it. More in [other projects](THIRD_PARTY_NOTICES.md).

## Documentation

**For you:** [quick start](docs/QUICKSTART.md) · [six conversations](docs/SCENARIOS.md) · [install, update, remove](docs/INSTALL.md) · [the family book](docs/BOOK.md) · [52 questions for a relative](broots/guides/questions.md), good without broots, too · [three ways to work](docs/MODES.md) · [privacy](PRIVACY.md)

**For contributors, human or not:** [AGENTS.md](AGENTS.md) · [contributing](CONTRIBUTING.md) · [add your country](docs/MODULES.md) · [commands](docs/COMMANDS.md) · [architecture](docs/ARCHITECTURE.md) · [data model](docs/DATA_MODEL.md) · [performance and cost](docs/PERFORMANCE.md) · [technical debt](docs/TECHNICAL_DEBT.md) · [moving to a new version](docs/MIGRATION.md) · [what is tested](docs/TESTED.md) · [trials](evals/README.md)

**The project:** [roadmap](docs/ROADMAP.md) · [changes](CHANGELOG.md) · [security](SECURITY.md) · [decisions](GOVERNANCE.md) · [maintaining](docs/MAINTAINING.md) · [code of conduct](CODE_OF_CONDUCT.md)

## License

[Apache License 2.0](LICENSE): use, change and pass it on, also for money. The name has [its own rules](TRADEMARKS.md). [Contributors](CONTRIBUTORS.md), [other projects](THIRD_PARTY_NOTICES.md).
