# Privacy

**What broots sends:** nothing about your family. It has no accounts, no statistics and no server. `broots upstream` contacts GitHub to download other projects or list their releases, only when you run it. `broots sources` and `broots module add` download public guides from there, and never send your question. And `broots tasks` reads the public list of tasks there (with your `GITHUB_TOKEN`, if you set one). With the skill your agent may ask GitHub whether there is a new version.

**What your AI service receives:** everything the agent reads or you write to it. That may include documents about living people. Check the terms of the service, especially storage and training, before you give it such papers.

**What stays on your computer:** the family folder, when you work with Claude Code or Codex. In Claude Cowork the conversation and its files are kept in your Claude account. `broots start` adds a `.gitignore` that keeps all of it out of git.

## Living people

- The instructions tell the agent not to look for contacts of living people and to keep them out of letters and public pages. An instruction is not a guarantee: in our trials an agent sometimes named a possibly living person.
- `broots book` leaves out everyone not marked as deceased and refuses to write a book in which it still finds their full names. It cannot recognise a first name alone, a pet name, a description or a face in a picture. See [what it does not catch](docs/BOOK.md#living-people).
- Read every book and letter yourself before you share it.

## Before you publish a repository

`broots privacy` looks for words from your own list, email addresses, phone numbers and home paths, including git history. It finds only what is on the list or fits its patterns.

## When you say what broots was like

Your agent may ask you once how it went. What you answer stays in a file on your computer. If you want to pass it on, you see the complete text first, and `broots feedback` refuses a text with names or full dates from your record. It then prints a link to a filled form, and you press the button yourself; or your agent sends it with your GitHub account if you tell it to. There is no other way in which feedback leaves your computer.

## When you contribute

Issues, discussions and pull requests are public for good, and copies stay in forks and e-mails even after deletion. Your agent may propose an improvement of broots after a search. It has to show you the text and wait for your yes, and nothing of your family belongs in it. See [the instruction](broots/guides/contribute.md). If something slipped through, report it as described in [security](SECURITY.md): private data is removed first and discussed afterwards.
