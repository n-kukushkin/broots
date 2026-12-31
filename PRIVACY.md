# Privacy

**What broots sends:** nothing about your family, except feedback you have read and allowed. It has no accounts, no statistics and no server. `broots upstream` contacts GitHub to download other projects or list their releases, only when you run it. `broots sources` and `broots module add` download public guides from there, or from the address of a module you add yourself, and never send your question. `broots about --online` asks which version is the newest and whether yours was withdrawn. And `broots tasks` reads the public list of tasks there (with your `GITHUB_TOKEN`, if you set one). With the skill your agent may do the same once a week.

**Letters to archives:** `broots request` prepares them, keeps your consent and what happened. It cannot send. You send the letter, or your agent does with your mail if you connected it and agreed to this very text. The archive then has your name, your address and what you wrote.

**What your AI service receives:** everything the agent reads or you write to it. That may include documents about living people. Check the terms of the service, especially storage and training, before you give it such papers.

**What stays on your computer:** the family folder, when you work with Claude Code or Codex. In Claude Cowork the conversation and its files are kept in your Claude account. `broots start` adds a `.gitignore` that keeps all of it out of git.

Some files there are easy to forget: `requests.jsonl` and `requests/` hold your letters and consents, `tree/` every change of an imported tree, and `.broots/index.sqlite` a searchable copy of all texts with some earlier versions, so a sentence you deleted may still be in it. Delete `.broots` and it is made anew without them. `broots backup` puts what is written, without earlier versions and without hidden files, into one file **that is not encrypted**. Nothing broots writes is encrypted: use the encryption of your computer.

## Living people

- The instructions tell the agent not to look for contacts of living people and to keep them out of letters and public pages. An instruction is not a guarantee: in our trials an agent sometimes named a possibly living person.
- `broots book` leaves out everyone not marked as deceased and refuses to write a book in which it still finds their full names. It cannot recognise a first name alone, a pet name, a description or a face in a picture. See [what it does not catch](docs/BOOK.md#living-people).
- Read every book and letter yourself before you share it.

## Before sharing a family export

For a local family folder, include `--family .` with `--sharing` to check names from local records, person tables and imported trees in memory. Each family keeps its own record. No central name list is needed. The check ignores Latin accents, common Arabic and Hebrew vowel marks, and Arabic letter stretching when comparing names. This can produce extra matches. It leaves the original spelling untouched.

Try the [extra checks for family text and HTML](docs/COMMANDS.md#review-a-family-export-before-sharing) with `broots privacy --sharing`. They flag possible recent dates and street addresses for your review. They do not remove information or determine who is alive.

## Before you publish a repository

`broots privacy` looks for words from your own list, email addresses, phone numbers and home paths, including git history. It finds only what is on the list or fits its patterns.

## When you say what broots was like

Your agent may ask you once how it went. What you answer stays in a file on your computer. If you want to pass it on, you see the complete text first, and `broots feedback` refuses a text with names from your record, or with a full date before last year in one of the usual spellings. It cannot know every spelling, so read the text you are shown; a single name in small letters it only points out, because it may be an ordinary word, and a name of one letter it does not notice. It then prints a link to a filled form, and you press the button yourself; or your agent sends it with your GitHub account if you tell it to. There is no other way in which feedback leaves your computer.

## When you contribute

Issues, discussions and pull requests are public for good, and copies stay in forks and e-mails even after deletion. Your agent may propose an improvement of broots after a search. It has to show you the text and wait for your yes, and nothing of your family belongs in it. See [the instruction](broots/guides/contribute.md). If something slipped through, report it as described in [security](SECURITY.md): private data is removed first and discussed afterwards.
