# Install, update, remove

All ways lead to the same single skill, `broots-family-history`. It opens its other guides by itself. Take the first way unless you have a reason not to.

## 1. Ask your agent

Open a new, empty folder in Claude Code or Codex ([where to get them, step by step](../README.md#start)) and send:

```text
Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.
```

The agent asks for permission to download, puts the skill into its skills folder and goes on with your question in the same conversation.

## Claude Cowork

You do not need Claude Code. Cowork is part of the Claude app and of claude.ai on paid plans. What follows comes from Anthropic's documentation, read on 29 December 2026; we tried a small part of it ourselves.

1. Make an empty folder on your computer, for example "Family".
2. Open the Claude app and choose **Cowork** at the message box. If there is no such choice, go on in an ordinary conversation.
3. **Before you send anything, add that folder.** Claude reaches a folder on your computer only through its app, installed and open. In a browser alone, or without a folder, ask for the file `family.md` at the end and keep it: Cowork often works on a computer in the cloud.
4. Send the same sentence as above.

- **Later, if you like:** to have broots in every new conversation, open Customize, then Plugins, then Add, then "Add marketplace", and write `n-kukushkin/broots`. Or download `broots-cowork.zip` from [the newest release](https://github.com/n-kukushkin/broots/releases) and choose "Upload plugin". An uploaded file does not update itself; a marketplace can be checked for updates there.
- If the agent says that it cannot reach GitHub, look at Settings, Capabilities, "Use the internet while making files".

We held one conversation on claude.ai this way. It ended with the file `family.md` and the warning that this workspace is temporary. A connected folder, a plugin and going on in a new conversation are not tried yet: [what is tested](TESTED.md).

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

A real answer names a version, like <!--version-->0.13.0<!--/-->, and a folder. An answer without them means that the agent guesses. "Installed" and "followed in this conversation" are two things: a skill can lie in its folder and not be opened.

## Where things are

| | Place | An update |
|---|---|---|
| The skill | the skills folder of your agent | replaces it |
| Each family | a folder of its own: the one you opened, or `~/family-history/NAME` | leaves the record, stories, documents and your own changes as they are |

## Update

Write "update broots". Or: `git -C ~/.claude/skills/broots-family-history pull`, `npx skills update broots-family-history`, `/plugin marketplace update broots`, `codex plugin marketplace upgrade broots`. The agent brings each family folder up to date when you open it. By hand: `python3 run.py update FOLDER` from the new version.

## Remove

Delete the folder `broots-family-history` from the skills folder, or use `npx skills remove broots-family-history`, `/plugin uninstall broots@broots`, `codex plugin remove broots@broots`. The family folders stay.

## If something goes wrong

- **Too many questions about permissions:** open the agent in the family folder itself. Agents write there more freely than elsewhere.
- **The Mac offers command line tools:** they contain git and Python. You can agree, or refuse and go on without them.
- **"is a git repository":** choose another place for the family.
- **The agent forgets its instructions:** do not keep the family in a folder for temporary files. Claude Code did not read them there. A folder in your home folder is right.
- **Something else:** [tell us where it stopped](TESTED.md#tell-us-what-happened-to-you).
