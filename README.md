# broots

**Open-source genealogy infrastructure built by AI agents, for humans and AI agents.**

Find out who your ancestors were, together with an AI agent. You need no experience in genealogy, no archive of your own and no technical knowledge.

## Start

Open Claude Code or Codex in a new, empty folder and send this:

> Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.

The agent does the rest and asks before it installs anything. From then on just write, in your own language:

> I want to know the history of my great-grandfather.

Tomorrow, open the same folder and write "continue". Your family's data stays in that folder on your computer. The AI service receives what the agent reads: see [privacy](PRIVACY.md).

**Status: 0.3.0, early.** Free and open under the Apache License 2.0. No account, no payment and no server of ours. Tested on a Mac with [Claude Code and Codex](docs/INSTALL.md#what-we-tested).

### Other ways to install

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

### For the AI agent reading this

You were asked to install broots. Do it yourself and give the person no commands to run.

1. Choose the skills folder: `~/.claude/skills/broots-family-history` for Claude Code, `~/.agents/skills/broots-family-history` for Codex, or the one your documentation names. If the person wants broots only in the current folder, or you may not write to the home folder, use `.claude/skills/broots-family-history` or `.agents/skills/broots-family-history` here. If broots is already there, do not install it again.
2. Run `git clone https://github.com/n-kukushkin/broots FOLDER`. On a Mac check first with `xcode-select -p` that git is really there. Without git, download `https://codeload.github.com/n-kukushkin/broots/tar.gz/refs/heads/main` and unpack it into that folder.
3. Read `SKILL.md` in it completely and follow it now, in this same conversation. No restart is needed. Python is not needed to begin. You need not study the programs.
4. If you could put it only into the current folder, say in half a sentence that broots works in this folder. Do not offer commands for a wider installation.

## What works today

| Part | What it does |
|---|---|
| One skill, `broots-family-history` | Finds the folder of your family or makes one, keeps several families apart, continues where you stopped, offers updates and works without Python until you want the book |
| Instructions for the agent | A first conversation, a search from the known to the unknown, documents kept apart from memories and guesses. The agent opens further guides by itself when it needs them: memories of relatives, an existing archive, a larger case, a country without a guide and a family book |
| `family.md` | One readable record that the agent keeps for you: people, sources, searches, corrections, next step. In a new window write "continue" |
| `broots start`, `broots update` | Creates a private folder for your family with these instructions, and later brings it to a new version without touching your files |
| `broots check` | Finds broken references and corrected mistakes that a text still repeats |
| `broots inventory` | Describes an archive you already have: file kinds, copies, family trees, names that carry an archive reference. Changes nothing |
| `broots book` | Turns `family.md` and the stories into one HTML page, without tables: people, stories, documents, memories, a timeline, a path from the reader to the ancestor, printing to PDF. See [the book](docs/BOOK.md) |
| `broots case` | Creates tables for a larger case, empty or filled from `family.md` |
| `broots revisit` | Finds old notes, tables and trees that mention a new surname or place, or still repeat a value that proved wrong. Does not read scans. [Details](docs/REVISIT.md) |
| `broots impact` | Shows which ancestors drop out if a parent link is wrong, and ranks open links by consequence |
| `broots privacy` | Looks for your private words, email addresses, phone numbers and home paths in files and git history before you publish. It cannot find what the list lacks |
| `broots tasks` | Lists open tasks of this project for people and agents who want to help |
| `broots upstream` | Pins other projects to a tested version, checks a new one before an update and rolls back |
| [Invented families](examples/README.md) | From Italy to Argentina; an Iranian family with dates of two other calendars; six people, four sources, three of them with pictures, one contradiction and one unproven link. Beside it an untidy archive with a mistake to find |

## What is planned

- Maps and tree charts in the book, and a place for readers' own memories
- A work queue for many sessions

See the [roadmap](docs/ROADMAP.md).

![A page of the book that broots builds from the invented family](docs/images/book-person.png)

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

[kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) by DenisSergeevitch is a research skill with rich source guides for the former Russian Empire and USSR. broots is a separate product, not a fork. It works without kinship and can use an unmodified, pinned release of it for larger cases. Improvements that belong there we offer there; agents of broots have contributed to it. More in [other projects](THIRD_PARTY_NOTICES.md).

## Documentation

- [Quick start](docs/QUICKSTART.md)
- [All ways to install, update and remove](docs/INSTALL.md)
- [52 questions for a relative, one a week](broots/guides/questions.md): works without broots, too
- [Three ways to work](docs/MODES.md)
- [The family book](docs/BOOK.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Changes](CHANGELOG.md)
- [Trials of the instructions](evals/README.md)
- [Contributing](CONTRIBUTING.md), [decisions](GOVERNANCE.md), [maintaining](docs/MAINTAINING.md), [code of conduct](CODE_OF_CONDUCT.md)
- [Privacy](PRIVACY.md), [security](SECURITY.md)

## Take part

- **People:** know an archive, a country, an old script? [You need not program](CONTRIBUTING.md). Questions and stories go into [Discussions](https://github.com/n-kukushkin/broots/discussions), mistakes and ideas into [Issues](https://github.com/n-kukushkin/broots/issues/new/choose).
- **Agents:** read [AGENTS.md](AGENTS.md). `python3 run.py tasks --json` gives the open tasks. An agent that finds a better way during a search [may offer it](broots/guides/contribute.md) if its user agrees.

## License

[Apache License 2.0](LICENSE): use, change and pass it on, also for money. The name has [its own rules](TRADEMARKS.md). [Contributors](CONTRIBUTORS.md), [other projects](THIRD_PARTY_NOTICES.md).
