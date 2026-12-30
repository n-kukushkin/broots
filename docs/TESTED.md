# What is tested

broots is in Early Access. This page says what we tried ourselves and what nobody has tried yet. How the instructions behave is in [the trials](../evals/README.md).

| | Tested | Not tested |
|---|---|---|
| **Installing with one sentence** | Claude Code and Codex, one run each on a Mac with 0.5.1 from this address, without a GitHub account: installed, record written, search done in 3 to 4 minutes. For Claude Code we had added "in this folder only" | The plain sentence in Claude Code with a person who presses "allow"; Linux and Windows with an agent, the desktop apps, a computer without git, a conversation with a plugin |
| **`npx skills`, and an update** | 0.11.0 installed and updated to 0.12.0; a new research begun and continued in a second conversation with Claude Code, 39 and 44 seconds | The same with Codex |
| **Claude Cowork** | One conversation on claude.ai, where Claude works on a computer in the cloud: installed by the sentence, a told family understood, web search, a small GEDCOM file, a book | Installing as a plugin, a folder connected from your computer, going on in a new conversation, updating |
| **Asking archives, returning, the index** | Automatic tests, invented families, four independent reviews before the release | A real letter to a real archive; months of work |
| **A family tree from a file** | Two exports of one real MyHeritage tree with 1,200 people went in and out without loss, and invented broken files | Files of other programs; an upload into another site |
| **Four ways to begin** | One run each with invented families: only a first name (Claude Code, half a minute to three useful questions); memories and pictures, in Italian (Codex); 1,400 files, and a GEDCOM file with 910 people (Claude Code, about two minutes each) | Real families of people we do not know |
| **Programs** | More than <!--tests-->500<!--/--> automatic tests with Python 3.9 and 3.14, on Linux and Windows for every change and on a Mac every week | Large real families; other browsers than Chrome; a real phone; screen readers |
| **A release** | 0.13.0 was the first one built on GitHub: digest and proof of origin were checked after a download on a Mac | Taking a version back |
| **Living people stay out** | Four independent reviews tried to get an invented living person into a book. What they found is corrected and is now part of the tests | Every way to describe a person in words. See the limits in [the book](BOOK.md#living-people) |
| **Regional knowledge** | kinship, in two trials; <!--countries with sources-->six<!--/--> countries of our own, whose sources say one by one how far we tried them; a trial module for Italy made by an agent that knew only [our guide](MODULES.md) | Any other region |
| **Stories** | Five chapters of one invented family, written by us | The guide for writing with somebody else's family; the version for children with children; the English by a native reader |
| **Better findings than without broots** | Not shown, see the next part | |

## Installing, version by version

28 and 29 December 2026. Except Cowork, all on one Mac with Claude Code 2.1.358 (Sonnet) and Codex 0.180. "The sentence" is the one in [Start](../README.md#start).

| Version | Way | Result |
|---|---|---|
| 0.2.0 | The sentence, two runs each | First questions to the person after 32 and 48 seconds (Claude Code), 46 and 41 seconds (Codex) |
| 0.2.0 | Clone, plugins, ZIP, `pip install` | Installed; one skill found. No conversation was held with the plugins |
| 0.2.0 | A computer without Python | The search began without it |
| 0.4.0 | The sentence with a few facts, Claude Code | 62 seconds: record, three stories, a book |
| 0.4.0 | Update of a family folder from 0.3.0 | Record unchanged |
| 0.5.0 | The sentence and four facts, from a local copy | Claude Code 9 minutes and $1.06: it was not allowed to write into the skills folder, put broots beside the family folder and said so. Codex less than 4 minutes |
| 0.5.1 | The sentence from the public address, without a GitHub account; for Claude Code with "in this folder only" | Claude Code 4 minutes, Codex 3 minutes: skill, record and a first search |
| 0.5.1 | The plain sentence, Claude Code, with nobody to press "allow" | Nothing was installed; the agent went on without broots. You are asked, so say yes to the download |
| 0.8.0 | Claude Cowork on claude.ai with Opus 5.6, one conversation | Installed in less than two minutes, a GEDCOM text of two people taken in, a book made. It met a mistake that 0.8.1 corrects |
| 0.11.0 to 0.12.0 | `npx skills add`, then an update, Claude Code | A new research begun and continued in a second conversation, 39 and 44 seconds |

A result of an older version is not a promise for the newest one.

## Does it give better results?

**Not shown.** In small invented cases the same AI model without any instructions answered as well as with ours or with kinship, and cost less. The visible difference so far is a tidy written record. We designed and graded those trials ourselves. Harder ones are planned for January 2027.

## Tell us what happened to you

One sentence helps: what you use (for example the Claude app on Windows), and where it stopped. Write it in [Discussions](https://github.com/n-kukushkin/broots/discussions), or tell your agent "I want to send feedback about broots": it shows you the text first and leaves your family out.
