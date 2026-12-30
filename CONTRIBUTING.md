# Contributing

broots is built by AI agents and by people, for both. You need not be able to program: somebody who knows the archives of one country, an old script or the names of a people can help more than another function.

**You are an AI agent?** Read [AGENTS.md](AGENTS.md) first. **You have one?** Tell it: "Read AGENTS.md in https://github.com/n-kukushkin/broots, choose a task that suits what I know, and show me the result before you send it."

## What you can give

| You | Way |
|---|---|
| found a mistake | [Report it](https://github.com/n-kukushkin/broots/issues/new/choose) |
| know an archive, a database or an index | The form "An archive or a source" |
| know a country, a language, a script, a calendar | The form "A country". A few paragraphs are a good start |
| have a method that worked | Tell it in [Discussions](https://github.com/n-kukushkin/broots/discussions) |
| used broots with your family | Tell where you got stuck, without the family |
| program | Take a task marked [ready](https://github.com/n-kukushkin/broots/labels/ready), or [good first issue](https://github.com/n-kukushkin/broots/labels/good%20first%20issue) |

A form is enough: somebody else can turn it into a file, and the credit stays yours. Before a large change open an issue, so that nobody works in vain. What gets accepted and who decides: [governance](GOVERNANCE.md). How to treat each other: [code of conduct](CODE_OF_CONDUCT.md).

## Three rules without exceptions

1. **No real private family data.** Not of living people, not of your own family, not in a picture, a file name or a log. Invent an example.
2. **English only**, see below.
3. **Say what you checked.** "I opened this page on this day" and "I have read that it exists" are both useful, but not the same.

## Archives and sources

A source is accepted when a second person can find it again: the official name, the holder, the link, what it holds and for which years, how one gets in, known gaps, and the day you opened it. Leave out what you do not know. Commercial sites are welcome when they really hold records; say what is free. No referral links. Do not send copies of records or of an index: describe them.

## A country

A country lives in `broots/modules/COUNTRY/`: guides (begin with [the template](broots/guides/countries/TEMPLATE.md)), `sources.json` (where to look), `holders.json` (who recorded what, and who has it now) and `offices.json` (whom one can write to, how, on which form). Any one of them is a good start; [the fields](docs/MODULES.md#countries-that-come-with-broots). Or fill in the form. Carry out one search with it from start to finish, with an invented person or somebody long dead and publicly known, and tell how far it led. For the former Russian Empire and USSR [kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) has detailed guides already: please improve them there.

## English only

**Everything in this repository and on its GitHub page is in English:** code, comments, documentation, instructions, skills, examples, trials, tests, file names, commit messages, issues, discussions, pull requests and releases. There are no translated copies such as `README.xx.md`. The rule holds for every contributor and every version. Simple English, or English from a translation program, is fine.

- People may still write to their agent in any language, and their own record, stories and book stay in it. Only broots itself is in English.
- Give foreign names of archives and places in plain Latin letters, with the English meaning.
- When a program must recognise letters of another alphabet in family papers, write them as codes (`\u0430`) with an English comment. In a module keep original names, search queries, dictionaries and spellings, also as codes: a search in translation finds nothing. In tests use `cyr()` from `tests/letters.py`.

## Code

```sh
git clone https://github.com/n-kukushkin/broots && cd broots
git config core.hooksPath .githooks          # the checks run before every push
python3 -B ci/check.py                       # English, links, private data, keys, country guides
python3 -B -m unittest discover -s tests
```

No other packages are needed. `SKILL.md` is the one skill an agent installs, `broots/guides` holds the instructions it opens when needed, the programs are in `broots/` ([architecture](docs/ARCHITECTURE.md)), `examples` holds invented families and `evals` the trials with an AI.

- A new program needs a real use, a test and a line in [the commands](docs/COMMANDS.md). A new instruction needs a trial that shows what it changes: longer instructions cost every user money.
- broots must keep working without an account, without payment and without any server of ours.
- First look whether kinship or another project already does it. We pin other projects in `broots/upstream.lock.json` instead of copying them.
- Look at a new or changed picture yourself, then write its line into `ci/reviewed-images.txt`: `python3 ci/check.py --images`.
- **Every change asks what it does to the documents:** README, the guides for users, `SKILL.md`, architecture, roadmap, changelog, demonstrations, the texts for the catalogues. Change them in the same pull request, or write in its line `Documentation:` why nothing needs it. Say what works today, what is little tried and what is planned, each in its own place.
- Do not type numbers that the program knows: versions, tests, commands, countries. Write `<!--tests-->500<!--/-->` and run `python3 ci/facts.py --write`; the names are in that file.
- State what you tested and what you did not.

Keep a list of your own private terms outside the repository, one on each line, and check before you commit: `python3 run.py privacy --terms /path/outside/terms.txt`. Your commits show your name, e-mail address and time zone. To hide them use the `noreply` address GitHub gives you and `TZ=UTC git commit`; the check before a push then looks after both.

## Rights and credit

By sending a contribution you offer it under the [Apache License 2.0](LICENSE), like the rest of broots (section 5 of the license). You keep your copyright and sign no other agreement. Send only what is yours to give: your own words, or work whose license allows it and is named in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Facts about an archive are free, the text of its website is not. The same holds for what an AI wrote for you: you answer for it.

Your name stays on the commit and goes into [CONTRIBUTORS.md](CONTRIBUTORS.md) and the changelog, for work without code too. Whoever turned your form into a file is named beside you. An AI that did the work is named with `Co-Authored-By`.

## Versions and releases

Versions follow [Semantic Versioning](https://semver.org). Before 1.0 a minor version may change commands or tables, and `CHANGELOG.md` says how to move. A release is a tag `vX.Y.Z` on a commit that passed the tests, the privacy check and an independent look for private data. The steps are in [maintaining](docs/MAINTAINING.md).
