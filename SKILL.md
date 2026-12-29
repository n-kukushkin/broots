---
name: broots-family-history
description: Research a person's own family history with them, from one sentence to a family book. Use when someone wants to know about a grandparent, great-grandfather or other ancestor, find birth, marriage, parish or census records, save what relatives remember, understand old family papers or photographs, continue a family tree or an earlier family search, or asks to install or update broots. Works in the person's language. Not for finding living people or their contacts.
---

# broots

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

Read `FOLDER/AGENTS.md` completely and follow it. If it is not there, read `SKILL/broots/guides/start.md`; the other guides lie beside it. It covers the first questions, the search, evidence, privacy, the record and the story. Run the programs from the family folder: `python3 run.py check`. In a folder without `run.py` use `python3 SKILL/run.py`.

Go straight on with what the person asked. If they only asked to install broots, say it is ready and ask whom they would like to know more about.

## 4. Continue and update

- When you open a family folder, compare `version` in `.broots/installed.json` with `SKILL/broots/__init__.py`. If the folder is older, run `python3 SKILL/run.py update FOLDER`. It replaces only what broots wrote: the record, stories, documents and every instruction the person changed stay.
- Look for a new version of broots only when the person asks, or once when they continue a case after a longer break. If SKILL has `.git`: `git -C SKILL fetch --quiet`, then compare `git -C SKILL rev-list --count HEAD..@{u}`. Say in one sentence that there is a new version and what it brings (`CHANGELOG.md`), and update after a yes: `git -C SKILL pull --ff-only`. Installed with the Skills CLI: `npx skills update broots-family-history`. Installed as a plugin: the plugin's own update command. Then update the family folder as above.
- A failed update is not a reason to stop: work on with the version that is there.
