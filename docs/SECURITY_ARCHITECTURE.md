# How broots is protected

Why: [what can go wrong](THREAT_MODEL.md). When something did: [incidents](INCIDENT_RESPONSE.md).

## From a change to your computer

```mermaid
flowchart LR
  change[Pull request] --> tests[Tests, English, private data, keys]
  change --> judge[Judge of risk, taken from main]
  judge -- high --> review[Independent review of this commit]
  tests --> main
  judge -- low --> main
  review --> main
  main --> tag[Tag, cannot be moved]
  tag --> build[Built and signed by GitHub]
  build --> release[Release, cannot be changed]
  build --> branch[Branch plugin for the catalogues]
```

| Level | What | Needs |
|---|---|---|
| Low | Texts for people, invented examples, added tests | The checks |
| Medium | Other programs, data that agents read, cases of the trials, tests that start a program | The checks; from outside also a review |
| High | Instructions for agents, what people paste or open in a browser, installing and updating, consent and privacy, workflows and checks, anything that opens the network, starts programs or deletes, a weaker test | A review of exactly this commit by somebody who did not write it |

`ci/risk.py` decides by files and lines. It asks no model and costs nothing. The workflow starts after the tests and is then taken from `main`, as is the judge; it compares two fixed commits, never opens the code of the change, and puts its answer as a mark on the commit. The review is a comment that begins with "Independent review" and names who wrote and who looked; a new commit needs a new one. After a review, or when one is taken back, the judge is asked again by hand, which needs the right to write here. The mark belongs to the commit, not to the pull request: if the judge sees the same commit in two open pull requests it gives no green mark, but one opened later shows the mark that its commit already has.

## Switched on at GitHub

Looked up through its interface on 29 December 2026:

- History of `main` and `plugin` cannot be rewritten or deleted, tags `v*` cannot be moved or deleted, releases cannot be changed afterwards. No exceptions, for the owner neither; the owner could only switch the rule off, and that is written into the log.
- Since 30 December 2026: `main` takes changes only through a pull request with the marks `tests passed` and `risk review`, both set by GitHub Actions. No exceptions here either; in an emergency the owner can switch the rule off, and the log shows it.
- Actions: only those of GitHub, each fixed to a commit; reading rights by default; runs of people from outside wait for a yes.
- Search for keys with refusal at the push, private reports of weaknesses, warnings about dependencies, CodeQL for Python and workflows.

**Not there:** a second human being. GitHub does not let an owner approve their own change, so the review is a check of our own and no approval. Keys of unknown services are not recognised.

## Why no more tools

Ruff, Bandit, Gitleaks, pip-audit, actionlint and Scorecard were considered. broots has no packages to audit; CodeQL and the search for keys cover the same ground without a program of strangers in our checks; the rules for workflows are thirty lines in `ci/check.py`. This changes with the first dependency.

## Check a release

```sh
gh release download v0.13.0 --repo n-kukushkin/broots --pattern broots-plugin.zip
gh attestation verify broots-plugin.zip --repo n-kukushkin/broots
```

It says from which commit and by which workflow the file was made. Releases before 0.13.0 have no such proof.

## The code of others

broots has one way to take it: `upstream`. The lock names project, commit and digest; `check` compares without running anything; `update` changes the lock only after the checks; `rollback` goes back. kinship is optional and never changed. DeepHoard is only listed, its updates are refused. A country module from outside is data: it is checked against the format and runs nothing.

## Before there is a service

None of this exists. Whoever builds an MCP server, an interface, a hosted service, or agents that work alone needs these first:

1. **One folder, one family, one key.** A family is chosen by who is asking and never by a name in the request. No path and no command comes from outside.
2. **Reading first.** Writing is a right of its own, with the revision that was read and a key that makes a repeated request harmless.
3. **Consent stays with a person.** Sending, attaching, publishing and paying are proposals until somebody signed in has said yes to this very content. An agent cannot say yes for them, and a text from outside cannot ask for it.
4. **Living people** are left out of every answer unless the family itself is asking.
5. **Limits** for time, size, number and money, and a stop that works at once.
6. **A log** of who did what to which record, without the contents and without keys.
7. **Deleting and taking away:** the whole family as files, and gone from the copies after a named time.
8. **Money** in a separate service that sees no family data. Nothing of the kind is being built.
