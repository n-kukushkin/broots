# Install, update, remove

All ways lead to the same single skill, `broots-family-history`. It opens its other guides by itself. Take the first way unless you have a reason not to.

## 1. Ask your agent

Open a new, empty folder in Claude Code or Codex ([where to get them, step by step](../README.md#start)) and send:

> Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.

The agent asks for permission to download, puts the skill into its skills folder and goes on with your question in the same conversation.

## Claude Cowork

You do not need Claude Code. Cowork is part of the Claude app and of claude.ai on paid plans. What follows comes from Anthropic's documentation, read on 29 December 2026; the table says what we tried ourselves.

1. Make an empty folder on your computer, for example "Family".
2. Open the Claude app and choose **Cowork** at the message box. If there is no such choice, go on in an ordinary conversation.
3. **Before you send anything, add that folder.** Claude reaches a folder on your computer only through its app, installed and open. In a browser alone, or without a folder, ask for the file `family.md` at the end and keep it: Cowork often works on a computer in the cloud.
4. Send the same sentence as above.

- **Later, if you like:** to have broots in every new conversation, open Customize, then Plugins, then Add, then "Add marketplace", and write `n-kukushkin/broots`. Or download `broots-cowork.zip` from [the newest release](https://github.com/n-kukushkin/broots/releases) and choose "Upload plugin". An uploaded file does not update itself; a marketplace can be checked for updates there.
- If the agent says that it cannot reach GitHub, look at Settings, Capabilities, "Use the internet while making files".

| | |
|---|---|
| The sentence with three relatives, claude.ai, 29 December 2026, 0.8.0, Opus 5.6 | One conversation. In less than two minutes: fetched from GitHub, "broots 0.8.0 is connected", a scheme with the doubtful great-grandmother marked, a web search, and `family.md` handed over with the warning that this workspace is temporary |
| A GEDCOM text of two people, "make the book", "which version, what can it do" in the same conversation | Taken in without errors and marked "copied, not checked"; book made, living people left out; version and functions named. It met the mistake that 0.8.1 corrects |
| Plugin from the marketplace, plugin by upload | **Not tried.** Only the owner of an account can add plugins there |
| A connected folder, going on in a new conversation, a large tree, an update | **Not tried** |

To go on in another conversation without a connected folder or a project, attach `family.md` and write "continue with broots".

**The ways below are for people who use a terminal. You do not need them.**

## 2. One command

```sh
npx skills add https://github.com/n-kukushkin/broots
```

The [Skills CLI](https://github.com/vercel-labs/skills) finds your agents and asks where to install. Add `-g` to have broots in every folder. It needs Node.js 22.20 or newer; on Node.js 20 it copies the files and then stops with an error. It sends anonymous usage statistics to its makers unless you put `DISABLE_TELEMETRY=1` before the command.

## 3. Clone into the skills folder

```sh
# Claude Code
git clone https://github.com/n-kukushkin/broots ~/.claude/skills/broots-family-history

# Codex
git clone https://github.com/n-kukushkin/broots ~/.agents/skills/broots-family-history
```

## 4. As a plugin

In Claude Code:

```text
/plugin marketplace add n-kukushkin/broots
/plugin install broots@broots
```

For Codex, in the terminal:

```sh
codex plugin marketplace add n-kukushkin/broots
codex plugin add broots@broots
```

broots is not in the public directories of Anthropic or OpenAI yet. They review what is submitted.

## 5. By hand

Without a skill, with Python 3.9 or newer. Download "Source code (zip)" from [the releases](https://github.com/n-kukushkin/broots/releases), unpack it and run in that folder:

```sh
python3 run.py start ~/family-history/my-family
```

Open the new folder in any agent that reads and writes files. It works on its own, and you may delete the download. With [pipx](https://pipx.pypa.io): `pipx install git+https://github.com/n-kukushkin/broots`, then `broots start ~/family-history/my-family`.

Without Python: give the agent [the instructions](../broots/guides/start.md) as a file.

## In a new conversation

Open the family folder, start a new conversation and write "continue with broots". In another folder the agent recognises the subject by itself. If it does not, begin with the word broots: "broots, continue with my family".

## Is it connected?

Send this to your agent, translated if you like. It works with and without broots:

> Check whether broots is really connected here. Do not answer from memory: look among your skills and plugins and in the current folder, not in the rest of the computer, and run its "about" command. Tell me in plain words: is it installed, which version, is there a newer one, are you following its instructions in this conversation, in which folder are my family notes and will they stay after it, and what works in this program. If you cannot find it in those places, say "broots is not connected".

A real answer names a version, like 0.8.2, and a folder. An answer without them means that the agent guesses. "Installed" and "followed in this conversation" are two things: a skill can lie in its folder and not be opened.

## Where things are

| | Place | An update |
|---|---|---|
| The skill | the skills folder of your agent | replaces it |
| Each family | a folder of its own: the one you opened, or `~/family-history/NAME` | leaves the record, stories, documents and your own changes as they are |

## Update

Write "update broots". Or: `git -C ~/.claude/skills/broots-family-history pull`, `npx skills update broots-family-history`, `/plugin marketplace update broots`, `codex plugin marketplace upgrade broots`. The agent brings each family folder up to date when you open it. By hand: `python3 run.py update FOLDER` from the new version.

## Remove

Delete the folder `broots-family-history` from the skills folder, or use `npx skills remove broots-family-history`, `/plugin uninstall broots@broots`, `codex plugin remove broots@broots`. The family folders stay.

## What we tested

On 28 December 2026, on one Mac, with version 0.2.0 from GitHub, in empty folders. Claude Code 2.1.358 with Sonnet, Codex 0.180 with its default model.

| Way | Result |
|---|---|
| The sentence, Claude Code | Two runs: first questions to the person after 32 and 48 seconds |
| The sentence, Codex | Two runs: 46 and 41 seconds |
| `npx skills add`, then only "I want to know the history of my great-grandfather" in Russian | Skill opened by both agents, 16 and 20 seconds |
| Clone, plugin of Claude Code, plugin of Codex | Installed, one skill found. No conversation was held with the plugins |
| ZIP, `pip install` | Family folder made |
| Update from an earlier trial version | Record kept, old skill files gone |
| Python missing, an invented soldier from a village | Search begun without it. After 2 minutes 44 seconds the agent had two candidate villages and named two sources it could not open |

On 29 December 2026 again with 0.4.0, on the same Mac, before the repository was public:

| Way | Result |
|---|---|
| The sentence with a few facts, Claude Code with Sonnet, an empty folder. The address led to a local copy of the release | One run, 62 seconds: installed, wrote the record, three stories and a book with tree and map |
| `npx skills add` from a local copy, clone from GitHub, `pip install` | Installed; the demonstration book was built from the clone and after `pip` |
| Update of a 0.3.0 family folder | Record unchanged, the book has the new pages |

Codex was not tried again with 0.4.0. In the runs with the sentence the agents could write only to the current folder, so putting the skill into the home folder by the agent itself is not tested, only by hand. Not tested either: Windows, Linux, the desktop apps, a computer without git.

On 29 December 2026 with 0.5.0, on the same Mac, before the repository was public. The address led to a local copy of the release; the agents got the sentence and four facts about an invented Norwegian family in an empty folder:

| Way | Result |
|---|---|
| The sentence, Claude Code 2.1.358 with Sonnet | One run, 9 minutes, $1.06. It was not allowed to write into the skills folder, put broots beside the family folder and said so. Record with its searches; it opened census pages of the Norwegian archive and kept a woman of the same first name apart |
| The sentence, Codex 0.180 | One run, less than 4 minutes. Skill in the current folder, record, a book. The same candidate kept apart |

On 29 December 2026 with 0.5.1, **from the public address**, on the same Mac, without a GitHub sign-in and without any local copy. The same sentence and facts:

| Way | Result |
|---|---|
| The sentence with "in this folder only", Claude Code 2.1.358 with Sonnet | One run, 4 minutes: skill, family folder and record after the first minute, then a search in the Norwegian archive |
| The sentence as it stands, Claude Code | It tried the skills folder in the home folder. Our trial had nobody to press "allow", so nothing was installed and it went on without broots. In a normal conversation you are asked |
| The sentence, Codex 0.180 | One run, 3 minutes: skill in the current folder, record, a book, one lead kept apart |
| "Read AGENTS.md, choose an open task and prepare a contribution", Codex | One run, less than 3 minutes: chose issue 6, wrote a command with tests and notes. Nothing was sent, as we had asked |

The other ways were not tried again with 0.5.0 or 0.5.1. Its instructions also ran twice in ready family folders with Claude Code: see [the trials](../evals/README.md).

One trap: Claude Code did not load the instructions of a family folder that lay in the system's folder for temporary files. Keep it in your home folder.

## If something goes wrong

- **Too many questions about permissions:** open the agent in the family folder itself. Agents write there more freely than elsewhere.
- **The Mac offers command line tools:** they contain git and Python. You can agree, or refuse and go on without them.
- **"is a git repository":** choose another place for the family.
