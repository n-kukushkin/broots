# Security

broots is an Early Access version. Only the latest release and `main` are supported.

## Reporting

Use **Security → Report a vulnerability** on the GitHub page of this repository. If that button is missing, open an issue that says only "security contact needed", without details. Never attach real family data. We aim to answer within a week, and we name you in the release notes if you like.

## What counts

- A program that shows, copies or sends data it promises to protect: a hidden person in a book, a write outside the chosen folder, a changed archive.
- A family file that makes `book`, `inventory` or `impact` run code or read other files.
- An instruction in `SKILL.md` or a guide that could make an agent harm its user, or that a document could abuse.
- An `upstream` command that installs something other than the pinned files.

## What broots does not protect against

- **Instructions hidden in documents.** An AI agent can be misled by text in a scan or a web page. Run it with the permissions you would give a stranger, and approve letters, payments and publishing yourself.
- **Code of other projects.** `upstream` checks that files match the pinned version. It does not make them safe. `check --run` executes them with your rights.

## Changes from outside

A skill is a text that acts on your computer. Every change is read before it is merged, and checks of outside changes run without secrets and without the right to write. Install from this repository, not from copies you do not know.
