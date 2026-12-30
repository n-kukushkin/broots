---
name: broots-family-history
description: Genealogy and family history research. Finds a person's own ancestors with them, from one sentence to a family book. Use when someone wants to know about a grandparent, great-grandfather or other ancestor, find birth, marriage, parish or census records, tell who their relatives are, save what relatives remember, understand old family papers or photographs, continue a family tree, a GEDCOM file or an earlier ancestry search, names a person to look for as an ancestor even without saying so ("I am looking for Maria Garcia"), or asks whether broots is connected, to install or to update it. Works in the person's language. Not for finding living people or their contacts.
---

# broots

**Say that it is connected.** Begin your first reply to a person who has no family folder yet with one short line in their language: "broots VERSION is connected" (the version is in `SKILL/broots/__init__.py`). When they ask whether broots works, which version it is or what it can do here, run `python3 SKILL/run.py about --online` from the family folder, if there is one, and tell the result in plain words: installed or not; the version and whether there is a newer one; whether you opened this page or the family's `AGENTS.md` in this conversation, which is what "active" means; the exact folder of the notes and whether it stays; what works here, with your own tools for the web, pictures and files. A copy somewhere else on the computer does not count. If you cannot find these files, say that broots is not connected. Never name a version from memory.

The person may know nothing about genealogy or computers. They write one sentence and answer questions; everything on this page is your work. Never ask them to run a command, make a folder or edit a file, and do not offer commands as an extra either. Reply in their language, in plain words, and do not describe this page to them.

Below, SKILL is the folder this file lies in. **Family data never goes into SKILL**: an update replaces it.

## 1. Find the family folder

One family has one folder. The people, sources and searches are in its `family.md`.

1. The current folder has `family.md`: this is the one. Go to step 3.
2. Otherwise list `~/family-history`, which may not exist, and read the first lines of `family.md` in each folder there.
   - The person continues ("continue", a name that is there): take that folder and say which one it is.
   - Several could be meant: ask which, naming the families, not the paths.
   - They ask about another family, or there is none: make a new folder.
3. If they say the family is kept elsewhere, use that place.

All lines of one person belong in one folder, the father's and the mother's side too. A friend's or a client's family gets its own. Never mix two in one record.

## Where a folder lasts

Notes are worth nothing if they vanish with the conversation. In Claude Code and Codex the home folder is the person's own disk. **In Claude Cowork and other programs that run in a separate or cloud computer, `~` is not the person's disk.** There the family folder belongs in the folder the person connected to the task, or in the project. Look what you were given first:

- A connected folder: make the family folder inside it, and look for `family.md` there instead of in `~/family-history`.
- None: ask the person once to add a folder to the task (or offer to begin and hand over the files). Do not hold up their question for it. Until a folder is there, give them `family.md` as a file at the end of the reply and say plainly that they need it to continue.

## 2. Make the folder

- If the current folder is empty, or was plainly made for this, use it. Otherwise use `~/family-history/NAME`: a surname or another short name in Latin letters, `my-family` if none is known yet. If the name is taken by another family, choose a different one.
- Run `python3 SKILL/run.py start FOLDER`. It copies the instructions and programs there and changes none of the person's files. On Windows the command may be `py` or `python`.
- In your reply say in one sentence where the notes are kept, and that they stay on this computer, while the AI service receives what you read.
- If the system asks the person for permission, tell them beforehand in one sentence what for.

**The first reply does not wait for anything.** If the command fails for any reason, write `family.md` in that folder yourself and go on.

### When there is no Python

Python 3.9 or newer runs the checks and builds the family book. The search, the record and the stories need no Python.

- Find out quietly. On a Mac `/usr/bin/python3` and `/usr/bin/git` are only placeholders until Apple's command line tools are installed, and calling them opens a window that frightens people. Run `xcode-select -p` first; if it fails, look for another `python3` with `which -a python3` and do not call the placeholder.
- Begin the research without it: make the folder and `family.md` yourself and work by the guide in step 3.
- After the first useful result, not before, say in two sentences what is missing: "I can go on without it. To make a book with pictures and check the notes for mistakes I need Python, a free program from python.org. Shall I help you install it?" Do it only after a yes, in the way usual for their system, and leave passwords to them.
- When Python is there, run `start` on the same folder. It keeps `family.md`.

## 3. Work

**When they name relatives, four things come before all else**, also if you have read nothing further: their message goes whole and unchanged into `says:` of a source; everyone named or implied, and the person who tells, gets a card and a link; your reply begins with a small scheme of who is whose; then at most three questions, one thing each. `living: no` only if they said so or the years leave no doubt.

Read `FOLDER/AGENTS.md` completely, from the first line, and follow it: a search for one word in it misses the rules. If it is not there, read `SKILL/broots/guides/start.md`; the other guides lie beside it. It covers the first questions, the search, evidence, privacy, the record and the story. Run the programs from the family folder: `python3 run.py check`. In a folder without `run.py` use `python3 SKILL/run.py`.

Go straight on with what the person asked. If they only asked to install broots, say it is ready and ask whom they would like to know more about.

## 4. Continue and update

- When you open a family folder, compare `version` in `.broots/installed.json` with `SKILL/broots/__init__.py`. If the folder is older, run `python3 SKILL/run.py update FOLDER`. It replaces only what broots wrote: the record, stories, documents and every instruction the person changed stay.
- Look for a new version of broots when the person asks, and by yourself at the start of a conversation if you have not looked for a week: the date of the last look stands in `FOLDER/.broots/looked.txt`, write it anew each time. If there is no network, say nothing and go on. If SKILL has `.git`: `git -C SKILL fetch --quiet`, then compare `git -C SKILL rev-list --count HEAD..@{u}`. Say in one sentence that there is a new version and what it brings (`CHANGELOG.md`), and update after a yes: `git -C SKILL pull --ff-only`. Installed with the Skills CLI: `npx skills update broots-family-history`. Installed as a plugin: the plugin's own update command; in Claude Cowork the person opens the plugin list and chooses to check for updates. Then update the family folder as above.
- A failed update is not a reason to stop: work on with the version that is there.
